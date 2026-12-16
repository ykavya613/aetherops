"""LLM service tests with an injected fake client (no network)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.config import Settings
from app.services.llm_service import LLMNotConfiguredError, LLMService


class FakeChat:
    def create(self, **kwargs):
        assert kwargs["model"] == "openai/gpt-oss-120b"
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="OK"))]
        )


class FakeGroqClient:
    def __init__(self):
        self.chat = SimpleNamespace(completions=FakeChat())


def test_unconfigured_raises_clear_error():
    svc = LLMService(Settings(groq_api_key=None))
    assert svc.is_configured is False
    with pytest.raises(LLMNotConfiguredError):
        svc.ping()


def test_complete_with_fake_client():
    svc = LLMService(Settings(groq_api_key="fake"), client=FakeGroqClient())
    assert svc.ping() == "OK"
    status = svc.status()
    assert status["configured"] is True
    assert "fake" not in str(status)
