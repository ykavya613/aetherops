"""Health endpoint tests (no live external APIs)."""

from __future__ import annotations


def test_health_ok_with_disabled_memory(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["phase"] == 2
    assert body["backend"]["status"] == "ok"
    assert body["database"]["status"] == "ok"
    assert body["database"]["schema_initialized"] is True
    assert body["memory"]["mode"] == "disabled"
    assert body["memory"]["enabled"] is False
    assert body["memory"]["status"] == "disabled"
    assert body["groq"]["configured"] is False
    assert body["groq"]["status"] == "not_configured"
    # /health never makes an inference call; connectivity stays unverified.
    assert body["groq"]["live_connectivity"] == "unverified"


def test_health_does_not_leak_groq_key(tmp_path):
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app

    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        groq_api_key="gsk_test_secret_must_not_appear",
        memory_mode="disabled",
        database_url=f"sqlite:///{(tmp_path / 'health.db').as_posix()}",
    )
    resp = TestClient(create_app(settings=settings)).get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["groq"]["configured"] is True
    assert body["groq"]["live_connectivity"] == "unverified"
    assert body["groq"]["model"]  # model id is not a secret
    assert "gsk_test_secret_must_not_appear" not in resp.text
    assert str(tmp_path) not in resp.text  # no internal paths/URLs
