"""Incident model. JSON columns preserve the seed's field structures."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, utcnow


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        Index("ix_incidents_status_started", "status", "started_at"),
        Index("ix_incidents_service_signal", "service", "signal"),
    )

    incident_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    service: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    signal: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open", index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    observed_log: Mapped[str | None] = mapped_column(Text, nullable=True)
    observed_metrics: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    customer_impact_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    confirmed_root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    # "unverified" until a human verifies an outcome; never set by create APIs.
    root_cause_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified"
    )
    investigation_checks: Mapped[list[Any] | None] = mapped_column(JSON, nullable=True)
    resolution_attempts: Mapped[list[Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    tickets: Mapped[list["SupportTicket"]] = relationship(back_populates="incident")  # noqa: F821
    decisions: Mapped[list["Decision"]] = relationship(back_populates="incident", order_by="Decision.recorded_at")  # noqa: F821
    outcomes: Mapped[list["Outcome"]] = relationship(back_populates="incident", order_by="Outcome.verified_at")  # noqa: F821
    memory_retentions: Mapped[list["MemoryRetention"]] = relationship(back_populates="incident")  # noqa: F821
