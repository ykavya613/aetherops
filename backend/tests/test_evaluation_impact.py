"""Isolated QA evaluation: impact results vs evaluation_cases.json.

This is the ONLY test module allowed to read the evaluation answer
key. Runtime application code never imports or reads that file, and
no expected answers are hardcoded in business logic.
"""

from __future__ import annotations

import json

import pytest

from app.config import DATA_DIR


@pytest.fixture(scope="module")
def evaluation_cases():
    path = DATA_DIR / "evaluation_cases.json"
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def test_live_customer_impact_matches_evaluation_key(client, evaluation_cases):
    for case in evaluation_cases:
        resp = client.get(f"/api/incidents/{case['live_incident_id']}/impact")
        assert resp.status_code == 200, case["live_incident_id"]
        body = resp.json()
        assert body["candidate_ticket_count"] == len(case["expected_candidate_ticket_ids"]), case
        assert {t["ticket_id"] for t in body["candidate_tickets"]} == set(
            case["expected_candidate_ticket_ids"]
        ), case
        assert {a["account_id"] for a in body["candidate_accounts"]} == set(
            case["expected_candidate_account_ids"]
        ), case
