"""Offline test setup.

Every test app uses its own temporary file database (never the dev
DB), MEMORY_MODE=disabled, and no live Groq/Hindsight calls.
``client`` is seeded; ``unseeded_client`` starts empty.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("MEMORY_MODE", "disabled")
os.environ.setdefault("GROQ_API_KEY", "")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.database import init_db, make_engine, make_session_factory  # noqa: E402
from app.services.seed_service import seed_database  # noqa: E402


def _make_app(tmp_path: Path, *, seed: bool):
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        memory_mode="disabled",
        groq_api_key=None,
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
    )
    engine = make_engine(settings.resolved_database_url)
    init_db(engine)
    if seed:
        session = make_session_factory(engine)()
        try:
            seed_database(session)
        finally:
            session.close()
    from app.main import create_app

    return create_app(settings=settings, engine=engine)


@pytest.fixture()
def client(tmp_path) -> TestClient:
    """Seeded app on a fresh temporary database."""
    return TestClient(_make_app(tmp_path, seed=True))


@pytest.fixture()
def unseeded_client(tmp_path) -> TestClient:
    return TestClient(_make_app(tmp_path, seed=False))


@pytest.fixture()
def db_session_factory(tmp_path):
    """Raw session factory on a fresh temp DB (for service-level tests)."""
    engine = make_engine(f"sqlite:///{(tmp_path / 'svc.db').as_posix()}")
    init_db(engine)
    return make_session_factory(engine)
