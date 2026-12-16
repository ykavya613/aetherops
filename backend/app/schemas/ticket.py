"""Support ticket response schema."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticket_id: str
    account_id: str
    incident_id: str | None = None
    service: str
    signal: str
    summary: str | None = None
    status: str
    reported_at: datetime
