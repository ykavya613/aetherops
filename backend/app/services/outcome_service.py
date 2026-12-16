"""Verified outcome submission (Phase 3).

SQLite is committed first (decision + outcome + incident update +
retention tracking row in one transaction). Only afterwards is
Hindsight retention attempted, so an external failure can never lose
a verified outcome — it is recorded as a retryable ``failed`` row.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import ensure_utc, utcnow
from app.models.decision import Decision
from app.models.incident import Incident
from app.models.memory_retention import STATUS_NOT_REQUESTED
from app.models.outcome import Outcome
from app.schemas.outcome import OutcomeCreateRequest
from app.services import memory_ingestion_service as ingestion


class DuplicateOutcomeError(ValueError):
    pass


def _unique_id(session: Session, model, pk: str, prefix: str) -> str:
    while True:
        candidate = f"{prefix}-{uuid.uuid4().hex[:8].upper()}"
        if session.get(model, candidate) is None:
            return candidate


def submit_verified_outcome(
    session: Session,
    incident: Incident,
    payload: OutcomeCreateRequest,
    *,
    bank_id: str,
    memory_service,
) -> dict:
    # Duplicate guard: same incident + same action already recorded.
    existing = session.scalar(
        select(Outcome).where(
            Outcome.incident_id == incident.incident_id,
            Outcome.action_taken == payload.action_taken,
        )
    )
    if existing is not None:
        raise DuplicateOutcomeError(
            f"An outcome with this action already exists for {incident.incident_id} "
            f"({existing.outcome_id}); duplicate submission rejected."
        )

    verified_at = payload.verified_at or utcnow()
    if incident.started_at and ensure_utc(verified_at) < ensure_utc(incident.started_at):
        raise ValueError("verified_at must not be before incident started_at.")

    decision = Decision(
        decision_id=_unique_id(session, Decision, "decision_id", "DEC"),
        incident_id=incident.incident_id,
        action=payload.decision_action,
        approval="human_approved",
        reason=payload.decision_reason,
        recorded_at=verified_at,
    )
    outcome = Outcome(
        outcome_id=_unique_id(session, Outcome, "outcome_id", "OUT"),
        incident_id=incident.incident_id,
        decision_id=decision.decision_id,
        action_taken=payload.action_taken,
        effectiveness=payload.effectiveness,
        verification=payload.verification,
        resolution_minutes=payload.resolution_minutes,
        verified_at=verified_at,
        lesson=payload.lesson,
    )
    incident.confirmed_root_cause = payload.confirmed_root_cause
    incident.root_cause_status = "human_verified"
    if payload.close_incident:
        incident.status = "closed"
        incident.ended_at = verified_at
    session.add_all([decision, outcome])
    session.flush()

    row = ingestion.get_or_create_retention(session, incident, outcome, bank_id)
    try:
        session.commit()
    except Exception:
        session.rollback()
        raise

    # Authoritative data is durable now; retention is best-effort/retryable.
    if getattr(memory_service, "enabled", False):
        ingestion.attempt_retention(session, row, incident, outcome, decision, memory_service)

    session.refresh(outcome)
    session.refresh(incident)
    session.refresh(row)
    return {
        "outcome": outcome,
        "retention_status": row.status,
        "incident_status": incident.status,
        "root_cause_status": incident.root_cause_status,
    }
