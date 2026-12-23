"""Endpoint de Monte Carlo: validación, filtros y resultado determinista."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.montecarlo import session_r_series, simulate
from server.timeutil import timestamp_for, zone

ET = zone("America/New_York")

SESSIONS = [
    date(2025, 6, 2),
    date(2025, 6, 3),
    date(2025, 6, 4),
    date(2025, 6, 5),
    date(2025, 6, 6),
    date(2025, 6, 9),
]

BASE_PAYLOAD = {
    "risk_per_trade": 100.0,
    "max_loss": 300.0,
    "profit_target": 600.0,
    "horizon_sessions": 10,
    "simulations": 100,
    "block_sessions": 2,
}


def _trade(trade_id: str, exit_ts: int, r_multiple: float) -> dict:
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
        "pnl": r_multiple * 100.0,
        "gross_pnl": r_multiple * 100.0 + 1.24,
        "fees": 1.24,
        "r_multiple": r_multiple,
        "risk_amount": 100.0,
        "signal_type": "ORB",
        "entry_reason": "prueba monte carlo",
        "exit_reason": "take_profit" if r_multiple > 0 else "stop_loss",
        "duration_sec": 600,
        "mfe_r": 1.0,
        "mae_r": -0.5,
        "mfe_usd": 100.0,
        "mae_usd": -50.0,
        "open_drawdown": 0.0,
        "contract": "MNQZ5",
        "expiry": "2025-12-19",
        "meta": {},
    }


def _sample_trades() -> list[tuple[str, int, float]]:
    """Seis sesiones y siete operaciones: una sesión tiene dos trades."""
    r_values = [1.5, -1.0, 2.0, -1.0, 0.5, 1.0]
    trades = [
        (f"t{i}", timestamp_for(day, "10:30"), r_value)
        for i, (day, r_value) in enumerate(zip(SESSIONS, r_values))
    ]
    trades.append(("t-extra", timestamp_for(SESSIONS[0], "11:30"), -0.5))
    return trades


@contextmanager
def _client(
    tmp_path: Path, trades: list[tuple[str, int, float]]
) -> Iterator[TestClient]:
    store = Store(tmp_path / "montecarlo.db")
    try:
        for trade_id, exit_ts, r_multiple in trades:
            store.insert_trade(_trade(trade_id, exit_ts, r_multiple))
        engine = TradingEngine(store, Settings())
        app = FastAPI()
        app.include_router(router, prefix="/api")
        app.state.engine = engine
        with TestClient(app) as client:
            yield client
    finally:
        store.close()


def test_montecarlo_endpoint_matches_simulate(tmp_path: Path) -> None:
    trades = _sample_trades()
    with _client(tmp_path, trades) as client:
        response = client.post("/api/stats/montecarlo", json=BASE_PAYLOAD)

    assert response.status_code == 200, response.text
    body = response.json()
    rows = [_trade(trade_id, exit_ts, r) for trade_id, exit_ts, r in trades]
    expected = simulate(
        session_r_series(rows),
        risk_per_trade=100.0,
        max_loss=300.0,
        profit_target=600.0,
        simulations=100,
        horizon_sessions=10,
        block_sessions=2,
    ).as_dict()

    assert body["sessions"] == 6
    assert body["trades"] == 7
    for key, value in expected.items():
        assert body[key] == value, key
    assert body["p_max_loss"] + body["p_target"] + body["p_neither"] == pytest.approx(1.0)


def test_montecarlo_endpoint_uses_defaults(tmp_path: Path) -> None:
    with _client(tmp_path, _sample_trades()) as client:
        response = client.post(
            "/api/stats/montecarlo",
            json={"risk_per_trade": 100.0, "max_loss": 300.0, "profit_target": 600.0},
        )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["horizon_sessions"] == 60
    assert body["simulations"] == 2000
    assert body["block_sessions"] == 20


def test_montecarlo_endpoint_passes_trailing(tmp_path: Path) -> None:
    trades = _sample_trades()
    payload = {**BASE_PAYLOAD, "trailing": True}
    with _client(tmp_path, trades) as client:
        response = client.post("/api/stats/montecarlo", json=payload)

    assert response.status_code == 200, response.text
    rows = [_trade(trade_id, exit_ts, r) for trade_id, exit_ts, r in trades]
    expected = simulate(
        session_r_series(rows),
        risk_per_trade=100.0,
        max_loss=300.0,
        profit_target=600.0,
        simulations=100,
        horizon_sessions=10,
        block_sessions=2,
        trailing=True,
    ).as_dict()
    assert response.json()["p_max_loss"] == expected["p_max_loss"]


def test_montecarlo_endpoint_accepts_max_simulations(tmp_path: Path) -> None:
    payload = {**BASE_PAYLOAD, "simulations": 20_000, "horizon_sessions": 1, "block_sessions": 1}
    with _client(tmp_path, _sample_trades()) as client:
        response = client.post("/api/stats/montecarlo", json=payload)

    assert response.status_code == 200, response.text
    assert response.json()["simulations"] == 20_000


def test_montecarlo_endpoint_filters_by_period(tmp_path: Path) -> None:
    old_trades = [
        (f"old-{i}", timestamp_for(day, "10:30"), 1.0)
        for i, day in enumerate(SESSIONS[:5])
    ]
    recent_ts = int((datetime.now(ET) - timedelta(days=1)).timestamp())
    trades = [*old_trades, ("recent", recent_ts, 1.0)]

    with _client(tmp_path, trades) as client:
        all_response = client.post("/api/stats/montecarlo", json=BASE_PAYLOAD)
        filtered = client.post(
            "/api/stats/montecarlo", json={**BASE_PAYLOAD, "period": "30d"}
        )

    assert all_response.status_code == 200, all_response.text
    assert all_response.json()["sessions"] == 6
    assert filtered.status_code == 400
    assert "Hay 1" in filtered.json()["detail"]


def test_montecarlo_endpoint_rejects_too_few_sessions(tmp_path: Path) -> None:
    trades = [
        (f"t{i}", timestamp_for(day, "10:30"), 1.0) for i, day in enumerate(SESSIONS[:4])
    ]
    with _client(tmp_path, trades) as client:
        response = client.post("/api/stats/montecarlo", json=BASE_PAYLOAD)

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "al menos 5 sesiones" in detail
    assert "Hay 4" in detail


def test_montecarlo_endpoint_rejects_empty_history(tmp_path: Path) -> None:
    with _client(tmp_path, []) as client:
        response = client.post("/api/stats/montecarlo", json=BASE_PAYLOAD)

    assert response.status_code == 400
    assert "Hay 0" in response.json()["detail"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"risk_per_trade": 0},
        {"risk_per_trade": -10},
        {"max_loss": 0},
        {"profit_target": -1},
        {"simulations": 0},
        {"simulations": 20_001},
        {"horizon_sessions": 0},
        {"horizon_sessions": 251},
        {"block_sessions": 0},
        {"block_sessions": 251},
        {"campo_extra": 1},
    ],
)
def test_montecarlo_endpoint_validates_inputs(
    tmp_path: Path, overrides: dict
) -> None:
    payload = {**BASE_PAYLOAD, **overrides}
    with _client(tmp_path, _sample_trades()) as client:
        response = client.post("/api/stats/montecarlo", json=payload)

    assert response.status_code == 422
