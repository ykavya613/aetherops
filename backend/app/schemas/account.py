"""Merchant account response schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.schemas.ticket import TicketResponse


class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    account_id: str
    name: str
    segment: str | None = None
    region: str | None = None


class AccountDetailResponse(AccountResponse):
    tickets: list[TicketResponse] = []
