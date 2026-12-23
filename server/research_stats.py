"""Statistical gate for backtests.

Pure functions for the four checks used by the research pipeline:

- Deflated Sharpe Ratio (DSR), Bailey and Lopez de Prado (2014).
- Probability of Backtest Overfitting (PBO) with CSCV, Bailey et al. (2016).
- Minimum Backtest Length (MinBTL), Bailey et al. (2014).
- Harvey-Liu-Zhu t-statistic threshold (t > 3.0), Harvey, Liu and Zhu (2016).

All Sharpe ratios here are per-period unless the name ends in ``annual``.
The backtest uses daily returns, so one period is one session.
"""

from __future__ import annotations

import itertools
import math
import statistics
from typing import Any, Sequence

TRADING_DAYS = 252
EULER_GAMMA = 0.5772156649015329
DSR_THRESHOLD = 0.95
PBO_THRESHOLD = 0.5
HLZ_THRESHOLD = 3.0
DEFAULT_CSCV_BLOCKS = 16

_NORMAL = statistics.NormalDist()


def _norm_cdf(value: float) -> float:
    return _NORMAL.cdf(value)


def _norm_ppf(probability: float) -> float:
    return _NORMAL.inv_cdf(probability)


def _moments(values: Sequence[float]) -> tuple[float, float, float, float]:
    """Return mean, population std, skewness and non-excess kurtosis."""
    count = len(values)
    if count == 0:
        return 0.0, 0.0, 0.0, 3.0
    mean = statistics.fmean(values)
    variance = sum((value - mean) ** 2 for value in values) / count
    if variance <= 0:
        return mean, 0.0, 0.0, 3.0
    std = math.sqrt(variance)
    third = sum((value - mean) ** 3 for value in values) / count
    fourth = sum((value - mean) ** 4 for value in values) / count
    skew = third / (std ** 3)
    kurtosis = fourth / (variance ** 2)
    return mean, std, skew, kurtosis


def sharpe_ratio(returns: Sequence[float]) -> float | None:
    """Per-period Sharpe ratio (mean / population std)."""
    if len(returns) < 2:
        return None
    mean, std, _, _ = _moments([float(value) for value in returns])
    if std <= 0:
        return None
    return mean / std


def expected_max_sharpe(trials: int, variance_sr: float) -> float:
    """Expected maximum Sharpe under the null after ``trials`` attempts."""
    if trials <= 1 or variance_sr <= 0:
        return 0.0
    z1 = _norm_ppf(1.0 - 1.0 / trials)
    z2 = _norm_ppf(1.0 - 1.0 / (trials * math.e))
    expected_max_z = (1.0 - EULER_GAMMA) * z1 + EULER_GAMMA * z2
    return math.sqrt(variance_sr) * expected_max_z


def deflated_sharpe_ratio(
    returns: Sequence[float],
    trials: int = 1,
    trial_sharpes: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Bailey and Lopez de Prado (2014) Deflated Sharpe Ratio.

    ``returns`` is the per-period return series of the selected strategy.
    ``trials`` is the number of attempts. ``trial_sharpes`` is the optional
    list of per-period Sharpe ratios of all trials; when it is missing, the
    variance of the Sharpe estimator is used as a fallback.
    """
    values = [float(value) for value in returns]
    observations = len(values)
    attempts = max(1, int(trials))
    result: dict[str, Any] = {
        "dsr": None,
        "z": None,
        "sr": None,
        "sr_annual": None,
        "sr0": None,
        "variance_sr": None,
        "skew": None,
        "kurtosis": None,
        "observations": observations,
        "trials": attempts,
    }
    if observations < 2:
        return result
    mean, std, skew, kurtosis = _moments(values)
    if std <= 0:
        return result
    sr = mean / std
    denominator_sq = 1.0 - skew * sr + ((kurtosis - 1.0) / 4.0) * sr * sr
    if denominator_sq <= 0:
        return result
    estimator_variance = denominator_sq / (observations - 1)
    variance_sr = estimator_variance
    if trial_sharpes is not None:
        clean = [
            float(value)
            for value in trial_sharpes
            if value is not None and math.isfinite(float(value))
        ]
        if len(clean) >= 2:
            trial_variance = statistics.pvariance(clean)
            if trial_variance > 0:
                variance_sr = trial_variance
    if variance_sr <= 0:
        variance_sr = estimator_variance
    sr0 = expected_max_sharpe(attempts, variance_sr)
    z = (sr - sr0) * math.sqrt(observations - 1) / math.sqrt(denominator_sq)
    result.update(
        {
            "dsr": _norm_cdf(z),
            "z": z,
            "sr": sr,
            "sr_annual": sr * math.sqrt(TRADING_DAYS),
            "sr0": sr0,
            "variance_sr": variance_sr,
            "skew": skew,
            "kurtosis": kurtosis,
        }
    )
    return result


def minimum_backtest_length(
    trials: int,
    sharpe_annual: float | None,
) -> dict[str, Any]:
    """Bailey et al. (2014) MinBTL in years and trading sessions."""
    attempts = max(1, int(trials))
    result: dict[str, Any] = {
        "years": None,
        "sessions": None,
        "trials": attempts,
        "sharpe_annual": sharpe_annual,
    }
    if sharpe_annual is None or sharpe_annual <= 0:
        return result
    if attempts <= 1:
        result["years"] = 0.0
        result["sessions"] = 0
        return result
    z1 = _norm_ppf(1.0 - 1.0 / attempts)
    z2 = _norm_ppf(1.0 - 1.0 / (attempts * math.e))
    expected_max_z = (1.0 - EULER_GAMMA) * z1 + EULER_GAMMA * z2
    years = (expected_max_z / sharpe_annual) ** 2
    result["years"] = years
    result["sessions"] = int(math.ceil(years * TRADING_DAYS))
    return result


def t_statistic(returns: Sequence[float]) -> float | None:
    """t-statistic of the mean return (sample std, ddof=1)."""
    values = [float(value) for value in returns]
    count = len(values)
    if count < 2:
        return None
    mean = statistics.fmean(values)
    std = statistics.stdev(values)
    if std <= 0:
        return None
    return mean / (std / math.sqrt(count))


def harvey_liu_zhu(
    returns: Sequence[float],
    threshold: float = HLZ_THRESHOLD,
) -> dict[str, Any]:
    """Harvey-Liu-Zhu multiple-testing hurdle: t > 3.0."""
    value = t_statistic(returns)
    return {
        "t_stat": value,
        "threshold": threshold,
        "pass": value is not None and value > threshold,
        "observations": len(returns),
    }


def _sharpe_from_sums(count: int, total: float, total_sq: float) -> float:
    if count <= 0:
        return 0.0
    mean = total / count
    variance = total_sq / count - mean * mean
    if variance <= 0:
        return 0.0
    return mean / math.sqrt(variance)


def probability_of_backtest_overfitting(
    matrix: Sequence[Sequence[float]],
    blocks: int = DEFAULT_CSCV_BLOCKS,
) -> dict[str, Any]:
    """Bailey et al. (2016) PBO with combinatorially symmetric CV.

    ``matrix`` has one row per period and one column per strategy. The
    function splits the rows into an even number of contiguous blocks, tests
    every half/half split, and counts how often the in-sample winner lands in
    the bottom half out of sample.
    """
    rows = [[float(value) for value in row] for row in matrix]
    observations = len(rows)
    strategies = len(rows[0]) if rows else 0
    result: dict[str, Any] = {
        "pbo": None,
        "splits": 0,
        "blocks": 0,
        "strategies": strategies,
        "observations": observations,
        "overfit_splits": 0,
        "mean_logit": None,
        "median_logit": None,
        "reason": None,
    }
    if strategies < 2:
        result["reason"] = "need at least 2 strategies"
        return result
    if any(len(row) != strategies for row in rows):
        raise ValueError("all matrix rows must have the same length")
    if observations < 4:
        result["reason"] = "need at least 4 observations"
        return result

    max_blocks = min(int(blocks), observations)
    block_count = 0
    for candidate in range(max_blocks - (max_blocks % 2), 1, -2):
        if observations % candidate == 0:
            block_count = candidate
            break
    if block_count == 0:
        block_count = 2
        if observations % 2:
            rows = rows[:-1]
            observations -= 1
    block_size = observations // block_count

    sums = [[0.0] * strategies for _ in range(block_count)]
    sums_sq = [[0.0] * strategies for _ in range(block_count)]
    for block in range(block_count):
        start = block * block_size
        for row in rows[start:start + block_size]:
            for index, value in enumerate(row):
                sums[block][index] += value
                sums_sq[block][index] += value * value

    half = block_count // 2
    sample_count = half * block_size
    total_splits = 0
    overfit_splits = 0
    logits: list[float] = []
    for chosen in itertools.combinations(range(block_count), half):
        chosen_set = set(chosen)
        out_blocks = [block for block in range(block_count) if block not in chosen_set]
        in_sample: list[float] = []
        out_sample: list[float] = []
        for index in range(strategies):
            in_sum = sum(sums[block][index] for block in chosen)
            in_sq = sum(sums_sq[block][index] for block in chosen)
            out_sum = sum(sums[block][index] for block in out_blocks)
            out_sq = sum(sums_sq[block][index] for block in out_blocks)
            in_sample.append(_sharpe_from_sums(sample_count, in_sum, in_sq))
            out_sample.append(_sharpe_from_sums(sample_count, out_sum, out_sq))
        best = max(range(strategies), key=lambda index: (in_sample[index], -index))
        best_out = out_sample[best]
        rank = 1 + sum(1 for value in out_sample if value < best_out)
        omega = rank / (strategies + 1)
        logit = math.log(omega / (1.0 - omega))
        logits.append(logit)
        total_splits += 1
        if logit <= 0:
            overfit_splits += 1

    result.update(
        {
            "pbo": overfit_splits / total_splits if total_splits else None,
            "splits": total_splits,
            "blocks": block_count,
            "observations": observations,
            "overfit_splits": overfit_splits,
            "mean_logit": statistics.fmean(logits) if logits else None,
            "median_logit": statistics.median(logits) if logits else None,
        }
    )
    return result


def evaluate_research_gate(
    returns: Sequence[float],
    *,
    trials: int = 1,
    trial_sharpes: Sequence[float] | None = None,
    pbo: float | None = None,
    beats_random_entry: bool | None = None,
    sessions: int | None = None,
) -> dict[str, Any]:
    """Combine DSR, HLZ t-stat, MinBTL, PBO and the random-entry control."""
    dsr = deflated_sharpe_ratio(returns, trials, trial_sharpes)
    t_test = harvey_liu_zhu(returns)
    min_btl = minimum_backtest_length(trials, dsr["sr_annual"])
    actual_sessions = len(returns) if sessions is None else int(sessions)
    dsr_pass = dsr["dsr"] is not None and dsr["dsr"] >= DSR_THRESHOLD
    min_btl_pass = (
        min_btl["sessions"] is not None
        and actual_sessions >= min_btl["sessions"]
    )
    pbo_pass = pbo is None or pbo <= PBO_THRESHOLD
    random_pass = beats_random_entry is True
    passed = bool(
        dsr_pass
        and t_test["pass"]
        and min_btl_pass
        and pbo_pass
        and random_pass
    )
    return {
        "dsr": dsr["dsr"],
        "dsr_z": dsr["z"],
        "dsr_threshold": DSR_THRESHOLD,
        "dsr_pass": dsr_pass,
        "sharpe": dsr["sr"],
        "sharpe_annual": dsr["sr_annual"],
        "expected_max_sharpe": dsr["sr0"],
        "variance_sr": dsr["variance_sr"],
        "skew": dsr["skew"],
        "kurtosis": dsr["kurtosis"],
        "observations": dsr["observations"],
        "attempts": dsr["trials"],
        "t_stat": t_test["t_stat"],
        "hlz_threshold": t_test["threshold"],
        "hlz_pass": t_test["pass"],
        "min_btl_years": min_btl["years"],
        "min_btl_sessions": min_btl["sessions"],
        "min_btl_pass": min_btl_pass,
        "pbo": pbo,
        "pbo_threshold": PBO_THRESHOLD,
        "pbo_pass": pbo_pass,
        "beats_random_entry": beats_random_entry,
        "random_entry_pass": random_pass,
        "pass": passed,
    }
