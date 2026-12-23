"""Monte Carlo drawdown for trade sequences in R.

Block bootstrap over sessions (20-session blocks) estimates the chance of
hitting the max loss before the profit target and the expected max drawdown.
Pure standard library: no database, no config, no engine imports.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any, Sequence

from .timeutil import et_date_str

DEFAULT_BLOCK_SESSIONS = 20
DEFAULT_SIMULATIONS = 2000
DEFAULT_HORIZON_SESSIONS = 60
DEFAULT_SEED = 20261223


@dataclass(frozen=True)
class MonteCarloResult:
    simulations: int
    horizon_sessions: int
    block_sessions: int
    risk_per_trade: float
    max_loss: float
    profit_target: float
    p_max_loss: float
    p_target: float
    p_neither: float
    expected_max_drawdown: float
    expected_max_drawdown_r: float
    p95_max_drawdown: float
    worst_max_drawdown: float
    expected_final_pnl: float
    mean_trades: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "simulations": self.simulations,
            "horizon_sessions": self.horizon_sessions,
            "block_sessions": self.block_sessions,
            "risk_per_trade": self.risk_per_trade,
            "max_loss": self.max_loss,
            "profit_target": self.profit_target,
            "p_max_loss": self.p_max_loss,
            "p_target": self.p_target,
            "p_neither": self.p_neither,
            "expected_max_drawdown": self.expected_max_drawdown,
            "expected_max_drawdown_r": self.expected_max_drawdown_r,
            "p95_max_drawdown": self.p95_max_drawdown,
            "worst_max_drawdown": self.worst_max_drawdown,
            "expected_final_pnl": self.expected_final_pnl,
            "mean_trades": self.mean_trades,
        }


def session_r_series(
    trades: Sequence[dict[str, Any]], tz: str = "America/New_York"
) -> list[list[float]]:
    """Group closed trades by exit session and return R multiples per session."""
    ordered = sorted(trades, key=lambda t: int(t["exit_ts"]))
    sessions: dict[str, list[float]] = {}
    for trade in ordered:
        day = et_date_str(int(trade["exit_ts"]), tz)
        sessions.setdefault(day, []).append(float(trade.get("r_multiple") or 0.0))
    return [sessions[day] for day in sorted(sessions)]


def make_blocks(
    sessions: Sequence[Sequence[float]], block_sessions: int = DEFAULT_BLOCK_SESSIONS
) -> list[list[list[float]]]:
    """Split sessions into consecutive blocks of block_sessions sessions."""
    if block_sessions < 1:
        raise ValueError("block_sessions must be >= 1")
    data = [list(session) for session in sessions]
    if not data:
        return []
    if len(data) <= block_sessions:
        return [data]
    return [
        data[index:index + block_sessions]
        for index in range(0, len(data), block_sessions)
    ]


def _sample_path(
    rng: random.Random,
    blocks: Sequence[Sequence[Sequence[float]]],
    horizon_sessions: int,
) -> list[float]:
    path: list[float] = []
    sessions = 0
    while sessions < horizon_sessions:
        block = blocks[rng.randrange(len(blocks))]
        for session in block:
            if sessions >= horizon_sessions:
                break
            path.extend(session)
            sessions += 1
    return path


def simulate(
    sessions: Sequence[Sequence[float]],
    *,
    risk_per_trade: float,
    max_loss: float,
    profit_target: float,
    simulations: int = DEFAULT_SIMULATIONS,
    horizon_sessions: int = DEFAULT_HORIZON_SESSIONS,
    block_sessions: int = DEFAULT_BLOCK_SESSIONS,
    seed: int = DEFAULT_SEED,
    trailing: bool = False,
) -> MonteCarloResult:
    """Simulate random session-block paths and measure barrier hits.

    Each trade adds r_multiple * risk_per_trade to equity. A path stops when
    equity touches -max_loss (loss first, worst case) or profit_target.
    With trailing=True the loss floor follows the equity peak.
    """
    if not sessions:
        raise ValueError("sessions must not be empty")
    if risk_per_trade <= 0:
        raise ValueError("risk_per_trade must be > 0")
    if max_loss <= 0:
        raise ValueError("max_loss must be > 0")
    if profit_target <= 0:
        raise ValueError("profit_target must be > 0")
    if simulations < 1:
        raise ValueError("simulations must be >= 1")
    if horizon_sessions < 1:
        raise ValueError("horizon_sessions must be >= 1")
    blocks = make_blocks(sessions, block_sessions)
    if not blocks:
        raise ValueError("sessions must not be empty")

    rng = random.Random(seed)
    hits_loss = 0
    hits_target = 0
    drawdowns: list[float] = []
    final_pnls: list[float] = []
    trade_counts: list[int] = []

    for _ in range(simulations):
        path = _sample_path(rng, blocks, horizon_sessions)
        equity = 0.0
        peak = 0.0
        max_dd = 0.0
        floor = -max_loss
        hit_loss = False
        hit_target = False
        used = 0
        for r_multiple in path:
            used += 1
            equity += r_multiple * risk_per_trade
            if equity > peak:
                peak = equity
            if trailing:
                trailing_floor = peak - max_loss
                if trailing_floor > floor:
                    floor = trailing_floor
            drawdown = peak - equity
            if drawdown > max_dd:
                max_dd = drawdown
            if equity <= floor:
                hit_loss = True
                break
            if equity >= profit_target:
                hit_target = True
                break
        if hit_loss:
            hits_loss += 1
        elif hit_target:
            hits_target += 1
        drawdowns.append(max_dd)
        final_pnls.append(equity)
        trade_counts.append(used)

    ordered_dd = sorted(drawdowns)
    p95_index = max(0, min(len(ordered_dd) - 1, math.ceil(0.95 * len(ordered_dd)) - 1))
    expected_dd = sum(drawdowns) / simulations
    return MonteCarloResult(
        simulations=simulations,
        horizon_sessions=horizon_sessions,
        block_sessions=block_sessions,
        risk_per_trade=round(risk_per_trade, 2),
        max_loss=round(max_loss, 2),
        profit_target=round(profit_target, 2),
        p_max_loss=round(hits_loss / simulations, 4),
        p_target=round(hits_target / simulations, 4),
        p_neither=round((simulations - hits_loss - hits_target) / simulations, 4),
        expected_max_drawdown=round(expected_dd, 2),
        expected_max_drawdown_r=round(expected_dd / risk_per_trade, 2),
        p95_max_drawdown=round(ordered_dd[p95_index], 2),
        worst_max_drawdown=round(ordered_dd[-1], 2),
        expected_final_pnl=round(sum(final_pnls) / simulations, 2),
        mean_trades=round(sum(trade_counts) / simulations, 1),
    )


def size_for_max_loss_probability(
    sessions: Sequence[Sequence[float]],
    *,
    account_size: float,
    max_loss: float,
    profit_target: float,
    target_prob: float = 0.05,
    min_risk_pct: float = 0.05,
    max_risk_pct: float = 5.0,
    simulations: int = DEFAULT_SIMULATIONS,
    horizon_sessions: int = DEFAULT_HORIZON_SESSIONS,
    block_sessions: int = DEFAULT_BLOCK_SESSIONS,
    seed: int = DEFAULT_SEED,
    trailing: bool = False,
) -> dict[str, Any]:
    """Largest risk per trade whose P(hit max loss first) <= target_prob."""
    if account_size <= 0:
        raise ValueError("account_size must be > 0")
    if not 0 < target_prob < 1:
        raise ValueError("target_prob must be between 0 and 1")
    if min_risk_pct <= 0 or max_risk_pct < min_risk_pct:
        raise ValueError("risk pct bounds are invalid")

    def run(risk: float) -> MonteCarloResult:
        return simulate(
            sessions,
            risk_per_trade=risk,
            max_loss=max_loss,
            profit_target=profit_target,
            simulations=simulations,
            horizon_sessions=horizon_sessions,
            block_sessions=block_sessions,
            seed=seed,
            trailing=trailing,
        )

    low = account_size * min_risk_pct / 100
    high = account_size * max_risk_pct / 100
    low_result = run(low)
    if low_result.p_max_loss > target_prob:
        return {
            "risk_per_trade": round(low, 2),
            "risk_pct": round(min_risk_pct, 3),
            "target_prob": target_prob,
            "feasible": False,
            "p_max_loss": low_result.p_max_loss,
            "result": low_result.as_dict(),
        }
    high_result = run(high)
    if high_result.p_max_loss <= target_prob:
        return {
            "risk_per_trade": round(high, 2),
            "risk_pct": round(max_risk_pct, 3),
            "target_prob": target_prob,
            "feasible": True,
            "p_max_loss": high_result.p_max_loss,
            "result": high_result.as_dict(),
        }
    best_risk = low
    best_result = low_result
    for _ in range(12):
        mid = (low + high) / 2
        result = run(mid)
        if result.p_max_loss <= target_prob:
            low = mid
            best_risk = mid
            best_result = result
        else:
            high = mid
    return {
        "risk_per_trade": round(best_risk, 2),
        "risk_pct": round(best_risk / account_size * 100, 3),
        "target_prob": target_prob,
        "feasible": True,
        "p_max_loss": best_result.p_max_loss,
        "result": best_result.as_dict(),
    }
