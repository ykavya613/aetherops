"""Decision response schema."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DecisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    decision_id: str
    incident_id: str
    action: str
    approval: str
    reason: str | None = None
    recorded_at: datetime | None = None
