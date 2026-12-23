"""Random-entry control benchmark.

For each real trade, enter in the same session and direction with the same
stop and target distance, but at a random minute. The control uses the same
execution engine, costs and session close rule as the real backtest.
"""

from __future__ import annotations

import random
from datetime import date
from typing import Any, Literal, Sequence, cast

from .config import Settings
from .execution import ExecutionEngine
from .models import Bar, Signal
from .stats import compute_stats
from .timeutil import et_date, et_hm, et_minutes, hm_to_minutes

RANDOM_ENTRY_SEED = 20250102


def _valid_entry_indices(settings: Settings, bars: list[Bar]) -> list[int]:
    """Bar indices whose open can be used as a random entry fill."""
    if len(bars) < 2:
        return []
    start_minute = hm_to_minutes(settings.orb.end)
    end_minute = hm_to_minutes(settings.risk.trade_window_end)
    excluded: tuple[int, int] | None = None
    risk = settings.risk
    if risk.entry_exclusion_start and risk.entry_exclusion_end:
        excluded = (
            hm_to_minutes(risk.entry_exclusion_start),
            hm_to_minutes(risk.entry_exclusion_end),
        )
    indices: list[int] = []
    for index in range(1, len(bars)):
        minute = et_minutes(bars[index].ts, settings.orb.timezone)
        if minute < start_minute or minute > end_minute:
            continue
        if excluded is not None and excluded[0] <= minute < excluded[1]:
            continue
        indices.append(index)
    return indices


def run_random_entry_control(
    settings: Settings,
    sessions: Sequence[tuple[date, dict[str, list[Bar]]]],
    trades: Sequence[dict[str, Any]],
    *,
    seed: int = RANDOM_ENTRY_SEED,
) -> dict[str, Any]:
    """Build one random-entry trade for each real trade and compute its stats."""
    control_settings = settings.model_copy(deep=True)
    control_settings.risk.size_at_fill = False
    control_settings.execution.simulate_partial_fills = False
    by_day = {day: data for day, data in sessions}
    control_trades: list[dict[str, Any]] = []
    skipped = 0
    ordered = sorted(
        trades,
        key=lambda trade: (int(trade["entry_ts"]), str(trade.get("id") or "")),
    )
    for index, trade in enumerate(ordered):
        day = et_date(int(trade["entry_ts"]))
        data = by_day.get(day)
        if data is None:
            skipped += 1
            continue
        bars = [bar for bar in data.get("MNQ", []) if et_date(bar.ts) == day]
        valid = _valid_entry_indices(control_settings, bars)
        if not valid:
            skipped += 1
            continue
        rng = random.Random(f"{seed}:{day.isoformat()}:{index}")
        entry_index = rng.choice(valid)
        entry_bar = bars[entry_index]
        direction = cast(Literal["long", "short"], str(trade["direction"]))
        entry_price = float(entry_bar.open)
        stop_distance = abs(float(trade["entry_price"]) - float(trade["stop"]))
        target_distance = abs(float(trade["target"]) - float(trade["entry_price"]))
        if stop_distance <= 0 or target_distance <= 0:
            skipped += 1
            continue
        tick = control_settings.execution.tick_size
        slip = (
            min(
                control_settings.execution.slippage_ticks,
                control_settings.execution.max_slippage_ticks,
            )
            * tick
        )
        fill_price = entry_price + slip if direction == "long" else entry_price - slip
        fill_price = round(fill_price / tick) * tick
        if direction == "long":
            stop = fill_price - stop_distance
            target = fill_price + target_distance
        else:
            stop = fill_price + stop_distance
            target = fill_price - target_distance
        signal = Signal(
            id=f"random-{trade.get('id', index)}-{entry_index}",
            ts=entry_bar.ts,
            direction=direction,
            entry_price=entry_price,
            stop=round(stop, 2),
            target=round(target, 2),
            qty=int(trade["qty"]),
            risk_amount=float(trade.get("risk_amount") or 0.0),
            signal_type="RANDOM_CONTROL",
            entry_reason="random entry control",
            reference_level=entry_price,
            breakout_level=entry_price,
            meta={
                "control_for": trade.get("id"),
                "control_entry_ts": entry_bar.ts,
                "control_entry_index": entry_index,
            },
        )
        execution = ExecutionEngine(
            control_settings,
            emit=lambda *args, **kwargs: None,
            mode="backtest",
        )
        execution.arm(signal)
        for bar in bars[entry_index:]:
            execution.on_bar(bar)
            if (
                control_settings.risk.close_at_session_end
                and execution.position
                and et_hm(bar.ts, control_settings.orb.timezone)
                >= control_settings.risk.session_close_time
            ):
                execution.close(bar.close, bar.ts + 60, "session_close")
        if execution.position:
            execution.close(bars[-1].close, bars[-1].ts + 60, "session_close")
        for closed in execution.closed_trades:
            record = closed.as_dict()
            record["meta"] = {
                **record.get("meta", {}),
                "control_for": trade.get("id"),
            }
            control_trades.append(record)
    stats = compute_stats(
        control_trades,
        control_settings.risk.initial_capital,
        sessions=[day for day, _ in sessions],
    )
    return {
        "seed": seed,
        "skipped": skipped,
        "trades": control_trades,
        "stats": stats,
    }
