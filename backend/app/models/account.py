"""MerchantAccount model (fictional merchant accounts from the seed)."""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MerchantAccount(Base):
    __tablename__ = "merchant_accounts"

    account_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    segment: Mapped[str | None] = mapped_column(String(64), nullable=True)
    region: Mapped[str | None] = mapped_column(String(128), nullable=True)

    tickets: Mapped[list["SupportTicket"]] = relationship(  # noqa: F821
        back_populates="account", cascade="save-update, merge"
    )
