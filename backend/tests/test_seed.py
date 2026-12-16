"""Seeding tests: counts, idempotency, FK integrity, rollback, integrity."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.config import DATA_DIR, REPO_ROOT
from app.models.account import MerchantAccount
from app.models.decision import Decision
from app.models.incident import Incident
from app.models.outcome import Outcome
from app.models.ticket import SupportTicket
from app.services.seed_service import SeedValidationError, seed_database


def _counts(session) -> dict[str, int]:
    return {
        "accounts": session.scalar(select(func.count()).select_from(MerchantAccount)),
        "incidents": session.scalar(select(func.count()).select_from(Incident)),
        "tickets": session.scalar(select(func.count()).select_from(SupportTicket)),
        "decisions": session.scalar(select(func.count()).select_from(Decision)),
        "outcomes": session.scalar(select(func.count()).select_from(Outcome)),
    }


EXPECTED = {"accounts": 12, "incidents": 20, "tickets": 52, "decisions": 16, "outcomes": 16}


def test_seed_imports_expected_counts(db_session_factory):
    session = db_session_factory()
    try:
        counts = seed_database(session)
        assert _counts(session) == EXPECTED
        assert counts["incidents"] == {"imported": 20, "skipped": 0}
    finally:
        session.close()


def test_seed_is_idempotent_and_never_overwrites(db_session_factory):
    session = db_session_factory()
    try:
        seed_database(session)
        # Mutate a record, then re-seed: must be skipped, not overwritten.
        incident = session.get(Incident, "INC-001")
        incident.title = "Locally modified title"
        session.commit()

        counts = seed_database(session)
        assert _counts(session) == EXPECTED
        assert counts["incidents"]["imported"] == 0
        assert counts["incidents"]["skipped"] == 20
        session.expire_all()
        assert session.get(Incident, "INC-001").title == "Locally modified title"
    finally:
        session.close()


def test_foreign_key_relationships(db_session_factory):
    session = db_session_factory()
    try:
        seed_database(session)
        outcome = session.get(Outcome, "O-001")
        assert outcome.incident.incident_id == "INC-001"
        assert outcome.decision.decision_id == "D-001"
        ticket = session.get(SupportTicket, "T-001")
        assert ticket.account.account_id == "M-001"
        assert ticket.incident.incident_id == "INC-001"
        live_ticket = session.get(SupportTicket, "T-033")
        assert live_ticket.incident_id is None  # live tickets are unassigned
        incident = session.get(Incident, "INC-001")
        assert len(incident.decisions) == 1
        assert len(incident.outcomes) == 1
        assert incident.root_cause_status == "human_verified"
    finally:
        session.close()


def test_invalid_seed_rolls_back_completely(db_session_factory, tmp_path):
    data = json.loads((DATA_DIR / "synthetic_seed.json").read_text(encoding="utf-8"))
    data["tickets"][0]["account_id"] = "M-DOES-NOT-EXIST"
    bad_path = tmp_path / "bad_seed.json"
    bad_path.write_text(json.dumps(data), encoding="utf-8")

    session = db_session_factory()
    try:
        with pytest.raises(SeedValidationError):
            seed_database(session, bad_path)
        assert _counts(session) == {k: 0 for k in EXPECTED}
    finally:
        session.close()


def test_persistence_across_sessions(db_session_factory):
    factory = db_session_factory
    s1 = factory()
    seed_database(s1)
    s1.close()
    s2 = factory()
    try:
        assert _counts(s2) == EXPECTED
    finally:
        s2.close()


def test_original_dataset_files_unmodified():
    # Integrity of the preserved copies in data/ (evaluation file is QA-only).
    for name in ("synthetic_seed.json", "evaluation_cases.json"):
        digest = hashlib.sha256((DATA_DIR / name).read_bytes()).hexdigest()
        assert digest == EXPECTED_HASHES[name], name
    # The repo-root originals (outside aetherops/) must match too, if present.
    root = REPO_ROOT.parent
    for name in ("synthetic_seed.json", "evaluation_cases.json"):
        original = root / name
        if original.is_file():
            assert hashlib.sha256(original.read_bytes()).hexdigest() == EXPECTED_HASHES[name]


EXPECTED_HASHES = {
    "synthetic_seed.json": "0e4e08208640a9432ffb7906e34528fb3ddfb11ea03f455fb5afb02e1f1d5dde",
    "evaluation_cases.json": "3d10530bbf4635054f36bef87dcf66be74f02ff3954029976e1c69fb6af82414",
}
