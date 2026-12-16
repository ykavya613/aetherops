"""Outcome response and verified-outcome submission schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.database import ensure_utc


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


class OutcomeCreateRequest(BaseModel):
    """Human-submitted verified outcome. An AI analysis alone can never
    satisfy this: verification evidence + explicit approval are required."""

    model_config = ConfigDict(extra="forbid")

    action_taken: str = Field(min_length=1)
    effectiveness: Literal["worked", "failed", "partial"]
    confirmed_root_cause: str = Field(min_length=1)
    verification: str = Field(min_length=1)  # human verification evidence
    human_approval: bool  # must be explicitly True
    decision_action: str = Field(min_length=1)
    decision_reason: str | None = None
    resolution_minutes: int | None = Field(default=None, ge=0)
    lesson: str | None = None
    verified_at: datetime | None = None
    close_incident: bool = False

    @field_validator("human_approval")
    @classmethod
    def _approval_explicit(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError("Explicit human approval is required (human_approval=true).")
        return v

    @field_validator("verified_at", mode="after")
    @classmethod
    def _verified_utc(cls, v: datetime | None) -> datetime | None:
        return ensure_utc(v) if v is not None else None


class OutcomeSubmissionResponse(OutcomeResponse):
    retention_status: str
    incident_status: str
    root_cause_status: str
    extra: dict[str, Any] = Field(default_factory=dict)
