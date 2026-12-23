"""Edge cases for Telegram/ntfy alerts (HTTP mocked)."""

from __future__ import annotations

import pytest

from server import notify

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


def test_send_rejects_empty_text_even_when_configured(monkeypatch) -> None:
    monkeypatch.setenv("NTFY_URL", "http://127.0.0.1:1/topic")
    called = []
    monkeypatch.setattr(notify, "_post", lambda *a, **k: called.append(1) or True)

    assert notify.send("") is False
    assert notify.send("   \n\t ") is False
    assert called == []


def test_alert_spawns_daemon_thread_when_enabled(monkeypatch) -> None:
    monkeypatch.setenv("NTFY_URL", "http://127.0.0.1:1/topic")
    sent: list[tuple[str, dict]] = []
    monkeypatch.setattr(notify, "send", lambda text, **kwargs: sent.append((text, kwargs)) or True)
    threads: list = []

    class FakeThread:
        def __init__(self, target=None, args=(), kwargs=None, daemon=None):
            self.target = target
            self.args = args
            self.kwargs = kwargs or {}
            self.daemon = daemon
            self.started = False
            threads.append(self)

        def start(self):
            self.started = True
            self.target(*self.args, **self.kwargs)

    monkeypatch.setattr(notify.threading, "Thread", FakeThread)

    notify.alert("hola", title="YEDBot", priority="high")

    assert len(threads) == 1
    assert threads[0].daemon is True
    assert threads[0].started is True
    assert sent == [("hola", {"title": "YEDBot", "priority": "high"})]


def test_format_event_ignores_empty_message() -> None:
    assert notify.format_event("ERROR", "engine", "") is None
    assert notify.format_event("ERROR", "engine", "   ") is None
    assert notify.format_event("ERROR", "engine", None) is None


def test_event_swallows_unexpected_errors(monkeypatch) -> None:
    def boom(*args, **kwargs):
        raise RuntimeError("formato roto")

    monkeypatch.setattr(notify, "format_event", boom)
    assert notify.event("ERROR", "engine", "boom") is None


def test_config_strips_whitespace_and_requires_both_telegram_fields(monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "  tok  ")
    assert notify.telegram_config() is None
    assert notify.is_enabled() is False

    monkeypatch.setenv("TELEGRAM_CHAT_ID", "  chat  ")
    assert notify.telegram_config() == ("tok", "chat")
    assert notify.is_enabled() is True

    monkeypatch.delenv("TELEGRAM_BOT_TOKEN")
    monkeypatch.delenv("TELEGRAM_CHAT_ID")
    monkeypatch.setenv("NTFY_URL", "  http://127.0.0.1:1/topic  ")
    assert notify.ntfy_config() == ("http://127.0.0.1:1/topic", "")
    assert notify.is_enabled() is True


def test_send_ntfy_without_token_omits_authorization_and_checks_status(monkeypatch) -> None:
    monkeypatch.setenv("NTFY_URL", "http://127.0.0.1:1/topic")
    captured: dict = {}

    def fake_urlopen(request, timeout):
        captured["headers"] = dict(request.header_items())
        captured["method"] = request.get_method()
        return _FakeResponse(captured.get("status", 200))

    monkeypatch.setattr(notify.urllib.request, "urlopen", fake_urlopen)
    assert notify.send("hola", title="T", priority="urgent") is True
    assert captured["method"] == "POST"
    assert "Authorization" not in captured["headers"]
    assert captured["headers"]["Title"] == "T"
    assert captured["headers"]["Priority"] == "urgent"

    captured["status"] = 500
    assert notify.send("hola") is False

    captured["status"] = 204
    assert notify.send("hola") is True


def test_send_telegram_non_2xx_returns_false(monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")
    monkeypatch.setattr(
        notify.urllib.request,
        "urlopen",
        lambda request, timeout: _FakeResponse(302),
    )
    assert notify.send("hola") is False


def test_main_default_message_and_failure(monkeypatch, capsys) -> None:
    monkeypatch.setenv("NTFY_URL", "http://127.0.0.1:1/topic")
    sent: list[tuple[str, dict]] = []
    monkeypatch.setattr(notify, "send", lambda text, **kwargs: sent.append((text, kwargs)) or False)

    assert notify.main([]) == 1
    assert capsys.readouterr().out.strip() == "failed"
    assert sent[0][0] == "YEDBot test alert"
    assert sent[0][1]["title"] == "YEDBot test"

    monkeypatch.setattr(notify, "send", lambda text, **kwargs: sent.append((text, kwargs)) or True)
    assert notify.main(["hola", "mundo"]) == 0
    assert capsys.readouterr().out.strip() == "sent"
    assert sent[-1][0] == "hola mundo"
