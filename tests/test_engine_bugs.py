"""Regresiones de los bugs del motor: estado, feed, noticias, config y replay."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.api import router
from server.config import Settings, last_config_error, load_settings
from server.db import Store
from server.engine import TradingEngine
from server.market.feed import Tick
from server.models import Bar, Position


def _engine(tmp_path, monkeypatch, settings: Settings | None = None):
    config_path = tmp_path / "config.json"
    config_path.write_text((settings or Settings()).model_dump_json(indent=2), encoding="utf-8")
    monkeypatch.setattr("server.config.CONFIG_PATH", config_path)
    store = Store(tmp_path / "engine.db")
    engine = TradingEngine(store, settings or Settings())
    return engine, store, config_path


def _position(entry_ts: int = 1_750_000_000) -> Position:
    return Position(
        id="open-position",
        symbol="MNQ",
        direction="long",
        qty=1,
        entry_price=20_800.0,
        entry_ts=entry_ts,
        stop=20_750.0,
        target=20_950.0,
        initial_stop=20_750.0,
        risk_amount=100.0,
        signal_id="open-signal",
        signal_type="ORB",
        entry_reason="posición de prueba",
    )


def _bar(ts: int, price: float = 20_000.0) -> Bar:
    return Bar(ts=ts, open=price, high=price + 1.0, low=price - 1.0, close=price, volume=10)


# ------------------------------------------------------------------ bug 1
def test_feed_change_while_stopped_keeps_stopped(tmp_path, monkeypatch) -> None:
    engine, store, _ = _engine(tmp_path, monkeypatch)
    try:
        assert engine.status == "stopped"

        ok, message = asyncio.run(
            engine.update_settings({"feed": {"start_date": "2025-06-03"}})
        )

        assert ok is True, message
        assert engine.status == "stopped"
        ok, message = engine.resume()
        assert ok is False
        assert "pausado" in message
    finally:
        store.close()


def test_feed_change_while_running_keeps_running(tmp_path, monkeypatch) -> None:
    engine, store, _ = _engine(tmp_path, monkeypatch)
    try:
        engine.status = "running"

        ok, message = asyncio.run(
            engine.update_settings({"feed": {"start_date": "2025-06-03"}})
        )

        assert ok is True, message
        assert engine.status == "running"
    finally:
        store.close()


def test_feed_change_while_paused_keeps_paused(tmp_path, monkeypatch) -> None:
    engine, store, _ = _engine(tmp_path, monkeypatch)
    try:
        engine.status = "paused"

        ok, message = asyncio.run(
            engine.update_settings({"feed": {"start_date": "2025-06-03"}})
        )

        assert ok is True, message
        assert engine.status == "paused"
    finally:
        store.close()


# ------------------------------------------------------------------ bug 2
def test_feed_change_with_open_position_requires_force(tmp_path, monkeypatch) -> None:
    engine, store, config_path = _engine(tmp_path, monkeypatch)
    try:
        engine.execution.position = _position()
        before = engine.settings.model_dump()
        before_bytes = config_path.read_bytes()

        ok, message = asyncio.run(
            engine.update_settings({"feed": {"start_date": "2025-06-04"}})
        )

        assert ok is False
        assert "posición abierta" in message
        assert engine.execution.position is not None
        assert engine.settings.model_dump() == before
        assert config_path.read_bytes() == before_bytes
    finally:
        store.close()


def test_forced_feed_change_closes_position_at_last_real_price(tmp_path, monkeypatch) -> None:
    engine, store, _ = _engine(tmp_path, monkeypatch)
    try:
        ts = 1_750_000_000
        engine.mnq = [_bar(ts, price=20_815.75)]
        engine.nq = [_bar(ts, price=20_815.75)]
        engine.es = [_bar(ts, price=5_000.0)]
        engine.last_tick_ts = ts
        engine.session_date = "2025-06-03"
        engine.execution.position = _position(entry_ts=ts - 600)

        ok, message = asyncio.run(
            engine.update_settings({"feed": {"start_date": "2025-06-04"}}, force=True)
        )

        assert ok is True, message
        assert engine.execution.position is None
        trades = store.all_closed_trades()
        assert len(trades) == 1
        assert trades[0]["exit_price"] == 20_815.75
        assert trades[0]["exit_reason"] == "feed_change"
        assert engine.settings.feed.start_date == "2025-06-04"
    finally:
        store.close()


# ------------------------------------------------------------------ bug 3
def test_missing_news_calendar_disables_filter_with_warning(tmp_path) -> None:
    settings = Settings(news={"filter_enabled": True, "calendar_path": "missing.csv"})
    store = Store(tmp_path / "news.db")
    try:
        engine = TradingEngine(store, settings)

        assert engine.settings.news.filter_enabled is False
        assert engine.settings.news.slippage_extra_ticks == 0
        assert engine.execution._news is None
        assert engine.strategy._news is None
        assert engine.execution._news_blocked(1_750_000_000) is False
        events = store.list_events(limit=20)
        assert any(
            event["level"] == "WARNING"
            and event["category"] == "config"
            and "Calendario" in event["message"]
            for event in events
        )
        assert engine.snapshot()["status"] == "stopped"
    finally:
        store.close()


def test_engine_starts_with_missing_news_calendar_for_slippage(tmp_path) -> None:
    settings = Settings(news={"slippage_extra_ticks": 2, "calendar_path": "missing.csv"})
    store = Store(tmp_path / "news-slippage.db")
    try:
        engine = TradingEngine(store, settings)

        assert engine.settings.news.slippage_extra_ticks == 0
        assert engine.execution._news is None
        assert engine.execution._slip(1_750_000_000) == engine.execution.tick
    finally:
        store.close()


# ------------------------------------------------------------------ bug 4
def test_broken_config_is_reported_in_snapshot_and_event(tmp_path, monkeypatch) -> None:
    config_path = tmp_path / "config.json"
    config_path.write_text('{"feed": {"provider": "synthetic"}}', encoding="utf-8")
    monkeypatch.setattr("server.config.CONFIG_PATH", config_path)

    loaded = load_settings()

    assert loaded.feed.provider == "simulated"
    backup = tmp_path / "config.json.broken"
    assert backup.exists()
    info = last_config_error()
    assert info is not None
    assert info["error"]
    assert info["backup"] == str(backup)

    store = Store(tmp_path / "broken.db")
    try:
        engine = TradingEngine(store, loaded, config_broken=info)
        assert engine.snapshot()["config_broken"] == info
        events = store.list_events(limit=20)
        assert any(
            event["level"] == "ERROR"
            and event["category"] == "config"
            and "Configuración inválida" in event["message"]
            for event in events
        )

        ok, message = asyncio.run(engine.update_settings({"strategy": {"tp_rr": 2.5}}))
        assert ok is True, message
        assert engine.snapshot()["config_broken"] is None

        assert load_settings().strategy.tp_rr == 2.5
        assert last_config_error() is None
    finally:
        store.close()


def test_status_endpoint_exposes_config_broken(tmp_path, monkeypatch) -> None:
    config_path = tmp_path / "config.json"
    config_path.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr("server.config.CONFIG_PATH", config_path)
    loaded = load_settings()
    info = last_config_error()
    assert info is not None

    store = Store(tmp_path / "status.db")
    try:
        engine = TradingEngine(store, loaded, config_broken=info)
        app = FastAPI()
        app.include_router(router, prefix="/api")
        app.state.engine = engine
        with TestClient(app) as client:
            body = client.get("/api/status").json()
        assert body["config_broken"] == info
    finally:
        store.close()


# ------------------------------------------------------------------ bug 5
def test_pace_recovers_short_delay_and_resets_after_pause(monkeypatch) -> None:
    from server.market import feed as feed_module

    clock = {"now": 100.0}
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)
        clock["now"] += delay

    monkeypatch.setattr(
        feed_module, "time", SimpleNamespace(monotonic=lambda: clock["now"])
    )
    monkeypatch.setattr(feed_module, "asyncio", SimpleNamespace(sleep=fake_sleep))

    next_at = asyncio.run(feed_module._pace(None, 0.005))
    assert sleeps[-1] == pytest.approx(0.005)
    assert next_at == pytest.approx(100.005)

    clock["now"] = 100.020
    next_at = asyncio.run(feed_module._pace(next_at, 0.005))
    assert sleeps[-1] == 0
    assert next_at == pytest.approx(100.010)

    clock["now"] = 110.0
    next_at = asyncio.run(feed_module._pace(next_at, 0.005))
    assert sleeps[-1] == pytest.approx(0.005)
    assert next_at == pytest.approx(110.005)


def test_process_throttles_snapshots_and_state_persists(tmp_path, monkeypatch) -> None:
    engine, store, _ = _engine(tmp_path, monkeypatch)
    try:
        queue = engine.subscribe()
        snapshot_calls: list[int] = []
        original_snapshot = engine.snapshot

        def counting_snapshot():
            snapshot_calls.append(1)
            return original_snapshot()

        monkeypatch.setattr(engine, "snapshot", counting_snapshot)
        kv_writes: list[str] = []
        original_set_kv = store.set_kv

        def counting_set_kv(key, value):
            kv_writes.append(key)
            return original_set_kv(key, value)

        monkeypatch.setattr(store, "set_kv", counting_set_kv)

        base = 1_750_000_000
        for index in range(3):
            ts = base + index * 60
            engine._process(
                Tick(ts=ts, bars={"NQ": _bar(ts), "MNQ": _bar(ts), "ES": _bar(ts)})
            )

        assert len(snapshot_calls) == 1
        assert kv_writes == ["engine_state"]
        snapshot_messages = []
        while not queue.empty():
            payload = queue.get_nowait()
            if payload.get("type") == "snapshot":
                snapshot_messages.append(payload)
        assert len(snapshot_messages) == 1

        engine._broadcast()
        assert len(snapshot_calls) == 2

        engine.status = "running"
        ts = base + 3 * 60
        engine._process(
            Tick(ts=ts, bars={"NQ": _bar(ts), "MNQ": _bar(ts), "ES": _bar(ts)})
        )
        assert len(kv_writes) == 2
        assert len(snapshot_calls) == 2
    finally:
        store.close()
