"""Incident schemas.

Create/update inputs deliberately exclude ``incident_id`` (server
generated), ``status`` lifecycle fields beyond creation defaults,
``confirmed_root_cause`` and ``root_cause_status`` — unverified
assumptions can never be submitted as confirmed causes via the API.
Extra fields are rejected (422) so this cannot be bypassed.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.database import ensure_utc
from app.schemas.decision import DecisionResponse
from app.schemas.outcome import OutcomeResponse

Severity = Literal["SEV-1", "SEV-2", "SEV-3", "SEV-4"]


def _to_utc(value: datetime) -> datetime:
    return ensure_utc(value)


class IncidentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=512)
    service: str = Field(min_length=1, max_length=128)
    signal: str = Field(min_length=1, max_length=128)
    severity: Severity
    started_at: datetime
    observed_log: str | None = None
    observed_metrics: dict[str, Any] | None = None

    @field_validator("started_at", mode="after")
    @classmethod
    def _started_at_utc(cls, v: datetime) -> datetime:
        return _to_utc(v)


class IncidentUpdate(BaseModel):
    """Restricted PATCH: incident-input fields only, never root-cause fields."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=512)
    service: str | None = Field(default=None, min_length=1, max_length=128)
    signal: str | None = Field(default=None, min_length=1, max_length=128)
    severity: Severity | None = None
    started_at: datetime | None = None
    observed_log: str | None = None
    observed_metrics: dict[str, Any] | None = None

    @field_validator("started_at", mode="after")
    @classmethod
    def _started_at_utc(cls, v: datetime | None) -> datetime | None:
        return _to_utc(v) if v is not None else None


class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    incident_id: str
    title: str
    service: str
    signal: str
    severity: str
    status: str
    started_at: datetime
    ended_at: datetime | None = None
    observed_log: str | None = None
    observed_metrics: dict[str, Any] | None = None
    customer_impact_summary: str | None = None
    confirmed_root_cause: str | None = None
    root_cause_status: str
    investigation_checks: list[Any] | None = None
    resolution_attempts: list[Any] | None = None
    created_at: datetime
    updated_at: datetime


class IncidentDetailResponse(IncidentResponse):
    decisions: list[DecisionResponse] = []
    outcomes: list[OutcomeResponse] = []
