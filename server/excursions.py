"""Exit quality: how far each closed trade went for and against you.

Pure functions over the closed trades. The engine already saves ``mfe_r``
(maximum favorable excursion in R) and ``mae_r`` (maximum adverse excursion in
R, negative when the trade went against you) on every close, so nothing here
reads candles or estimates a future return.

Definitions, fixed before the data:

- A close is measured when ``r_multiple``, ``mfe_r`` and ``mae_r`` are finite.
  A close without them is counted in ``unmeasured`` and skipped.
- ``capture`` is ``realized_r / mfe_r`` when ``mfe_r > 0``; ``giveback_r`` is
  ``mfe_r - realized_r``. A missing number stays ``null``.
- ``pct_went_negative`` is the share of winning trades whose ``mae_r`` was
  below zero (the trade was underwater at some point).
- ``stopped`` are the closes with ``exit_reason == "stop_loss"``;
  ``pct_mfe_above_half_r`` is the share of those that were at least +0.5R in
  profit at some point before the stop.
- ``left_on_table_r`` is the sum of the winners' giveback in R.
"""

from __future__ import annotations

import math
from typing import Any

MIN_EXCURSION_SAMPLE = 10
DEFAULT_ROWS = 200
MAX_ROWS = 500

NOTE = (
    "MFE and MAE come from the engine's saved excursion of each trade in R. "
    "Capture is realized R divided by MFE; giveback is MFE minus realized R."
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


def _round(value: float | None, places: int = 3) -> float | None:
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


def _ordered(rows: list[Any]) -> list[dict[str, Any]]:
    data = [row for row in (_as_dict(raw) for raw in rows) if row is not None]
    return sorted(data, key=lambda row: (str(row.get("exit_ts") or ""), _id_key(row)))


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _group(rows: list[dict[str, Any]]) -> dict[str, Any]:
    realized = [row["realized_r"] for row in rows if row["realized_r"] is not None]
    mfe = [row["mfe_r"] for row in rows if row["mfe_r"] is not None]
    mae = [row["mae_r"] for row in rows if row["mae_r"] is not None]
    return {
        "count": len(rows),
        "avg_mfe_r": _round(_mean(mfe)),
        "avg_mae_r": _round(_mean(mae)),
        "avg_realized_r": _round(_mean(realized)),
    }


def build_exit_quality(rows: list[Any], *, limit: int = DEFAULT_ROWS) -> dict[str, Any]:
    """MFE and MAE per closed trade plus the averages that answer exit questions."""
    source = rows if isinstance(rows, list) else []
    cap = max(
        1,
        min(
            MAX_ROWS,
            int(limit)
            if isinstance(limit, int) and not isinstance(limit, bool)
            else DEFAULT_ROWS,
        ),
    )

    listed: list[dict[str, Any]] = []
    measured_rows: list[dict[str, Any]] = []
    unmeasured = 0
    for trade in _ordered(source):
        realized = _finite(trade.get("r_multiple"))
        mfe = _finite(trade.get("mfe_r"))
        mae = _finite(trade.get("mae_r"))
        base = {
            "id": trade.get("id"),
            "direction": str(trade.get("direction") or ""),
            "exit_reason": str(trade.get("exit_reason") or "").strip().lower(),
            "realized_r": realized,
            "mfe_r": mfe,
            "mae_r": mae,
            "capture": None,
            "giveback_r": None,
        }
        if realized is None or mfe is None or mae is None:
            unmeasured += 1
            listed.append(base)
            continue
        capture = realized / mfe if mfe > 0 else None
        giveback = mfe - realized
        base.update({"capture": capture, "giveback_r": giveback})
        measured_rows.append(base)
        listed.append(base)

    winners = [row for row in measured_rows if row["realized_r"] > 0]
    losers = [row for row in measured_rows if row["realized_r"] < 0]
    stopped = [row for row in measured_rows if row["exit_reason"] == "stop_loss"]

    winner_group = _group(winners)
    winner_giveback = [
        row["giveback_r"] for row in winners if row["giveback_r"] is not None
    ]
    winner_capture = [row["capture"] for row in winners if row["capture"] is not None]
    winner_mae = [row["mae_r"] for row in winners if row["mae_r"] is not None]
    winner_group["avg_giveback_r"] = _round(_mean(winner_giveback))
    capture_mean = _mean(winner_capture)
    winner_group["avg_capture_pct"] = _round(
        capture_mean * 100.0 if capture_mean is not None else None, 1
    )
    winner_group["pct_went_negative"] = _round(
        (sum(1 for value in winner_mae if value < 0) / len(winner_mae) * 100.0)
        if winner_mae
        else None,
        1,
    )

    stopped_mfe = [row["mfe_r"] for row in stopped if row["mfe_r"] is not None]
    stopped_group = _group(stopped)
    stopped_group["pct_mfe_above_half_r"] = _round(
        (sum(1 for value in stopped_mfe if value >= 0.5) / len(stopped_mfe) * 100.0)
        if stopped_mfe
        else None,
        1,
    )

    left_on_table = sum(winner_giveback) if winner_giveback else None
    available = bool(measured_rows)
    if not available:
        reason = "no measured closed trades"
    else:
        reason = None

    display = list(reversed(listed))
    rows_out = [
        {
            "id": row["id"],
            "direction": row["direction"],
            "exit_reason": row["exit_reason"],
            "realized_r": _round(row["realized_r"]),
            "mfe_r": _round(row["mfe_r"]),
            "mae_r": _round(row["mae_r"]),
            "capture": _round(row["capture"], 4),
            "giveback_r": _round(row["giveback_r"]),
        }
        for row in display[:cap]
    ]

    return {
        "trades": len(source),
        "measured": len(measured_rows),
        "unmeasured": unmeasured,
        "available": available,
        "reason": reason,
        "ready": len(measured_rows) >= MIN_EXCURSION_SAMPLE,
        "avg_mfe_r": _round(
            _mean([row["mfe_r"] for row in measured_rows if row["mfe_r"] is not None])
        ),
        "avg_mae_r": _round(
            _mean([row["mae_r"] for row in measured_rows if row["mae_r"] is not None])
        ),
        "avg_realized_r": _round(
            _mean([row["realized_r"] for row in measured_rows])
        ),
        "winners": winner_group,
        "losers": _group(losers),
        "stopped": stopped_group,
        "left_on_table_r": _round(left_on_table),
        "rows": rows_out,
        "rows_total": len(listed),
        "rows_truncated": len(listed) > cap,
        "note": NOTE,
    }
