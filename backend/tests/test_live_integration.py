"""Live integration tests — explicitly skipped unless opted in.

Enable Groq:   $env:RUN_LIVE_GROQ=1  (requires GROQ_API_KEY in .env)
Enable memory: $env:RUN_LIVE_HINDSIGHT=1 (requires MEMORY_MODE=hindsight
               and a dedicated test bank)
Skipped live tests are NEVER evidence of live success.
"""

from __future__ import annotations

import os

import pytest

from app.config import get_settings

RUN_GROQ = os.getenv("RUN_LIVE_GROQ") == "1"
RUN_HINDSIGHT = os.getenv("RUN_LIVE_HINDSIGHT") == "1"


@pytest.mark.skipif(not (RUN_GROQ and get_settings().groq_configured),
                    reason="Live Groq pending: set RUN_LIVE_GROQ=1 and GROQ_API_KEY")
def test_live_groq_ping():
    from app.services.llm_service import LLMService

    reply = LLMService(get_settings()).ping()
    assert reply.strip()


@pytest.mark.skipif(not (RUN_HINDSIGHT and get_settings().memory_mode == "hindsight"),
                    reason="Live Hindsight pending: set RUN_LIVE_HINDSIGHT=1, MEMORY_MODE=hindsight")
def test_live_hindsight_retain_recall_roundtrip():
    from app.services.memory_service import build_memory_service

    memory = build_memory_service(get_settings())
    marker = "INC-LIVE-SMOKE-TEST opossum zephyr verified smoke experience"
    result = memory.retain(marker, context="live integration test (test bank only)")
    assert result.stored is True
    recalled = memory.recall("INC-LIVE-SMOKE-TEST opossum zephyr")
    assert recalled.status == "ok"
    assert any("opossum" in r.text for r in recalled.results)


@pytest.mark.skip(reason="Full persistent-memory workflow requires live Groq + live Hindsight (both pending)")
def test_live_full_workflow():
    pass
