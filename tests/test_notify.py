"""Tests for Telegram/ntfy alerts."""

from __future__ import annotations

import json
import threading
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from server import notify
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine

ENV_NAMES = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "NTFY_URL", "NTFY_TOKEN")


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


def test_disabled_without_env(monkeypatch) -> None:
    called = []
    monkeypatch.setattr(notify.threading, "Thread", lambda *a, **k: called.append(1))
    assert notify.is_enabled() is False
    assert notify.send("hello") is False
    notify.alert("hello")
    assert called == []


def test_telegram_send(monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return _FakeResponse(200)

    monkeypatch.setattr(notify.urllib.request, "urlopen", fake_urlopen)
    assert notify.is_enabled() is True
    assert notify.send("entry done") is True
    assert captured["url"] == "https://api.telegram.org/bot123:abc/sendMessage"
    assert captured["body"] == {
        "chat_id": "999",
        "text": "entry done",
        "disable_web_page_preview": True,
    }
    assert captured["timeout"] == notify.TIMEOUT_SECONDS


def test_telegram_failure_returns_false(monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")

    def fail(request, timeout):
        raise OSError("network down")

    monkeypatch.setattr(notify.urllib.request, "urlopen", fail)
    assert notify.send("hello") is False


def test_telegram_preferred_when_both_configured(monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")
    monkeypatch.setenv("NTFY_URL", "http://127.0.0.1:1/topic")
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        return _FakeResponse(200)

    monkeypatch.setattr(notify.urllib.request, "urlopen", fake_urlopen)
    assert notify.send("hello") is True
    assert "api.telegram.org" in captured["url"]


def test_ntfy_send_to_local_server(monkeypatch) -> None:
    captured = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            captured["path"] = self.path
            captured["headers"] = {k.lower(): v for k, v in self.headers.items()}
            captured["body"] = self.rfile.read(length).decode("utf-8")
            self.send_response(200)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        monkeypatch.setenv("NTFY_URL", f"http://127.0.0.1:{port}/my-topic")
        monkeypatch.setenv("NTFY_TOKEN", "tk_test")
        assert notify.send("hello", title="YEDBot", priority="high") is True
    finally:
        server.shutdown()
        server.server_close()

    assert captured["path"] == "/my-topic"
    assert captured["body"] == "hello"
    assert captured["headers"]["title"] == "YEDBot"
    assert captured["headers"]["priority"] == "high"
    assert captured["headers"]["authorization"] == "Bearer tk_test"


def test_format_event_mapping() -> None:
    assert notify.format_event("SUCCESS", "execution", "Entrada ejecutada long 1 @ 100.00")[0] == "entry"
    assert notify.format_event("SUCCESS", "trade", "Operación cerrada long 1 · P&L neto +10.00 USD")[0] == "exit"
    assert notify.format_event("ERROR", "trade", "Operación cerrada long 1 · P&L neto -10.00 USD")[2] == "high"
    assert notify.format_event("WARNING", "system", "Motor detenido")[0] == "stop"
    assert notify.format_event("WARNING", "data", "Fin de los datos disponibles; motor detenido")[0] == "stop"
    assert notify.format_event("WARNING", "risk", "Señal descartada: Límite de pérdida diaria alcanzado (-750.00 USD)")[0] == "daily_loss"
    assert notify.format_event("ERROR", "risk", "PARADA DE EMERGENCIA: manual. Entradas bloqueadas.")[0] == "emergency"
    assert notify.format_event("ERROR", "engine", "Error procesando vela: boom")[0] == "error"
    assert notify.format_event("ERROR", "data", "Error en el feed de datos: boom")[0] == "error"
    assert notify.format_event("INFO", "system", "Motor listo; inicio manual requerido") is None
    assert notify.format_event("WARNING", "risk", "Señal descartada: Cooldown activo") is None
    assert notify.format_event("ERROR", "execution", "Posición cerrada por Stop Loss @ 99.00") is None


def test_event_sends_and_dedupes_daily_loss(monkeypatch) -> None:
    sent = []
    monkeypatch.setattr(notify, "alert", lambda text, **kwargs: sent.append((text, kwargs)))
    notify.event("SUCCESS", "execution", "Entrada ejecutada long 1 @ 100.00")
    notify.event("SUCCESS", "trade", "Operación cerrada long 1 · P&L neto +10.00 USD")
    notify.event("WARNING", "system", "Motor detenido")
    notify.event("WARNING", "risk", "Señal descartada: Límite de pérdida diaria alcanzado (-750.00 USD)")
    notify.event("WARNING", "risk", "Señal descartada: Límite de pérdida diaria alcanzado (-760.00 USD)")
    notify.event("ERROR", "engine", "Error procesando vela: boom")
    notify.event("INFO", "system", "Motor listo; inicio manual requerido")
    assert [text.split(":")[0] for text, _ in sent] == [
        "ENTRY",
        "EXIT",
        "STOP",
        "DAILY LOSS LIMIT",
        "ERROR",
    ]
    notify.reset()
    notify.event("WARNING", "risk", "Señal descartada: Límite de pérdida diaria alcanzado (-770.00 USD)")
    assert len(sent) == 6


def test_daily_loss_dedupe_uses_et_date(monkeypatch) -> None:
    sent = []
    monkeypatch.setattr(notify, "alert", lambda text, **kwargs: sent.append(text))
    # 2026-12-23 03:00 UTC = 2026-12-22 22:00 ET: mismo día UTC, distinto día ET.
    ts = int(datetime(2026, 12, 23, 3, 0, tzinfo=timezone.utc).timestamp())
    monkeypatch.setattr(notify.time, "time", lambda: ts)

    class FakeDate:
        @classmethod
        def today(cls):
            return date(1999, 1, 1)

    monkeypatch.setattr(notify, "date", FakeDate, raising=False)
    message = "Señal descartada: Límite de pérdida diaria alcanzado (-750.00 USD)"
    notify.event("WARNING", "risk", message)
    assert notify._last_daily_loss_day == "2026-12-22"
    assert len(sent) == 1

    # Otra alerta el mismo día ET no se repite.
    notify.event("WARNING", "risk", message)
    assert len(sent) == 1

    # 2026-12-23 05:30 UTC = 2026-12-23 00:30 ET: nuevo día ET, sí se envía.
    ts_next = int(datetime(2026, 12, 23, 5, 30, tzinfo=timezone.utc).timestamp())
    monkeypatch.setattr(notify.time, "time", lambda: ts_next)
    notify.event("WARNING", "risk", message)
    assert notify._last_daily_loss_day == "2026-12-23"
    assert len(sent) == 2


def test_engine_emit_calls_notify(monkeypatch, tmp_path) -> None:
    sent = []
    monkeypatch.setattr(notify, "alert", lambda text, **kwargs: sent.append(text))
    store = Store(tmp_path / "notify.db")
    try:
        engine = TradingEngine(store, Settings())
        engine._emit("SUCCESS", "execution", "Entrada ejecutada long 1 @ 100.00 · SL 99.00 · TP 103.00")
        engine._emit("SUCCESS", "trade", "Operación cerrada long 1 · P&L neto +10.00 USD (+1.00 R) · take_profit")
        engine._emit("WARNING", "system", "Motor detenido")
        engine._emit("WARNING", "risk", "Señal descartada: Límite de pérdida diaria alcanzado (-750.00 USD)")
        engine._emit("ERROR", "engine", "Error procesando vela: boom")
        engine._emit("INFO", "system", "Motor listo; inicio manual requerido")
    finally:
        store.close()
    assert len(sent) == 5
    assert sent[0].startswith("ENTRY:")
    assert sent[1].startswith("EXIT:")
    assert sent[2].startswith("STOP:")
    assert sent[3].startswith("DAILY LOSS LIMIT:")
    assert sent[4].startswith("ERROR:")


def test_event_filter_skips_disabled_kinds(monkeypatch) -> None:
    notify.save_provider_config(
        "ntfy",
        ntfy_url="https://ntfy.sh/mi-tema",
        events=["entry", "error"],
    )
    sent = []
    monkeypatch.setattr(notify, "alert", lambda text, **kwargs: sent.append(text))

    notify.event("SUCCESS", "execution", "Entrada ejecutada long 1 @ 100.00")
    notify.event("SUCCESS", "trade", "Operación cerrada long 1 · P&L neto +10.00 USD")
    notify.event("WARNING", "system", "Motor detenido")
    notify.event("ERROR", "risk", "PARADA DE EMERGENCIA: manual. Entradas bloqueadas.")
    notify.event("WARNING", "risk", "Señal descartada: Límite de pérdida diaria alcanzado (-750.00 USD)")
    notify.event("ERROR", "engine", "Error procesando vela: boom")

    assert [text.split(":")[0] for text in sent] == ["ENTRY", "ERROR"]


def test_disabled_daily_loss_does_not_consume_dedupe(monkeypatch) -> None:
    notify.save_provider_config("ntfy", ntfy_url="https://ntfy.sh/mi-tema", events=["entry"])
    sent = []
    monkeypatch.setattr(notify, "alert", lambda text, **kwargs: sent.append(text))
    message = "Señal descartada: Límite de pérdida diaria alcanzado (-750.00 USD)"

    notify.event("WARNING", "risk", message)
    assert sent == []
    assert notify._last_daily_loss_day is None

    notify.save_provider_config(
        "ntfy", ntfy_url="https://ntfy.sh/mi-tema", events=["daily_loss"]
    )
    notify.event("WARNING", "risk", message)
    assert len(sent) == 1
    assert notify._last_daily_loss_day is not None


def test_is_event_enabled_defaults_and_unknown_kind() -> None:
    assert notify.is_event_enabled("entry") is True
    assert notify.is_event_enabled("error") is True
    assert notify.is_event_enabled("bogus") is False

    notify.save_provider_config("off", events=["stop"])
    assert notify.is_event_enabled("stop") is True
    assert notify.is_event_enabled("entry") is False
    assert notify.is_event_enabled("bogus") is False


def test_main_cli(monkeypatch, capsys) -> None:
    assert notify.main(["hello"]) == 1
    assert "disabled" in capsys.readouterr().out
    monkeypatch.setenv("NTFY_URL", "http://127.0.0.1:1/topic")
    monkeypatch.setattr(notify, "send", lambda text, **kwargs: True)
    assert notify.main(["hello"]) == 0
    assert capsys.readouterr().out.strip() == "sent"
