"""Configuración y prueba de notificaciones desde la API."""

from __future__ import annotations

import json
import urllib.error

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import notify
from server.api import router as api_router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.notify_api import router as notify_router

ENV_NAMES = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "NTFY_URL", "NTFY_TOKEN")
SECRET = "123456:SECRET-TOKEN-ABCD"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    notify.reset()
    yield
    notify.reset()


class _FakeResponse:
    def __init__(self, status: int = 200) -> None:
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@pytest.fixture
def engine(tmp_path):
    store = Store(tmp_path / "notify-api.db")
    instance = TradingEngine(store, Settings())
    yield instance
    store.close()


@pytest.fixture
def client(engine):
    app = FastAPI()
    app.include_router(api_router, prefix="/api")
    app.include_router(notify_router, prefix="/api")
    app.state.engine = engine
    with TestClient(app) as instance:
        yield instance


def test_status_defaults_to_off(client) -> None:
    response = client.get("/api/notify/status")

    assert response.status_code == 200
    assert response.json() == {
        "enabled": False,
        "provider": "off",
        "configured": False,
        "source": "none",
        "events": ["entry", "exit", "stop", "emergency", "daily_loss", "error"],
        "telegram": {
            "configured": False,
            "chat_id": "",
            "token_masked": "",
            "token_set": False,
        },
        "ntfy": {
            "configured": False,
            "url": "",
            "token_masked": "",
            "token_set": False,
        },
    }


def test_put_telegram_config_masks_token_and_enables(client) -> None:
    response = client.put(
        "/api/notify/config",
        json={
            "provider": "telegram",
            "telegram_bot_token": SECRET,
            "telegram_chat_id": "999888",
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is True
    assert body["message"] == "Notificaciones guardadas."
    status = body["status"]
    assert status["enabled"] is True
    assert status["provider"] == "telegram"
    assert status["configured"] is True
    assert status["source"] == "config"
    assert status["telegram"]["chat_id"] == "999888"
    assert status["telegram"]["token_set"] is True
    assert status["telegram"]["token_masked"] == "••••ABCD"
    assert SECRET not in response.text

    saved = json.loads(notify.NOTIFY_PATH.read_text(encoding="utf-8"))
    assert saved["provider"] == "telegram"
    assert saved["telegram_bot_token"] == SECRET
    assert saved["telegram_chat_id"] == "999888"

    status_response = client.get("/api/notify/status")
    assert status_response.status_code == 200
    assert SECRET not in status_response.text
    assert status_response.json()["telegram"]["token_masked"] == "••••ABCD"


def test_put_keeps_saved_token_when_field_is_empty(client, monkeypatch) -> None:
    client.put(
        "/api/notify/config",
        json={
            "provider": "telegram",
            "telegram_bot_token": SECRET,
            "telegram_chat_id": "111",
        },
    )
    response = client.put(
        "/api/notify/config",
        json={
            "provider": "telegram",
            "telegram_bot_token": "",
            "telegram_chat_id": "222",
        },
    )

    assert response.status_code == 200, response.text
    status = response.json()["status"]
    assert status["telegram"]["chat_id"] == "222"
    assert status["telegram"]["token_masked"] == "••••ABCD"
    saved = json.loads(notify.NOTIFY_PATH.read_text(encoding="utf-8"))
    assert saved["telegram_bot_token"] == SECRET

    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(200)

    monkeypatch.setattr(notify.urllib.request, "urlopen", fake_urlopen)
    assert notify.send("hola") is True
    assert captured["url"] == f"https://api.telegram.org/bot{SECRET}/sendMessage"
    assert captured["body"]["chat_id"] == "222"
    assert captured["body"]["text"] == "hola"


def test_put_ntfy_config_and_validation(client) -> None:
    response = client.put(
        "/api/notify/config",
        json={
            "provider": "ntfy",
            "ntfy_url": "https://ntfy.sh/mi-tema",
            "ntfy_token": "tk_secret_1234",
        },
    )

    assert response.status_code == 200, response.text
    status = response.json()["status"]
    assert status["enabled"] is True
    assert status["provider"] == "ntfy"
    assert status["configured"] is True
    assert status["ntfy"]["url"] == "https://ntfy.sh/mi-tema"
    assert status["ntfy"]["token_masked"] == "••••1234"
    assert "tk_secret_1234" not in response.text

    bad_url = client.put(
        "/api/notify/config",
        json={"provider": "ntfy", "ntfy_url": "ntfy.sh/sin-esquema"},
    )
    assert bad_url.status_code == 400
    assert "http://" in bad_url.json()["detail"]

    missing_token = client.put(
        "/api/notify/config",
        json={"provider": "telegram", "telegram_chat_id": "123"},
    )
    assert missing_token.status_code == 400
    assert "token" in missing_token.json()["detail"].lower()

    missing_chat = client.put(
        "/api/notify/config",
        json={"provider": "telegram", "telegram_bot_token": SECRET},
    )
    assert missing_chat.status_code == 400
    assert "chat" in missing_chat.json()["detail"].lower()

    bad_provider = client.put("/api/notify/config", json={"provider": "sms"})
    assert bad_provider.status_code == 422


def test_put_off_disables_even_with_env(client, monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", SECRET)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "777")

    env_status = client.get("/api/notify/status").json()
    assert env_status["enabled"] is True
    assert env_status["provider"] == "telegram"
    assert env_status["source"] == "env"
    assert env_status["telegram"]["chat_id"] == "777"
    assert env_status["telegram"]["token_masked"] == "••••ABCD"
    assert SECRET not in json.dumps(env_status)

    response = client.put("/api/notify/config", json={"provider": "off"})

    assert response.status_code == 200, response.text
    status = response.json()["status"]
    assert status["enabled"] is False
    assert status["provider"] == "off"
    assert status["configured"] is False
    assert status["source"] == "none"
    assert notify.is_enabled() is False
    assert notify.send("hola") is False


def test_env_fallback_status_and_test_endpoint(client, monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", SECRET)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "555")
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(200)

    monkeypatch.setattr(notify.urllib.request, "urlopen", fake_urlopen)

    status = client.get("/api/notify/status").json()
    assert status["enabled"] is True
    assert status["provider"] == "telegram"
    assert status["source"] == "env"
    assert status["telegram"]["chat_id"] == "555"
    assert status["telegram"]["token_masked"] == "••••ABCD"

    response = client.post("/api/notify/test")

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["error"] is None
    assert "Mensaje de prueba enviado" in body["message"]
    assert SECRET not in response.text
    assert captured["url"] == f"https://api.telegram.org/bot{SECRET}/sendMessage"
    assert captured["body"]["chat_id"] == "555"
    assert captured["body"]["text"] == notify.TEST_MESSAGE


def test_test_endpoint_ntfy_success_and_failure(client, monkeypatch) -> None:
    client.put(
        "/api/notify/config",
        json={
            "provider": "ntfy",
            "ntfy_url": "https://ntfy.sh/mi-tema",
            "ntfy_token": "tk_secret_1234",
        },
    )
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["headers"] = {k.lower(): v for k, v in request.headers.items()}
        captured["body"] = request.data.decode("utf-8")
        return _FakeResponse(200)

    monkeypatch.setattr(notify.urllib.request, "urlopen", fake_urlopen)
    ok_response = client.post("/api/notify/test")
    assert ok_response.status_code == 200
    assert ok_response.json()["ok"] is True
    assert captured["url"] == "https://ntfy.sh/mi-tema"
    assert captured["headers"]["authorization"] == "Bearer tk_secret_1234"
    assert captured["body"] == notify.TEST_MESSAGE

    def fail_network(request, timeout):
        raise OSError("network down")

    monkeypatch.setattr(notify.urllib.request, "urlopen", fail_network)
    failed = client.post("/api/notify/test")
    assert failed.status_code == 200
    body = failed.json()
    assert body["ok"] is False
    assert "conectar" in body["error"]
    assert "tk_secret_1234" not in failed.text

    def fail_auth(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, None)

    monkeypatch.setattr(notify.urllib.request, "urlopen", fail_auth)
    rejected = client.post("/api/notify/test")
    assert rejected.status_code == 200
    body = rejected.json()
    assert body["ok"] is False
    assert "token" in body["error"].lower()
    assert "tk_secret_1234" not in rejected.text


def test_test_endpoint_when_disabled(client) -> None:
    response = client.post("/api/notify/test")

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is False
    assert "apagadas" in body["error"].lower()


def test_status_and_snapshot_do_not_leak_secrets(client, engine) -> None:
    client.put(
        "/api/notify/config",
        json={
            "provider": "telegram",
            "telegram_bot_token": SECRET,
            "telegram_chat_id": "999",
        },
    )

    for path in ("/api/status", "/api/config", "/api/notify/status"):
        response = client.get(path)
        assert response.status_code == 200
        assert SECRET not in response.text

    snapshot_text = json.dumps(engine.snapshot(), ensure_ascii=False)
    assert SECRET not in snapshot_text


def test_corrupt_config_file_falls_back_to_env(client, monkeypatch) -> None:
    notify.NOTIFY_PATH.write_text("{no es json", encoding="utf-8")
    monkeypatch.setenv("NTFY_URL", "https://ntfy.sh/tema")
    monkeypatch.setenv("NTFY_TOKEN", "tk_env_9999")

    status = client.get("/api/notify/status").json()

    assert status["enabled"] is True
    assert status["provider"] == "ntfy"
    assert status["source"] == "env"
    assert status["ntfy"]["url"] == "https://ntfy.sh/tema"
    assert status["ntfy"]["token_masked"] == "••••9999"


def test_notify_endpoints_require_auth_when_enabled(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")

    assert client.get("/api/notify/status").status_code == 401
    assert client.put("/api/notify/config", json={"provider": "off"}).status_code == 401
    assert client.post("/api/notify/test").status_code == 401

    ok = client.get(
        "/api/notify/status", headers={"Authorization": "Bearer secret-token"}
    )
    assert ok.status_code == 200


def test_mask_secret_never_returns_full_value() -> None:
    assert notify.mask_secret("") == ""
    assert notify.mask_secret("abc") == "••••"
    assert notify.mask_secret("abcd") == "••••"
    assert notify.mask_secret("123456:ABCD") == "••••ABCD"


def test_put_events_selection_is_saved_and_filters_alerts(client, monkeypatch) -> None:
    response = client.put(
        "/api/notify/config",
        json={
            "provider": "telegram",
            "telegram_bot_token": SECRET,
            "telegram_chat_id": "999",
            "events": ["error", "entry", "entry"],
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"]["events"] == ["entry", "error"]
    saved = json.loads(notify.NOTIFY_PATH.read_text(encoding="utf-8"))
    assert saved["events"] == ["entry", "error"]

    sent: list[str] = []
    monkeypatch.setattr(notify, "alert", lambda text, **kwargs: sent.append(text))
    notify.event("SUCCESS", "execution", "Entrada ejecutada long 1 @ 100.00")
    notify.event("SUCCESS", "trade", "Operación cerrada long 1 · P&L neto +10.00 USD")
    notify.event("ERROR", "engine", "Error procesando vela: boom")
    assert [text.split(":")[0] for text in sent] == ["ENTRY", "ERROR"]

    status = client.get("/api/notify/status").json()
    assert status["events"] == ["entry", "error"]
    assert SECRET not in json.dumps(status)


def test_put_without_events_keeps_saved_selection(client) -> None:
    first = client.put(
        "/api/notify/config",
        json={
            "provider": "ntfy",
            "ntfy_url": "https://ntfy.sh/mi-tema",
            "events": ["exit", "stop"],
        },
    )
    assert first.status_code == 200, first.text

    second = client.put(
        "/api/notify/config",
        json={"provider": "ntfy", "ntfy_url": "https://ntfy.sh/otro-tema"},
    )
    assert second.status_code == 200, second.text
    assert second.json()["status"]["events"] == ["exit", "stop"]


def test_put_unknown_event_returns_400_in_spanish(client) -> None:
    response = client.put(
        "/api/notify/config",
        json={"provider": "off", "events": ["entry", "bogus"]},
    )

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "Evento de notificación no válido" in detail
    assert "bogus" in detail
    assert notify.NOTIFY_PATH.exists() is False
    assert client.get("/api/notify/status").json()["events"] == [
        "entry",
        "exit",
        "stop",
        "emergency",
        "daily_loss",
        "error",
    ]


def test_put_empty_events_disables_all_alerts(client, monkeypatch) -> None:
    response = client.put(
        "/api/notify/config",
        json={
            "provider": "ntfy",
            "ntfy_url": "https://ntfy.sh/mi-tema",
            "events": [],
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"]["events"] == []

    sent: list[str] = []
    monkeypatch.setattr(notify, "alert", lambda text, **kwargs: sent.append(text))
    notify.event("SUCCESS", "execution", "Entrada ejecutada long 1 @ 100.00")
    notify.event("ERROR", "engine", "Error procesando vela: boom")
    assert sent == []


def test_old_config_without_events_defaults_to_all(client, monkeypatch) -> None:
    notify.NOTIFY_PATH.write_text(
        json.dumps(
            {
                "provider": "telegram",
                "telegram_bot_token": SECRET,
                "telegram_chat_id": "999",
            }
        ),
        encoding="utf-8",
    )

    status = client.get("/api/notify/status").json()
    assert status["events"] == ["entry", "exit", "stop", "emergency", "daily_loss", "error"]

    sent: list[str] = []
    monkeypatch.setattr(notify, "alert", lambda text, **kwargs: sent.append(text))
    notify.event("WARNING", "system", "Motor detenido")
    assert len(sent) == 1
