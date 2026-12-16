"""Read-only dashboard summary: live counts only, nothing hardcoded."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.account import MerchantAccount
from app.models.incident import Incident
from app.models.outcome import Outcome
from app.models.ticket import SupportTicket

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def dashboard_summary(session: Session = Depends(get_db)) -> dict:
    def count(model, *where) -> int:
        return int(session.scalar(select(func.count()).select_from(model).where(*where)) or 0)

    severity_rows = session.execute(
        select(Incident.severity, func.count()).group_by(Incident.severity)
    ).all()
    return {
        "total_incidents": count(Incident),
        "open_incidents": count(Incident, Incident.status == "open"),
        "closed_incidents": count(Incident, Incident.status == "closed"),
        "incidents_by_severity": {str(k): int(v) for k, v in severity_rows},
        "merchant_accounts": count(MerchantAccount),
        "support_tickets": count(SupportTicket),
        "verified_outcomes": count(
            Outcome, Outcome.verification.is_not(None), Outcome.verified_at.is_not(None)
        ),
    }
