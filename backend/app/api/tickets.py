"""Support ticket endpoints (read-only)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ticket import SupportTicket
from app.schemas.common import PaginatedResponse
from app.schemas.ticket import TicketResponse

router = APIRouter(prefix="/api/tickets", tags=["tickets"])


@router.get("", response_model=PaginatedResponse[TicketResponse])
def list_tickets(
    session: Session = Depends(get_db),
    account_id: str | None = None,
    incident_id: str | None = None,
    service: str | None = None,
    signal: str | None = None,
    status: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    filters = []
    if account_id:
        filters.append(SupportTicket.account_id == account_id)
    if incident_id:
        filters.append(SupportTicket.incident_id == incident_id)
    if service:
        filters.append(SupportTicket.service == service)
    if signal:
        filters.append(SupportTicket.signal == signal)
    if status:
        filters.append(SupportTicket.status == status)
    total = session.scalar(
        select(func.count()).select_from(SupportTicket).where(*filters)
    ) or 0
    stmt = (
        select(SupportTicket).where(*filters)
        .order_by(SupportTicket.reported_at.asc(), SupportTicket.ticket_id.asc())
        .limit(limit).offset(offset)
    )
    return {"items": list(session.scalars(stmt).all()), "total": int(total),
            "limit": limit, "offset": offset}


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(ticket_id: str, session: Session = Depends(get_db)):
    ticket = session.get(SupportTicket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found.")
    return ticket
