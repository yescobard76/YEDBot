"""Laboratorio: read-only slices, idea helpers and shared constants.

Nothing in this module changes the live config, the strategy, the engine or
the holdout. Slices read closed trades and optional 1m bars. Ideas live in
SQLite. The gate runs the existing research tooling on W1-W6 only.
"""

from __future__ import annotations

import bisect
import json
import math
import statistics
from pathlib import Path
from typing import Any, Mapping, Sequence

from .config import BASE_DIR
from .research_stats import t_statistic
from .timeutil import et_date, local_dt

MIN_SLICE_N = 20
SLICE_NOTE = "not enough data"

WEEKDAYS: tuple[tuple[str, str], ...] = (
    ("mon", "Mon"),
    ("tue", "Tue"),
    ("wed", "Wed"),
    ("thu", "Thu"),
    ("fri", "Fri"),
    ("sat", "Sat"),
    ("sun", "Sun"),
)
ATR_BUCKETS: tuple[tuple[str, str], ...] = (
    ("low", "ATR < 8 pts"),
    ("mid", "ATR 8-16 pts"),
    ("high", "ATR 16-28 pts"),
    ("very_high", "ATR >= 28 pts"),
    ("unknown", "ATR unknown"),
)
RSI_BUCKETS: tuple[tuple[str, str], ...] = (
    ("oversold", "RSI < 30"),
    ("low", "RSI 30-50"),
    ("high", "RSI 50-70"),
    ("overbought", "RSI >= 70"),
    ("unknown", "RSI unknown"),
)
TREND_BUCKETS: tuple[tuple[str, str], ...] = (
    ("up", "Up: price > EMA50 and VWAP"),
    ("down", "Down: price < EMA50 and VWAP"),
    ("chop", "Chop: mixed EMA50/VWAP"),
    ("unknown", "Trend unknown"),
)
SMT_BUCKETS: tuple[tuple[str, str], ...] = (
    ("confirmed", "SMT confirmed"),
    ("none", "No SMT"),
    ("disabled", "SMT disabled"),
    ("unknown", "SMT unknown"),
)
DIRECTION_BUCKETS: tuple[tuple[str, str], ...] = (
    ("long", "Long"),
    ("short", "Short"),
    ("unknown", "Unknown"),
)

TREND_FILTERS: tuple[str, ...] = (
    "ema20_1m",
    "ema50_1m",
    "ema200_1m",
    "ema20_5m",
    "ema50_5m",
    "ema200_5m",
    "ema20_15m",
    "ema50_15m",
    "ema200_15m",
    "vwap",
    "ema50_1m_vwap",
    "ema50_5m_vwap",
    "ema50_15m_vwap",
)

ALLOWED_PARAMETER_PATCHES: dict[str, dict[str, dict[str, Any]]] = {
    "strategy": {
        "or_retracement_pct": {"type": "float", "min": 0.10, "max": 0.49},
        "entry_reference": {
            "type": "choice",
            "choices": ["or_mid", "or_retracement", "breakout_level", "half_leg", "none"],
        },
        "entry_trigger": {"type": "choice", "choices": ["touch", "close"]},
        "tp_rr": {"type": "float", "min": 0.5, "max": 10.0},
        "setup_validity_minutes": {"type": "int", "min": 15, "max": 480},
        "retest_tolerance_ticks": {"type": "int", "min": 0, "max": 100},
        "retest_depth": {"type": "float", "min": 0.0, "max": 1.0},
        "require_recovery_close": {"type": "bool"},
        "use_smt": {"type": "bool"},
        "require_smt": {"type": "bool"},
        "confirm_tf": {"type": "choice", "choices": ["1m", "5m", "15m", "30m"]},
        "breakout_buffer_ticks": {"type": "int", "min": 0, "max": 80},
        "min_range_ticks": {"type": "int", "min": 0, "max": 400},
        "allow_reentry_after_false_breakout": {"type": "bool"},
    },
    "risk": {
        "risk_per_trade_pct": {"type": "float", "min": 0.1, "max": 10.0},
        "max_daily_loss_pct": {"type": "float", "min": 0.5, "max": 30.0},
        "max_daily_profit_pct": {"type": "float", "min": 0.0, "max": 100.0},
        "max_trades_per_day": {"type": "int", "min": 1, "max": 20},
        "max_contracts": {"type": "int", "min": 1, "max": 50},
        "max_sl_ticks": {"type": "int", "min": 10, "max": 1000},
        "trade_window_start": {"type": "time"},
        "trade_window_end": {"type": "time"},
        "entry_exclusion_start": {"type": "time_or_empty"},
        "entry_exclusion_end": {"type": "time_or_empty"},
        "size_at_fill": {"type": "bool"},
    },
    "smt": {
        "require_recovery": {"type": "bool"},
    },
}


def _finite(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def _parse_meta(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def _bar_tuple(bar: Any) -> tuple[int, float, float, float, float, float] | None:
    if isinstance(bar, Mapping):
        ts = bar.get("t", bar.get("ts"))
        open_ = bar.get("o", bar.get("open"))
        high = bar.get("h", bar.get("high"))
        low = bar.get("l", bar.get("low"))
        close = bar.get("c", bar.get("close"))
        volume = bar.get("v", bar.get("volume", 0.0))
    else:
        ts = getattr(bar, "ts", None)
        open_ = getattr(bar, "open", None)
        high = getattr(bar, "high", None)
        low = getattr(bar, "low", None)
        close = getattr(bar, "close", None)
        volume = getattr(bar, "volume", 0.0)
    o = _finite(open_)
    h = _finite(high)
    lo = _finite(low)
    c = _finite(close)
    if ts is None or o is None or h is None or lo is None or c is None:
        return None
    try:
        ts_int = int(ts)
    except (TypeError, ValueError):
        return None
    v = _finite(volume) or 0.0
    return ts_int, o, h, lo, c, v


def _normalise_bars(
    bars: Sequence[Any] | None,
) -> list[tuple[int, float, float, float, float, float]]:
    if not bars:
        return []
    by_ts: dict[int, tuple[int, float, float, float, float, float]] = {}
    for raw in bars:
        item = _bar_tuple(raw)
        if item is not None:
            by_ts[item[0]] = item
    return [by_ts[ts] for ts in sorted(by_ts)]


def _atr_series(
    bars: Sequence[tuple[int, float, float, float, float, float]],
    period: int = 14,
) -> list[float | None]:
    count = len(bars)
    out: list[float | None] = [None] * count
    if count < 2:
        return out
    trs: list[float] = []
    for index, (_ts, _o, high, low, _close, _v) in enumerate(bars):
        if index == 0:
            trs.append(high - low)
        else:
            prev_close = bars[index - 1][4]
            trs.append(max(high - low, abs(high - prev_close), abs(low - prev_close)))
    value: float | None = None
    for index in range(1, count):
        if index < period:
            out[index] = sum(trs[1:index + 1]) / index
        elif index == period:
            value = sum(trs[1:period + 1]) / period
            out[index] = value
        else:
            if value is None:
                value = sum(trs[1:period + 1]) / period
            value = (value * (period - 1) + trs[index]) / period
            out[index] = value
    return out


def _rsi_series(
    bars: Sequence[tuple[int, float, float, float, float, float]],
    period: int = 14,
) -> list[float | None]:
    count = len(bars)
    out: list[float | None] = [None] * count
    if count < period + 1:
        return out
    closes = [bar[4] for bar in bars]
    gains = [0.0] * count
    losses = [0.0] * count
    for index in range(1, count):
        change = closes[index] - closes[index - 1]
        if change > 0:
            gains[index] = change
        elif change < 0:
            losses[index] = -change
    avg_gain = sum(gains[1:period + 1]) / period
    avg_loss = sum(losses[1:period + 1]) / period
    for index in range(period, count):
        if index > period:
            avg_gain = (avg_gain * (period - 1) + gains[index]) / period
            avg_loss = (avg_loss * (period - 1) + losses[index]) / period
        if avg_loss == 0:
            out[index] = 100.0 if avg_gain > 0 else 50.0
        else:
            rs = avg_gain / avg_loss
            out[index] = 100.0 - 100.0 / (1.0 + rs)
    return out


def _ema_series(
    bars: Sequence[tuple[int, float, float, float, float, float]],
    period: int = 50,
) -> list[float | None]:
    count = len(bars)
    out: list[float | None] = [None] * count
    if count < period:
        return out
    closes = [bar[4] for bar in bars]
    alpha = 2.0 / (period + 1.0)
    seed = sum(closes[:period]) / period
    out[period - 1] = seed
    prev = seed
    for index in range(period, count):
        prev = alpha * closes[index] + (1.0 - alpha) * prev
        out[index] = prev
    return out


def _vwap_series(
    bars: Sequence[tuple[int, float, float, float, float, float]],
) -> list[float | None]:
    out: list[float | None] = [None] * len(bars)
    cum_pv = 0.0
    cum_v = 0.0
    current_day = None
    for index, (ts, _o, high, low, close, volume) in enumerate(bars):
        day = et_date(ts)
        if day != current_day:
            current_day = day
            cum_pv = 0.0
            cum_v = 0.0
        typical = (high + low + close) / 3.0
        vol = max(volume, 0.0)
        cum_pv += typical * vol
        cum_v += vol
        out[index] = cum_pv / cum_v if cum_v > 0 else close
    return out


def _atr_bucket(value: float | None) -> str:
    if value is None:
        return "unknown"
    if value < 8.0:
        return "low"
    if value < 16.0:
        return "mid"
    if value < 28.0:
        return "high"
    return "very_high"


def _rsi_bucket(value: float | None) -> str:
    if value is None:
        return "unknown"
    if value < 30.0:
        return "oversold"
    if value < 50.0:
        return "low"
    if value < 70.0:
        return "high"
    return "overbought"


def _trend_bucket(
    price: float | None,
    ema: float | None,
    vwap: float | None,
) -> str:
    if price is None or ema is None or vwap is None:
        return "unknown"
    if price > ema and price > vwap:
        return "up"
    if price < ema and price < vwap:
        return "down"
    return "chop"


def _smt_bucket(trade: Mapping[str, Any], meta: Mapping[str, Any]) -> str:
    label = str(meta.get("smt_label") or "").strip().lower()
    if label in {"confirmed", "none", "disabled"}:
        return label
    signal_type = str(trade.get("signal_type") or "")
    if "SMT" in signal_type:
        return "confirmed"
    if signal_type:
        return "none"
    return "unknown"


def _group_stats(trades: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    count = len(trades)
    rs = [float(trade.get("r_multiple") or 0.0) for trade in trades]
    pnls = [float(trade.get("pnl") or 0.0) for trade in trades]
    mean_r = round(statistics.fmean(rs), 2) if rs else None
    wins = sum(value for value in pnls if value > 0)
    losses = sum(-value for value in pnls if value < 0)
    profit_factor = round(wins / losses, 2) if losses > 0 else None
    t_value = t_statistic(rs)
    insufficient = count < MIN_SLICE_N
    return {
        "n": count,
        "mean_r": mean_r,
        "profit_factor": profit_factor,
        "t_stat": round(t_value, 2) if t_value is not None else None,
        "insufficient": insufficient,
        "note": SLICE_NOTE if insufficient else "",
    }


def _build_dimension(
    keys: Sequence[str],
    labels: Mapping[str, str],
    rows: Sequence[tuple[str, Mapping[str, Any]]],
    *,
    sort_by_n: bool = False,
) -> list[dict[str, Any]]:
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for key, trade in rows:
        grouped.setdefault(key, []).append(trade)
    order = list(keys)
    extra = sorted(key for key in grouped if key not in order)
    ordered_keys = [key for key in order if key in grouped] + extra
    if sort_by_n:
        ordered_keys.sort(key=lambda key: (-len(grouped[key]), key))
    out: list[dict[str, Any]] = []
    for key in ordered_keys:
        stats = _group_stats(grouped[key])
        out.append({"key": key, "label": labels.get(key, key), **stats})
    return out


def build_slices(
    trades: Sequence[Mapping[str, Any]] | None,
    bars: Sequence[Any] | None = None,
) -> dict[str, Any]:
    """Group closed trades by weekday, hour, ATR, RSI, trend, SMT, side and exit."""
    source = [trade for trade in (trades or []) if isinstance(trade, Mapping)]
    normalised_bars = _normalise_bars(bars)
    atr_values = _atr_series(normalised_bars) if normalised_bars else []
    rsi_values = _rsi_series(normalised_bars) if normalised_bars else []
    ema_values = _ema_series(normalised_bars) if normalised_bars else []
    vwap_values = _vwap_series(normalised_bars) if normalised_bars else []
    bar_ts = [bar[0] for bar in normalised_bars]
    rows: list[dict[str, Any]] = []
    for trade in source:
        meta = _parse_meta(trade.get("meta"))
        entry_ts = int(trade.get("entry_ts") or 0)
        dt = local_dt(entry_ts) if entry_ts else None
        weekday = WEEKDAYS[dt.weekday()][0] if dt else "unknown"
        hour = f"{dt.hour:02d}" if dt else "unknown"
        price = _finite(trade.get("entry_price"))
        atr_value = _finite(meta.get("atr"))
        rsi_value = _finite(meta.get("rsi"))
        ema_value = _finite(meta.get("ema"))
        vwap_value = _finite(meta.get("vwap"))
        if normalised_bars:
            index = bisect.bisect_right(bar_ts, entry_ts - 60) - 1
            if index >= 0:
                if atr_values[index] is not None:
                    atr_value = atr_values[index]
                if rsi_values[index] is not None:
                    rsi_value = rsi_values[index]
                if ema_values[index] is not None:
                    ema_value = ema_values[index]
                if vwap_values[index] is not None:
                    vwap_value = vwap_values[index]
                if price is None:
                    price = normalised_bars[index][4]
        trend = _trend_bucket(price, ema_value, vwap_value)
        if trend == "unknown":
            meta_trend = str(meta.get("trend") or "").strip().lower()
            if meta_trend in {"up", "down", "chop"}:
                trend = meta_trend
        rows.append(
            {
                "trade": trade,
                "weekday": weekday,
                "hour": hour,
                "atr": _atr_bucket(atr_value),
                "rsi": _rsi_bucket(rsi_value),
                "trend": trend,
                "smt": _smt_bucket(trade, meta),
                "direction": str(trade.get("direction") or "unknown").strip().lower() or "unknown",
                "exit_reason": str(trade.get("exit_reason") or "unknown").strip() or "unknown",
            }
        )
    weekday_labels = dict(WEEKDAYS)
    hour_keys = sorted({row["hour"] for row in rows})
    hour_labels = {key: f"{key}:00" if key != "unknown" else "Unknown" for key in hour_keys}
    exit_keys = sorted({row["exit_reason"] for row in rows})
    exit_labels = {key: key for key in exit_keys}
    slices = {
        "weekday": _build_dimension(
            [key for key, _ in WEEKDAYS],
            weekday_labels,
            [(row["weekday"], row["trade"]) for row in rows],
        ),
        "hour": _build_dimension(
            hour_keys,
            hour_labels,
            [(row["hour"], row["trade"]) for row in rows],
        ),
        "atr": _build_dimension(
            [key for key, _ in ATR_BUCKETS],
            dict(ATR_BUCKETS),
            [(row["atr"], row["trade"]) for row in rows],
        ),
        "rsi": _build_dimension(
            [key for key, _ in RSI_BUCKETS],
            dict(RSI_BUCKETS),
            [(row["rsi"], row["trade"]) for row in rows],
        ),
        "trend": _build_dimension(
            [key for key, _ in TREND_BUCKETS],
            dict(TREND_BUCKETS),
            [(row["trend"], row["trade"]) for row in rows],
        ),
        "smt": _build_dimension(
            [key for key, _ in SMT_BUCKETS],
            dict(SMT_BUCKETS),
            [(row["smt"], row["trade"]) for row in rows],
        ),
        "direction": _build_dimension(
            [key for key, _ in DIRECTION_BUCKETS],
            dict(DIRECTION_BUCKETS),
            [(row["direction"], row["trade"]) for row in rows],
        ),
        "exit_reason": _build_dimension(
            exit_keys,
            exit_labels,
            [(row["exit_reason"], row["trade"]) for row in rows],
            sort_by_n=True,
        ),
    }
    return {
        "trades": len(source),
        "min_n": MIN_SLICE_N,
        "note": f"Groups with n < {MIN_SLICE_N} show '{SLICE_NOTE}'.",
        "bars_used": bool(normalised_bars),
        "slices": slices,
    }


def trusted_slices(slices: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Only slice groups with at least MIN_SLICE_N trades."""
    out: list[dict[str, Any]] = []
    raw = slices.get("slices")
    if not isinstance(raw, Mapping):
        return out
    for dimension, groups in raw.items():
        if not isinstance(groups, Sequence):
            continue
        for group in groups:
            if not isinstance(group, Mapping):
                continue
            count = int(group.get("n") or 0)
            group_key = str(group.get("key") or "")
            if group.get("insufficient") or count < MIN_SLICE_N or group_key == "unknown":
                continue
            out.append(
                {
                    "dimension": str(dimension),
                    "group": group_key,
                    "label": str(group.get("label") or group.get("key") or ""),
                    "n": count,
                    "mean_r": group.get("mean_r"),
                    "profit_factor": group.get("profit_factor"),
                    "t_stat": group.get("t_stat"),
                }
            )
    return out


def insufficient_groups(slices: Mapping[str, Any]) -> int:
    raw = slices.get("slices")
    if not isinstance(raw, Mapping):
        return 0
    count = 0
    for groups in raw.values():
        if not isinstance(groups, Sequence):
            continue
        for group in groups:
            if isinstance(group, Mapping) and group.get("insufficient"):
                count += 1
    return count


def current_config(root: Path | None = None) -> dict[str, Any]:
    """Read-only view of the live config values that the lab may propose."""
    path = Path(root or BASE_DIR) / "profiles" / "live_8765" / "config.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = {}
    out: dict[str, Any] = {}
    for section, params in ALLOWED_PARAMETER_PATCHES.items():
        raw_section = data.get(section) if isinstance(data, dict) else None
        values = raw_section if isinstance(raw_section, dict) else {}
        out[section] = {key: values.get(key) for key in params}
    return out


def change_key(change: Any) -> str:
    try:
        return json.dumps(change, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError):
        return ""
