"""Hindsight adapter using the official ``hindsight-client`` SDK.

Docs pattern (verified against Hindsight Python client docs):
    from hindsight_client import Hindsight
    client = Hindsight(base_url="http://localhost:8888", timeout=30.0)
    client.retain(bank_id=..., content=..., retain_async=False)
    result = client.recall(bank_id=..., query=...)
    for item in result.results: item.text

The client is created lazily so importing the app (and the disabled
mode) never requires a live server or the SDK to be reachable.
Errors are returned as structured results, never fabricated data.
"""

from __future__ import annotations

from typing import Any

from app.services.memory_service import RecallResult, RetainedMemory, RetainResult


class HindsightMemoryService:
    mode = "hindsight"
    enabled = True

    def __init__(self, settings, client: Any | None = None) -> None:
        self.settings = settings
        self.bank_id = settings.hindsight_bank_id
        self.base_url = settings.hindsight_api_url
        self._client = client  # injectable for tests; normally lazy

    def _get_client(self):
        if self._client is None:
            from hindsight_client import Hindsight

            kwargs: dict[str, Any] = {
                "base_url": self.base_url,
                "timeout": float(self.settings.hindsight_timeout_seconds),
            }
            if self.settings.hindsight_api_key:
                kwargs["api_key"] = self.settings.hindsight_api_key
            self._client = Hindsight(**kwargs)
        return self._client

    def retain(
        self,
        content: str,
        *,
        context: str | None = None,
        document_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> RetainResult:
        try:
            client = self._get_client()
            kwargs: dict[str, Any] = {"bank_id": self.bank_id, "content": content}
            if context:
                kwargs["context"] = context
            if document_id:
                kwargs["document_id"] = document_id
            if metadata:
                kwargs["metadata"] = metadata
            kwargs["retain_async"] = False
            try:
                client.retain(**kwargs)
            except TypeError:
                # Older/newer SDK without retain_async: retry minimally.
                kwargs.pop("retain_async", None)
                client.retain(**kwargs)
            return RetainResult(status="retained", stored=True, bank_id=self.bank_id)
        except Exception as exc:  # noqa: BLE001
            return RetainResult(
                status="error",
                stored=False,
                bank_id=self.bank_id,
                detail=f"{type(exc).__name__}: {exc}",
            )

    def recall(self, query: str, *, max_tokens: int | None = None) -> RecallResult:
        try:
            client = self._get_client()
            kwargs: dict[str, Any] = {"bank_id": self.bank_id, "query": query}
            if max_tokens is not None:
                kwargs["max_tokens"] = max_tokens
            response = client.recall(**kwargs)
            items = []
            for r in getattr(response, "results", []) or []:
                items.append(
                    RetainedMemory(
                        text=getattr(r, "text", str(r)),
                        memory_type=getattr(r, "type", None),
                        chunk_id=getattr(r, "chunk_id", None),
                    )
                )
            return RecallResult(status="ok", results=items, bank_id=self.bank_id)
        except Exception as exc:  # noqa: BLE001
            return RecallResult(
                status="error",
                results=[],
                bank_id=self.bank_id,
                detail=f"{type(exc).__name__}: {exc}",
            )

    def status(self) -> dict[str, Any]:
        base = {
            "mode": self.mode,
            "enabled": True,
            "configured": True,
            "bank_id": self.bank_id,
            "api_url": self.base_url,
        }
        try:
            client = self._get_client()
            version_req = getattr(client, "get_version", None)
            if callable(version_req):
                version = version_req()
                base.update(
                    status="ok",
                    api_version=getattr(version, "api_version", None),
                )
            else:
                base.update(status="configured", detail="SDK has no get_version(); reachability unverified.")
        except Exception as exc:  # noqa: BLE001 - type/message only, no secrets in URL
            base.update(status="unreachable", detail=f"{type(exc).__name__}: {exc}")
        return base
