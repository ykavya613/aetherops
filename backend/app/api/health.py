"""GET /health - truthful readiness without exposing secrets.

Distinguishes: app running, database reachable, schema initialized,
Groq configured (live connectivity unverified unless a smoke test was
run — /health never makes an inference call), and Hindsight
disabled / enabled-reachable / enabled-unavailable.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Request

from app.database import check_database

router = APIRouter(tags=["health"])


@router.get("/health")
def health(request: Request) -> dict:
    settings = request.app.state.settings
    database = check_database(request.app.state.engine)
    memory = request.app.state.memory_service.status()
    groq = request.app.state.llm_service.status()

    degraded = (
        database["status"] != "ok"
        or not database.get("schema_initialized", False)
        or memory.get("status") in ("unreachable", "error")
    )
    return {
        "status": "degraded" if degraded else "ok",
        "service": settings.app_name,
        "phase": 2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "backend": {"status": "ok"},
        "database": database,
        "memory": memory,
        "groq": groq,
    }
