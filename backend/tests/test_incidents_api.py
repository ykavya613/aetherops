"""Incident API tests (seeded temporary DB, no external calls)."""

from __future__ import annotations

import pytest

VALID_PAYLOAD = {
    "title": "Authorization timeouts during peak traffic",
    "service": "payment-api",
    "signal": "AUTH_TIMEOUT",
    "severity": "SEV-2",
    "started_at": "2026-12-16T09:00:00Z",
    "observed_log": "WARN payment-api: connection acquisition timeout",
    "observed_metrics": {"db_pool_utilization_pct": 97},
}


def test_list_incidents_seeded(client):
    body = client.get("/api/incidents").json()
    assert body["total"] == 20
    assert len(body["items"]) == 20


def test_list_pagination_and_sorting(client):
    page1 = client.get("/api/incidents", params={"limit": 5, "offset": 0}).json()
    page2 = client.get("/api/incidents", params={"limit": 5, "offset": 5}).json()
    assert len(page1["items"]) == 5 and len(page2["items"]) == 5
    ids1 = {i["incident_id"] for i in page1["items"]}
    ids2 = {i["incident_id"] for i in page2["items"]}
    assert ids1.isdisjoint(ids2)
    # Deterministic newest-first by started_at.
    started = [i["started_at"] for i in page1["items"]]
    assert started == sorted(started, reverse=True)


def test_list_filters_and_search(client):
    by_status = client.get("/api/incidents", params={"status": "open"}).json()
    assert by_status["total"] == 4
    assert all(i["status"] == "open" for i in by_status["items"])

    by_service = client.get("/api/incidents", params={"service": "payment-api"}).json()
    assert by_service["total"] == 6

    by_severity = client.get("/api/incidents", params={"severity": "SEV-3"}).json()
    assert by_severity["total"] == 1

    by_id = client.get("/api/incidents", params={"search": "INC-001"}).json()
    assert [i["incident_id"] for i in by_id["items"]] == ["INC-001"]

    by_title = client.get("/api/incidents", params={"search": "webhook"}).json()
    assert by_title["total"] >= 1
    assert all("webhook" in i["title"].lower() for i in by_title["items"])


def test_get_incident_detail_includes_decisions_and_outcomes(client):
    resp = client.get("/api/incidents/INC-001")
    assert resp.status_code == 200
    body = resp.json()
    assert body["incident_id"] == "INC-001"
    assert body["root_cause_status"] == "human_verified"
    assert [d["decision_id"] for d in body["decisions"]] == ["D-001"]
    assert body["decisions"][0]["approval"] == "human_approved"
    assert [o["outcome_id"] for o in body["outcomes"]] == ["O-001"]
    assert body["outcomes"][0]["effectiveness"] == "worked"


def test_get_missing_incident_404_everywhere(client):
    assert client.get("/api/incidents/NOPE").status_code == 404
    assert client.get("/api/incidents/NOPE/impact").status_code == 404
    assert client.get("/api/incidents/NOPE/decisions").status_code == 404
    assert client.get("/api/incidents/NOPE/outcomes").status_code == 404


def test_create_incident_201_defaults_open_unverified(client):
    resp = client.post("/api/incidents", json=VALID_PAYLOAD)
    assert resp.status_code == 201
    body = resp.json()
    assert body["incident_id"]  # server-generated
    assert body["status"] == "open"
    assert body["root_cause_status"] == "unverified"
    assert body["confirmed_root_cause"] is None
    assert body["observed_metrics"]["db_pool_utilization_pct"] == 97
    # Persisted and retrievable.
    fetched = client.get(f"/api/incidents/{body['incident_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == VALID_PAYLOAD["title"]
    assert client.get("/api/incidents").json()["total"] == 21


def test_create_rejects_confirmed_root_cause_input(client):
    payload = {**VALID_PAYLOAD, "confirmed_root_cause": "I am sure it is the pool"}
    assert client.post("/api/incidents", json=payload).status_code == 422
    payload2 = {**VALID_PAYLOAD, "root_cause_status": "human_verified"}
    assert client.post("/api/incidents", json=payload2).status_code == 422


def test_create_validation_errors(client):
    # Missing required field.
    payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "title"}
    assert client.post("/api/incidents", json=payload).status_code == 422
    # Invalid severity.
    assert client.post(
        "/api/incidents", json={**VALID_PAYLOAD, "severity": "CRITICAL"}
    ).status_code == 422
    # Invalid timestamp.
    assert client.post(
        "/api/incidents", json={**VALID_PAYLOAD, "started_at": "not-a-date"}
    ).status_code == 422
    # Empty title.
    assert client.post(
        "/api/incidents", json={**VALID_PAYLOAD, "title": ""}
    ).status_code == 422


def test_duplicate_id_conflict_at_service_level(db_session_factory):
    from app.schemas.incident import IncidentCreate
    from app.services.incident_service import DuplicateIncidentError, create_incident

    session = db_session_factory()
    try:
        payload = IncidentCreate(**VALID_PAYLOAD)
        create_incident(session, payload, incident_id="INC-EXPLICIT-1")
        with pytest.raises(DuplicateIncidentError):
            create_incident(session, payload, incident_id="INC-EXPLICIT-1")
    finally:
        session.close()


def test_patch_restricted_fields(client):
    created = client.post("/api/incidents", json=VALID_PAYLOAD).json()
    resp = client.patch(
        f"/api/incidents/{created['incident_id']}", json={"title": "Updated title"}
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Updated title"
    # Root-cause fields are forbidden on PATCH too.
    bad = client.patch(
        f"/api/incidents/{created['incident_id']}",
        json={"confirmed_root_cause": "pool"},
    )
    assert bad.status_code == 422


def test_decisions_and_outcomes_endpoints(client):
    decisions = client.get("/api/incidents/INC-002/decisions").json()
    assert [d["decision_id"] for d in decisions] == ["D-002"]
    outcomes = client.get("/api/incidents/INC-002/outcomes").json()
    assert [o["outcome_id"] for o in outcomes] == ["O-002"]
    assert outcomes[0]["verification"]  # human verification visible
    # Live incident: no decisions/outcomes yet.
    assert client.get("/api/incidents/LIVE-001/decisions").json() == []
    assert client.get("/api/incidents/LIVE-001/outcomes").json() == []


def test_no_delete_endpoint(client):
    assert client.request("DELETE", "/api/incidents/INC-001").status_code == 405
