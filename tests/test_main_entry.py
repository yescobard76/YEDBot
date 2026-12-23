"""Tests for the FastAPI application factory in server/main.py."""

from __future__ import annotations

import importlib
import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import server.config as config
import server.db as db
import server.engine as engine_module
from server.config import Settings


class FakeStore:
    def __init__(self, *args, **kwargs) -> None:
        self.path = args[0] if args else None
        self.closed = False

    def close(self) -> None:
        self.closed = True


class FakeEngine:
    def __init__(self, store, settings, config_broken=None) -> None:
        self.store = store
        self.settings = settings
        self.config_broken = config_broken
        self.emitted: list[tuple[str, str, str]] = []
        self.stopped = False

    def _emit(self, level: str, category: str, message: str) -> None:
        self.emitted.append((level, category, message))

    async def stop(self) -> None:
        self.stopped = True


@pytest.fixture
def main_module(monkeypatch):
    monkeypatch.setattr(config, "load_settings", lambda: Settings())
    monkeypatch.setattr(config, "last_config_error", lambda: None)
    monkeypatch.setattr(db, "Store", FakeStore)
    monkeypatch.setattr(engine_module, "TradingEngine", FakeEngine)
    sys.modules.pop("server.main", None)
    module = importlib.import_module("server.main")
    try:
        yield module
    finally:
        sys.modules.pop("server.main", None)


def test_create_app_wires_state_lifespan_and_static_dashboard(main_module, monkeypatch) -> None:
    monkeypatch.setattr(main_module, "DIST", main_module.BASE_DIR / "frontend" / "dist")
    app = main_module.create_app()

    assert isinstance(app, FastAPI)
    assert isinstance(app.state.engine, FakeEngine)
    assert isinstance(app.state.store, FakeStore)
    assert app.state.engine.settings == Settings()

    with TestClient(app) as client:
        response = client.get("/")
        assert response.status_code == 200
        assert response.headers["X-Content-Type-Options"] == "nosniff"

    assert app.state.engine.emitted == [("INFO", "system", "Motor listo; inicio manual requerido")]
    assert app.state.engine.stopped is True
    assert app.state.store.closed is True


def test_create_app_without_dist_serves_build_instructions(main_module, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(main_module, "DIST", tmp_path / "missing-dist")
    app = main_module.create_app()

    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "El frontend no está compilado" in response.text
    assert "/api/status" in response.text
    assert response.headers["X-Frame-Options"] == "DENY"


def test_create_app_passes_config_error_and_loaded_settings(main_module, monkeypatch) -> None:
    custom = Settings()
    custom.risk.max_sl_ticks = 123
    broken = {"error": "config rota", "backup": None}
    monkeypatch.setattr(main_module, "load_settings", lambda: custom)
    monkeypatch.setattr(main_module, "last_config_error", lambda: broken)

    app = main_module.create_app()

    assert app.state.engine.settings.risk.max_sl_ticks == 123
    assert app.state.engine.config_broken == broken


def test_module_level_app_is_created(main_module) -> None:
    assert isinstance(main_module.app, FastAPI)
    assert isinstance(main_module.app.state.engine, FakeEngine)
