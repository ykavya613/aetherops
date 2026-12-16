"""Phase 3 endpoints: analysis, outcomes, memory status/history.

Mounted under /api/incidents alongside the Phase 2 router.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis import IncidentAnalysis
from app.models.decision import Decision
from app.models.memory_retention import MemoryRetention
from app.models.outcome import Outcome
from app.schemas.analysis import (
    AnalysisRequest,
    AnalysisResponse,
    MemoryStatusResponse,
    RetentionRecordResponse,
)
from app.schemas.outcome import OutcomeCreateRequest, OutcomeSubmissionResponse
from app.services import incident_agent, incident_service, memory_ingestion_service, outcome_service
from app.services.incident_agent import AgentDeps

router = APIRouter(prefix="/api/incidents", tags=["analysis"])


def _incident_or_404(session: Session, incident_id: str):
    incident = incident_service.get_incident(session, incident_id, with_relations=True)
    if incident is None:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found.")
    return incident


_ERROR_STATUS = {
    "not_configured": 503,
    "memory_unavailable": 409,
    "rate_limit": 429,
    "timeout": 504,
    "auth": 502,
    "bad_response": 502,
    "provider": 502,
}


@router.post("/{incident_id}/analyze", response_model=AnalysisResponse)
def analyze(
    incident_id: str, payload: AnalysisRequest, request: Request, session: Session = Depends(get_db)
):
    incident = _incident_or_404(session, incident_id)
    deps = AgentDeps(
        settings=request.app.state.settings,
        llm_service=request.app.state.llm_service,
        memory_service=request.app.state.memory_service,
    )
    try:
        return incident_agent.analyze_incident(
            session, incident, use_memory=payload.use_memory, deps=deps
        )
    except incident_agent.AnalysisError as exc:
        raise HTTPException(status_code=_ERROR_STATUS.get(exc.kind, 502), detail=exc.message) from exc


@router.post("/{incident_id}/outcomes", response_model=OutcomeSubmissionResponse, status_code=201)
def submit_outcome(
    incident_id: str, payload: OutcomeCreateRequest, request: Request, session: Session = Depends(get_db)
):
    incident = _incident_or_404(session, incident_id)
    settings = request.app.state.settings
    try:
        result = outcome_service.submit_verified_outcome(
            session, incident, payload,
            bank_id=settings.hindsight_bank_id,
            memory_service=request.app.state.memory_service,
        )
    except outcome_service.DuplicateOutcomeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    outcome: Outcome = result["outcome"]
    return OutcomeSubmissionResponse(
        outcome_id=outcome.outcome_id,
        incident_id=outcome.incident_id,
        decision_id=outcome.decision_id,
        action_taken=outcome.action_taken,
        effectiveness=outcome.effectiveness,
        verification=outcome.verification,
        resolution_minutes=outcome.resolution_minutes,
        verified_at=outcome.verified_at,
        lesson=outcome.lesson,
        retention_status=result["retention_status"],
        incident_status=result["incident_status"],
        root_cause_status=result["root_cause_status"],
    )


@router.get("/{incident_id}/memory", response_model=MemoryStatusResponse)
def memory_status(incident_id: str, request: Request, session: Session = Depends(get_db)):
    _incident_or_404(session, incident_id)
    memory = request.app.state.memory_service
    status = memory.status() if hasattr(memory, "status") else {}
    latest = session.scalar(
        select(IncidentAnalysis)
        .where(IncidentAnalysis.incident_id == incident_id, IncidentAnalysis.mode == "memory")
        .order_by(IncidentAnalysis.created_at.desc())
    )
    rows = list(session.scalars(
        select(MemoryRetention)
        .where(MemoryRetention.incident_id == incident_id)
        .order_by(MemoryRetention.created_at.desc())
    ).all())
    return {
        "incident_id": incident_id,
        "memory_mode": getattr(memory, "mode", status.get("mode", "unknown")),
        "memory_enabled": bool(getattr(memory, "enabled", False)),
        "memory_status": status.get("status", "unknown"),
        "last_retrieved_evidence": (latest.evidence_json if latest else []) or [],
        "retention_records": rows,
    }


@router.post(
    "/{incident_id}/retentions/{retention_id}/retry",
    response_model=RetentionRecordResponse,
)
def retry_retention(
    incident_id: str, retention_id: str, request: Request, session: Session = Depends(get_db)
):
    incident = _incident_or_404(session, incident_id)
    row = session.get(MemoryRetention, retention_id)
    if row is None or row.incident_id != incident_id:
        raise HTTPException(status_code=404, detail=f"Retention record {retention_id} not found.")
    memory = request.app.state.memory_service
    if not getattr(memory, "enabled", False):
        raise HTTPException(
            status_code=409,
            detail="Retention cannot be retried while MEMORY_MODE=disabled; "
                   "the outcome remains safely stored in SQLite.",
        )
    if row.status == "retained":
        return row  # idempotent no-op: prevents duplicate ingestion
    outcome = session.get(Outcome, row.outcome_id) if row.outcome_id else None
    if outcome is None:
        raise HTTPException(status_code=404, detail="Linked outcome not found for retention record.")
    decision = session.get(Decision, outcome.decision_id) if outcome.decision_id else None
    return memory_ingestion_service.attempt_retention(
        session, row, incident, outcome, decision, memory
    )


@router.get("/{incident_id}/analyses", response_model=list[AnalysisResponse])
def list_analyses(incident_id: str, session: Session = Depends(get_db)):
    _incident_or_404(session, incident_id)
    rows = list(session.scalars(
        select(IncidentAnalysis)
        .where(IncidentAnalysis.incident_id == incident_id)
        .order_by(IncidentAnalysis.created_at.desc())
    ).all())
    return [r.response_json for r in rows]


@router.get("/{incident_id}/analysis-comparison")
def analysis_comparison(incident_id: str, session: Session = Depends(get_db)):
    _incident_or_404(session, incident_id)
    def latest(mode: str):
        row = session.scalar(
            select(IncidentAnalysis)
            .where(IncidentAnalysis.incident_id == incident_id, IncidentAnalysis.mode == mode)
            .order_by(IncidentAnalysis.created_at.desc())
        )
        return row.response_json if row else None

    return {
        "incident_id": incident_id,
        "baseline": latest("baseline"),
        "memory": latest("memory"),
    }
