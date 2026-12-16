"""AetherOps FastAPI application entry point.

Run from the ``backend/`` directory:
    uvicorn app.main:app --reload --port 8000

``create_app`` accepts explicit settings/engine overrides for tests;
with no arguments it uses environment configuration and creates any
missing tables (never drops data) so a fresh database works at once.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.accounts import router as accounts_router
from app.api.analysis import router as analysis_router
from app.api.dashboard import router as dashboard_router
from app.api.health import router as health_router
from app.api.incidents import router as incidents_router
from app.api.tickets import router as tickets_router
from app.config import Settings, get_settings
from app.database import init_db, make_engine, make_session_factory
from app.services.llm_service import LLMService
from app.services.memory_service import build_memory_service


def create_app(settings: Settings | None = None, engine=None) -> FastAPI:
    settings = settings or get_settings()
    engine = engine or make_engine(settings.resolved_database_url)
    init_db(engine)

    app = FastAPI(title=settings.app_name, version="0.2.0")
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)
    app.state.memory_service = build_memory_service(settings)
    app.state.llm_service = LLMService(settings)

    origins = [o.strip() for o in settings.frontend_origin.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(incidents_router)
    app.include_router(analysis_router)
    app.include_router(accounts_router)
    app.include_router(tickets_router)
    app.include_router(dashboard_router)
    return app


app = create_app()
