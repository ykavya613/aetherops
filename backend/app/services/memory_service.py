"""Memory-service interface shared by the Hindsight adapter and the
explicitly disabled mode.

Contract (Phase 1):
- ``retain`` stores one verified experience and reports whether it was
  actually accepted (``stored=True`` only for the Hindsight adapter on
  a successful SDK call).
- ``recall`` returns retrieved items, or an explicitly ``disabled``
  empty result. Disabled mode never fabricates memories.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass
class RetainedMemory:
    text: str
    memory_type: str | None = None
    chunk_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RetainResult:
    status: str  # "retained" | "disabled" | "error"
    stored: bool
    bank_id: str | None = None
    detail: str | None = None


@dataclass
class RecallResult:
    status: str  # "ok" | "disabled" | "error"
    results: list[RetainedMemory] = field(default_factory=list)
    bank_id: str | None = None
    detail: str | None = None


@runtime_checkable
class MemoryService(Protocol):
    mode: str
    enabled: bool

    def retain(
        self,
        content: str,
        *,
        context: str | None = None,
        document_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> RetainResult: ...

    def recall(
        self,
        query: str,
        *,
        max_tokens: int | None = None,
    ) -> RecallResult: ...

    def status(self) -> dict[str, Any]: ...


class DisabledMemoryService:
    """Explicitly disabled memory: app runs, nothing is stored/recalled."""

    mode = "disabled"
    enabled = False

    def __init__(self, bank_id: str | None = None) -> None:
        self.bank_id = bank_id

    def retain(self, content: str, **_: Any) -> RetainResult:
        return RetainResult(
            status="disabled",
            stored=False,
            bank_id=self.bank_id,
            detail="MEMORY_MODE=disabled; nothing was retained.",
        )

    def recall(self, query: str, **_: Any) -> RecallResult:
        return RecallResult(
            status="disabled",
            results=[],
            bank_id=self.bank_id,
            detail="MEMORY_MODE=disabled; no memories were recalled.",
        )

    def status(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "enabled": False,
            "configured": False,
            "status": "disabled",
            "bank_id": self.bank_id,
            "detail": "Hindsight is disabled via MEMORY_MODE=disabled.",
        }


def build_memory_service(settings) -> MemoryService:
    """Factory: Hindsight adapter only when explicitly requested."""
    if settings.memory_mode == "hindsight":
        from app.services.hindsight_service import HindsightMemoryService

        return HindsightMemoryService(settings)
    return DisabledMemoryService(bank_id=settings.hindsight_bank_id)
