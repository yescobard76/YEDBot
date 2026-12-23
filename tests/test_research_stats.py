"""Tests for the statistical gate: DSR, PBO/CSCV, MinBTL and HLZ."""

from __future__ import annotations

import math
import statistics

import pytest

from server.research_stats import (
    DSR_THRESHOLD,
    EULER_GAMMA,
    HLZ_THRESHOLD,
    PBO_THRESHOLD,
    deflated_sharpe_ratio,
    evaluate_research_gate,
    expected_max_sharpe,
    harvey_liu_zhu,
    minimum_backtest_length,
    probability_of_backtest_overfitting,
    sharpe_ratio,
    t_statistic,
)


def _normal_cdf(value: float) -> float:
    return statistics.NormalDist().cdf(value)


def test_deflated_sharpe_matches_psr_formula_when_one_trial():
    returns = [0.01, -0.005, 0.02, 0.0, 0.015, -0.01, 0.005, 0.01]
    result = deflated_sharpe_ratio(returns, trials=1)
    mean = statistics.fmean(returns)
    std = statistics.pstdev(returns)
    sr = mean / std
    skew = sum((x - mean) ** 3 for x in returns) / len(returns) / std ** 3
    kurt = sum((x - mean) ** 4 for x in returns) / len(returns) / std ** 4
    denominator = math.sqrt(1 - skew * sr + ((kurt - 1) / 4) * sr * sr)
    z = sr * math.sqrt(len(returns) - 1) / denominator
    assert result["sr"] == pytest.approx(sr)
    assert result["sr_annual"] == pytest.approx(sr * math.sqrt(252))
    assert result["sr0"] == 0.0
    assert result["z"] == pytest.approx(z)
    assert result["dsr"] == pytest.approx(_normal_cdf(z))
    assert result["skew"] == pytest.approx(skew)
    assert result["kurtosis"] == pytest.approx(kurt)


def test_deflated_sharpe_falls_with_more_attempts():
    returns = [0.01, -0.005, 0.02, 0.0, 0.015, -0.01, 0.005, 0.01]
    one = deflated_sharpe_ratio(returns, trials=1)
    ten = deflated_sharpe_ratio(returns, trials=10)
    hundred = deflated_sharpe_ratio(returns, trials=100)
    assert one["dsr"] > ten["dsr"] > hundred["dsr"]
    assert one["sr0"] == 0.0
    assert ten["sr0"] > 0.0
    assert hundred["sr0"] > ten["sr0"]


def test_deflated_sharpe_uses_trial_sharpe_dispersion():
    returns = [0.01, -0.005, 0.02, 0.0, 0.015, -0.01, 0.005, 0.01]
    narrow = deflated_sharpe_ratio(returns, trials=5, trial_sharpes=[0.1, 0.11, 0.09])
    wide = deflated_sharpe_ratio(returns, trials=5, trial_sharpes=[-0.5, 0.0, 0.5])
    assert wide["sr0"] > narrow["sr0"]
    assert wide["dsr"] < narrow["dsr"]


def test_deflated_sharpe_handles_short_or_flat_returns():
    assert deflated_sharpe_ratio([0.01], trials=1)["dsr"] is None
    assert deflated_sharpe_ratio([0.01, 0.01, 0.01], trials=1)["dsr"] is None
    assert sharpe_ratio([0.01, 0.01]) is None
    assert sharpe_ratio([0.01, -0.01]) == 0.0


def test_expected_max_sharpe_is_zero_for_one_trial_and_grows():
    assert expected_max_sharpe(1, 0.01) == 0.0
    assert expected_max_sharpe(10, 0.0) == 0.0
    assert expected_max_sharpe(10, 0.01) > 0.0
    assert expected_max_sharpe(100, 0.01) > expected_max_sharpe(10, 0.01)


def test_minimum_backtest_length_formula_and_monotonicity():
    one = minimum_backtest_length(1, 1.0)
    assert one["years"] == 0.0
    assert one["sessions"] == 0

    trials = 10
    z1 = statistics.NormalDist().inv_cdf(1 - 1 / trials)
    z2 = statistics.NormalDist().inv_cdf(1 - 1 / (trials * math.e))
    expected_max_z = (1 - EULER_GAMMA) * z1 + EULER_GAMMA * z2
    expected_years = (expected_max_z / 1.0) ** 2
    result = minimum_backtest_length(trials, 1.0)
    assert result["years"] == pytest.approx(expected_years)
    assert result["sessions"] == math.ceil(expected_years * 252)

    assert minimum_backtest_length(100, 1.0)["years"] > result["years"]
    assert minimum_backtest_length(10, 2.0)["years"] < result["years"]
    assert minimum_backtest_length(10, 0.0)["years"] is None
    assert minimum_backtest_length(10, -1.0)["years"] is None
    assert minimum_backtest_length(10, None)["years"] is None


def test_harvey_liu_zhu_t_statistic_and_threshold():
    returns = [0.01, -0.01, 0.02, 0.0]
    expected = statistics.fmean(returns) / (
        statistics.stdev(returns) / math.sqrt(len(returns))
    )
    assert t_statistic(returns) == pytest.approx(expected)
    assert t_statistic([0.01, 0.01, 0.01]) is None
    assert t_statistic([0.01]) is None

    strong = harvey_liu_zhu([0.01] * 9 + [0.011])
    assert strong["t_stat"] > HLZ_THRESHOLD
    assert strong["pass"] is True
    assert strong["threshold"] == HLZ_THRESHOLD

    weak = harvey_liu_zhu([0.01, -0.01] * 5)
    assert weak["pass"] is False


def test_pbo_is_zero_when_one_strategy_dominates():
    rows = []
    for index in range(16):
        rows.append([0.01 + 0.001 * (index % 3), -0.01, -0.005])
    result = probability_of_backtest_overfitting(rows, blocks=4)
    assert result["pbo"] == 0.0
    assert result["blocks"] == 4
    assert result["splits"] == 6
    assert result["strategies"] == 3
    assert result["observations"] == 16
    assert result["mean_logit"] > 0


def test_pbo_is_one_when_the_in_sample_winner_reverses():
    rows = []
    for _ in range(4):
        rows.append([0.01, -0.01])
    for _ in range(4):
        rows.append([-0.01, 0.01])
    result = probability_of_backtest_overfitting(rows, blocks=2)
    assert result["pbo"] == 1.0
    assert result["splits"] == 2
    assert result["overfit_splits"] == 2
    assert result["median_logit"] < 0


def test_pbo_chooses_even_divisor_and_handles_bad_input():
    rows = [[0.01 * (index % 5), -0.01 * (index % 3)] for index in range(20)]
    result = probability_of_backtest_overfitting(rows, blocks=16)
    assert result["blocks"] == 10
    assert result["splits"] == math.comb(10, 5)

    assert probability_of_backtest_overfitting([[0.01], [0.02], [0.03], [0.04]])[
        "pbo"
    ] is None
    assert probability_of_backtest_overfitting([[0.01, 0.02], [0.03, 0.04]])[
        "pbo"
    ] is None
    with pytest.raises(ValueError, match="same length"):
        probability_of_backtest_overfitting([[0.01, 0.02], [0.03]])


def test_research_gate_requires_all_checks():
    returns = [0.001 + (0.0001 if index % 2 else -0.0001) for index in range(252)]
    passed = evaluate_research_gate(
        returns,
        trials=1,
        pbo=None,
        beats_random_entry=True,
        sessions=252,
    )
    assert passed["dsr"] >= DSR_THRESHOLD
    assert passed["hlz_pass"] is True
    assert passed["min_btl_pass"] is True
    assert passed["pbo_pass"] is True
    assert passed["random_entry_pass"] is True
    assert passed["pass"] is True

    no_control = evaluate_research_gate(
        returns,
        trials=1,
        pbo=None,
        beats_random_entry=False,
        sessions=252,
    )
    assert no_control["pass"] is False

    overfit = evaluate_research_gate(
        returns,
        trials=1,
        pbo=PBO_THRESHOLD + 0.1,
        beats_random_entry=True,
        sessions=252,
    )
    assert overfit["pbo_pass"] is False
    assert overfit["pass"] is False
