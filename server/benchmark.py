"""Buy-and-hold benchmark for the closed book.

Pure functions over the closed trades and the MNQ bars. Nothing here
estimates a future return.

Definitions, fixed before the data:

- The window starts at the first ``entry_ts`` of a valid close and ends at the
  last ``exit_ts``. A close is valid when its timestamps parse and
  ``entry_ts <= exit_ts``.
- The benchmark buys at the open of the first bar at or after the window start
  and sells at the close of the last bar at or before the window end. It pays
  no fees and no slippage.
- ``buy_hold_return_pct`` is ``(end_price / start_price - 1) * 100``.
  ``bot_return_pct`` is the sum of ``pnl`` over the measured closes divided by
  the initial capital, times 100. ``buy_hold_pnl`` is the same initial capital
  times the buy-and-hold return.
- ``buy_hold_max_drawdown_pct`` is the deepest fall of the bar closes from
  their running peak inside the window, starting from the buy price.
  ``bot_max_drawdown_pct`` is the deepest fall of the additive equity curve
  (initial capital plus the measured closes in order) from its running peak.
- The window is covered only when the first bar is at or before the window
  start and at least one bar closed inside the window. Otherwise ``available``
  is false and no number is invented.
- ``ready`` is false until ``MIN_BENCHMARK_SAMPLE`` measured closes.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from datetime import datetime, timezone
from typing import Any

MIN_BENCHMARK_SAMPLE = 10
DEFAULT_CAPITAL = 25_000.0

NOTE = (
    "Buy and hold buys at the open of the first trade bar and sells at the "
    "close of the last trade bar, with no fees and no slippage. The bot line "
    "is the net result of the closed trades over the same window."
)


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


def _round(value: float | None, places: int = 2) -> float | None:
    if value is None or math.isnan(value) or math.isinf(value):
        return None
    return round(value, places)


def _parse_ts(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            moment = datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    elif isinstance(value, str) and value.strip():
        text = value.strip()
        try:
            moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            try:
                moment = datetime.fromtimestamp(float(text), tz=timezone.utc)
            except (OverflowError, OSError, ValueError):
                return None
    else:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _id_key(row: dict[str, Any]) -> str:
    return str(row.get("id") or "")


def _as_dict(row: Any) -> dict[str, Any] | None:
    if isinstance(row, dict):
        return row
    if hasattr(row, "model_dump"):
        try:
            dumped = row.model_dump()
        except Exception:
            return None
        return dumped if isinstance(dumped, dict) else None
    return None


def _bar_values(item: Any) -> tuple[int, float, float] | None:
    """Return (ts, open, close) from a Bar object or a dict."""
    if isinstance(item, dict):
        ts = _finite(item.get("t", item.get("ts")))
        open_price = _finite(item.get("o", item.get("open")))
        close_price = _finite(item.get("c", item.get("close")))
    else:
        ts = _finite(getattr(item, "ts", None))
        open_price = _finite(getattr(item, "open", None))
        close_price = _finite(getattr(item, "close", None))
    if ts is None or open_price is None or close_price is None:
        return None
    if open_price <= 0 or close_price <= 0:
        return None
    return int(ts), open_price, close_price


def _normalize_bars(bars: Any) -> list[tuple[int, float, float]]:
    out: list[tuple[int, float, float]] = []
    if not isinstance(bars, (list, tuple)):
        return out
    for item in bars:
        values = _bar_values(item)
        if values is not None:
            out.append(values)
    out.sort(key=lambda row: row[0])
    return out


def _max_drawdown_pct(closes: list[float], start_peak: float) -> float:
    peak = start_peak
    worst = 0.0
    for close in closes:
        if close > peak:
            peak = close
        if peak > 0:
            drop = (peak - close) / peak * 100.0
            if drop > worst:
                worst = drop
    return worst


def _bot_drawdown_pct(pnls: list[float], capital: float) -> float:
    equity = capital
    peak = capital
    worst = 0.0
    for pnl in pnls:
        equity += pnl
        if equity > peak:
            peak = equity
        if peak > 0:
            drop = (peak - equity) / peak * 100.0
            if drop > worst:
                worst = drop
    return worst


def _empty_payload(
    *,
    reason: str,
    trades: int,
    measured: int,
    unmeasured: int,
    capital: float,
) -> dict[str, Any]:
    return {
        "available": False,
        "reason": reason,
        "trades": trades,
        "measured": measured,
        "unmeasured": unmeasured,
        "initial_capital": _round(capital),
        "ready": False,
        "window": None,
        "bot_pnl": None,
        "bot_return_pct": None,
        "buy_hold_pnl": None,
        "buy_hold_return_pct": None,
        "difference_pct": None,
        "outperformed": None,
        "bot_max_drawdown_pct": None,
        "buy_hold_max_drawdown_pct": None,
        "note": NOTE,
    }


def build_benchmark(
    rows: list[Any],
    bars: Any,
    *,
    initial_capital: float | None = None,
) -> dict[str, Any]:
    """The closed book against simply holding MNQ over the same window."""
    source = rows if isinstance(rows, list) else []
    capital = _finite(initial_capital)
    if capital is None or capital <= 0:
        capital = DEFAULT_CAPITAL

    valid_rows: list[dict[str, Any]] = []
    for raw in source:
        row = _as_dict(raw)
        if row is None:
            continue
        opened = _parse_ts(row.get("entry_ts"))
        closed = _parse_ts(row.get("exit_ts"))
        if opened is None or closed is None or opened > closed:
            continue
        valid_rows.append({"row": row, "opened": opened, "closed": closed})
    valid_rows.sort(
        key=lambda item: (
            item["closed"].isoformat(),
            _id_key(item["row"]),
        )
    )
    measured_rows = [
        item for item in valid_rows if _finite(item["row"].get("pnl")) is not None
    ]
    trades = len(source)
    measured = len(measured_rows)
    unmeasured = max(0, trades - measured)
    if not measured_rows:
        return _empty_payload(
            reason="no measured closed trades",
            trades=trades,
            measured=0,
            unmeasured=unmeasured,
            capital=capital,
        )

    pnls = [float(item["row"]["pnl"]) for item in measured_rows]
    net_total = sum(pnls)
    bot_return_pct = net_total / capital * 100.0
    bot_dd = _bot_drawdown_pct(pnls, capital)

    start_ts = min(item["opened"] for item in valid_rows)
    end_ts = max(item["closed"] for item in valid_rows)

    def unavailable(reason: str) -> dict[str, Any]:
        payload = _empty_payload(
            reason=reason,
            trades=trades,
            measured=measured,
            unmeasured=unmeasured,
            capital=capital,
        )
        payload["bot_pnl"] = _round(net_total)
        payload["bot_return_pct"] = _round(bot_return_pct)
        payload["bot_max_drawdown_pct"] = _round(bot_dd)
        return payload

    candles = _normalize_bars(bars)
    if not candles:
        return unavailable("no bars available")
    times = [row[0] for row in candles]
    start_epoch = int(start_ts.timestamp())
    end_epoch = int(end_ts.timestamp())
    if times[0] > start_epoch:
        return unavailable("bars do not cover the trade window")
    start_index = bisect_left(times, start_epoch)
    if start_index >= len(candles):
        return unavailable("bars do not cover the trade window")
    end_index = bisect_right(times, end_epoch) - 1
    if end_index < start_index:
        return unavailable("bars do not cover the trade window")

    used = candles[start_index : end_index + 1]
    start_price = used[0][1]
    end_price = used[-1][2]
    buy_hold_return_pct = (end_price / start_price - 1.0) * 100.0
    buy_hold_pnl = capital * buy_hold_return_pct / 100.0
    closes = [row[2] for row in used]
    buy_hold_dd = _max_drawdown_pct(closes, start_price)
    difference = bot_return_pct - buy_hold_return_pct

    return {
        "available": True,
        "reason": None,
        "trades": trades,
        "measured": measured,
        "unmeasured": unmeasured,
        "initial_capital": _round(capital),
        "ready": measured >= MIN_BENCHMARK_SAMPLE,
        "window": {
            "start_ts": start_ts.isoformat(),
            "end_ts": end_ts.isoformat(),
            "start_price": _round(start_price, 4),
            "end_price": _round(end_price, 4),
            "bars": len(used),
        },
        "bot_pnl": _round(net_total),
        "bot_return_pct": _round(bot_return_pct),
        "buy_hold_pnl": _round(buy_hold_pnl),
        "buy_hold_return_pct": _round(buy_hold_return_pct),
        "difference_pct": _round(difference),
        "outperformed": bool(difference > 0),
        "bot_max_drawdown_pct": _round(bot_dd),
        "buy_hold_max_drawdown_pct": _round(buy_hold_dd),
        "note": NOTE,
    }
