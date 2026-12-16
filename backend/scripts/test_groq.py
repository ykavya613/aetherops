"""Groq smoke test: verifies GROQ_API_KEY + GROQ_MODEL with a tiny call.

Usage (PowerShell, from backend/):
    python -m scripts.test_groq
    python scripts\\test_groq.py

Exit codes: 0 = OK, 2 = not configured, 1 = API/config error.
Never prints the API key.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402
from app.services.llm_service import LLMNotConfiguredError, LLMService  # noqa: E402


def main() -> int:
    settings = get_settings()
    service = LLMService(settings)
    print(f"Model: {settings.groq_model}")
    print(f"API key configured: {service.is_configured}")
    if not service.is_configured:
        print("FAIL: GROQ_API_KEY is not set. Copy ..\\.env.example to ..\\.env and set it.")
        return 2
    try:
        reply = service.ping()
    except LLMNotConfiguredError as exc:
        print(f"FAIL (not configured): {exc}")
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL: {type(exc).__name__}: {exc}")
        return 1
    print(f"Reply: {reply.strip()!r}")
    print("OK: Groq key and model verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
