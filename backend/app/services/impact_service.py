"""Deterministic candidate customer-impact matching.

A ticket is a candidate iff ALL hold:
1. ticket.service == incident.service
2. ticket.signal == incident.signal
3. incident.started_at <= ticket.reported_at <= started_at + window

The ticket.incident_id link is NOT used (live tickets are unassigned).
No Groq/Hindsight/AI is involved. Results are candidates only —
causation and total affected population are not confirmed.
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import ensure_utc
from app.models.account import MerchantAccount
from app.models.incident import Incident
from app.models.ticket import SupportTicket
from app.schemas.impact import DISCLAIMER


def compute_candidate_impact(
    session: Session, incident: Incident, window_minutes: int = 60
) -> dict:
    start = ensure_utc(incident.started_at)
    end = start + timedelta(minutes=window_minutes)

    stmt = (
        select(SupportTicket)
        .where(
            SupportTicket.service == incident.service,
            SupportTicket.signal == incident.signal,
        )
        .options(selectinload(SupportTicket.account))
        .order_by(SupportTicket.reported_at.asc(), SupportTicket.ticket_id.asc())
    )
    candidates: list[SupportTicket] = []
    accounts_by_id: dict[str, MerchantAccount] = {}
    for ticket in session.scalars(stmt).all():
        reported = ensure_utc(ticket.reported_at)
        if reported is None or not (start <= reported <= end):  # inclusive bounds
            continue
        candidates.append(ticket)
        if ticket.account is not None and ticket.account.account_id not in accounts_by_id:
            accounts_by_id[ticket.account.account_id] = ticket.account

    return {
        "incident_id": incident.incident_id,
        "matching_window_minutes": window_minutes,
        "candidate_ticket_count": len(candidates),
        "candidate_account_count": len(accounts_by_id),
        "candidate_tickets": candidates,
        "candidate_accounts": list(accounts_by_id.values()),
        "matching_criteria": {
            "service": f"ticket.service == incident.service ({incident.service})",
            "signal": f"ticket.signal == incident.signal ({incident.signal})",
            "time_window": (
                f"incident.started_at ({start.isoformat()}) <= ticket.reported_at "
                f"<= started_at + {window_minutes} minutes ({end.isoformat()}), inclusive"
            ),
        },
        "disclaimer": DISCLAIMER,
    }
