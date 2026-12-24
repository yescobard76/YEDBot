"""Honesty block: paper goal, cost stress, benchmark, exit quality and risk sizing."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.api import router
from server.benchmark import build_benchmark
from server.config import Settings
from server.cost_stress import build_cost_stress
from server.db import Store
from server.engine import TradingEngine
from server.excursions import build_exit_quality
from server.paper_goal import paper_goal
from server.risk_sizing import build_risk_sizing

NOW = datetime(2026, 6, 20, 12, 0, tzinfo=timezone.utc)


def _trade(
    trade_id: str,
    exit_ts: int,
    pnl: float,
    *,
    r_multiple: float | None = None,
    fees: float = 1.24,
    qty: int = 1,
    entry_price: float = 20_000.0,
    exit_price: float = 20_010.0,
    direction: str = "long",
    exit_reason: str = "take_profit",
    mfe_r: float = 1.0,
    mae_r: float = -0.5,
    mode: str = "paper",
    duration_sec: int = 600,
) -> dict:
    r_value = r_multiple if r_multiple is not None else pnl / 100.0
    return {
        "id": trade_id,
        "mode": mode,
        "signal_id": f"signal-{trade_id}",
        "symbol": "MNQ",
        "direction": direction,
        "qty": qty,
        "entry_ts": exit_ts - duration_sec,
        "entry_price": entry_price,
        "exit_ts": exit_ts,
        "exit_price": exit_price,
        "stop": entry_price - 10.0,
        "target": entry_price + 30.0,
        "pnl": pnl,
        "gross_pnl": pnl + fees,
        "fees": fees,
        "r_multiple": r_value,
        "risk_amount": 100.0,
        "signal_type": "ORB",
        "entry_reason": "test",
        "exit_reason": exit_reason,
        "duration_sec": duration_sec,
        "mfe_r": mfe_r,
        "mae_r": mae_r,
        "mfe_usd": mfe_r * 100.0,
        "mae_usd": mae_r * 100.0,
        "open_drawdown": 0.0,
        "contract": "MNQZ5",
        "expiry": "2025-12-19",
        "meta": {},
    }


def _series() -> list[dict]:
    """Ten trades: seven wins and three losses, net positive, PF above 1.335."""
    pnls = [200.0, -100.0, 300.0, -100.0, 250.0, -100.0, 150.0, 200.0, 100.0, 250.0]
    return [
        _trade(f"t{i}", 1_736_800_000 + i * 86_400, pnl, exit_reason="take_profit" if pnl > 0 else "stop_loss")
        for i, pnl in enumerate(pnls)
    ]


# --------------------------------------------------------------------- paper goal


def test_paper_goal_empty() -> None:
    goal = paper_goal([], now=NOW)
    assert goal["trades"] == 0
    assert goal["status"] == "empty"
    assert goal["on_track"] is False
    assert goal["reached"] is False
    assert goal["profit_factor"] is None
    assert goal["t_stat"] is None


def test_paper_goal_counts_only_paper_trades() -> None:
    rows = [*_series(), _trade("live-1", 1_736_900_000, 500.0, mode="live")]
    goal = paper_goal(rows, now=NOW)
    assert goal["trades"] == 10
    assert goal["net"] == pytest.approx(1150.0)


def test_paper_goal_passes_with_enough_trades_and_pf() -> None:
    rows = _series() + [
        _trade(f"extra-{i}", 1_737_000_000 + i * 60, 100.0) for i in range(30)
    ]
    goal = paper_goal(rows, now=NOW)
    assert goal["trades"] == 40
    assert goal["profit_factor"] > 1.335
    assert goal["on_track"] is True
    assert goal["reached"] is True
    assert goal["status"] == "passed"


def test_paper_goal_below_target() -> None:
    rows = [
        _trade("a", 1_736_800_000, 100.0),
        _trade("b", 1_736_800_100, -200.0),
    ]
    goal = paper_goal(rows, now=NOW)
    assert goal["status"] == "below"
    assert goal["on_track"] is False
    assert goal["reached"] is False
    assert goal["profit_factor"] == pytest.approx(0.5)


def test_paper_goal_t_stat_and_profit_dependence() -> None:
    rows = [
        _trade("a", 1_736_800_000, 900.0, r_multiple=9.0),
        _trade("b", 1_736_800_100, -100.0, r_multiple=-1.0),
        _trade("c", 1_736_800_200, -100.0, r_multiple=-1.0),
        _trade("d", 1_736_800_300, 100.0, r_multiple=1.0),
    ]
    goal = paper_goal(rows, now=NOW)
    assert goal["pf_without_best"] == pytest.approx(0.5)
    assert goal["net_without_best"] == pytest.approx(-100.0)
    assert goal["pf_without_top3"] == pytest.approx(0.0)
    assert goal["net_without_top3"] == pytest.approx(-100.0)
    assert goal["r_std"] is not None
    assert goal["t_stat"] is not None
    assert goal["t_stat"] < 2.0
    assert goal["t_trades_needed"] is not None


def test_paper_goal_streaks_and_drawdown() -> None:
    rows = [
        _trade("a", 1_736_800_000, -100.0),
        _trade("b", 1_736_800_100, -100.0),
        _trade("c", 1_736_800_200, 300.0),
    ]
    goal = paper_goal(rows, now=NOW)
    assert goal["longest_loss_streak"] == 2
    assert goal["longest_loss_streak_pnl"] == pytest.approx(-200.0)
    assert goal["longest_win_streak"] == 1
    assert goal["max_drawdown"] == pytest.approx(200.0)
    assert goal["recovery_factor"] == pytest.approx(0.5)


# --------------------------------------------------------------------- cost stress


def test_cost_stress_fee_and_slippage_scenarios() -> None:
    rows = [
        _trade("a", 1_736_800_000, 200.0, fees=2.0, qty=2),
        _trade("b", 1_736_800_100, -100.0, fees=2.0, qty=2),
    ]
    result = build_cost_stress(rows, initial_capital=25_000.0, point_value=2.0)
    assert result["measured"] == 2
    assert result["net_total"] == pytest.approx(100.0)
    assert result["fees_total"] == pytest.approx(4.0)
    assert result["net_before_fees"] == pytest.approx(104.0)
    assert result["break_even_fee_multiple"] == pytest.approx(26.0)
    assert result["fees_share_of_gross_pct"] == pytest.approx(3.8, abs=0.1)
    double = next(row for row in result["scenarios"] if row["multiple"] == 2.0)
    assert double["net"] == pytest.approx(96.0)
    assert double["delta"] == pytest.approx(-4.0)
    one_bp = next(row for row in result["slippage_scenarios"] if row["bps_per_side"] == 1.0)
    assert one_bp["extra_cost"] == pytest.approx(32.01)
    assert one_bp["net"] == pytest.approx(67.99)
    assert [row["bps_per_side"] for row in result["slippage_scenarios"]] == [1.0, 5.0, 10.0]


def test_cost_stress_skips_unmeasured_rows() -> None:
    rows = [_trade("a", 1_736_800_000, 100.0), {"id": "bad", "pnl": None, "fees": 1.0}]
    result = build_cost_stress(rows, initial_capital=25_000.0)
    assert result["measured"] == 1
    assert result["unmeasured"] == 1
    assert result["ready"] is False


# --------------------------------------------------------------------- benchmark


def test_benchmark_compares_bot_with_buy_and_hold() -> None:
    rows = [
        _trade("a", 1_736_800_000, 500.0),
        _trade("b", 1_736_800_600, -100.0),
    ]
    bars = [
        {"t": 1_736_799_400, "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.5},
        {"t": 1_736_800_000, "o": 100.0, "h": 105.0, "l": 99.0, "c": 104.0},
        {"t": 1_736_800_600, "o": 104.0, "h": 110.0, "l": 103.0, "c": 110.0},
        {"t": 1_736_801_200, "o": 110.0, "h": 111.0, "l": 109.0, "c": 111.0},
    ]
    result = build_benchmark(rows, bars, initial_capital=25_000.0)
    assert result["available"] is True
    assert result["window"]["start_price"] == pytest.approx(100.0)
    assert result["window"]["end_price"] == pytest.approx(110.0)
    assert result["buy_hold_return_pct"] == pytest.approx(10.0)
    assert result["bot_return_pct"] == pytest.approx(1.6)
    assert result["difference_pct"] == pytest.approx(-8.4)
    assert result["outperformed"] is False
    assert result["buy_hold_max_drawdown_pct"] == pytest.approx(0.0)


def test_benchmark_unavailable_without_bars() -> None:
    result = build_benchmark(_series(), [], initial_capital=25_000.0)
    assert result["available"] is False
    assert result["reason"] == "no bars available"
    assert result["buy_hold_return_pct"] is None


def test_benchmark_unavailable_when_bars_start_late() -> None:
    rows = [_trade("a", 1_736_800_000, 100.0)]
    bars = [{"t": 1_736_800_000, "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.0}]
    result = build_benchmark(rows, bars, initial_capital=25_000.0)
    assert result["available"] is False
    assert result["reason"] == "bars do not cover the trade window"


# --------------------------------------------------------------------- exit quality


def test_exit_quality_winners_and_stops() -> None:
    rows = [
        _trade("w", 1_736_800_000, 200.0, r_multiple=2.0, mfe_r=2.5, mae_r=-0.2, exit_reason="take_profit"),
        _trade("l", 1_736_800_100, -100.0, r_multiple=-1.0, mfe_r=0.8, mae_r=-1.1, exit_reason="stop_loss"),
    ]
    result = build_exit_quality(rows)
    assert result["available"] is True
    assert result["measured"] == 2
    assert result["avg_mfe_r"] == pytest.approx(1.65)
    assert result["avg_mae_r"] == pytest.approx(-0.65)
    assert result["winners"]["count"] == 1
    assert result["winners"]["avg_capture_pct"] == pytest.approx(80.0)
    assert result["winners"]["avg_giveback_r"] == pytest.approx(0.5)
    assert result["winners"]["pct_went_negative"] == pytest.approx(100.0)
    assert result["stopped"]["count"] == 1
    assert result["stopped"]["pct_mfe_above_half_r"] == pytest.approx(100.0)
    assert result["left_on_table_r"] == pytest.approx(0.5)


def test_exit_quality_skips_rows_without_excursions() -> None:
    rows = [_trade("a", 1_736_800_000, 100.0), {"id": "b", "r_multiple": 1.0, "mfe_r": None, "mae_r": None}]
    result = build_exit_quality(rows)
    assert result["measured"] == 1
    assert result["unmeasured"] == 1
    assert result["ready"] is False


# --------------------------------------------------------------------- risk sizing


def test_risk_sizing_kelly_and_levels() -> None:
    rows = _series()
    result = build_risk_sizing(rows, initial_capital=25_000.0, current_risk_pct=1.0, runs=50, horizon=20)
    assert result["measured"] == 10
    assert result["ready"] is True
    assert result["kelly_pct"] is not None
    assert result["half_kelly_pct"] == pytest.approx(result["kelly_pct"] / 2, abs=0.01)
    assert result["quarter_kelly_pct"] == pytest.approx(result["kelly_pct"] / 4, abs=0.01)
    assert [level["risk_pct"] for level in result["levels"]] == [0.25, 0.5, 1.0, 2.0, 5.0]
    for level in result["levels"]:
        assert 0.0 <= level["ruin_probability"] <= 1.0
        assert 0.0 <= level["loss_probability"] <= 1.0
    again = build_risk_sizing(rows, initial_capital=25_000.0, current_risk_pct=1.0, runs=50, horizon=20)
    assert again["levels"] == result["levels"]


def test_risk_sizing_small_sample() -> None:
    result = build_risk_sizing(_series()[:3], initial_capital=25_000.0, runs=10, horizon=5)
    assert result["small_sample"] is True
    assert result["ready"] is False


# --------------------------------------------------------------------- API endpoint


@contextmanager
def _client(tmp_path: Path, trades: list[dict]) -> Iterator[TestClient]:
    store = Store(tmp_path / "analytics.db")
    try:
        for trade in trades:
            store.insert_trade(trade)
        engine = TradingEngine(store, Settings())
        app = FastAPI()
        app.include_router(router, prefix="/api")
        app.state.engine = engine
        with TestClient(app) as client:
            yield client
    finally:
        store.close()


def test_analytics_endpoint_returns_all_blocks(tmp_path: Path) -> None:
    with _client(tmp_path, _series()) as client:
        response = client.get("/api/stats/analytics")

    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"paper_goal", "cost_stress", "benchmark", "exit_quality", "risk_sizing"}
    assert body["paper_goal"]["trades"] == 10
    assert body["cost_stress"]["measured"] == 10
    assert body["exit_quality"]["measured"] == 10
    assert body["risk_sizing"]["measured"] == 10
    assert body["benchmark"]["available"] is False


def test_paper_goal_endpoint_returns_goal(tmp_path: Path) -> None:
    with _client(tmp_path, _series()) as client:
        response = client.get("/api/paper-goal")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["trades"] == 10
    assert body["target_trades"] == 40
    assert body["target_pf"] == pytest.approx(1.335)
    assert body["status"] == "on_track"
    assert body["reached"] is False
    assert body["t_stat"] is not None


def test_analytics_endpoint_filters_by_period(tmp_path: Path) -> None:
    old = _trade("old", 1_700_000_000, 100.0)
    recent_ts = int(datetime.now(timezone.utc).timestamp()) - 3600
    recent = _trade("recent", recent_ts, 50.0)
    with _client(tmp_path, [old, recent]) as client:
        all_body = client.get("/api/stats/analytics").json()
        filtered = client.get("/api/stats/analytics", params={"period": "30d"}).json()

    assert all_body["paper_goal"]["trades"] == 2
    assert filtered["paper_goal"]["trades"] == 1
    assert filtered["cost_stress"]["measured"] == 1
