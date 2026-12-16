"""SupportTicket model. ``incident_id`` is nullable: live tickets are
not pre-assigned to incidents (impact matching is deterministic, not
based on this link)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SupportTicket(Base):
    __tablename__ = "support_tickets"
    __table_args__ = (
        Index("ix_tickets_service_signal_reported", "service", "signal", "reported_at"),
    )

    ticket_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("merchant_accounts.account_id"), nullable=False, index=True
    )
    incident_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("incidents.incident_id"), nullable=True, index=True
    )
    service: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    signal: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    reported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    account: Mapped["MerchantAccount"] = relationship(back_populates="tickets")  # noqa: F821
    incident: Mapped["Incident | None"] = relationship(back_populates="tickets")
