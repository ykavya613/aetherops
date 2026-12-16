"""Groq LLM service using the official ``groq`` Python SDK.

The client is created lazily; no network call happens on import or on
``status()``. ``status()`` reports configuration only (key presence +
model name), never the key itself.
"""

from __future__ import annotations

from typing import Any


class LLMNotConfiguredError(RuntimeError):
    pass


class LLMService:
    def __init__(self, settings, client: Any | None = None) -> None:
        self.settings = settings
        self.model = settings.groq_model
        self._client = client  # injectable for tests

    @property
    def is_configured(self) -> bool:
        return bool(getattr(self.settings, "groq_api_key", None))

    def _get_client(self):
        if self._client is None:
            if not self.is_configured:
                raise LLMNotConfiguredError(
                    "GROQ_API_KEY is not set. Copy .env.example to .env and set it there."
                )
            from groq import Groq

            self._client = Groq(
                api_key=self.settings.groq_api_key,
                timeout=float(getattr(self.settings, "groq_timeout_seconds", 30.0)),
            )
        return self._client

    def complete(
        self,
        prompt: str,
        *,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.2,
    ) -> str:
        """Return assistant text for a prompt. Raises on config/API errors."""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        response = self._get_client().chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return response.choices[0].message.content or ""

    def ping(self) -> str:
        """Smoke test: tiny completion proving key + model work."""
        # Reasoning models may spend the whole budget before visible text.
        return self.complete("Reply with exactly: OK", max_tokens=64, temperature=0)

    def status(self) -> dict[str, Any]:
        return {
            "configured": self.is_configured,
            "status": "configured" if self.is_configured else "not_configured",
            # /health must not burn inference quota; live connectivity is
            # only proven by scripts/test_groq.py.
            "live_connectivity": "unverified",
            "model": self.model,
            "detail": (
                "GROQ_API_KEY is set; live connectivity unverified "
                "(run scripts/test_groq.py to verify)."
                if self.is_configured
                else "GROQ_API_KEY is not set; LLM calls will fail until configured."
            ),
        }
