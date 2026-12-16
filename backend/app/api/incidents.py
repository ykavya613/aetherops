"""Incident endpoints, impact, decisions and outcomes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.decision import Decision
from app.models.outcome import Outcome
from app.schemas.common import PaginatedResponse
from app.schemas.decision import DecisionResponse
from app.schemas.impact import ImpactResponse
from app.schemas.incident import (
    IncidentCreate,
    IncidentDetailResponse,
    IncidentResponse,
    IncidentUpdate,
)
from app.schemas.outcome import OutcomeResponse
from app.services import incident_service, impact_service

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


def _get_or_404(session: Session, incident_id: str, *, relations: bool = False):
    incident = incident_service.get_incident(session, incident_id, with_relations=relations)
    if incident is None:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found.")
    return incident


@router.get("", response_model=PaginatedResponse[IncidentResponse])
def list_incidents(
    session: Session = Depends(get_db),
    search: str | None = None,
    status: str | None = None,
    severity: str | None = None,
    service: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    items, total = incident_service.list_incidents(
        session, search=search, status=status, severity=severity,
        service=service, limit=limit, offset=offset,
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.post("", response_model=IncidentResponse, status_code=201)
def create_incident(payload: IncidentCreate, session: Session = Depends(get_db)):
    try:
        return incident_service.create_incident(session, payload)
    except incident_service.DuplicateIncidentError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{incident_id}", response_model=IncidentDetailResponse)
def get_incident(incident_id: str, session: Session = Depends(get_db)):
    return _get_or_404(session, incident_id, relations=True)


@router.patch("/{incident_id}", response_model=IncidentResponse)
def update_incident(
    incident_id: str, payload: IncidentUpdate, session: Session = Depends(get_db)
):
    incident = _get_or_404(session, incident_id)
    return incident_service.update_incident(session, incident, payload)


@router.get("/{incident_id}/impact", response_model=ImpactResponse)
def get_impact(incident_id: str, request: Request, session: Session = Depends(get_db)):
    incident = _get_or_404(session, incident_id)
    window = request.app.state.settings.impact_window_minutes
    result = impact_service.compute_candidate_impact(session, incident, window)
    return result


@router.get("/{incident_id}/decisions", response_model=list[DecisionResponse])
def get_decisions(incident_id: str, session: Session = Depends(get_db)):
    _get_or_404(session, incident_id)
    stmt = (
        select(Decision)
        .where(Decision.incident_id == incident_id)
        .order_by(Decision.recorded_at.asc(), Decision.decision_id.asc())
    )
    return list(session.scalars(stmt).all())


@router.get("/{incident_id}/outcomes", response_model=list[OutcomeResponse])
def get_outcomes(incident_id: str, session: Session = Depends(get_db)):
    _get_or_404(session, incident_id)
    stmt = (
        select(Outcome)
        .where(Outcome.incident_id == incident_id)
        .order_by(Outcome.verified_at.asc(), Outcome.outcome_id.asc())
    )
    return list(session.scalars(stmt).all())
