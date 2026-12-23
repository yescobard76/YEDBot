"""Tests de endurecimiento: Host/Origin, docs, logs, cabeceras y validación."""

from __future__ import annotations

import logging

import pytest
from fastapi import FastAPI, WebSocketDisconnect
from fastapi.testclient import TestClient

from server.api import protect_http, router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.security import (
    SECURITY_HEADERS,
    RedactSecretsFilter,
    add_security_headers,
    allowed_origins,
    host_allowed,
    install_log_redaction,
    is_loopback_host,
    origin_allowed,
    redact_query_secrets,
)


@pytest.fixture
def client(tmp_path, monkeypatch):
    for name in (
        "YED_AUTH_TOKEN",
        "YED_AUTH_USER",
        "YED_AUTH_PASSWORD",
        "YED_ALLOWED_HOSTS",
        "YED_ALLOWED_ORIGINS",
    ):
        monkeypatch.delenv(name, raising=False)
    store = Store(tmp_path / "security.db")
    engine = TradingEngine(store, Settings())
    app = FastAPI()
    app.middleware("http")(protect_http)
    app.middleware("http")(add_security_headers)
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    with TestClient(app) as instance:
        yield instance
    store.close()


def test_redact_query_secrets() -> None:
    assert redact_query_secrets("/api/status?token=abc123&x=1") == (
        "/api/status?token=[redacted]&x=1"
    )
    assert redact_query_secrets("/api/ws?auth=YWJj&token=xyz") == (
        "/api/ws?auth=[redacted]&token=[redacted]"
    )
    assert redact_query_secrets("/api/status?level=ERROR") == "/api/status?level=ERROR"


def test_redact_filter_cleans_uvicorn_access_record() -> None:
    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:5000", "GET", "/api/status?token=secret&x=1", "1.1", 200),
        None,
    )
    assert RedactSecretsFilter().filter(record) is True
    message = record.getMessage()
    assert "secret" not in message
    assert "token=[redacted]" in message
    assert "x=1" in message


def test_redact_filter_cleans_message_and_dict_args() -> None:
    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        "GET /api/ws?auth=YWJj",
        None,
        None,
    )
    RedactSecretsFilter().filter(record)
    assert record.getMessage() == "GET /api/ws?auth=[redacted]"

    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        "%(path)s",
        ({"path": "/api/health?token=abc"},),
        None,
    )
    RedactSecretsFilter().filter(record)
    assert record.getMessage() == "/api/health?token=[redacted]"


def test_install_log_redaction_is_idempotent() -> None:
    install_log_redaction()
    install_log_redaction()
    filters = [
        item
        for item in logging.getLogger("uvicorn.access").filters
        if isinstance(item, RedactSecretsFilter)
    ]
    assert len(filters) == 1


def test_host_allowed() -> None:
    assert host_allowed("127.0.0.1:8765")
    assert host_allowed("localhost:8765")
    assert host_allowed("[::1]:8765")
    assert host_allowed("192.168.1.20:8765")
    assert host_allowed("desktop.tailnet.ts.net")
    assert host_allowed("testserver")
    assert not host_allowed("evil.example.com")
    assert not host_allowed("")
    assert not host_allowed("evil.example.com:8765")


def test_host_allowed_env(monkeypatch) -> None:
    monkeypatch.setenv("YED_ALLOWED_HOSTS", "yed.example.com, otro.example.com")
    assert host_allowed("yed.example.com")
    assert host_allowed("otro.example.com:443")
    assert not host_allowed("evil.example.com")


def test_origin_allowed() -> None:
    assert origin_allowed("", "127.0.0.1:8765")
    assert origin_allowed("http://127.0.0.1:8765", "127.0.0.1:8765")
    assert origin_allowed("https://desktop.tailnet.ts.net", "desktop.tailnet.ts.net")
    assert origin_allowed("http://localhost:5173", "127.0.0.1:8765")
    assert origin_allowed("https://desktop.tailnet.ts.net:443", "desktop.tailnet.ts.net")
    assert not origin_allowed("http://evil.example.com", "127.0.0.1:8765")
    assert not origin_allowed("null", "127.0.0.1:8765")
    assert not origin_allowed("http://127.0.0.1:9999", "127.0.0.1:8765")


def test_origin_allowed_env(monkeypatch) -> None:
    monkeypatch.setenv("YED_ALLOWED_ORIGINS", "https://yed.example.com")
    assert "https://yed.example.com" in allowed_origins()
    assert origin_allowed("https://yed.example.com", "127.0.0.1:8765")


def test_is_loopback_host() -> None:
    assert is_loopback_host("127.0.0.1")
    assert is_loopback_host("localhost")
    assert is_loopback_host("::1")
    assert not is_loopback_host("0.0.0.0")
    assert not is_loopback_host("192.168.1.20")


def test_api_rejects_foreign_host_and_origin(client) -> None:
    assert client.get("/api/status").status_code == 200
    assert client.get("/api/status", headers={"Host": "evil.example.com"}).status_code == 403
    assert client.get("/", headers={"Host": "evil.example.com"}).status_code == 403
    assert (
        client.get(
            "/api/status",
            headers={"Host": "127.0.0.1:8765", "Origin": "http://evil.example.com"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/status",
            headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765"},
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/api/status",
            headers={"Host": "desktop.tailnet.ts.net", "Origin": "https://desktop.tailnet.ts.net"},
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/api/status",
            headers={"Host": "127.0.0.1:8765", "Origin": "http://localhost:5173"},
        ).status_code
        == 200
    )


def test_api_allows_configured_host_and_origin(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_ALLOWED_HOSTS", "yed.example.com")
    monkeypatch.setenv("YED_ALLOWED_ORIGINS", "https://yed.example.com")
    response = client.get(
        "/api/status",
        headers={"Host": "yed.example.com", "Origin": "https://yed.example.com"},
    )
    assert response.status_code == 200


def test_websocket_rejects_foreign_host_and_origin(client) -> None:
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/ws", headers={"Host": "evil.example.com"}):
            pass
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            "/api/ws",
            headers={"Host": "127.0.0.1:8765", "Origin": "http://evil.example.com"},
        ):
            pass
    with client.websocket_connect(
        "/api/ws",
        headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765"},
    ) as ws:
        assert ws.receive_json()["type"] == "snapshot"


def test_docs_require_auth_when_enabled(client, monkeypatch) -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200

    monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")
    for path in ("/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 401, path
    auth = {"Authorization": "Bearer secret-token"}
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path, headers=auth).status_code == 200, path
    assert client.get("/openapi.json?token=secret-token").status_code == 200


def test_security_headers_present(client) -> None:
    response = client.get("/api/status")
    for name, value in SECURITY_HEADERS.items():
        assert response.headers.get(name) == value


def test_invalid_trade_dates_return_400(client) -> None:
    for path in ("/api/trades", "/api/trades/export.csv"):
        bad = client.get(path, params={"date_from": "basura"})
        assert bad.status_code == 400, path
        assert "date_from" in bad.json()["detail"]
        bad_to = client.get(path, params={"date_to": "inf"})
        assert bad_to.status_code == 400, path
        assert "date_to" in bad_to.json()["detail"]
        ok = client.get(path, params={"date_from": "1700000000"})
        assert ok.status_code == 200, path


def test_events_limit_is_bounded(client) -> None:
    assert client.get("/api/events", params={"limit": 10}).status_code == 200
    assert client.get("/api/events", params={"limit": 0}).status_code == 422
    assert client.get("/api/events", params={"limit": 1001}).status_code == 422


def test_request_length_limits(client) -> None:
    assert (
        client.post("/api/backtest/run", json={"label": "x" * 201}).status_code == 422
    )
    assert (
        client.post(
            "/api/emergency", json={"reason": "x" * 501, "close_positions": False}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/backtest/presets", json={"presets": ["baseline"] * 26}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/backtest/compare",
            json={"result_ids": ["a", "b"], "metrics": ["trades"] * 16},
        ).status_code
        == 422
    )


def test_run_warns_when_exposed_without_auth(monkeypatch, capsys) -> None:
    import run as run_module

    for name in ("YED_AUTH_TOKEN", "YED_AUTH_USER", "YED_AUTH_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("YED_OPEN", "0")
    monkeypatch.setattr(run_module.uvicorn, "run", lambda *args, **kwargs: None)

    monkeypatch.setenv("YED_HOST", "127.0.0.1")
    run_module.main()
    assert "AVISO" not in capsys.readouterr().out

    monkeypatch.setenv("YED_HOST", "0.0.0.0")
    run_module.main()
    assert "SIN login" in capsys.readouterr().out

    monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")
    run_module.main()
    out = capsys.readouterr().out
    assert "AVISO" in out
    assert "SIN login" not in out
