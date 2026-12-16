"""Merchant account endpoints (read-only for the MVP)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.account import MerchantAccount
from app.schemas.account import AccountDetailResponse, AccountResponse
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


@router.get("", response_model=PaginatedResponse[AccountResponse])
def list_accounts(
    session: Session = Depends(get_db),
    segment: str | None = None,
    region: str | None = None,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    filters = []
    if segment:
        filters.append(MerchantAccount.segment == segment)
    if region:
        filters.append(MerchantAccount.region == region)
    if search:
        filters.append(MerchantAccount.name.ilike(f"%{search}%"))
    total = session.scalar(
        select(func.count()).select_from(MerchantAccount).where(*filters)
    ) or 0
    stmt = (
        select(MerchantAccount).where(*filters)
        .order_by(MerchantAccount.account_id.asc())
        .limit(limit).offset(offset)
    )
    return {"items": list(session.scalars(stmt).all()), "total": int(total),
            "limit": limit, "offset": offset}


@router.get("/{account_id}", response_model=AccountDetailResponse)
def get_account(account_id: str, session: Session = Depends(get_db)):
    stmt = (
        select(MerchantAccount)
        .where(MerchantAccount.account_id == account_id)
        .options(selectinload(MerchantAccount.tickets))
    )
    account = session.scalar(stmt)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found.")
    # Deterministic ticket order regardless of load order.
    account.tickets = sorted(account.tickets, key=lambda t: (t.reported_at, t.ticket_id))
    return account
