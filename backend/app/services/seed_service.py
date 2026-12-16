"""Validated, transactional, idempotent import of synthetic_seed.json.

Reads ONLY the seed dataset (never evaluation_cases.json). The whole
file is validated (structure, references, timestamps) before anything
is written; the import then runs in one transaction. Existing IDs are
skipped, never overwritten, so re-running leaves counts unchanged and
cannot silently clobber modified records. No Groq/Hindsight calls.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import DATA_DIR
from app.database import ensure_utc
from app.models.account import MerchantAccount
from app.models.decision import Decision
from app.models.incident import Incident
from app.models.outcome import Outcome
from app.models.ticket import SupportTicket

DEFAULT_SEED_PATH = DATA_DIR / "synthetic_seed.json"

SECTIONS = ("accounts", "incidents", "tickets", "decisions", "outcomes")


class SeedValidationError(ValueError):
    """Raised before any write when the dataset is invalid."""


def parse_timestamp(value: str | None, *, field: str) -> datetime | None:
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SeedValidationError(f"Invalid timestamp for {field}: {value!r}") from exc
    return ensure_utc(parsed) or parsed.replace(tzinfo=timezone.utc)


def _validate(data: dict) -> None:
    if not isinstance(data, dict):
        raise SeedValidationError("Seed file must be a JSON object.")
    for section in SECTIONS:
        if section not in data or not isinstance(data[section], list):
            raise SeedValidationError(f"Seed section {section!r} missing or not a list.")

    account_ids = set()
    for row in data["accounts"]:
        for field in ("account_id", "name"):
            if not row.get(field):
                raise SeedValidationError(f"Account missing {field}: {row!r}")
        if row["account_id"] in account_ids:
            raise SeedValidationError(f"Duplicate account_id in seed: {row['account_id']}")
        account_ids.add(row["account_id"])

    incident_ids = set()
    for row in data["incidents"]:
        for field in ("incident_id", "title", "service", "signal", "severity", "started_at"):
            if not row.get(field):
                raise SeedValidationError(f"Incident missing {field}: {row!r}")
        if row["incident_id"] in incident_ids:
            raise SeedValidationError(f"Duplicate incident_id in seed: {row['incident_id']}")
        incident_ids.add(row["incident_id"])
        parse_timestamp(row["started_at"], field="incidents.started_at")
        parse_timestamp(row.get("ended_at"), field="incidents.ended_at")

    for row in data["tickets"]:
        for field in ("ticket_id", "account_id", "service", "signal", "reported_at"):
            if not row.get(field):
                raise SeedValidationError(f"Ticket missing {field}: {row!r}")
        if row["account_id"] not in account_ids:
            raise SeedValidationError(
                f"Ticket {row['ticket_id']} references unknown account {row['account_id']}"
            )
        if row.get("incident_id") is not None and row["incident_id"] not in incident_ids:
            raise SeedValidationError(
                f"Ticket {row['ticket_id']} references unknown incident {row['incident_id']}"
            )
        parse_timestamp(row["reported_at"], field="tickets.reported_at")

    decision_ids = set()
    decision_incident: dict[str, str] = {}
    for row in data["decisions"]:
        for field in ("decision_id", "incident_id", "action", "approval"):
            if not row.get(field):
                raise SeedValidationError(f"Decision missing {field}: {row!r}")
        if row["incident_id"] not in incident_ids:
            raise SeedValidationError(
                f"Decision {row['decision_id']} references unknown incident {row['incident_id']}"
            )
        decision_ids.add(row["decision_id"])
        decision_incident[row["decision_id"]] = row["incident_id"]
        parse_timestamp(row.get("recorded_at"), field="decisions.recorded_at")

    for row in data["outcomes"]:
        for field in ("outcome_id", "incident_id", "action_taken", "effectiveness"):
            if not row.get(field):
                raise SeedValidationError(f"Outcome missing {field}: {row!r}")
        if row["incident_id"] not in incident_ids:
            raise SeedValidationError(
                f"Outcome {row['outcome_id']} references unknown incident {row['incident_id']}"
            )
        if row.get("decision_id") is not None:
            if row["decision_id"] not in decision_ids:
                raise SeedValidationError(
                    f"Outcome {row['outcome_id']} references unknown decision {row['decision_id']}"
                )
            if decision_incident[row["decision_id"]] != row["incident_id"]:
                raise SeedValidationError(
                    f"Outcome {row['outcome_id']} decision belongs to a different incident"
                )
        parse_timestamp(row.get("verified_at"), field="outcomes.verified_at")


def _existing_ids(session: Session, model, pk: str) -> set[str]:
    return set(session.scalars(select(getattr(model, pk))).all())


def seed_database(session: Session, seed_path: Path | None = None) -> dict[str, dict[str, int]]:
    """Import the seed file. Returns {section: {imported, skipped}}.

    Raises SeedValidationError (no writes performed) on invalid data.
    Commits once on success; rolls back on any error.
    """
    path = Path(seed_path) if seed_path else DEFAULT_SEED_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SeedValidationError(f"Cannot read seed file {path}: {exc}") from exc
    _validate(data)

    counts: dict[str, dict[str, int]] = {s: {"imported": 0, "skipped": 0} for s in SECTIONS}
    try:
        existing = {
            "accounts": _existing_ids(session, MerchantAccount, "account_id"),
            "incidents": _existing_ids(session, Incident, "incident_id"),
            "tickets": _existing_ids(session, SupportTicket, "ticket_id"),
            "decisions": _existing_ids(session, Decision, "decision_id"),
            "outcomes": _existing_ids(session, Outcome, "outcome_id"),
        }

        for row in data["accounts"]:
            if row["account_id"] in existing["accounts"]:
                counts["accounts"]["skipped"] += 1
                continue
            session.add(MerchantAccount(
                account_id=row["account_id"], name=row["name"],
                segment=row.get("segment"), region=row.get("region"),
            ))
            counts["accounts"]["imported"] += 1

        for row in data["incidents"]:
            if row["incident_id"] in existing["incidents"]:
                counts["incidents"]["skipped"] += 1
                continue
            session.add(Incident(
                incident_id=row["incident_id"], title=row["title"], service=row["service"],
                signal=row["signal"], severity=row["severity"],
                status=row.get("status") or "open",
                started_at=parse_timestamp(row["started_at"], field="incidents.started_at"),
                ended_at=parse_timestamp(row.get("ended_at"), field="incidents.ended_at"),
                observed_log=row.get("observed_log"),
                observed_metrics=row.get("observed_metrics"),
                customer_impact_summary=row.get("customer_impact_summary"),
                confirmed_root_cause=row.get("confirmed_root_cause"),
                root_cause_status=row.get("root_cause_status") or "unverified",
                investigation_checks=row.get("investigation_checks"),
                resolution_attempts=row.get("resolution_attempts"),
            ))
            counts["incidents"]["imported"] += 1

        session.flush()  # incidents visible before dependent FK rows

        for row in data["tickets"]:
            if row["ticket_id"] in existing["tickets"]:
                counts["tickets"]["skipped"] += 1
                continue
            session.add(SupportTicket(
                ticket_id=row["ticket_id"], account_id=row["account_id"],
                incident_id=row.get("incident_id"), service=row["service"],
                signal=row["signal"], summary=row.get("summary"),
                status=row.get("status") or "open",
                reported_at=parse_timestamp(row["reported_at"], field="tickets.reported_at"),
            ))
            counts["tickets"]["imported"] += 1

        for row in data["decisions"]:
            if row["decision_id"] in existing["decisions"]:
                counts["decisions"]["skipped"] += 1
                continue
            session.add(Decision(
                decision_id=row["decision_id"], incident_id=row["incident_id"],
                action=row["action"], approval=row["approval"], reason=row.get("reason"),
                recorded_at=parse_timestamp(row.get("recorded_at"), field="decisions.recorded_at"),
            ))
            counts["decisions"]["imported"] += 1

        session.flush()  # decisions visible before outcomes

        for row in data["outcomes"]:
            if row["outcome_id"] in existing["outcomes"]:
                counts["outcomes"]["skipped"] += 1
                continue
            session.add(Outcome(
                outcome_id=row["outcome_id"], incident_id=row["incident_id"],
                decision_id=row.get("decision_id"), action_taken=row["action_taken"],
                effectiveness=row["effectiveness"], verification=row.get("verification"),
                resolution_minutes=row.get("resolution_minutes"),
                verified_at=parse_timestamp(row.get("verified_at"), field="outcomes.verified_at"),
                lesson=row.get("lesson"),
            ))
            counts["outcomes"]["imported"] += 1

        session.commit()
    except Exception:
        session.rollback()
        raise
    return counts
