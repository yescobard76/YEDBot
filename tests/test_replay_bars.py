"""Read-only candles for the Replay screen: ``/api/trades/{id}/bars``."""

from __future__ import annotations

from datetime import date, datetime, time as dtime, timedelta
from zoneinfo import ZoneInfo

from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.market.synthetic import build_session
from server.models import Bar

ET = ZoneInfo("America/New_York")
DAY = date(2025, 6, 3)


def _ts(day: date, hhmm: str) -> int:
    hour, minute = (int(part) for part in hhmm.split(":"))
    return int(datetime.combine(day, dtime(hour, minute), tzinfo=ET).timestamp())


def _trade(trade_id: str, entry_ts: int, exit_ts: int) -> dict:
    return {
        "id": trade_id,
        "mode": "paper",
        "signal_id": f"signal-{trade_id}",
        "symbol": "MNQ",
        "direction": "long",
        "qty": 1,
        "entry_ts": entry_ts,
        "entry_price": 20_000.0,
        "exit_ts": exit_ts,
        "exit_price": 20_100.0,
        "stop": 19_950.0,
        "target": 20_150.0,
        "pnl": 200.0,
        "gross_pnl": 202.0,
        "fees": 2.0,
        "r_multiple": 2.0,
        "risk_amount": 100.0,
        "signal_type": "ORB",
        "entry_reason": "test",
        "exit_reason": "take_profit",
        "duration_sec": exit_ts - entry_ts,
        "mfe_r": 2.2,
        "mae_r": -0.2,
        "mfe_usd": 220.0,
        "mae_usd": -20.0,
        "open_drawdown": 10.0,
        "contract": "MNQM5",
        "expiry": "2025-06-20",
        "meta": {},
    }


def _bar(ts: int, price: float) -> Bar:
    return Bar(ts, price, price + 2.0, price - 2.0, price + 1.0, 10.0)


def _client(engine: TradingEngine) -> TestClient:
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    return TestClient(app)


def test_trade_bars_uses_simulated_session(tmp_path) -> None:
    store = Store(tmp_path / "replay-sim.db")
    store.insert_trade(_trade("sim-1", _ts(DAY, "10:05"), _ts(DAY, "11:15")))
    engine = TradingEngine(store, Settings())
    try:
        with _client(engine) as client:
            response = client.get("/api/trades/sim-1/bars")
            assert response.status_code == 200
            body = response.json()
            expected = build_session(DAY, engine.settings)["MNQ"]

            assert body["trade_id"] == "sim-1"
            assert body["session"] == DAY.isoformat()
            assert body["source"] == "simulated"
            assert body["count"] == len(expected) == len(body["bars"])
            assert body["bars"][0]["t"] == expected[0].ts
            assert body["bars"][-1]["t"] == expected[-1].ts
            assert {"t", "o", "h", "l", "c", "v"} <= set(body["bars"][0])
            assert [bar["t"] for bar in body["bars"]] == sorted(bar["t"] for bar in body["bars"])
            assert client.get("/api/trades", params={"period": "all"}).json()["total"] == 1
    finally:
        store.close()


def test_trade_bars_slices_csv_dataset_by_session(tmp_path) -> None:
    class FakeDataset:
        def __init__(self, bars: list[dict]) -> None:
            self.bars = bars

    class FakeFeed:
        kind = "csv"

        def __init__(self, bars: list[dict]) -> None:
            self.dataset = FakeDataset(bars)

    previous = _ts(DAY - timedelta(days=1), "15:59")
    following = _ts(DAY + timedelta(days=1), "09:00")
    ticks = [
        {"MNQ": _bar(previous, 19_900.0), "NQ": _bar(previous, 20_900.0), "ES": _bar(previous, 5_900.0)}
    ]
    for minute in range(5):
        ts = _ts(DAY, "09:00") + minute * 60
        ticks.append(
            {
                "MNQ": _bar(ts, 20_000.0 + minute),
                "NQ": _bar(ts, 21_000.0 + minute),
                "ES": _bar(ts, 6_000.0 + minute),
            }
        )
    ticks.append(
        {"MNQ": _bar(following, 20_100.0), "NQ": _bar(following, 21_100.0), "ES": _bar(following, 6_100.0)}
    )

    store = Store(tmp_path / "replay-csv.db")
    store.insert_trade(_trade("csv-1", _ts(DAY, "09:01"), _ts(DAY, "09:03")))
    engine = TradingEngine(store, Settings())
    engine.feed = FakeFeed(ticks)
    try:
        with _client(engine) as client:
            body = client.get("/api/trades/csv-1/bars").json()

            assert body["source"] == "csv"
            assert body["session"] == DAY.isoformat()
            assert body["count"] == 5
            assert [bar["t"] for bar in body["bars"]] == [_ts(DAY, "09:00") + i * 60 for i in range(5)]
            assert body["bars"][0]["c"] == 20_001.0
            assert body["bars"][-1]["c"] == 20_005.0
    finally:
        store.close()


def test_trade_bars_falls_back_to_chart_history(tmp_path) -> None:
    store = Store(tmp_path / "replay-history.db")
    store.insert_trade(_trade("hist-1", _ts(DAY, "09:02"), _ts(DAY, "09:04")))
    engine = TradingEngine(store, Settings())
    engine.feed = None
    for minute in range(10):
        ts = _ts(DAY, "09:00") + minute * 60
        engine.chart_history.append(_bar(ts, 20_000.0 + minute).as_dict())
    engine.chart_history.append(_bar(_ts(DAY + timedelta(days=1), "09:00"), 20_500.0).as_dict())
    try:
        with _client(engine) as client:
            body = client.get("/api/trades/hist-1/bars").json()

            assert body["source"] == "history"
            assert body["count"] == 10
            assert body["bars"][0]["t"] == _ts(DAY, "09:00")
            assert body["bars"][-1]["t"] == _ts(DAY, "09:09")
    finally:
        store.close()


def test_trade_bars_returns_empty_list_without_data(tmp_path) -> None:
    store = Store(tmp_path / "replay-empty.db")
    store.insert_trade(_trade("empty-1", _ts(DAY, "10:00"), _ts(DAY, "10:30")))
    engine = TradingEngine(store, Settings())
    engine.feed = None
    try:
        with _client(engine) as client:
            body = client.get("/api/trades/empty-1/bars").json()

            assert body == {
                "trade_id": "empty-1",
                "session": DAY.isoformat(),
                "bars": [],
                "count": 0,
                "source": "history",
            }
    finally:
        store.close()


def test_trade_bars_unknown_trade_is_404(tmp_path) -> None:
    store = Store(tmp_path / "replay-404.db")
    engine = TradingEngine(store, Settings())
    try:
        with _client(engine) as client:
            response = client.get("/api/trades/missing/bars")
            assert response.status_code == 404
            assert response.json()["detail"] == "Operación no encontrada"
    finally:
        store.close()
