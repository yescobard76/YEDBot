"""Ajustes comunes de pytest."""

from __future__ import annotations

import pytest

from server import notify


@pytest.fixture(autouse=True)
def _isolate_notify_config(monkeypatch, tmp_path):
    """Cada test arranca sin notificaciones guardadas en disco."""
    monkeypatch.setattr(notify, "NOTIFY_PATH", tmp_path / "notify.json")
    notify.reset()
    yield
    notify.reset()
