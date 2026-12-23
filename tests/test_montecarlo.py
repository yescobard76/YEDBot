"""Monte Carlo drawdown tests: block bootstrap, barriers, and sizing."""

from __future__ import annotations

from datetime import date

import pytest

from server.montecarlo import (
    make_blocks,
    session_r_series,
    simulate,
    size_for_max_loss_probability,
)
from server.timeutil import timestamp_for


def test_make_blocks_groups_consecutive_sessions() -> None:
    sessions = [[float(i)] for i in range(45)]
    blocks = make_blocks(sessions, 20)
    assert [len(block) for block in blocks] == [20, 20, 5]
    assert blocks[0][0] == [0.0]
    assert blocks[1][0] == [20.0]
    assert make_blocks([[1.0], [2.0]], 20) == [[[1.0], [2.0]]]


def test_simulate_is_deterministic_and_all_winners_hit_target() -> None:
    sessions = [[1.0] for _ in range(30)]
    kwargs = {
        "risk_per_trade": 100.0,
        "max_loss": 500.0,
        "profit_target": 300.0,
        "simulations": 100,
        "horizon_sessions": 10,
        "block_sessions": 5,
        "seed": 7,
    }
    first = simulate(sessions, **kwargs)
    second = simulate(sessions, **kwargs)
    assert first == second
    assert first.p_target == 1.0
    assert first.p_max_loss == 0.0
    assert first.p_neither == 0.0
    assert first.expected_max_drawdown == 0.0
    assert first.mean_trades == 3.0


def test_simulate_all_losers_hit_max_loss() -> None:
    sessions = [[-1.0] for _ in range(30)]
    result = simulate(
        sessions,
        risk_per_trade=100.0,
        max_loss=250.0,
        profit_target=300.0,
        simulations=50,
        horizon_sessions=10,
        block_sessions=5,
        seed=7,
    )
    assert result.p_max_loss == 1.0
    assert result.p_target == 0.0
    assert result.expected_max_drawdown >= 250.0
    assert result.worst_max_drawdown >= result.expected_max_drawdown


def test_simulate_loss_wins_when_both_barriers_touch_same_trade() -> None:
    sessions = [[-3.0]]
    result = simulate(
        sessions,
        risk_per_trade=100.0,
        max_loss=300.0,
        profit_target=300.0,
        simulations=10,
        horizon_sessions=1,
        block_sessions=1,
        seed=1,
    )
    assert result.p_max_loss == 1.0
    assert result.p_target == 0.0


def test_trailing_floor_follows_peak() -> None:
    sessions = [[1.0, -2.0]]
    kwargs = {
        "risk_per_trade": 100.0,
        "max_loss": 150.0,
        "profit_target": 1_000.0,
        "simulations": 10,
        "horizon_sessions": 1,
        "block_sessions": 1,
        "seed": 1,
    }
    fixed = simulate(sessions, **kwargs)
    trailing = simulate(sessions, trailing=True, **kwargs)
    assert fixed.p_max_loss == 0.0
    assert trailing.p_max_loss == 1.0


def test_size_for_max_loss_probability_keeps_risk_low() -> None:
    sessions = [[-1.0, -1.0, 1.0, 1.0, 1.0, 1.0] for _ in range(20)]
    sized = size_for_max_loss_probability(
        sessions,
        account_size=50_000.0,
        max_loss=2_000.0,
        profit_target=3_000.0,
        target_prob=0.05,
        min_risk_pct=0.05,
        max_risk_pct=3.0,
        simulations=200,
        horizon_sessions=20,
        block_sessions=10,
        seed=11,
    )
    assert sized["feasible"] is True
    assert sized["p_max_loss"] <= 0.05
    assert 0 < sized["risk_per_trade"] <= 1_000.0
    assert sized["result"]["p_max_loss"] <= 0.05


def test_size_for_max_loss_probability_reports_infeasible_for_losers() -> None:
    sessions = [[-1.0, -1.0] for _ in range(20)]
    sized = size_for_max_loss_probability(
        sessions,
        account_size=50_000.0,
        max_loss=2_000.0,
        profit_target=3_000.0,
        target_prob=0.05,
        min_risk_pct=2.0,
        max_risk_pct=3.0,
        simulations=50,
        horizon_sessions=10,
        block_sessions=5,
        seed=3,
    )
    assert sized["feasible"] is False
    assert sized["p_max_loss"] > 0.05
    assert sized["risk_per_trade"] == pytest.approx(1_000.0)


def test_session_r_series_groups_by_exit_day() -> None:
    day1 = timestamp_for(date(2025, 6, 3), "10:30")
    day2 = timestamp_for(date(2025, 6, 4), "11:00")
    trades = [
        {"exit_ts": day2, "r_multiple": 2.0},
        {"exit_ts": day1, "r_multiple": -1.0},
        {"exit_ts": day1 + 600, "r_multiple": 1.5},
    ]
    assert session_r_series(trades) == [[-1.0, 1.5], [2.0]]
