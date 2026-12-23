"""Tests de los endpoints /api/update/status y /api/update/apply."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import api, update
from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine


def base_status(**overrides):
    result = {
        "ok": True,
        "available": True,
        "current_commit": "aaaaaaa",
        "current_commit_full": "a" * 40,
        "latest_commit": "bbbbbbb",
        "latest_commit_full": "b" * 40,
        "behind": 2,
        "ahead": 0,
        "changes": ["Add update check", "Fix banner"],
        "change_count": 2,
        "branch": "main",
        "dirty": False,
        "can_apply": True,
        "reason": None,
        "checked_at": 1766450000,
        "cached": False,
        "error": None,
    }
    result.update(overrides)
    return result


@pytest.fixture(autouse=True)
def _clean_cache():
    update.clear_cache()
    yield
    update.clear_cache()


@pytest.fixture
def engine(tmp_path):
    store = Store(tmp_path / "update.db")
    instance = TradingEngine(store, Settings())
    yield instance
    store.close()


@pytest.fixture
def client(engine):
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    with TestClient(app) as instance:
        yield instance


def test_update_status_reports_available(client, monkeypatch) -> None:
    calls = []

    def fake_check(*, force=False):
        calls.append(force)
        return base_status()

    monkeypatch.setattr(api.update_service, "check_for_update", fake_check)

    response = client.get("/api/update/status")

    assert response.status_code == 200
    body = response.json()
    assert body["available"] is True
    assert body["change_count"] == 2
    assert body["changes"] == ["Add update check", "Fix banner"]
    assert body["engine_busy"] is False
    assert body["blocked_reason"] is None
    assert body["can_apply"] is True
    assert calls == [False]


def test_update_status_refresh_query(client, monkeypatch) -> None:
    calls = []

    def fake_check(*, force=False):
        calls.append(force)
        return base_status(cached=not force)

    monkeypatch.setattr(api.update_service, "check_for_update", fake_check)

    response = client.get("/api/update/status?refresh=true")

    assert response.status_code == 200
    assert calls == [True]


def test_update_status_blocks_when_engine_running_or_paused(client, engine, monkeypatch) -> None:
    monkeypatch.setattr(api.update_service, "check_for_update", lambda **kwargs: base_status())

    engine.status = "running"
    body = client.get("/api/update/status").json()
    assert body["engine_busy"] is True
    assert body["can_apply"] is False
    assert "motor" in body["blocked_reason"]

    engine.status = "paused"
    body = client.get("/api/update/status").json()
    assert body["engine_busy"] is True
    assert body["can_apply"] is False
    assert "motor" in body["blocked_reason"]


def test_update_status_blocks_when_position_or_pending_entry(client, engine, monkeypatch) -> None:
    monkeypatch.setattr(api.update_service, "check_for_update", lambda **kwargs: base_status())

    monkeypatch.setattr(engine.execution, "position", object(), raising=False)
    body = client.get("/api/update/status").json()
    assert body["engine_busy"] is True
    assert body["can_apply"] is False
    assert "posición" in body["blocked_reason"]

    monkeypatch.setattr(engine.execution, "position", None, raising=False)
    monkeypatch.setattr(engine.execution, "pending_entry", object(), raising=False)
    body = client.get("/api/update/status").json()
    assert body["engine_busy"] is True
    assert "entrada pendiente" in body["blocked_reason"]


def test_update_status_keeps_repo_blocker(client, monkeypatch) -> None:
    monkeypatch.setattr(
        api.update_service,
        "check_for_update",
        lambda **kwargs: base_status(can_apply=False, reason="Hay cambios locales sin guardar en el código."),
    )

    body = client.get("/api/update/status").json()

    assert body["engine_busy"] is False
    assert body["can_apply"] is False
    assert "cambios locales" in body["blocked_reason"]


def test_update_apply_refuses_when_engine_running(client, engine, monkeypatch) -> None:
    def fail_if_called(**kwargs):
        raise AssertionError("apply_update no debe llamarse con el motor activo")

    monkeypatch.setattr(api.update_service, "apply_update", fail_if_called)
    engine.status = "running"

    response = client.post("/api/update/apply")

    assert response.status_code == 409
    assert "motor" in response.json()["detail"]


def test_update_apply_refuses_when_position_open(client, engine, monkeypatch) -> None:
    def fail_if_called(**kwargs):
        raise AssertionError("apply_update no debe llamarse con una posición abierta")

    monkeypatch.setattr(api.update_service, "apply_update", fail_if_called)
    monkeypatch.setattr(engine.execution, "position", object(), raising=False)

    response = client.post("/api/update/apply")

    assert response.status_code == 409
    assert "posición" in response.json()["detail"]


def test_update_apply_success(client, monkeypatch) -> None:
    captured = {}

    def fake_apply(*, guard=None):
        captured["guard"] = guard
        assert guard is not None
        assert guard() is None
        return {
            "ok": True,
            "updated": True,
            "previous_commit": "aaaaaaa",
            "current_commit": "bbbbbbb",
            "changes": ["Add update check"],
            "change_count": 1,
            "message": "Actualización aplicada. Reinicia la app para usar la nueva versión.",
        }

    monkeypatch.setattr(api.update_service, "apply_update", fake_apply)

    response = client.post("/api/update/apply")

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["updated"] is True
    assert "Reinicia la app" in body["message"]
    assert callable(captured["guard"])


def test_update_apply_guard_rechecks_engine_state(client, engine, monkeypatch) -> None:
    def fake_apply(*, guard=None):
        engine.status = "running"
        blocker = guard() if guard else None
        return {"ok": False, "updated": False, "message": blocker or "sin bloqueo"}

    monkeypatch.setattr(api.update_service, "apply_update", fake_apply)

    response = client.post("/api/update/apply")

    assert response.status_code == 409
    assert "motor" in response.json()["detail"]


def test_update_apply_failure_returns_409(client, monkeypatch) -> None:
    monkeypatch.setattr(
        api.update_service,
        "apply_update",
        lambda **kwargs: {
            "ok": False,
            "updated": False,
            "message": "No se pudo aplicar la actualización: Not possible to fast-forward, aborting.",
        },
    )

    response = client.post("/api/update/apply")

    assert response.status_code == 409
    assert "fast-forward" in response.json()["detail"]
