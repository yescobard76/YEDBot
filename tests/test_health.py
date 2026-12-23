"""Tests for the real /api/health check."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import api
from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine


@pytest.fixture
def engine(tmp_path):
    store = Store(tmp_path / "health.db")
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


def test_health_ok_when_engine_stopped(client) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"]
    assert body["time"] > 0
    assert body["engine"]["status"] == "stopped"
    assert body["engine"]["running"] is False
    assert body["db"]["ok"] is True
    assert body["db"]["writable"] is True
    assert body["disk"]["ok"] is True
    assert body["problems"] == []


def test_health_reports_running_engine_and_candle(client, engine) -> None:
    now = time.time()
    engine.status = "running"
    engine.last_tick_ts = int(now) - 5
    engine._last_received_wall = now - 1

    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["engine"]["running"] is True
    assert body["engine"]["last_candle_ts"] == engine.last_tick_ts
    assert body["engine"]["last_candle_age_sec"] >= 5
    assert body["engine"]["last_tick_age_sec"] <= 2


def test_health_degraded_when_engine_stale(client, engine) -> None:
    now = time.time()
    engine.status = "running"
    engine.last_tick_ts = int(now) - 1000
    engine._last_received_wall = now - 1000

    response = client.get("/api/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert any("engine stale" in problem for problem in body["problems"])


def test_health_stale_threshold_from_env(client, engine, monkeypatch) -> None:
    monkeypatch.setenv("YED_HEALTH_STALE_SEC", "1")
    engine.status = "running"
    engine._last_received_wall = time.time() - 5

    response = client.get("/api/health")
    assert response.status_code == 503
    assert any("engine stale" in problem for problem in response.json()["problems"])


def test_health_degraded_when_db_not_writable(client, engine) -> None:
    path = Path(engine.store.path)
    os.chmod(path, 0o444)
    try:
        response = client.get("/api/health")
    finally:
        os.chmod(path, 0o666)
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["db"]["writable"] is False
    assert "database is not writable" in body["problems"]


def test_health_degraded_when_disk_low(client, monkeypatch) -> None:
    monkeypatch.setattr(
        api,
        "_check_disk",
        lambda path, min_free_mb: {
            "ok": False,
            "free_mb": 10.0,
            "free_pct": 0.1,
            "min_free_mb": min_free_mb,
        },
    )
    response = client.get("/api/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert any("low disk space" in problem for problem in body["problems"])


def test_check_db_missing_file(tmp_path) -> None:
    result = api._check_db(tmp_path / "missing.db")
    assert result["ok"] is False
    assert result["writable"] is False
    assert "not found" in result["error"]


def test_check_disk_reports_space(tmp_path) -> None:
    result = api._check_disk(tmp_path, 1)
    assert result["ok"] is True
    assert result["free_mb"] > 0
    assert result["min_free_mb"] == 1
