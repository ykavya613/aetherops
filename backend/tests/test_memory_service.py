"""Disabled/adapters tests using fakes only - no network."""

from __future__ import annotations

from types import SimpleNamespace

from app.config import Settings
from app.services.hindsight_service import HindsightMemoryService
from app.services.memory_service import DisabledMemoryService, build_memory_service


def test_disabled_mode_retains_and_recalls_nothing():
    svc = DisabledMemoryService(bank_id="b1")
    retained = svc.retain("anything")
    assert retained.status == "disabled"
    assert retained.stored is False

    recalled = svc.recall("anything")
    assert recalled.status == "disabled"
    assert recalled.results == []  # never fabricated


def test_factory_uses_disabled_by_default():
    svc = build_memory_service(Settings(memory_mode="disabled"))
    assert isinstance(svc, DisabledMemoryService)


class FakeHindsightClient:
    def __init__(self):
        self.retained = None

    def retain(self, **kwargs):
        self.retained = kwargs

    def recall(self, **kwargs):
        return SimpleNamespace(
            results=[SimpleNamespace(text=f"hit for {kwargs['query']}", type="world", chunk_id=None)]
        )

    def get_version(self):
        return SimpleNamespace(api_version="fake-1.0", features=None)


def test_hindsight_adapter_with_fake_client():
    svc = HindsightMemoryService(Settings(memory_mode="hindsight"), client=FakeHindsightClient())
    retained = svc.retain("INC-001 verified outcome ...", document_id="INC-001")
    assert retained.stored is True
    assert svc._client.retained["bank_id"] == svc.bank_id

    recalled = svc.recall("pool saturation")
    assert recalled.status == "ok"
    assert recalled.results[0].text.startswith("hit for")
