"""Centralized environment configuration.

Precedence (highest first), via pydantic-settings:
1. Process environment variables (e.g. set in PowerShell / CI).
2. Repo-root ``.env`` (``aetherops/.env``) if it exists.
3. Backend-local ``.env`` (``aetherops/backend/.env``) if it exists.
4. Built-in defaults below.

Only the first existing env file is loaded, making precedence explicit
and independent of the caller's working directory. Secrets are never
hardcoded, printed, or returned by the API.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
DATA_DIR = REPO_ROOT / "data"

_ENV_CANDIDATES = (REPO_ROOT / ".env", BACKEND_DIR / ".env")


def resolve_env_file() -> Path | None:
    """First existing env file wins (repo-root before backend-local)."""
    for candidate in _ENV_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def resolve_database_url(database_url: str) -> str:
    """Resolve a relative SQLite path against the repo root.

    Keeps in-memory (``sqlite://`` / ``sqlite:///:memory:``) and absolute
    URLs untouched, so tests/deployment overrides keep working while the
    default always lands at the same absolute file regardless of CWD.
    """
    prefix = "sqlite:///"
    if database_url.startswith(prefix):
        remainder = database_url[len(prefix):]
        if remainder and remainder != ":memory:" and not Path(remainder).is_absolute():
            # Covers both sqlite:///./aetherops.db and sqlite:///aetherops.db
            relative = remainder[2:] if remainder.startswith("./") else remainder
            absolute = (REPO_ROOT / relative).resolve()
            return f"sqlite:///{absolute.as_posix()}"
    return database_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=resolve_env_file(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_name: str = "AetherOps"
    app_env: str = "development"
    # Both spellings: browsers treat localhost and 127.0.0.1 as different origins.
    frontend_origin: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Groq (LLM). Empty by default -> health reports "not_configured".
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-120b"
    groq_timeout_seconds: float = 30.0

    # Hindsight (official OSS service, when available).
    # MEMORY_MODE: "disabled" (default, explicit no-op) or "hindsight".
    memory_mode: Literal["disabled", "hindsight"] = "disabled"
    hindsight_api_url: str = "http://localhost:8888"
    hindsight_bank_id: str = "aetherops-demo"
    hindsight_api_key: str | None = None
    hindsight_timeout_seconds: float = 10.0

    # Application database (SQLite). Relative paths resolve to repo root.
    database_url: str = "sqlite:///./aetherops.db"

    # Customer-impact matching window (minutes, inclusive).
    impact_window_minutes: int = 60

    @property
    def resolved_database_url(self) -> str:
        return resolve_database_url(self.database_url)

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_api_key and self.groq_api_key.strip())

    @property
    def groq_key_present(self) -> bool:
        return self.groq_configured


@lru_cache
def get_settings() -> Settings:
    return Settings()
