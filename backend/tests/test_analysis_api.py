"""Phase 3 analysis tests with injected fakes (no live Groq/Hindsight)."""

from __future__ import annotations

import json

import pytest

from app.services.memory_service import DisabledMemoryService, RecallResult, RetainedMemory


class FakeLLM:
    model = "fake-model"

    def __init__(self, responder=None, exc=None):
        self.responder = responder or (lambda prompt: self._default(prompt))
        self.exc = exc
        self.prompts: list[str] = []
        self.systems: list[str] = []

    def _default(self, prompt: str) -> str:
        payload = {
            "summary": "Timeouts correlate with connection pool saturation.",
            "hypotheses": [{
                "description": "DB connection pool exhausted",
                "supporting_observations": ["pool utilization high"],
                "contradictory_observations": [],
                "suggested_verification_checks": ["check pool saturation"],
                # Deliberately include a fabricated ID: server must strip it.
                "supporting_incident_ids": ["INC-001", "INC-9999-FABRICATED"],
            }],
            "investigation_steps": ["Check pool metrics"],
            "avoid_repeating": ["Restarting a single worker"],
            "recommended_actions": [{
                "action": "Restore approved pool configuration",
                "reason": "Verified fix in prior incidents",
                "relevant_evidence": ["INC-001"],
                "requires_human_approval": True,
            }],
            "uncertainty": ["Current root cause unconfirmed"],
            "evidence": [],
        }
        return json.dumps(payload)

    def complete(self, prompt, system=None, **kwargs):
        self.prompts.append(prompt)
        self.systems.append(system or "")
        if self.exc:
            raise self.exc
        return self.responder(prompt)


class FakeMemory:
    mode = "hindsight"
    enabled = True

    def __init__(self, results=None, status="ok"):
        self._results = results or []
        self._status = status
        self.queries: list[str] = []

    def recall(self, query, **kwargs):
        self.queries.append(query)
        return RecallResult(status=self._status, results=self._results, bank_id="test-bank")

    def retain(self, content, **kwargs):
        from app.services.memory_service import RetainResult
        return RetainResult(status="retained", stored=True, bank_id="test-bank")

    def status(self):
        return {"mode": "hindsight", "enabled": True, "status": "ok"}


VERIFIED_MEMORY_TEXT = (
    "[INC-001] Human-verified incident experience.\nOutcome: O-001\n"
    "Confirmed root cause (human verified): Application database connection pool exhausted\n"
    "Successful attempts: Restore approved pool configuration and reduce slow-query pressure (worked)"
)


@pytest.fixture()
def fake_llm():
    def set_llm(client, llm):
        client.app.state.llm_service = llm
        return llm
    return set_llm


def _analyze(client, incident_id, use_memory):
    return client.post(f"/api/incidents/{incident_id}/analyze", json={"use_memory": use_memory})


# --- baseline ---------------------------------------------------------

def test_baseline_analysis_no_memory_retrieval(client, fake_llm):
    llm = fake_llm(client, FakeLLM())
    client.app.state.memory_service = FakeMemory()  # must stay unused
    resp = _analyze(client, "LIVE-001", False)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["mode"] == "baseline"
    assert body["memory_status"] == "not_used"
    assert body["evidence"] == []
    assert body["requires_human_approval"] is True
    assert body["candidate_impact"]["candidate_ticket_count"] == 3
    assert body["analysis_id"].startswith("ANA-")
    assert body["model"] == "fake-model"
    # Fabricated ID stripped; only validated evidence IDs survive (none here).
    assert body["hypotheses"][0]["supporting_incident_ids"] == []
    # Prompt must not contain historical resolution text/outcome IDs.
    assert "O-001" not in llm.prompts[0]
    assert "slow-query pressure" not in llm.prompts[0]


def test_baseline_persisted_in_history(client, fake_llm):
    fake_llm(client, FakeLLM())
    _analyze(client, "LIVE-001", False)
    history = client.get("/api/incidents/LIVE-001/analyses").json()
    assert len(history) == 1 and history[0]["mode"] == "baseline"
    comparison = client.get("/api/incidents/LIVE-001/analysis-comparison").json()
    assert comparison["baseline"]["analysis_id"] == history[0]["analysis_id"]
    assert comparison["memory"] is None


# --- memory mode ------------------------------------------------------

def test_memory_analysis_validates_evidence(client, fake_llm):
    fake_llm(client, FakeLLM())
    memory = FakeMemory(results=[RetainedMemory(text=VERIFIED_MEMORY_TEXT)])
    client.app.state.memory_service = memory
    resp = _analyze(client, "LIVE-001", True)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["mode"] == "memory"
    assert body["memory_status"] == "ok"
    assert [e["incident_id"] for e in body["evidence"]] == ["INC-001"]
    assert body["evidence"][0]["historical_root_cause"]
    assert "payment-api" in memory.queries[0] and "AUTH_TIMEOUT" in memory.queries[0]
    # INC-001 survives hypothesis filtering; fabricated ID does not.
    assert body["hypotheses"][0]["supporting_incident_ids"] == ["INC-001"]


def test_memory_rejects_unverified_and_fabricated_evidence(client, fake_llm):
    fake_llm(client, FakeLLM())
    live_text = "[LIVE-001] current open incident, unverified"  # exists but not verified/closed
    fab_text = "[INC-4242] no such incident in database"
    client.app.state.memory_service = FakeMemory(results=[
        RetainedMemory(text=live_text), RetainedMemory(text=fab_text),
    ])
    resp = _analyze(client, "LIVE-002", True)
    assert resp.status_code == 200
    body = resp.json()
    assert body["evidence"] == []
    assert body["memory_status"] == "empty"
    assert any("No relevant validated" in u for u in body["uncertainty"])
    assert any("discarded" in u for u in body["uncertainty"])


def test_memory_disabled_mode_returns_409(client, fake_llm):
    fake_llm(client, FakeLLM())
    client.app.state.memory_service = DisabledMemoryService(bank_id="b")
    resp = _analyze(client, "LIVE-001", True)
    assert resp.status_code == 409
    assert "could not run" in resp.json()["detail"]


def test_memory_unavailable_returns_409(client, fake_llm):
    fake_llm(client, FakeLLM())
    client.app.state.memory_service = FakeMemory(status="error")
    resp = _analyze(client, "LIVE-001", True)
    assert resp.status_code == 409
    assert "could not run" in resp.json()["detail"]


def test_empty_recall_is_empty_not_fabricated(client, fake_llm):
    fake_llm(client, FakeLLM())
    client.app.state.memory_service = FakeMemory(results=[])
    body = _analyze(client, "LIVE-004", True).json()
    assert body["memory_status"] == "empty"
    assert body["evidence"] == []
    assert any("insufficient" in u or "No relevant" in u for u in body["uncertainty"])


def test_contradictory_evidence_prompted_with_current_metrics(client, fake_llm):
    llm = fake_llm(client, FakeLLM())
    client.app.state.memory_service = FakeMemory(results=[RetainedMemory(text=VERIFIED_MEMORY_TEXT)])
    resp = _analyze(client, "LIVE-003", True)
    assert resp.status_code == 200
    prompt = llm.prompts[0]
    # LIVE-003 healthy pool (32) must reach the model alongside history.
    assert '"db_pool_utilization_pct": 32' in prompt
    assert "prioritize current evidence" in llm.systems[0].lower()


# --- Groq failures ------------------------------------------------------

def test_groq_not_configured_503(client, fake_llm):
    from app.config import Settings
    from app.services.llm_service import LLMService
    client.app.state.llm_service = LLMService(Settings(_env_file=None, groq_api_key=None))  # type: ignore[call-arg]
    resp = _analyze(client, "LIVE-001", False)
    assert resp.status_code == 503


def test_groq_rate_limit_429_and_timeout_504(client, fake_llm):
    class RateLimitError(Exception):
        pass
    fake_llm(client, FakeLLM(exc=RateLimitError("429 too many requests")))
    assert _analyze(client, "LIVE-001", False).status_code == 429

    fake_llm(client, FakeLLM(exc=TimeoutError("request timed out")))
    assert _analyze(client, "LIVE-001", False).status_code == 504


def test_malformed_json_and_schema_502(client, fake_llm):
    fake_llm(client, FakeLLM(responder=lambda p: "not json at all"))
    assert _analyze(client, "LIVE-001", False).status_code == 502
    fake_llm(client, FakeLLM(responder=lambda p: json.dumps({"unexpected": 1})))
    assert _analyze(client, "LIVE-001", False).status_code == 502


def test_flaky_malformed_then_valid_succeeds_on_bounded_retry(client, fake_llm):
    calls = {"n": 0}

    def responder(prompt):
        calls["n"] += 1
        if calls["n"] == 1:
            return "not json"
        return FakeLLM()._default(prompt)

    llm = fake_llm(client, FakeLLM(responder=responder))
    resp = _analyze(client, "LIVE-001", False)
    assert resp.status_code == 200, resp.text
    assert calls["n"] == 2
    assert "IMPORTANT" in llm.prompts[1]


def test_analyze_missing_incident_404(client, fake_llm):
    fake_llm(client, FakeLLM())
    assert _analyze(client, "NOPE", False).status_code == 404


def test_irrelevant_historical_evidence_discarded(client, fake_llm):
    # INC-002 is merchant-webhooks/SIGNATURE_MISMATCH; LIVE-001 is
    # payment-api/AUTH_TIMEOUT -> verified but irrelevant, must be dropped.
    fake_llm(client, FakeLLM())
    text = ("[INC-002] Human-verified incident experience.\nOutcome: O-002\n"
            "Confirmed root cause (human verified): stale signing-key version")
    client.app.state.memory_service = FakeMemory(results=[RetainedMemory(text=text)])
    body = _analyze(client, "LIVE-001", True).json()
    assert body["evidence"] == []
    assert any("discarded" in u for u in body["uncertainty"])


def test_failed_analysis_not_persisted(client, fake_llm):
    fake_llm(client, FakeLLM(exc=RuntimeError("provider boom")))
    assert _analyze(client, "LIVE-001", False).status_code == 502
    assert client.get("/api/incidents/LIVE-001/analyses").json() == []
