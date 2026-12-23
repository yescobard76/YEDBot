"""Tests for optional API login (token or HTTP Basic)."""

from __future__ import annotations

import base64

import pytest
from fastapi import FastAPI, WebSocketDisconnect
from fastapi.testclient import TestClient

from server.api import router
from server.config import Settings, load_auth_config
from server.db import Store
from server.engine import TradingEngine


def _basic(user: str, password: str) -> str:
    raw = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
    return f"Basic {raw}"


@pytest.fixture
def client(tmp_path, monkeypatch):
    for name in ("YED_AUTH_TOKEN", "YED_AUTH_USER", "YED_AUTH_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    store = Store(tmp_path / "auth.db")
    engine = TradingEngine(store, Settings())
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    with TestClient(app) as instance:
        yield instance
    store.close()


def test_auth_disabled_by_default(client) -> None:
    assert client.get("/api/status").status_code == 200
    assert client.post("/api/bot/stop").status_code == 200


def test_token_protects_read_and_control(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")

    read = client.get("/api/status")
    assert read.status_code == 401
    assert read.headers["www-authenticate"] == "Bearer"
    assert read.json()["detail"] == "Authentication required"

    assert client.get("/api/status", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.get("/api/status", headers={"Authorization": "Bearer secret-token"}).status_code == 200
    assert client.get("/api/status?token=secret-token").status_code == 200

    assert client.post("/api/bot/stop").status_code == 401
    assert client.put("/api/config", json={"patch": {}}).status_code == 401
    assert client.post("/api/emergency", json={"reason": "test", "close_positions": False}).status_code == 401

    auth = {"Authorization": "Bearer secret-token"}
    assert client.post("/api/bot/stop", headers=auth).status_code == 200
    assert client.get("/api/config", headers=auth).status_code == 200


def test_basic_auth(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_AUTH_USER", "yoanis")
    monkeypatch.setenv("YED_AUTH_PASSWORD", "pw-123")

    missing = client.get("/api/status")
    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == 'Basic realm="YEDBot"'

    assert client.get("/api/status", headers={"Authorization": _basic("yoanis", "bad")}).status_code == 401
    assert client.get("/api/status", headers={"Authorization": "Basic !!!"}).status_code == 401
    assert client.get("/api/status", headers={"Authorization": "Bearer pw-123"}).status_code == 401
    assert client.get("/api/status", headers={"Authorization": _basic("yoanis", "pw-123")}).status_code == 200

    encoded = base64.b64encode(b"yoanis:pw-123").decode("ascii")
    assert client.get(f"/api/status?auth={encoded}").status_code == 200


def test_token_and_basic_both_work(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")
    monkeypatch.setenv("YED_AUTH_USER", "yoanis")
    monkeypatch.setenv("YED_AUTH_PASSWORD", "pw-123")

    assert client.get("/api/status", headers={"Authorization": "Bearer secret-token"}).status_code == 200
    assert client.get("/api/status", headers={"Authorization": _basic("yoanis", "pw-123")}).status_code == 200
    assert client.get("/api/status").status_code == 401


def test_basic_needs_user_and_password(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_AUTH_USER", "yoanis")
    assert client.get("/api/status").status_code == 200


def test_health_requires_auth_when_enabled(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")
    assert client.get("/api/health").status_code == 401
    assert client.get("/api/health?token=secret-token").status_code == 200


def test_websocket_requires_auth(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/ws"):
            pass

    with client.websocket_connect("/api/ws?token=secret-token") as ws:
        message = ws.receive_json()
    assert message["type"] == "snapshot"


def test_websocket_accepts_basic_query(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_AUTH_USER", "yoanis")
    monkeypatch.setenv("YED_AUTH_PASSWORD", "pw-123")
    encoded = base64.b64encode(b"yoanis:pw-123").decode("ascii")

    with client.websocket_connect(f"/api/ws?auth={encoded}") as ws:
        message = ws.receive_json()
    assert message["type"] == "snapshot"


def test_load_auth_config(monkeypatch) -> None:
    for name in ("YED_AUTH_TOKEN", "YED_AUTH_USER", "YED_AUTH_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    assert load_auth_config().enabled is False

    monkeypatch.setenv("YED_AUTH_TOKEN", "  tok  ")
    cfg = load_auth_config()
    assert cfg.token == "tok"
    assert cfg.enabled is True
    assert cfg.basic_enabled is False
