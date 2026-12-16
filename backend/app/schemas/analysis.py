"""AI analysis schemas (Phase 3).

``LLMReport`` is what the model must return as JSON. ``AnalysisResponse``
is the API response: the server replaces model-claimed evidence with
evidence it validated itself against SQLite, and strips any
fabricated incident references from hypotheses.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.impact import ImpactResponse


def _as_list(value):
    """Tolerate models returning a lone string where a list is expected
    (observed live from gpt-oss-120b for `uncertainty`)."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return value


class Hypothesis(BaseModel):
    _lists = field_validator(
        "supporting_observations", "contradictory_observations",
        "suggested_verification_checks", "supporting_incident_ids",
        mode="before",
    )(_as_list)

    description: str
    supporting_observations: list[str] = Field(default_factory=list)
    contradictory_observations: list[str] = Field(default_factory=list)
    suggested_verification_checks: list[str] = Field(default_factory=list)
    supporting_incident_ids: list[str] = Field(default_factory=list)


class RecommendedAction(BaseModel):
    _lists = field_validator("relevant_evidence", mode="before")(_as_list)

    action: str
    reason: str
    relevant_evidence: list[str] = Field(default_factory=list)
    requires_human_approval: bool = True


class EvidenceReference(BaseModel):
    incident_id: str
    memory_text: str
    historical_root_cause: str | None = None
    historical_outcome: str | None = None
    relevance: str


class LLMReport(BaseModel):
    """Strict shape expected from the Groq JSON response."""

    model_config = ConfigDict(extra="ignore")

    _lists = field_validator(
        "investigation_steps", "avoid_repeating", "uncertainty", mode="before"
    )(_as_list)

    summary: str
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    investigation_steps: list[str] = Field(default_factory=list)
    avoid_repeating: list[str] = Field(default_factory=list)
    recommended_actions: list[RecommendedAction] = Field(default_factory=list)
    uncertainty: list[str] = Field(default_factory=list)
    # Intentionally untyped: the server discards model-claimed evidence
    # and substitutes its own SQLite-validated references, so a malformed
    # model evidence item must never fail the whole report.
    evidence: list[Any] = Field(default_factory=list)


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    use_memory: bool = False


class AnalysisResponse(BaseModel):
    incident_id: str
    analysis_id: str
    mode: Literal["baseline", "memory"]
    model: str
    summary: str
    hypotheses: list[Hypothesis]
    investigation_steps: list[str]
    avoid_repeating: list[str]
    candidate_impact: ImpactResponse
    recommended_actions: list[RecommendedAction]
    evidence: list[EvidenceReference]
    uncertainty: list[str]
    requires_human_approval: bool = True
    memory_status: str  # not_used | ok | empty
    latency_ms: int
    generated_at: datetime


class RetentionRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    retention_id: str
    incident_id: str | None = None
    outcome_id: str | None = None
    bank_id: str
    retention_key: str
    status: str
    attempt_count: int
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime
    retained_at: datetime | None = None


class MemoryStatusResponse(BaseModel):
    incident_id: str
    memory_mode: str
    memory_enabled: bool
    memory_status: str
    last_retrieved_evidence: list[EvidenceReference] = Field(default_factory=list)
    retention_records: list[RetentionRecordResponse] = Field(default_factory=list)
