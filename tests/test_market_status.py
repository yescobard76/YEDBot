"""Tests del endpoint GET /api/market/status (sesión de mercado)."""

from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import market_status
from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.timeutil import timestamp_for


@pytest.fixture
def engine(tmp_path):
    store = Store(tmp_path / "market.db")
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


def freeze(monkeypatch, day: date, hhmm: str) -> None:
    ts = timestamp_for(day, hhmm)
    monkeypatch.setattr(market_status, "_now", lambda: float(ts))


def test_market_status_open_on_trading_day(client, engine, monkeypatch) -> None:
    engine.feed.kind = "live"
    freeze(monkeypatch, date(2025, 6, 3), "10:30")

    response = client.get("/api/market/status")

    assert response.status_code == 200
    assert response.json() == {
        "now_et": "2025-06-03T10:30:00-04:00",
        "session_start": "09:00",
        "session_end": "16:00",
        "is_open": True,
        "next_open": "2025-06-04T09:00:00-04:00",
        "feed_kind": "live",
        "state": "open",
    }


def test_market_status_closed_after_session(client, engine, monkeypatch) -> None:
    engine.feed.kind = "live"
    freeze(monkeypatch, date(2025, 6, 3), "17:00")

    body = client.get("/api/market/status").json()

    assert body["now_et"] == "2025-06-03T17:00:00-04:00"
    assert body["is_open"] is False
    assert body["state"] == "closed"
    assert body["next_open"] == "2025-06-04T09:00:00-04:00"


def test_market_status_pre_session_opens_today(client, engine, monkeypatch) -> None:
    engine.feed.kind = "live"
    freeze(monkeypatch, date(2025, 6, 3), "08:15")

    body = client.get("/api/market/status").json()

    assert body["now_et"] == "2025-06-03T08:15:00-04:00"
    assert body["is_open"] is False
    assert body["state"] == "closed"
    assert body["next_open"] == "2025-06-03T09:00:00-04:00"


def test_market_status_weekend_opens_monday(client, engine, monkeypatch) -> None:
    engine.feed.kind = "live"
    freeze(monkeypatch, date(2025, 6, 7), "10:30")

    body = client.get("/api/market/status").json()

    assert body["is_open"] is False
    assert body["state"] == "closed"
    assert body["next_open"] == "2025-06-09T09:00:00-04:00"


def test_market_status_holiday_skips_to_next_trading_day(client, engine, monkeypatch) -> None:
    engine.feed.kind = "live"
    freeze(monkeypatch, date(2025, 7, 4), "10:30")

    body = client.get("/api/market/status").json()

    assert body["is_open"] is False
    assert body["state"] == "closed"
    assert body["next_open"] == "2025-07-07T09:00:00-04:00"


def test_market_status_early_close_ends_at_cme_time(client, engine, monkeypatch) -> None:
    engine.feed.kind = "live"

    freeze(monkeypatch, date(2025, 7, 3), "12:30")
    open_body = client.get("/api/market/status").json()
    assert open_body["is_open"] is True
    assert open_body["state"] == "open"

    freeze(monkeypatch, date(2025, 7, 3), "14:00")
    closed_body = client.get("/api/market/status").json()
    assert closed_body["is_open"] is False
    assert closed_body["state"] == "closed"
    assert closed_body["next_open"] == "2025-07-07T09:00:00-04:00"


@pytest.mark.parametrize(
    ("hhmm", "expected"),
    [("09:00", True), ("15:59", True), ("16:00", False)],
)
def test_market_status_session_boundaries(client, engine, monkeypatch, hhmm, expected) -> None:
    engine.feed.kind = "live"
    freeze(monkeypatch, date(2025, 6, 3), hhmm)

    body = client.get("/api/market/status").json()

    assert body["is_open"] is expected
    assert body["state"] == ("open" if expected else "closed")


def test_market_status_replay_state_for_simulated_feed(client, engine, monkeypatch) -> None:
    freeze(monkeypatch, date(2025, 6, 3), "10:30")

    body = client.get("/api/market/status").json()

    assert body["feed_kind"] == "simulated"
    assert body["state"] == "replay"
    assert body["is_open"] is True
    assert body["next_open"] == "2025-06-04T09:00:00-04:00"


def test_market_status_csv_state_for_historical_feed(client, engine, monkeypatch) -> None:
    engine.feed.kind = "csv"
    freeze(monkeypatch, date(2025, 6, 3), "10:30")

    body = client.get("/api/market/status").json()

    assert body["feed_kind"] == "csv"
    assert body["state"] == "csv"
    assert body["is_open"] is True


def test_market_status_winter_offset(client, engine, monkeypatch) -> None:
    engine.feed.kind = "live"
    freeze(monkeypatch, date(2025, 12, 22), "10:00")

    body = client.get("/api/market/status").json()

    assert body["now_et"] == "2025-12-22T10:00:00-05:00"
    assert body["next_open"] == "2025-12-23T09:00:00-05:00"


def test_market_status_falls_back_to_configured_provider() -> None:
    fake = SimpleNamespace(settings=Settings(feed={"provider": "csv"}), feed=None)
    now = float(timestamp_for(date(2025, 6, 3), "10:30"))

    body = market_status.build_market_status(fake, now=now)

    assert body["feed_kind"] == "csv"
    assert body["state"] == "csv"


def test_market_status_unknown_feed_kind_is_replay() -> None:
    fake = SimpleNamespace(settings=Settings(), feed=SimpleNamespace(kind="none"))
    now = float(timestamp_for(date(2025, 6, 3), "10:30"))

    body = market_status.build_market_status(fake, now=now)

    assert body["feed_kind"] == "simulated"
    assert body["state"] == "replay"


def test_market_status_is_read_only(client) -> None:
    assert client.post("/api/market/status").status_code == 405
