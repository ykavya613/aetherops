"""Verified outcome submission + retention lifecycle tests (fakes only)."""

from __future__ import annotations

from app.services.memory_service import RecallResult, RetainedMemory, RetainResult

PAYLOAD = {
    "action_taken": "Restore approved pool configuration and reduce slow-query pressure",
    "effectiveness": "worked",
    "confirmed_root_cause": "Application database connection pool exhausted after traffic surge",
    "verification": "Operator verified metric recovery and sample merchant workflow",
    "human_approval": True,
    "decision_action": "Restore approved pool configuration before next peak",
    "decision_reason": "Verified from prior incidents",
    "resolution_minutes": 25,
    "lesson": "Check pool saturation before restarting workers",
    "verified_at": "2026-12-15T08:25:00Z",
    "close_incident": True,
}


class FakeMemoryOk:
    mode = "hindsight"
    enabled = True

    def __init__(self, succeed=True):
        self.succeed = succeed
        self.retained: list[str] = []

    def retain(self, content, **kwargs):
        self.retained.append(content)
        if self.succeed:
            return RetainResult(status="retained", stored=True, bank_id="test-bank")
        return RetainResult(status="error", stored=False, bank_id="test-bank", detail="Hindsight unavailable (fake)")

    def recall(self, query, **kwargs):
        return RecallResult(status="ok", results=[RetainedMemory(text=self.retained[0])] if self.retained else [], bank_id="test-bank")

    def status(self):
        return {"mode": "hindsight", "enabled": True, "status": "ok"}


def test_submit_outcome_disabled_memory_persists_not_retained(client):
    # Default test app: MEMORY_MODE=disabled.
    resp = client.post("/api/incidents/LIVE-001/outcomes", json=PAYLOAD)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["retention_status"] == "not_requested"
    assert body["incident_status"] == "closed"
    assert body["root_cause_status"] == "human_verified"
    # Visible through existing read endpoints.
    outcomes = client.get("/api/incidents/LIVE-001/outcomes").json()
    assert [o["outcome_id"] for o in outcomes] == [body["outcome_id"]]
    detail = client.get("/api/incidents/LIVE-001").json()
    assert detail["confirmed_root_cause"] == PAYLOAD["confirmed_root_cause"]
    assert len(detail["decisions"]) == 1
    assert detail["decisions"][0]["approval"] == "human_approved"
    # Memory endpoint shows the not_requested tracking row, honestly.
    mem = client.get("/api/incidents/LIVE-001/memory").json()
    assert mem["memory_mode"] == "disabled"
    assert mem["retention_records"][0]["status"] == "not_requested"


def test_outcome_validation(client):
    no_evidence = {**PAYLOAD, "verification": ""}
    assert client.post("/api/incidents/LIVE-001/outcomes", json=no_evidence).status_code == 422
    no_approval = {**PAYLOAD, "human_approval": False}
    assert client.post("/api/incidents/LIVE-001/outcomes", json=no_approval).status_code == 422
    no_root = {k: v for k, v in PAYLOAD.items() if k != "confirmed_root_cause"}
    assert client.post("/api/incidents/LIVE-001/outcomes", json=no_root).status_code == 422
    before_start = {**PAYLOAD, "verified_at": "2026-12-15T07:00:00Z"}
    assert client.post("/api/incidents/LIVE-001/outcomes", json=before_start).status_code == 422
    assert client.post("/api/incidents/NOPE/outcomes", json=PAYLOAD).status_code == 404


def test_duplicate_outcome_409(client):
    assert client.post("/api/incidents/LIVE-001/outcomes", json=PAYLOAD).status_code == 201
    assert client.post("/api/incidents/LIVE-001/outcomes", json=PAYLOAD).status_code == 409


def test_retention_success_marks_retained(client):
    memory = FakeMemoryOk(succeed=True)
    client.app.state.memory_service = memory
    resp = client.post("/api/incidents/LIVE-001/outcomes", json=PAYLOAD)
    assert resp.status_code == 201
    assert resp.json()["retention_status"] == "retained"
    assert len(memory.retained) == 1
    assert "INC-001" not in memory.retained[0]  # this incident is LIVE-001
    assert "LIVE-001" in memory.retained[0]
    mem = client.get("/api/incidents/LIVE-001/memory").json()
    rec = mem["retention_records"][0]
    assert rec["status"] == "retained" and rec["attempt_count"] == 1 and rec["retained_at"]


def test_retention_failure_preserves_outcome_and_allows_retry(client):
    failing = FakeMemoryOk(succeed=False)
    client.app.state.memory_service = failing
    resp = client.post("/api/incidents/LIVE-001/outcomes", json=PAYLOAD)
    assert resp.status_code == 201, resp.text  # outcome NOT lost
    assert resp.json()["retention_status"] == "failed"
    assert client.get("/api/incidents/LIVE-001/outcomes").json()[0]["verification"]

    mem = client.get("/api/incidents/LIVE-001/memory").json()
    rec = mem["retention_records"][0]
    assert rec["status"] == "failed" and rec["attempt_count"] == 1 and rec["last_error"]

    # Retry with a now-healthy memory service.
    client.app.state.memory_service = FakeMemoryOk(succeed=True)
    retried = client.post(f"/api/incidents/LIVE-001/retentions/{rec['retention_id']}/retry")
    assert retried.status_code == 200, retried.text
    assert retried.json()["status"] == "retained"
    assert retried.json()["attempt_count"] == 2

    # Retrying an already-retained record is an idempotent no-op.
    again = client.post(f"/api/incidents/LIVE-001/retentions/{rec['retention_id']}/retry")
    assert again.status_code == 200
    assert again.json()["attempt_count"] == 2


def test_retry_rejected_while_disabled(client):
    client.post("/api/incidents/LIVE-001/outcomes", json=PAYLOAD)
    rec = client.get("/api/incidents/LIVE-001/memory").json()["retention_records"][0]
    resp = client.post(f"/api/incidents/LIVE-001/retentions/{rec['retention_id']}/retry")
    assert resp.status_code == 409


def test_memory_endpoint_404_and_empty_history(client):
    assert client.get("/api/incidents/NOPE/memory").status_code == 404
    mem = client.get("/api/incidents/LIVE-004/memory").json()
    assert mem["retention_records"] == []
    assert mem["last_retrieved_evidence"] == []
