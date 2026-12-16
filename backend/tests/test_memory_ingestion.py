"""Historical memory ingestion tests (fake memory service, seeded DB)."""

from __future__ import annotations

from app.services import memory_ingestion_service as ingestion
from app.services.memory_service import DisabledMemoryService, RecallResult, RetainedMemory, RetainResult
from app.services.seed_service import seed_database


class FakeMemory:
    mode = "hindsight"
    enabled = True

    def __init__(self, succeed=True):
        self.succeed = succeed
        self.retained: dict[str, str] = {}  # document_id -> content

    def retain(self, content, document_id=None, **kwargs):
        if not self.succeed:
            return RetainResult(status="error", stored=False, bank_id="b", detail="down (fake)")
        self.retained[document_id or content[:40]] = content
        return RetainResult(status="retained", stored=True, bank_id="b")

    def recall(self, query, **kwargs):
        hits = [RetainedMemory(text=t) for t in self.retained.values()
                if any(word in t for word in query.split() if len(word) > 3)]
        return RecallResult(status="ok", results=hits, bank_id="b")

    def status(self):
        return {"mode": "hindsight", "enabled": True, "status": "ok"}


def _seeded(session):
    seed_database(session)


def test_eligible_experiences_exactly_the_16_verified(db_session_factory):
    session = db_session_factory()
    try:
        _seeded(session)
        experiences = ingestion.eligible_experiences(session)
        assert len(experiences) == 16
        ids = {inc.incident_id for inc, _, _ in experiences}
        assert all(i.startswith("INC-") for i in ids)
        assert not any(i.startswith("LIVE-") for i in ids)  # live cases never ingested
    finally:
        session.close()


def test_memory_content_contains_verified_experience_fields(db_session_factory):
    session = db_session_factory()
    try:
        _seeded(session)
        inc, out, dec = ingestion.eligible_experiences(session)[0]
        content, metadata = ingestion.build_memory_content(inc, out, dec)
        for needle in (inc.incident_id, out.outcome_id, inc.service, inc.confirmed_root_cause,
                       "Failed attempts", "Successful attempts", out.verification):
            assert needle in content, needle
        assert metadata["source_incident_id"] == inc.incident_id
        assert ingestion.document_id_for(inc.incident_id, out.outcome_id) == f"{inc.incident_id}-{out.outcome_id}"
    finally:
        session.close()


def test_ingest_with_fake_memory_retains_and_verifies(db_session_factory):
    session = db_session_factory()
    try:
        _seeded(session)
        memory = FakeMemory()
        summary = ingestion.ingest_eligible_experiences(session, memory, "test-bank")
        assert summary["retained"] == 16 and summary["failed"] == 0
        assert len(memory.retained) == 16
        # Separately verify discoverability through recall.
        inc, out, _ = ingestion.eligible_experiences(session)[0]
        assert ingestion.verify_recall(memory, inc.incident_id, out.outcome_id) is True
        # Re-ingestion is idempotent via tracking rows.
        summary2 = ingestion.ingest_eligible_experiences(session, memory, "test-bank")
        assert summary2["retained"] == 0 and summary2["already_retained"] == 16
    finally:
        session.close()


def test_ingest_failure_marks_failed_not_retained(db_session_factory):
    session = db_session_factory()
    try:
        _seeded(session)
        summary = ingestion.ingest_eligible_experiences(session, FakeMemory(succeed=False), "test-bank")
        assert summary["failed"] == 16 and summary["retained"] == 0
    finally:
        session.close()


def test_disabled_mode_skips_without_marking_retained(db_session_factory):
    session = db_session_factory()
    try:
        _seeded(session)
        summary = ingestion.ingest_eligible_experiences(session, DisabledMemoryService(), "test-bank")
        assert summary["skipped_disabled"] == 16
        assert summary["retained"] == 0
        from sqlalchemy import func, select
        from app.models.memory_retention import MemoryRetention
        count = session.scalar(select(func.count()).select_from(MemoryRetention))
        assert count == 0  # nothing written/marked in disabled mode
    finally:
        session.close()
