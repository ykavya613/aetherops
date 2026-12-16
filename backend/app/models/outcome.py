"""Outcome model (human-verified resolutions)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Outcome(Base):
    __tablename__ = "outcomes"

    outcome_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    incident_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("incidents.incident_id"), nullable=False, index=True
    )
    decision_id: Mapped[str | None] = mapped_column(
        String(32), ForeignKey("decisions.decision_id"), nullable=True, index=True
    )
    action_taken: Mapped[str] = mapped_column(Text, nullable=False)
    effectiveness: Mapped[str] = mapped_column(String(32), nullable=False)
    verification: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lesson: Mapped[str | None] = mapped_column(Text, nullable=True)

    incident: Mapped["Incident"] = relationship(back_populates="outcomes")  # noqa: F821
    decision: Mapped["Decision | None"] = relationship(back_populates="outcomes")
    memory_retentions: Mapped[list["MemoryRetention"]] = relationship(back_populates="outcome")  # noqa: F821
