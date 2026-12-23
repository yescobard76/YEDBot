"""Filtros de fecha de /api/trades y /api/trades/export.csv."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.timeutil import zone

ET = zone("America/New_York")


def _trade(trade_id: str, exit_ts: int) -> dict:
    return {
        "id": trade_id,
        "mode": "paper",
        "signal_id": f"signal-{trade_id}",
        "symbol": "MNQ",
        "direction": "long",
        "qty": 1,
        "entry_ts": exit_ts - 600,
        "entry_price": 20_000.0,
        "exit_ts": exit_ts,
        "exit_price": 20_010.0,
        "stop": 19_990.0,
        "target": 20_030.0,
        "pnl": 20.0,
        "gross_pnl": 21.24,
        "fees": 1.24,
        "r_multiple": 1.0,
        "risk_amount": 75.0,
        "signal_type": "ORB+SMT+Retest",
        "entry_reason": "filtro de fecha",
        "exit_reason": "take_profit",
        "duration_sec": 600,
        "mfe_r": 1.2,
        "mae_r": -0.1,
        "mfe_usd": 24.0,
        "mae_usd": -2.0,
        "open_drawdown": 0.0,
        "contract": "MNQZ5",
        "expiry": "2025-12-19",
        "meta": {},
    }


@contextmanager
def _client(tmp_path: Path, trades: list[tuple[str, int]]) -> Iterator[TestClient]:
    store = Store(tmp_path / "trades.db")
    try:
        for trade_id, exit_ts in trades:
            store.insert_trade(_trade(trade_id, exit_ts))
        engine = TradingEngine(store, Settings())
        app = FastAPI()
        app.include_router(router, prefix="/api")
        app.state.engine = engine
        with TestClient(app) as client:
            yield client
    finally:
        store.close()


def test_date_to_date_only_includes_the_whole_day(tmp_path: Path) -> None:
    exit_ts = int(datetime(2025, 6, 3, 15, 56, tzinfo=ET).timestamp())
    with _client(tmp_path, [("tarde", exit_ts)]) as client:
        params = {"period": "all", "date_from": "2025-06-03", "date_to": "2025-06-03"}
        body = client.get("/api/trades", params=params).json()
        assert body["total"] == 1
        assert [item["id"] for item in body["items"]] == ["tarde"]

        export = client.get("/api/trades/export.csv", params=params)
        assert export.status_code == 200
        lines = export.content.decode("utf-8-sig").strip().splitlines()
        assert len(lines) == 2

        assert (
            client.get("/api/trades", params={"period": "all", "date_to": "2025-06-02"}).json()["total"]
            == 0
        )
        assert (
            client.get("/api/trades", params={"period": "all", "date_to": "2025-06-04"}).json()["total"]
            == 1
        )
        exact_before = client.get(
            "/api/trades",
            params={"period": "all", "date_to": "2025-06-03T15:00:00-04:00"},
        ).json()
        assert exact_before["total"] == 0
        exact_after = client.get(
            "/api/trades",
            params={"period": "all", "date_to": "2025-06-03T15:56:00-04:00"},
        ).json()
        assert exact_after["total"] == 1


def test_date_to_date_only_handles_dst_change(tmp_path: Path) -> None:
    before_midnight = int(datetime(2025, 3, 9, 23, 59, tzinfo=ET).timestamp())
    next_day = int(datetime(2025, 3, 10, 0, 0, tzinfo=ET).timestamp())
    with _client(tmp_path, [("domingo", before_midnight), ("lunes", next_day)]) as client:
        body = client.get(
            "/api/trades",
            params={"period": "all", "date_from": "2025-03-09", "date_to": "2025-03-09"},
        ).json()
        assert [item["id"] for item in body["items"]] == ["domingo"]
