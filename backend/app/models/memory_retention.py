"""MemoryRetention: tracking rows for future Hindsight retention.

Tracking only in Phase 2 — no live retention happens yet, and a row
must never be marked ``retained`` unless an actual Hindsight retain
call has been verified (Phase 3/4).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, utcnow

# Explicit lifecycle states.
STATUS_NOT_REQUESTED = "not_requested"
STATUS_PENDING = "pending"
STATUS_RETAINED = "retained"
STATUS_FAILED = "failed"
ALL_STATUSES = {STATUS_NOT_REQUESTED, STATUS_PENDING, STATUS_RETAINED, STATUS_FAILED}


class MemoryRetention(Base):
    __tablename__ = "memory_retentions"
    __table_args__ = (
        UniqueConstraint("outcome_id", "bank_id", "retention_key", name="uq_retention_outcome_bank_key"),
    )

    retention_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    incident_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("incidents.incident_id"), nullable=True, index=True
    )
    outcome_id: Mapped[str | None] = mapped_column(
        String(32), ForeignKey("outcomes.outcome_id"), nullable=True, index=True
    )
    bank_id: Mapped[str] = mapped_column(String(128), nullable=False)
    # Stable idempotency key so a retried retention cannot duplicate memory.
    retention_key: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=STATUS_NOT_REQUESTED, index=True
    )
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
    retained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    incident: Mapped["Incident | None"] = relationship(back_populates="memory_retentions")  # noqa: F821
    outcome: Mapped["Outcome | None"] = relationship(back_populates="memory_retentions")
