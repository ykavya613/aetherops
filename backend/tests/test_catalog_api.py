"""Accounts, tickets and dashboard summary API tests."""

from __future__ import annotations


def test_accounts_list_and_filters(client):
    body = client.get("/api/accounts").json()
    assert body["total"] == 12
    smb = client.get("/api/accounts", params={"segment": "SMB"}).json()
    assert smb["total"] == 6
    assert all(a["segment"] == "SMB" for a in smb["items"])


def test_account_detail_includes_tickets(client):
    body = client.get("/api/accounts/M-001").json()
    assert body["account_id"] == "M-001"
    ticket_ids = {t["ticket_id"] for t in body["tickets"]}
    assert {"T-001", "T-023", "T-028", "T-033"} <= ticket_ids
    assert client.get("/api/accounts/M-NOPE").status_code == 404


def test_tickets_list_filters_and_detail(client):
    body = client.get("/api/tickets").json()
    assert body["total"] == 52

    open_tickets = client.get("/api/tickets", params={"status": "open", "limit": 100}).json()
    assert open_tickets["total"] == 16

    by_account = client.get("/api/tickets", params={"account_id": "M-002"}).json()
    assert all(t["account_id"] == "M-002" for t in by_account["items"])

    detail = client.get("/api/tickets/T-033").json()
    assert detail["incident_id"] is None  # live ticket, unassigned by design
    assert client.get("/api/tickets/T-NOPE").status_code == 404


def test_dashboard_summary_from_database(client):
    body = client.get("/api/dashboard/summary").json()
    assert body == {
        "total_incidents": 20,
        "open_incidents": 4,
        "closed_incidents": 16,
        "incidents_by_severity": {"SEV-2": 19, "SEV-3": 1},
        "merchant_accounts": 12,
        "support_tickets": 52,
        "verified_outcomes": 16,
    }
