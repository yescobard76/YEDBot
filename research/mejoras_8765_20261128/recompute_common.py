"""Utilidades comunes de las re-simulaciones read-only de mejoras 8765.

No carga configuración, DB ni holdout por sí mismo: sólo agrega los trades que
ya produjeron los scripts de recomputación. Mantiene las mismas tolerancias y
la misma convención de ventanas que los runners originales.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from _windows import WINDOWS
from server.stats import compute_stats

INITIAL = 25_000.0
IS_WINDOWS = frozenset({"W1", "W2", "W3", "W4"})
OOS_WINDOWS = frozenset({"W5", "W6"})


def metrics_from_result(result: dict[str, Any]) -> dict[str, Any]:
    """Métricas de una ventana en el formato publicado."""
    metrics = result["metrics"]
    return {
        "trades": int(metrics.get("trades") or 0),
        "net": round(float(metrics.get("net_profit") or 0.0), 2),
        "pf": metrics.get("profit_factor"),
        "dd": round(float(metrics.get("max_drawdown") or 0.0), 2),
    }


def stats_summary(stats: dict[str, Any]) -> dict[str, Any]:
    """Reduce `compute_stats` a las cuatro columnas que usa la tabla."""
    return {
        "trades": int(stats["trades"]),
        "net": round(float(stats["net_profit"]), 2),
        "pf": stats["profit_factor"],
        "dd": round(float(stats["max_drawdown"]), 2),
    }


def validate_net(label: str, metrics: dict[str, Any], trades: list[dict]) -> None:
    """Comprueba que el neto de las métricas coincide con los trades."""
    net = round(sum(float(t.get("pnl") or 0.0) for t in trades), 2)
    if abs(float(metrics["net"]) - net) > 0.05:
        raise RuntimeError(f"{label}: metrics {metrics['net']} != trades {net}")


def _sessions_for(all_sessions: list[date], keys: frozenset[str]) -> list[date]:
    ranges = [(start, end) for key, start, end, _days in WINDOWS if key in keys]
    return [
        day
        for day in all_sessions
        if any(start <= day.isoformat() <= end for start, end in ranges)
    ]


def aggregate_variant(
    ordered: list[dict[str, Any]], name: str, all_sessions: list[date]
) -> dict[str, Any]:
    """Concatena una variante y calcula agregado, IS, OOS y ventanas."""
    trades = [
        trade
        for block in ordered
        for trade in block["variants"][name]["trades"]
    ]
    trades.sort(key=lambda trade: int(trade["exit_ts"]))
    is_trades = [trade for trade in trades if trade["window"] in IS_WINDOWS]
    oos_trades = [trade for trade in trades if trade["window"] in OOS_WINDOWS]
    return {
        "aggregate": stats_summary(compute_stats(trades, INITIAL, sessions=all_sessions)),
        "is": stats_summary(
            compute_stats(
                is_trades,
                INITIAL,
                sessions=_sessions_for(all_sessions, IS_WINDOWS),
            )
        ),
        "oos": stats_summary(
            compute_stats(
                oos_trades,
                INITIAL,
                sessions=_sessions_for(all_sessions, OOS_WINDOWS),
            )
        ),
        "windows": {
            block["window"]: block["variants"][name]["metrics"]
            for block in ordered
        },
        "trades": trades,
    }


def compare_value(
    actual: Any,
    expected: Any,
    label: str,
    failures: list[str],
    *,
    tolerance: float = 0.01,
) -> None:
    """Compara un escalar; `None` sólo coincide con `None`."""
    if actual is None or expected is None:
        ok = actual == expected
    else:
        ok = abs(float(actual) - float(expected)) <= tolerance
    if not ok:
        failures.append(f"{label}: actual={actual!r} expected={expected!r}")


def compare_metrics(
    actual: dict[str, Any],
    expected: dict[str, Any],
    label: str,
    failures: list[str],
) -> None:
    """Compara trades exactos y net/PF/DD con tolerancia de un centavo."""
    for key in ("trades", "net", "pf", "dd"):
        tolerance = 0.0 if key == "trades" else 0.01
        compare_value(
            actual.get(key),
            expected.get(key),
            f"{label}.{key}",
            failures,
            tolerance=tolerance,
        )
