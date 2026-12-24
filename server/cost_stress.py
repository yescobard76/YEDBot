"""Cost stress over the closed book.

Pure functions over the closed trades, read in close order (``exit_ts``, then
``id``).

Definitions, fixed before the data:

- A close is measured when ``pnl`` and ``fees`` are finite and ``fees >= 0``.
  A close with no finite result is counted in ``unmeasured`` and skipped.
- ``net_before_fees`` is ``sum(pnl + fees)``: the result the book would have
  with zero fees, with prices unchanged.
- A fee scenario multiplies the saved ``fees`` of every close by ``multiple``:
  ``net = pnl - fees * (multiple - 1)``. The profit factor is recomputed from
  those net results.
- ``break_even_fee_multiple`` is the multiple where the total net is zero:
  ``net_before_fees / fees_total``. It is ``null`` when there are no fees or
  when the book already loses money before fees.
- A slippage scenario adds ``bps_per_side`` basis points on the entry
  notional and on the exit notional of every close with valid ``qty``,
  ``entry_price`` and ``exit_price``. The notional is ``qty * point_value *
  (entry_price + exit_price)``. Closes without a known contract value are
  counted in ``slippage_skipped``.
- ``ready`` is false until ``MIN_COST_SAMPLE`` measured closes.
"""

from __future__ import annotations

import math
from typing import Any

MIN_COST_SAMPLE = 10
FEE_SCENARIOS = (1.0, 1.5, 2.0, 3.0)
SLIPPAGE_SCENARIOS_BPS = (1.0, 5.0, 10.0)
DEFAULT_CAPITAL = 25_000.0
DEFAULT_POINT_VALUE = 2.0

NOTE = (
    "Scales the fees saved on each trade and adds basis points on the entry and "
    "exit notional. It does not change the prices, the strategy or the closed "
    "results."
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


def _profit_factor(values: list[float]) -> float | None:
    wins = sum(value for value in values if value > 0)
    losses = sum(-value for value in values if value < 0)
    if losses > 0:
        return wins / losses
    return None


def _counts(values: list[float]) -> tuple[int, int]:
    return (
        sum(1 for value in values if value > 0),
        sum(1 for value in values if value < 0),
    )


def _notional(row: dict[str, Any], point_value: float) -> float | None:
    qty = _finite(row.get("qty"))
    entry = _finite(row.get("entry_price"))
    exit_price = _finite(row.get("exit_price"))
    if qty is None or entry is None or exit_price is None:
        return None
    if qty <= 0 or entry <= 0 or exit_price <= 0:
        return None
    value_per_price = qty * point_value if point_value > 0 else None
    if value_per_price is None:
        direction = str(row.get("direction") or "").strip().lower()
        gross = _finite(row.get("gross_pnl"))
        if direction in ("long", "short") and gross is not None:
            move = (exit_price - entry) if direction == "long" else (entry - exit_price)
            if abs(move) > 1e-12:
                derived = gross / move
                if derived > 0 and math.isfinite(derived):
                    value_per_price = derived
    if value_per_price is None or value_per_price <= 0:
        return None
    total = value_per_price * (entry + exit_price)
    return total if math.isfinite(total) and total > 0 else None


def build_cost_stress(
    rows: list[Any],
    *,
    initial_capital: float | None = None,
    point_value: float = DEFAULT_POINT_VALUE,
) -> dict[str, Any]:
    """The closed book under higher fees and extra slippage."""
    source = rows if isinstance(rows, list) else []
    capital = _finite(initial_capital)
    if capital is None or capital <= 0:
        capital = DEFAULT_CAPITAL
    multiplier = _finite(point_value)
    if multiplier is None or multiplier <= 0:
        multiplier = DEFAULT_POINT_VALUE

    measured: list[tuple[float, float]] = []
    notionals: list[float | None] = []
    unmeasured = 0
    ordered: list[dict[str, Any]] = []
    for raw in source:
        row = _as_dict(raw)
        if row is None:
            unmeasured += 1
            continue
        ordered.append(row)
    ordered.sort(key=lambda row: (str(row.get("exit_ts") or ""), _id_key(row)))
    for row in ordered:
        pnl = _finite(row.get("pnl"))
        fees = _finite(row.get("fees"))
        if pnl is None or fees is None or fees < 0:
            unmeasured += 1
            continue
        measured.append((pnl, fees))
        notionals.append(_notional(row, multiplier))

    net_total = sum(pnl for pnl, _fees in measured)
    fees_total = sum(fees for _pnl, fees in measured)
    net_before_fees = net_total + fees_total
    slippage_skipped = sum(1 for value in notionals if value is None)

    scenarios: list[dict[str, Any]] = []
    for fee_multiple in FEE_SCENARIOS:
        values = [pnl - fees * (fee_multiple - 1.0) for pnl, fees in measured]
        net = sum(values)
        wins, losses = _counts(values)
        scenarios.append(
            {
                "multiple": fee_multiple,
                "net": _round(net),
                "delta": _round(net - net_total),
                "net_pct": _round(net / capital * 100.0),
                "profit_factor": _round(_profit_factor(values)),
                "wins": wins,
                "losses": losses,
                "measured": len(values),
            }
        )

    slippage_scenarios: list[dict[str, Any]] = []
    for bps in SLIPPAGE_SCENARIOS_BPS:
        values = []
        extra_cost = 0.0
        for (pnl, _fees), notional in zip(measured, notionals, strict=True):
            if notional is None:
                values.append(pnl)
                continue
            cost = notional * bps / 10_000.0
            extra_cost += cost
            values.append(pnl - cost)
        net = sum(values)
        wins, losses = _counts(values)
        slippage_scenarios.append(
            {
                "bps_per_side": bps,
                "extra_cost": _round(extra_cost),
                "net": _round(net),
                "delta": _round(net - net_total),
                "net_pct": _round(net / capital * 100.0),
                "profit_factor": _round(_profit_factor(values)),
                "wins": wins,
                "losses": losses,
                "measured": len(values),
                "skipped": slippage_skipped,
            }
        )

    profitable_before_fees = net_before_fees > 0
    break_even = (
        net_before_fees / fees_total
        if profitable_before_fees and fees_total > 0
        else None
    )
    return {
        "trades": len(source),
        "measured": len(measured),
        "unmeasured": unmeasured,
        "initial_capital": _round(capital),
        "net_total": _round(net_total),
        "net_total_pct": _round(net_total / capital * 100.0),
        "fees_total": _round(fees_total),
        "net_before_fees": _round(net_before_fees),
        "fees_per_trade": _round(fees_total / len(measured)) if measured else None,
        "fees_share_of_gross_pct": _round(
            fees_total / net_before_fees * 100.0, 1
        )
        if profitable_before_fees and fees_total > 0
        else None,
        "break_even_fee_multiple": _round(break_even),
        "profitable_before_fees": profitable_before_fees,
        "scenarios": scenarios,
        "slippage_scenarios": slippage_scenarios,
        "slippage_skipped": slippage_skipped,
        "ready": len(measured) >= MIN_COST_SAMPLE,
        "note": NOTE,
    }
