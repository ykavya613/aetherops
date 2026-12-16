"""Outcome response schema."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class OutcomeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    outcome_id: str
    incident_id: str
    decision_id: str | None = None
    action_taken: str
    effectiveness: str
    verification: str | None = None
    resolution_minutes: int | None = None
    verified_at: datetime | None = None
    lesson: str | None = None
