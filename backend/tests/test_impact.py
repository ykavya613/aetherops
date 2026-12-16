"""Deterministic customer-impact tests (seeded + synthetic boundaries)."""

from __future__ import annotations

from datetime import datetime, timezone

from app.models.ticket import SupportTicket
from app.services.seed_service import parse_timestamp

INCIDENT_PAYLOAD = {
    "title": "Boundary test incident",
    "service": "payment-api",
    "signal": "AUTH_TIMEOUT",
    "severity": "SEV-2",
    "started_at": "2026-12-16T09:00:00Z",
}


def _add_ticket(client, tmp_session_factory=None, **overrides):
    """Insert a ticket directly (tickets are read-only via API)."""
    # Access the app's session factory through a fresh request is not
    # possible here; tests use the seeded client fixture's engine via
    # a helper exposed on app state.
    app = client.app  # TestClient wraps the ASGI app
    session = app.state.session_factory()
    defaults = dict(
        ticket_id="T-BOUNDARY",
        account_id="M-001",
        incident_id=None,
        service="payment-api",
        signal="AUTH_TIMEOUT",
        summary="boundary probe",
        status="open",
        reported_at=parse_timestamp("2026-12-16T09:00:00Z", field="test"),
    )
    defaults.update(overrides)
    session.add(SupportTicket(**defaults))
    session.commit()
    session.close()


def _create_incident(client) -> str:
    resp = client.post("/api/incidents", json=INCIDENT_PAYLOAD)
    assert resp.status_code == 201
    return resp.json()["incident_id"]


def test_live001_impact_matches_rule(client):
    body = client.get("/api/incidents/LIVE-001/impact").json()
    assert body["incident_id"] == "LIVE-001"
    assert body["matching_window_minutes"] == 60
    assert body["candidate_ticket_count"] == 3
    assert [t["ticket_id"] for t in body["candidate_tickets"]] == ["T-033", "T-034", "T-035"]
    assert [a["account_id"] for a in body["candidate_accounts"]] == ["M-001", "M-002", "M-003"]
    assert "Causation" in body["disclaimer"]
    assert body["matching_criteria"]["service"]


def test_window_boundaries_inclusive(client):
    incident_id = _create_incident(client)
    # Exactly at start, exactly at +60min: included. +61min, before: excluded.
    _add_ticket(client, ticket_id="T-AT-START", reported_at=parse_timestamp("2026-12-16T09:00:00Z", field="t"))
    _add_ticket(client, ticket_id="T-AT-END", reported_at=parse_timestamp("2026-12-16T10:00:00Z", field="t"))
    _add_ticket(client, ticket_id="T-AFTER-END", reported_at=parse_timestamp("2026-12-16T10:01:00Z", field="t"))
    _add_ticket(client, ticket_id="T-BEFORE", reported_at=parse_timestamp("2026-12-16T08:59:00Z", field="t"))

    body = client.get(f"/api/incidents/{incident_id}/impact").json()
    ids = {t["ticket_id"] for t in body["candidate_tickets"]}
    assert ids == {"T-AT-START", "T-AT-END"}


def test_excludes_different_service_and_signal(client):
    incident_id = _create_incident(client)
    when = parse_timestamp("2026-12-16T09:05:00Z", field="t")
    _add_ticket(client, ticket_id="T-DIFF-SVC", service="checkout-ui", reported_at=when)
    _add_ticket(client, ticket_id="T-DIFF-SIG", signal="QUEUE_BACKLOG", reported_at=when)
    _add_ticket(client, ticket_id="T-MATCH", reported_at=when)

    body = client.get(f"/api/incidents/{incident_id}/impact").json()
    assert [t["ticket_id"] for t in body["candidate_tickets"]] == ["T-MATCH"]


def test_account_deduplication(client):
    incident_id = _create_incident(client)
    # Two tickets from the same account (M-001) + one from M-002.
    _add_ticket(client, ticket_id="T-DUP-1", account_id="M-001",
                reported_at=parse_timestamp("2026-12-16T09:01:00Z", field="t"))
    _add_ticket(client, ticket_id="T-DUP-2", account_id="M-001",
                reported_at=parse_timestamp("2026-12-16T09:02:00Z", field="t"))
    _add_ticket(client, ticket_id="T-DUP-3", account_id="M-002",
                reported_at=parse_timestamp("2026-12-16T09:03:00Z", field="t"))

    body = client.get(f"/api/incidents/{incident_id}/impact").json()
    assert body["candidate_ticket_count"] == 3
    assert body["candidate_account_count"] == 2
    assert [a["account_id"] for a in body["candidate_accounts"]] == ["M-001", "M-002"]


def test_zero_matches(client):
    resp = client.post("/api/incidents", json={
        **INCIDENT_PAYLOAD, "service": "unknown-service", "signal": "UNKNOWN_SIGNAL",
    })
    incident_id = resp.json()["incident_id"]
    body = client.get(f"/api/incidents/{incident_id}/impact").json()
    assert body["candidate_ticket_count"] == 0
    assert body["candidate_account_count"] == 0
    assert body["candidate_tickets"] == []
    assert body["candidate_accounts"] == []


def test_utc_normalization_offset_input(client):
    # Incident created with +05:30 offset == 09:00Z; ticket at 09:30Z matches.
    assert datetime.fromisoformat("2026-12-16T14:30:00+05:30").astimezone(
        timezone.utc
    ).isoformat() == "2026-12-16T09:00:00+00:00"
    resp = client.post("/api/incidents", json={
        **INCIDENT_PAYLOAD, "started_at": "2026-12-16T14:30:00+05:30",
    })
    assert resp.status_code == 201
    incident_id = resp.json()["incident_id"]
    _add_ticket(client, ticket_id="T-UTC-1",
                reported_at=parse_timestamp("2026-12-16T09:30:00Z", field="t"))
    body = client.get(f"/api/incidents/{incident_id}/impact").json()
    assert [t["ticket_id"] for t in body["candidate_tickets"]] == ["T-UTC-1"]


def test_impact_does_not_use_preassigned_incident_link(client):
    # LIVE-001 tickets have incident_id=None yet must match (rule-based).
    body = client.get("/api/incidents/LIVE-001/impact").json()
    assert all(t["incident_id"] is None for t in body["candidate_tickets"])
    assert body["candidate_ticket_count"] == 3
