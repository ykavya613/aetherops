"""AI analysis schemas (Phase 3).

``LLMReport`` is what the model must return as JSON. ``AnalysisResponse``
is the API response: the server replaces model-claimed evidence with
evidence it validated itself against SQLite, and strips any
fabricated incident references from hypotheses.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.impact import ImpactResponse


class Hypothesis(BaseModel):
    description: str
    supporting_observations: list[str] = Field(default_factory=list)
    contradictory_observations: list[str] = Field(default_factory=list)
    suggested_verification_checks: list[str] = Field(default_factory=list)
    supporting_incident_ids: list[str] = Field(default_factory=list)


class RecommendedAction(BaseModel):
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

    summary: str
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    investigation_steps: list[str] = Field(default_factory=list)
    avoid_repeating: list[str] = Field(default_factory=list)
    recommended_actions: list[RecommendedAction] = Field(default_factory=list)
    uncertainty: list[str] = Field(default_factory=list)
    evidence: list[EvidenceReference] = Field(default_factory=list)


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
