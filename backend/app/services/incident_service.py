"""Incident queries and creation (Phase 2: no AI, no memory retention)."""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.incident import Incident
from app.schemas.incident import IncidentCreate, IncidentUpdate


class DuplicateIncidentError(ValueError):
    """Raised when an explicitly requested incident ID already exists (-> 409)."""


def _generate_incident_id(session: Session) -> str:
    while True:
        candidate = f"INC-{uuid.uuid4().hex[:8].upper()}"
        if session.get(Incident, candidate) is None:
            return candidate


def list_incidents(
    session: Session,
    *,
    search: str | None = None,
    status: str | None = None,
    severity: str | None = None,
    service: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Incident], int]:
    filters = []
    if status:
        filters.append(Incident.status == status)
    if severity:
        filters.append(Incident.severity == severity)
    if service:
        filters.append(Incident.service == service)
    if search:
        pattern = f"%{search}%"
        filters.append(or_(Incident.incident_id.ilike(pattern), Incident.title.ilike(pattern)))

    total = session.scalar(select(func.count()).select_from(Incident).where(*filters)) or 0
    stmt = (
        select(Incident)
        .where(*filters)
        .order_by(Incident.started_at.desc(), Incident.incident_id.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt).all()), int(total)


def get_incident(session: Session, incident_id: str, *, with_relations: bool = False) -> Incident | None:
    stmt = select(Incident).where(Incident.incident_id == incident_id)
    if with_relations:
        stmt = stmt.options(
            selectinload(Incident.decisions), selectinload(Incident.outcomes)
        )
    return session.scalar(stmt)


def create_incident(session: Session, payload: IncidentCreate, *, incident_id: str | None = None) -> Incident:
    new_id = incident_id or _generate_incident_id(session)
    if session.get(Incident, new_id) is not None:
        raise DuplicateIncidentError(f"Incident {new_id} already exists.")
    incident = Incident(
        incident_id=new_id,
        title=payload.title,
        service=payload.service,
        signal=payload.signal,
        severity=payload.severity,
        status="open",  # new incidents always start open…
        root_cause_status="unverified",  # …and with unverified root cause
        started_at=payload.started_at,
        observed_log=payload.observed_log,
        observed_metrics=payload.observed_metrics,
        investigation_checks=[],
        resolution_attempts=[],
    )
    # Schema forbids confirmed_root_cause on input; never accept it here.
    session.add(incident)
    try:
        session.commit()
    except Exception:
        session.rollback()
        raise
    session.refresh(incident)
    return incident


def update_incident(session: Session, incident: Incident, payload: IncidentUpdate) -> Incident:
    """Apply only permitted input fields (schema already forbids the rest)."""
    for field in (
        "title", "service", "signal", "severity",
        "started_at", "observed_log", "observed_metrics",
    ):
        value = getattr(payload, field)
        if value is not None:
            setattr(incident, field, value)
    try:
        session.commit()
    except Exception:
        session.rollback()
        raise
    session.refresh(incident)
    return incident
