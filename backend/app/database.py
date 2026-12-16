"""SQLAlchemy engine/session setup.

- SQLite foreign keys are enforced on every connection.
- Relative SQLite URLs resolve to an absolute repo-root path
  (see ``app.config.resolve_database_url``); absolute URLs, in-memory
  databases and deployment overrides pass through unchanged.
- ``init_db`` creates missing tables only (``create_all``) — it never
  drops or resets a populated database.
- The database URL (which may contain credentials) is never exposed
  in API responses.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timezone

from fastapi import Request
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings, resolve_database_url


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(value: datetime | None) -> datetime | None:
    """Normalize naive (SQLite-stored) datetimes to aware UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _enable_sqlite_fk(dbapi_connection, _record) -> None:
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def make_engine(database_url: str | None = None):
    url = resolve_database_url(database_url or get_settings().resolved_database_url)
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=connect_args, pool_pre_ping=True)
    if url.startswith("sqlite"):
        event.listen(engine, "connect", _enable_sqlite_fk)
    return engine


def make_session_factory(engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db(engine) -> None:
    """Create any missing tables. Never drops existing data."""
    from app import models  # noqa: F401  (ensures all models are registered)

    Base.metadata.create_all(bind=engine)


REQUIRED_TABLES = {
    "merchant_accounts",
    "incidents",
    "support_tickets",
    "decisions",
    "outcomes",
    "memory_retentions",
    "incident_analyses",
}


def check_database(engine=None) -> dict:
    """Reachability + schema status, without leaking the URL."""
    eng = engine if engine is not None else default_engine
    try:
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        tables = set(inspect(eng).get_table_names())
        schema_initialized = REQUIRED_TABLES.issubset(tables)
        return {"status": "ok", "schema_initialized": schema_initialized}
    except Exception as exc:  # noqa: BLE001 - type only, no URL/secret/stack trace
        return {
            "status": "error",
            "schema_initialized": False,
            "error_type": type(exc).__name__,
        }


def get_db(request: Request) -> Iterator[Session]:
    """Request-scoped session from the app's configured factory."""
    factory = request.app.state.session_factory
    session = factory()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# Default engine/factory for scripts (seed) and module-level app wiring.
default_engine = make_engine()
SessionLocal = make_session_factory(default_engine)
engine = default_engine  # backwards-compatible alias (Phase 1)
