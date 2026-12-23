"""Monte Carlo y estadística de investigación: validaciones y casos límite."""

from __future__ import annotations

import pytest

from server.montecarlo import (
    make_blocks,
    session_r_series,
    simulate,
    size_for_max_loss_probability,
)
from server.research_stats import (
    _moments,
    _sharpe_from_sums,
    deflated_sharpe_ratio,
    evaluate_research_gate,
    expected_max_sharpe,
    harvey_liu_zhu,
    minimum_backtest_length,
    probability_of_backtest_overfitting,
    sharpe_ratio,
    t_statistic,
)


def test_make_blocks_validates_block_size_and_handles_short_input() -> None:
    with pytest.raises(ValueError, match="block_sessions must be >= 1"):
        make_blocks([[1.0]], 0)
    assert make_blocks([], 5) == []
    assert make_blocks([[1.0], [2.0]], 5) == [[[1.0], [2.0]]]
    assert make_blocks([[1.0], [2.0], [3.0]], 2) == [[[1.0], [2.0]], [[3.0]]]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"sessions": []}, "sessions must not be empty"),
        ({"risk_per_trade": 0.0}, "risk_per_trade must be > 0"),
        ({"max_loss": 0.0}, "max_loss must be > 0"),
        ({"profit_target": 0.0}, "profit_target must be > 0"),
        ({"simulations": 0}, "simulations must be >= 1"),
        ({"horizon_sessions": 0}, "horizon_sessions must be >= 1"),
    ],
)
def test_simulate_validates_its_parameters(kwargs: dict, message: str) -> None:
    base = {
        "sessions": [[1.0], [-1.0]],
        "risk_per_trade": 100.0,
        "max_loss": 500.0,
        "profit_target": 500.0,
        "simulations": 10,
        "horizon_sessions": 5,
        "block_sessions": 2,
    }
    base.update(kwargs)
    with pytest.raises(ValueError, match=message):
        simulate(**base)


def test_simulate_stops_sampling_at_the_horizon() -> None:
    result = simulate(
        [[1.0], [1.0], [1.0]],
        risk_per_trade=100.0,
        max_loss=500.0,
        profit_target=150.0,
        simulations=20,
        horizon_sessions=2,
        block_sessions=10,
        seed=7,
    )
    assert result.p_target == 1.0
    assert result.p_max_loss == 0.0
    assert result.mean_trades == 2.0
    assert result.expected_final_pnl == 200.0


def test_size_for_max_loss_probability_validates_bounds() -> None:
    sessions = [[1.0], [-1.0]]
    with pytest.raises(ValueError, match="account_size must be > 0"):
        size_for_max_loss_probability(
            sessions, account_size=0.0, max_loss=100.0, profit_target=100.0
        )
    with pytest.raises(ValueError, match="target_prob must be between 0 and 1"):
        size_for_max_loss_probability(
            sessions, account_size=1000.0, max_loss=100.0, profit_target=100.0, target_prob=1.0
        )
    with pytest.raises(ValueError, match="risk pct bounds are invalid"):
        size_for_max_loss_probability(
            sessions,
            account_size=1000.0,
            max_loss=100.0,
            profit_target=100.0,
            min_risk_pct=2.0,
            max_risk_pct=1.0,
        )


def test_size_for_max_loss_probability_accepts_the_maximum_risk_when_safe() -> None:
    result = size_for_max_loss_probability(
        [[1.0], [1.0], [1.0]],
        account_size=10_000.0,
        max_loss=1_000.0,
        profit_target=1_000.0,
        target_prob=0.05,
        min_risk_pct=0.5,
        max_risk_pct=2.0,
        simulations=30,
        horizon_sessions=3,
        block_sessions=3,
        seed=11,
    )
    assert result["feasible"] is True
    assert result["risk_pct"] == 2.0
    assert result["risk_per_trade"] == 200.0
    assert result["p_max_loss"] == 0.0


def test_session_r_series_groups_by_exit_day_in_order() -> None:
    trades = [
        {"exit_ts": 1_700_000_000, "r_multiple": 1.5},
        {"exit_ts": 1_700_000_060, "r_multiple": -1.0},
        {"exit_ts": 1_700_100_000, "r_multiple": None},
    ]
    series = session_r_series(trades)
    assert [len(day) for day in series] == [2, 1]
    assert series[0] == [1.5, -1.0]
    assert series[1] == [0.0]


def test_research_stats_handles_empty_and_flat_series() -> None:
    assert _moments([]) == (0.0, 0.0, 0.0, 3.0)
    assert sharpe_ratio([]) is None
    assert sharpe_ratio([0.01]) is None
    assert sharpe_ratio([0.01, 0.01]) is None
    assert t_statistic([0.01]) is None
    assert t_statistic([0.01, 0.01]) is None
    assert expected_max_sharpe(1, 0.5) == 0.0
    assert expected_max_sharpe(5, 0.0) == 0.0
    assert minimum_backtest_length(5, None)["years"] is None
    assert minimum_backtest_length(5, 0.0)["years"] is None
    assert minimum_backtest_length(1, 1.0) == {
        "years": 0.0,
        "sessions": 0,
        "trials": 1,
        "sharpe_annual": 1.0,
    }
    assert _sharpe_from_sums(0, 0.0, 0.0) == 0.0
    assert _sharpe_from_sums(2, 0.0, 0.0) == 0.0


def test_deflated_sharpe_returns_empty_fields_for_degenerate_samples() -> None:
    short = deflated_sharpe_ratio([0.01])
    assert short["dsr"] is None
    assert short["observations"] == 1

    flat = deflated_sharpe_ratio([0.01, 0.01, 0.01])
    assert flat["dsr"] is None
    assert flat["sr"] is None


def test_deflated_sharpe_uses_trial_dispersion_when_available() -> None:
    returns = [0.01, -0.005, 0.02, 0.004, -0.002, 0.015]
    without = deflated_sharpe_ratio(returns, trials=5)
    with_trials = deflated_sharpe_ratio(returns, trials=5, trial_sharpes=[0.1, 0.2, 0.3])
    assert with_trials["variance_sr"] == pytest.approx(0.0066667, rel=1e-4)
    assert with_trials["dsr"] != without["dsr"]
    # Sharpe de los trials constante: no aporta varianza y se usa el estimador.
    constant = deflated_sharpe_ratio(returns, trials=5, trial_sharpes=[0.2, 0.2, 0.2])
    assert constant["variance_sr"] == pytest.approx(without["variance_sr"])


def test_harvey_liu_zhu_and_research_gate_require_evidence() -> None:
    weak = harvey_liu_zhu([0.01, -0.01, 0.005, -0.002])
    assert weak["pass"] is False
    assert harvey_liu_zhu([0.01])["t_stat"] is None

    gate = evaluate_research_gate([0.01, -0.01, 0.005, -0.002], trials=1)
    assert gate["pass"] is False
    assert gate["random_entry_pass"] is False
    assert gate["pbo_pass"] is True


def test_pbo_handles_odd_observations_and_rejects_ragged_rows() -> None:
    matrix = [
        [0.01, -0.01],
        [0.02, -0.02],
        [0.015, -0.015],
        [0.005, -0.005],
        [0.03, -0.03],
    ]
    result = probability_of_backtest_overfitting(matrix, blocks=16)
    assert result["blocks"] == 2
    assert result["observations"] == 4
    assert result["splits"] == 2
    assert result["pbo"] is not None

    with pytest.raises(ValueError, match="same length"):
        probability_of_backtest_overfitting([[0.1, 0.2], [0.3]])
    assert probability_of_backtest_overfitting([[0.1], [0.2], [0.3], [0.4]])["reason"] == (
        "need at least 2 strategies"
    )
    assert probability_of_backtest_overfitting([[0.1, 0.2], [0.3, 0.4]])["reason"] == (
        "need at least 4 observations"
    )
