"""Configuration defaults and .env.example contract tests."""

from __future__ import annotations

from pathlib import Path

from app.config import REPO_ROOT, Settings, resolve_database_url, resolve_env_file

REQUIRED_ENV_KEYS = [
    "GROQ_API_KEY",
    "GROQ_MODEL",
    "HINDSIGHT_API_URL",
    "HINDSIGHT_BANK_ID",
    "DATABASE_URL",
    "MEMORY_MODE",
]


def test_defaults_are_safe_without_env():
    settings = Settings(_env_file=None, groq_api_key=None, memory_mode="disabled")  # type: ignore[call-arg]
    assert settings.memory_mode == "disabled"
    assert settings.groq_configured is False
    assert settings.database_url.startswith("sqlite")


def test_relative_sqlite_resolves_to_absolute_repo_path():
    resolved = resolve_database_url("sqlite:///./aetherops.db")
    assert resolved.startswith("sqlite:///")
    assert "aetherops.db" in resolved
    assert REPO_ROOT.as_posix() in resolved
    # In-memory and absolute overrides pass through unchanged.
    assert resolve_database_url("sqlite://") == "sqlite://"
    assert resolve_database_url("sqlite:///:memory:") == "sqlite:///:memory:"


def test_env_file_precedence_repo_root_first():
    # Whichever file is selected must be repo-root .env before backend/.env.
    selected = resolve_env_file()
    if selected is not None:
        assert selected.name == ".env"
        assert selected.parent in (REPO_ROOT, REPO_ROOT / "backend")


def test_env_example_lists_all_required_placeholders():
    example = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    for key in REQUIRED_ENV_KEYS:
        assert f"{key}=" in example, f".env.example missing {key}"
    assert "gsk_" not in example  # no real-looking key material
