"""Candidate customer-impact response schemas."""

from __future__ import annotations

from pydantic import BaseModel

from app.schemas.account import AccountResponse
from app.schemas.ticket import TicketResponse

DISCLAIMER = (
    "Candidate customer impact based on correlated support tickets. "
    "Causation and total affected population are not confirmed."
)


class ImpactResponse(BaseModel):
    incident_id: str
    matching_window_minutes: int
    candidate_ticket_count: int
    candidate_account_count: int
    candidate_tickets: list[TicketResponse]
    candidate_accounts: list[AccountResponse]
    matching_criteria: dict[str, str]
    disclaimer: str = DISCLAIMER
