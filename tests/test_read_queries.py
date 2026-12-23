"""Consultas ligeras y cachés de lectura: mismos números que el camino completo."""

from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.stats import compute_stats, historical_series
from server.timeutil import timestamp_for

STATS_KEYS = (
    "entry_ts",
    "exit_ts",
    "pnl",
    "fees",
    "r_multiple",
    "mfe_r",
    "mae_r",
    "open_drawdown",
    "duration_sec",
    "direction",
    "signal_type",
)


def _trade(
    trade_id: str,
    exit_ts: int,
    pnl: float,
    *,
    r_multiple: float = 1.0,
    risk_amount: float = 100.0,
    meta: object = None,
    direction: str = "long",
    signal_type: str = "ORB",
    mode: str = "paper",
) -> dict:
    return {
        "id": trade_id,
        "mode": mode,
        "signal_id": f"sig-{trade_id}",
        "symbol": "MNQ",
        "direction": direction,
        "qty": 1,
        "entry_ts": exit_ts - 600,
        "entry_price": 20_000.0,
        "exit_ts": exit_ts,
        "exit_price": 20_010.0,
        "stop": 19_990.0,
        "target": 20_030.0,
        "pnl": pnl,
        "gross_pnl": pnl + 1.24,
        "fees": 1.24,
        "r_multiple": r_multiple,
        "risk_amount": risk_amount,
        "signal_type": signal_type,
        "entry_reason": "test",
        "exit_reason": "take_profit" if pnl > 0 else "stop_loss",
        "duration_sec": 600,
        "meta": {} if meta is None else meta,
    }


def test_light_trade_queries_match_full_rows(tmp_path: Path) -> None:
    store = Store(tmp_path / "light.db")
    try:
        day = date(2026, 12, 1)
        store.insert_trade(
            _trade(
                "a",
                timestamp_for(day, "10:00"),
                150.0,
                r_multiple=1.5,
                meta={"signal_entry": 19_999.0, "config_sha256": "cfg-1"},
            )
        )
        store.insert_trade(
            _trade(
                "b",
                timestamp_for(day, "11:00"),
                -75.0,
                r_multiple=0.0,
                risk_amount=75.0,
                direction="short",
                signal_type="SMT",
                meta={"config_sha256": "cfg-1"},
            )
        )
        store.insert_trade(
            _trade(
                "c",
                timestamp_for(day, "12:00"),
                50.0,
                r_multiple=0.5,
                meta=json.dumps({"signal_entry": 20_001.0, "config_sha256": "cfg-2"}),
                mode="live",
            )
        )
        store._conn.execute("UPDATE trades SET meta = ? WHERE id = ?", ("{roto", "a"))
        store._conn.commit()

        full = store.list_trades({}, limit=100)
        light = store.stats_trades()
        assert len(light) == len(full)
        for full_row, light_row in zip(full, light):
            for key in STATS_KEYS:
                assert light_row[key] == full_row[key], key
        assert compute_stats(light, 25_000.0) == compute_stats(full, 25_000.0)
        assert next(
            row for row in light if row["exit_ts"] == timestamp_for(day, "11:00")
        )["r_multiple"] == -1.0

        mono = store.montecarlo_trades()
        assert [(row["exit_ts"], row["r_multiple"]) for row in mono] == [
            (row["exit_ts"], row["r_multiple"]) for row in full
        ]

        settings = Settings()
        assert historical_series(store.historical_trades(), settings) == historical_series(
            store.all_closed_trades(), settings
        )
    finally:
        store.close()


def test_paper_trades_for_config_matches_meta_filter(tmp_path: Path) -> None:
    store = Store(tmp_path / "paper.db")
    try:
        day = date(2026, 12, 1)
        store.insert_trade(
            _trade("p1", timestamp_for(day, "10:00"), 100.0, meta={"config_sha256": "cfg-1"})
        )
        store.insert_trade(
            _trade("p2", timestamp_for(day, "11:00"), -40.0, meta={"config_sha256": "cfg-1"})
        )
        store.insert_trade(
            _trade("p3", timestamp_for(day, "12:00"), 25.0, meta={"config_sha256": "cfg-2"})
        )
        store.insert_trade(
            _trade("l1", timestamp_for(day, "13:00"), 30.0, meta={"config_sha256": "cfg-1"}, mode="live")
        )
        store.insert_trade(
            _trade("p4", timestamp_for(day, "14:00"), 10.0, meta={"config_sha256": "cfg-1"})
        )
        store._conn.execute("UPDATE trades SET meta = ? WHERE id = ?", ("{roto", "p4"))
        store._conn.commit()

        expected = [
            trade
            for trade in store.all_closed_trades("paper")
            if (trade.get("meta") or {}).get("config_sha256") == "cfg-1"
        ]
        got = store.paper_trades_for_config("cfg-1")
        assert [row["exit_ts"] for row in got] == [row["exit_ts"] for row in expected]
        assert compute_stats(got, 25_000.0) == compute_stats(expected, 25_000.0)
    finally:
        store.close()


def test_stats_cache_invalidates_when_trades_or_capital_change(tmp_path: Path) -> None:
    store = Store(tmp_path / "cache.db")
    try:
        day = date(2026, 12, 1)
        store.insert_trade(
            _trade("t1", timestamp_for(day, "10:00"), 100.0, r_multiple=1.0)
        )
        engine = TradingEngine(store, Settings())
        first = engine.stats()
        assert first["trades"] == 1
        assert engine.stats() is first

        store.insert_trade(
            _trade("t2", timestamp_for(day, "11:00"), -50.0, r_multiple=-0.5)
        )
        second = engine.stats()
        assert second is not first
        assert second["trades"] == 2
        assert second["net_profit"] == 50.0

        store.update_trade_journal("t1", notes="nota")
        third = engine.stats()
        assert third["trades"] == 2
        assert third["net_profit"] == 50.0

        engine.settings.risk.initial_capital = 50_000.0
        fourth = engine.stats()
        assert fourth["equity_curve"][0]["equity"] == 50_000.0
    finally:
        store.close()


def test_stats_period_cache_invalidates_after_new_trade(tmp_path: Path) -> None:
    store = Store(tmp_path / "period.db")
    try:
        now = int(time.time())
        store.insert_trade(_trade("t1", now - 3600, 100.0, r_multiple=1.0))
        engine = TradingEngine(store, Settings())
        app = FastAPI()
        app.include_router(router, prefix="/api")
        app.state.engine = engine
        with TestClient(app) as client:
            first = client.get("/api/stats", params={"period": "30d"}).json()
            assert first["trades"] == 1
            store.insert_trade(_trade("t2", now - 1800, 50.0, r_multiple=0.5))
            second = client.get("/api/stats", params={"period": "30d"}).json()
            assert second["trades"] == 2
            assert second["net_profit"] == 150.0
    finally:
        store.close()


def test_montecarlo_sessions_cache_invalidates_after_new_trade(tmp_path: Path) -> None:
    store = Store(tmp_path / "mono.db")
    try:
        day = date(2026, 12, 1)
        for index in range(6):
            store.insert_trade(
                _trade(
                    f"m{index}",
                    timestamp_for(day, f"{10 + index:02d}:00"),
                    100.0,
                    r_multiple=1.0,
                )
            )
        engine = TradingEngine(store, Settings())
        sessions, count = engine.montecarlo_sessions({}, "all")
        assert count == 6
        assert engine.montecarlo_sessions({}, "all")[0] is sessions

        store.insert_trade(
            _trade("m6", timestamp_for(day, "16:00"), -50.0, r_multiple=-0.5)
        )
        sessions2, count2 = engine.montecarlo_sessions({}, "all")
        assert count2 == 7
        assert sessions2 is not sessions
    finally:
        store.close()


def test_snapshot_caches_invalidate_when_trades_change(tmp_path: Path) -> None:
    store = Store(tmp_path / "snapshot.db")
    try:
        day = date(2026, 12, 1)
        store.insert_trade(
            _trade(
                "t1",
                timestamp_for(day, "10:00"),
                100.0,
                meta={"signal_entry": 19_999.0, "config_sha256": "cfg"},
            )
        )
        engine = TradingEngine(store, Settings())
        engine.config_sha256 = "cfg"
        first = engine.historical_series_data()
        assert engine.historical_series_data() is first
        paper = engine.paper_current()
        assert paper["trades"] == 1
        assert engine.paper_current() is paper

        store.insert_trade(
            _trade(
                "t2",
                timestamp_for(day, "11:00"),
                50.0,
                meta={"signal_entry": 20_001.0, "config_sha256": "cfg"},
            )
        )
        second = engine.historical_series_data()
        assert second is not first
        assert second["series"][0]["trades"] == 2
        paper2 = engine.paper_current()
        assert paper2["trades"] == 2
    finally:
        store.close()
