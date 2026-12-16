"""Historical memory preparation + retention lifecycle (Phase 3).

Eligibility (ALL required): incident closed, root cause
``human_verified``, outcome carries human verification evidence, and
the linked decision is ``human_approved``. Live/open/unverified
records and the evaluation answer key are never ingested.

Deduplication: a stable ``retention_key`` (``incident:outcome``) and
Hindsight ``document_id`` (``incident-outcome``, supported by the
installed hindsight-client 1.3.2) are used, and an already-``retained``
tracking row is skipped. The provider offers no exactly-once
guarantee for ambiguous failures (e.g. timeout after the server
accepted the write), so a ``failed`` row is retried deliberately by
an operator rather than automatically re-sent in a loop.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import utcnow
from app.models.decision import Decision
from app.models.incident import Incident
from app.models.memory_retention import (
    STATUS_FAILED,
    STATUS_NOT_REQUESTED,
    STATUS_PENDING,
    STATUS_RETAINED,
    MemoryRetention,
)
from app.models.outcome import Outcome


def retention_key_for(incident_id: str, outcome_id: str) -> str:
    return f"{incident_id}:{outcome_id}"


def document_id_for(incident_id: str, outcome_id: str) -> str:
    return f"{incident_id}-{outcome_id}"


def _safe_error(exc: Exception) -> str:
    # Type + message only; truncated. SDK errors must not carry keys.
    return f"{type(exc).__name__}: {exc}"[:500]


def build_memory_content(
    incident: Incident, outcome: Outcome, decision: Decision | None
) -> tuple[str, dict[str, str]]:
    """Stable, self-describing memory text + string metadata for Hindsight."""
    attempts = incident.resolution_attempts or []
    failed = [a for a in attempts if isinstance(a, dict) and a.get("result") == "failed"]
    worked = [a for a in attempts if isinstance(a, dict) and a.get("result") == "worked"]

    def fmt(items: list[dict]) -> str:
        return "; ".join(
            f"{a.get('action')} ({a.get('result')})" for a in items
        ) or "none recorded"

    checks = "; ".join(str(c) for c in (incident.investigation_checks or [])) or "none recorded"
    started = incident.started_at.isoformat() if incident.started_at else "unknown"
    content = "\n".join([
        f"[{incident.incident_id}] Human-verified incident experience.",
        f"Outcome: {outcome.outcome_id}",
        f"Date: {started}",
        f"Service: {incident.service} | Signal: {incident.signal} | Severity: {incident.severity}",
        f"Title/symptoms: {incident.title}",
        f"Observed log: {incident.observed_log}",
        f"Observed metrics: {incident.observed_metrics}",
        f"Confirmed root cause (human verified): {incident.confirmed_root_cause}",
        f"Investigation checks: {checks}",
        f"Failed attempts: {fmt(failed)}",
        f"Successful attempts: {fmt(worked)}",
        f"Verified decision ({decision.approval if decision else 'none'}): "
        f"{decision.action if decision else 'none'}",
        f"Verified outcome: {outcome.action_taken} — effectiveness: {outcome.effectiveness}",
        f"Verification evidence: {outcome.verification}",
        f"Lesson: {outcome.lesson}",
    ])
    metadata = {
        "source_incident_id": incident.incident_id,
        "outcome_id": outcome.outcome_id,
        "service": incident.service,
        "signal": incident.signal,
        "root_cause_status": incident.root_cause_status,
    }
    return content, metadata


def eligible_experiences(session: Session) -> list[tuple[Incident, Outcome, Decision | None]]:
    """All DB experiences meeting every eligibility condition."""
    stmt = (
        select(Incident, Outcome, Decision)
        .join(Outcome, Outcome.incident_id == Incident.incident_id)
        .outerjoin(Decision, Decision.decision_id == Outcome.decision_id)
        .where(
            Incident.status == "closed",
            Incident.root_cause_status == "human_verified",
            Outcome.verification.is_not(None),
            Outcome.verification != "",
        )
        .order_by(Incident.incident_id.asc(), Outcome.outcome_id.asc())
    )
    results = []
    for incident, outcome, decision in session.execute(stmt).all():
        if decision is not None and decision.approval != "human_approved":
            continue
        if decision is None and outcome.decision_id is not None:
            continue  # dangling reference cannot be verified
        results.append((incident, outcome, decision))
    return results


def get_or_create_retention(
    session: Session, incident: Incident, outcome: Outcome, bank_id: str
) -> MemoryRetention:
    key = retention_key_for(incident.incident_id, outcome.outcome_id)
    stmt = select(MemoryRetention).where(
        MemoryRetention.outcome_id == outcome.outcome_id,
        MemoryRetention.bank_id == bank_id,
        MemoryRetention.retention_key == key,
    )
    row = session.scalar(stmt)
    if row is None:
        row = MemoryRetention(
            retention_id=f"RET-{uuid.uuid4().hex[:8].upper()}",
            incident_id=incident.incident_id,
            outcome_id=outcome.outcome_id,
            bank_id=bank_id,
            retention_key=key,
            status=STATUS_NOT_REQUESTED,
            attempt_count=0,
        )
        session.add(row)
        session.flush()
    return row


def attempt_retention(
    session: Session,
    row: MemoryRetention,
    incident: Incident,
    outcome: Outcome,
    decision: Decision | None,
    memory_service,
) -> MemoryRetention:
    """One bounded retention attempt. Updates the tracking row truthfully:
    ``retained`` only after the SDK call succeeds."""
    if row.status == STATUS_RETAINED:
        return row  # idempotent: never re-send a confirmed retention
    if not getattr(memory_service, "enabled", False):
        row.status = STATUS_NOT_REQUESTED
        row.last_error = "Memory mode disabled; retention not attempted."
        session.commit()
        return row

    content, metadata = build_memory_content(incident, outcome, decision)
    row.status = STATUS_PENDING
    row.attempt_count = (row.attempt_count or 0) + 1
    session.commit()

    result = memory_service.retain(
        content,
        context=f"AetherOps verified incident {incident.incident_id}",
        document_id=document_id_for(incident.incident_id, outcome.outcome_id),
        metadata=metadata,
    )
    if result.stored:
        row.status = STATUS_RETAINED
        row.retained_at = utcnow()
        row.last_error = None
    else:
        row.status = STATUS_FAILED
        row.retained_at = None
        row.last_error = (result.detail or "Hindsight retain failed")[:500]
    session.commit()
    session.refresh(row)
    return row


def ingest_eligible_experiences(session: Session, memory_service, bank_id: str) -> dict:
    """Retain every eligible experience (or report disabled-mode skips)."""
    experiences = eligible_experiences(session)
    summary = {"eligible": len(experiences), "retained": 0, "failed": 0,
               "skipped_disabled": 0, "already_retained": 0}
    if not getattr(memory_service, "enabled", False):
        summary["skipped_disabled"] = len(experiences)
        return summary
    for incident, outcome, decision in experiences:
        row = get_or_create_retention(session, incident, outcome, bank_id)
        session.commit()
        if row.status == STATUS_RETAINED:
            summary["already_retained"] += 1
            continue
        attempt_retention(session, row, incident, outcome, decision, memory_service)
        if row.status == STATUS_RETAINED:
            summary["retained"] += 1
        else:
            summary["failed"] += 1
    return summary


def verify_recall(memory_service, incident_id: str, outcome_id: str) -> bool:
    """True iff a recall for the incident surfaces its outcome text."""
    result = memory_service.recall(f"{incident_id} {incident_id} verified root cause outcome")
    if result.status != "ok":
        return False
    return any(
        incident_id in item.text and outcome_id in item.text for item in result.results
    )
