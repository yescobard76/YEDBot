"""Reconciliacion trade a trade y auditoria de riesgo de la config viva del 8765.

Solo lectura. Lee:
- el ledger comun `raw_resultados_comparacion.json` (variantes original, viva_8c,
  viva_signal_price) ya calculado;
- la DB paper del 8765 en `mode=ro`;
- la config viva, el lock del protocolo y su materializacion.

No escribe la config, no abre la API, no ejecuta backtests y no toca el proceso.

Uso:
    python scripts/audit_reconciliacion_riesgo_comunes_20261205.py
    python scripts/audit_reconciliacion_riesgo_comunes_20261205.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import statistics as stats
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = ROOT / "reports" / "reconciliacion_riesgo_comunes_20261205"
LEDGER = ROOT / "reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_comparacion.json"
LIVE = ROOT / "profiles/live_8765/config.json"
DB = ROOT / "profiles/live_8765/yedbot.db"
LOCK = ROOT / "docs/protocolo_backtest.lock.json"
ORIGINAL_CANON = ROOT / "reports/comparacion_viva_vs_original_raw_20261204/original_canonica_raw.json"
X2 = ROOT / "reports/autoloop/live_vs_original_final_20261126.json"
OUT_JSON = OUT / "RECONCILIACION_RIESGO_COMUNES.json"

INITIAL_CAPITAL = 25_000.0
TICK = 0.25
TICK_VALUE = 0.5
POINT_VALUE = 2.0
FEE_PER_CONTRACT = 2 * 0.62  # comision por lado, ida y vuelta
MAX_LOSS_300_8 = 300 * TICK_VALUE * 8
DAILY_LOSS_LIMIT = 0.03 * INITIAL_CAPITAL

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def r2(value: float) -> float:
    return round(float(value), 2)


def r3(value: float) -> float:
    return round(float(value), 3)


def r4(value: float) -> float:
    return round(float(value), 4)


def sgn(trade: dict[str, Any]) -> int:
    return 1 if trade["direction"] == "long" else -1


def points(trade: dict[str, Any]) -> float:
    return (trade["exit_price"] - trade["entry_price"]) * sgn(trade)


def fee(qty: int) -> float:
    return FEE_PER_CONTRACT * qty


def pnl(qty: int, entry: float, exit_: float, direction: int) -> float:
    return (exit_ - entry) * POINT_VALUE * qty * direction - fee(qty)


def config_canonical(payload: dict[str, Any]) -> str:
    from server.config import Settings
    from server.experiments import config_sha256

    return config_sha256(Settings.model_validate(payload))


def flatten(payload: Any, prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    if isinstance(payload, dict):
        for key, value in payload.items():
            out.update(flatten(value, f"{prefix}.{key}" if prefix else key))
    else:
        out[prefix] = payload
    return out


def load_db() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    con = sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        con.execute("PRAGMA query_only=ON")
        columns = [row[1] for row in con.execute("PRAGMA table_info(trades)")]
        trades = [dict(zip(columns, row)) for row in con.execute("SELECT * FROM trades")]
        equity = [
            {"ts": ts, "equity": value}
            for ts, value in con.execute("SELECT ts, equity FROM equity ORDER BY ts")
        ]
        kv = {
            key: json.loads(value)
            for key, value in con.execute("SELECT key, value FROM kv").fetchall()
        }
    finally:
        con.close()
    return trades, {"equity": equity, "kv": kv}


def max_drawdown(curve: list[float]) -> dict[str, Any]:
    peak = curve[0]
    worst = 0.0
    info: dict[str, Any] = {"peak": curve[0], "trough": curve[0]}
    for value in curve:
        peak = max(peak, value)
        drop = peak - value
        if drop > worst:
            worst = drop
            info = {"peak": peak, "trough": value}
    info["dd"] = worst
    return info


def fill_gap(ledger: dict[str, Any]) -> dict[str, Any]:
    variants = ledger["variants"]
    nxt = {t["signal_id"]: t for t in variants["viva_8c"]["trades"]}
    sp = {t["signal_id"]: t for t in variants["viva_signal_price"]["trades"]}
    assert set(nxt) == set(sp), "los dos brazos deben tener las mismas senales"

    rows = []
    price_effect = 0.0
    sizing_effect = 0.0
    for sid in sorted(nxt):
        a, b = nxt[sid], sp[sid]
        assert a["direction"] == b["direction"] and a["exit_ts"] == b["exit_ts"]
        direction = sgn(a)
        q_sp, q_next = b["qty"], a["qty"]
        price = 2 * q_sp * (a["entry_price"] - b["entry_price"]) * direction
        sizing = (
            2 * (a["exit_price"] - a["entry_price"]) * direction * (q_sp - q_next)
            - FEE_PER_CONTRACT * (q_sp - q_next)
        )
        delta = b["pnl"] - a["pnl"]
        price_effect += price
        sizing_effect += sizing
        rows.append(
            {
                "signal_id": sid,
                "window": a["window"],
                "direction": a["direction"],
                "qty_signal_price": q_sp,
                "qty_next_open": q_next,
                "entry_signal_price": b["entry_price"],
                "entry_next_open": a["entry_price"],
                "exit_price": a["exit_price"],
                "delta_pnl": r2(delta),
                "price_effect": r2(price),
                "sizing_effect": r2(sizing),
                "residual": r2(delta - price - sizing),
            }
        )

    residual = sum(row["residual"] for row in rows)
    net_sp = sum(t["pnl"] for t in sp.values())
    net_next = sum(t["pnl"] for t in nxt.values())
    adverse_ticks = [
        ((nxt[sid]["entry_price"] - sp[sid]["entry_price"]) * sgn(nxt[sid])) / TICK
        for sid in nxt
    ]
    top = sorted(rows, key=lambda row: -abs(row["price_effect"]))[:8]
    qty_changed = [row for row in rows if row["qty_signal_price"] != row["qty_next_open"]]
    return {
        "net_signal_price": r2(net_sp),
        "net_next_open": r2(net_next),
        "gap": r2(net_sp - net_next),
        "price_effect": r2(price_effect),
        "sizing_effect": r2(sizing_effect),
        "residual": r2(residual),
        "price_share_pct": r2(100 * price_effect / (net_sp - net_next)),
        "sizing_share_pct": r2(100 * sizing_effect / (net_sp - net_next)),
        "qty_changed_trades": len(qty_changed),
        "qty_changed": qty_changed,
        "entry_slippage_ticks": {
            "mean": r2(stats.mean(adverse_ticks)),
            "median": r2(stats.median(adverse_ticks)),
            "p90": r2(sorted(adverse_ticks)[int(0.9 * len(adverse_ticks))]),
            "max_adverse": r2(max(adverse_ticks)),
            "min_favourable": r2(min(adverse_ticks)),
            "adverse_count": sum(1 for value in adverse_ticks if value > 0),
            "n": len(adverse_ticks),
        },
        "top_price_effects": top,
        "per_trade": rows,
    }


def db_vs_signal_price(
    ledger: dict[str, Any], db_trades: list[dict[str, Any]]
) -> dict[str, Any]:
    sp = {t["signal_id"]: t for t in ledger["variants"]["viva_signal_price"]["trades"]}
    db = {t["signal_id"]: t for t in db_trades}
    assert set(db) == set(sp), "DB y harness signal_price deben emparejar 1:1"

    rows = []
    execution_effect = 0.0
    sizing_effect = 0.0
    tick_diffs = []
    for sid in sorted(db):
        d, s = db[sid], sp[sid]
        assert d["direction"] == s["direction"]
        direction = sgn(s)
        p_db = (d["exit_price"] - d["entry_price"]) * direction
        p_sp = (s["exit_price"] - s["entry_price"]) * direction
        execution = 2 * s["qty"] * (p_db - p_sp)
        sizing = 2 * p_db * (d["qty"] - s["qty"]) - FEE_PER_CONTRACT * (d["qty"] - s["qty"])
        delta = d["pnl"] - s["pnl"]
        execution_effect += execution
        sizing_effect += sizing
        if abs(p_db - p_sp) > 1e-9:
            tick_diffs.append(
                {
                    "signal_id": sid,
                    "points": r4(p_db - p_sp),
                    "ticks": r4((p_db - p_sp) / TICK),
                    "qty_db": d["qty"],
                    "qty_harness": s["qty"],
                    "exit_reason": d["exit_reason"],
                }
            )
        rows.append(
            {
                "signal_id": sid,
                "qty_db": d["qty"],
                "qty_harness": s["qty"],
                "points_db": r4(p_db),
                "points_harness": r4(p_sp),
                "delta_pnl": r2(delta),
                "execution_effect": r2(execution),
                "sizing_effect": r2(sizing),
                "residual": r2(delta - execution - sizing),
            }
        )

    return {
        "db_trades": len(db),
        "harness_trades": len(sp),
        "matched": len(rows),
        "net_db": r2(sum(t["pnl"] for t in db.values())),
        "net_harness": r2(sum(t["pnl"] for t in sp.values())),
        "delta": r2(sum(t["pnl"] for t in db.values()) - sum(t["pnl"] for t in sp.values())),
        "execution_effect": r2(execution_effect),
        "sizing_effect": r2(sizing_effect),
        "residual": r2(sum(row["residual"] for row in rows)),
        "contracts_db": sum(t["qty"] for t in db.values()),
        "contracts_harness": sum(t["qty"] for t in sp.values()),
        "fees_db": r2(sum(t["fees"] for t in db.values())),
        "fees_harness": r2(sum(t["fees"] for t in sp.values())),
        "exact_points": len(rows) - len(tick_diffs),
        "tick_diffs": tick_diffs,
        "per_trade": rows,
    }


def classify_exit(live_exit: str, orig_exit: str, effect: float) -> str:
    if abs(effect) < 0.005:
        return "sin_salida"
    pair = (live_exit, orig_exit)
    if pair == ("stop_loss", "stop_loss"):
        return "stop"
    if pair == ("take_profit", "take_profit"):
        return "objetivo"
    if "stop_loss" in pair and "take_profit" in pair:
        return "stop_vs_objetivo"
    if "session_close" in pair:
        return "cierre_tiempo"
    return "otro"


def common_signals(ledger: dict[str, Any]) -> dict[str, Any]:
    variants = ledger["variants"]
    nxt = {t["signal_id"]: t for t in variants["viva_8c"]["trades"]}
    orig = {t["signal_id"]: t for t in variants["original"]["trades"]}
    common = sorted(set(nxt) & set(orig))

    buckets: dict[str, float] = defaultdict(float)
    counts: Counter[str] = Counter()
    rows = []
    for sid in common:
        a, b = nxt[sid], orig[sid]
        assert a["direction"] == b["direction"]
        direction = sgn(a)
        q_l, q_o = a["qty"], b["qty"]
        entry = 2 * q_o * (b["entry_price"] - a["entry_price"]) * direction
        sizing = (
            2 * (b["exit_price"] - a["entry_price"]) * direction * (q_l - q_o)
            - FEE_PER_CONTRACT * (q_l - q_o)
        )
        exit_effect = 2 * q_l * (a["exit_price"] - b["exit_price"]) * direction
        delta = a["pnl"] - b["pnl"]
        bucket = classify_exit(a["exit_reason"], b["exit_reason"], exit_effect)
        buckets[bucket] += exit_effect
        buckets["entrada"] += entry
        buckets["sizing"] += sizing
        counts[bucket] += 1
        rows.append(
            {
                "signal_id": sid,
                "window": a["window"],
                "direction": a["direction"],
                "qty_live": q_l,
                "qty_original": q_o,
                "entry_live": a["entry_price"],
                "entry_original": b["entry_price"],
                "entry_diff_ticks": r2(
                    (b["entry_price"] - a["entry_price"]) * direction / TICK
                ),
                "exit_live": a["exit_price"],
                "exit_original": b["exit_price"],
                "exit_live_reason": a["exit_reason"],
                "exit_original_reason": b["exit_reason"],
                "delta_pnl": r2(delta),
                "entry_effect": r2(entry),
                "sizing_effect": r2(sizing),
                "exit_effect": r2(exit_effect),
                "exit_bucket": bucket,
                "residual": r2(delta - entry - sizing - exit_effect),
            }
        )

    live_net = sum(t["pnl"] for t in nxt.values() if t["signal_id"] in set(common))
    orig_net = sum(t["pnl"] for t in orig.values() if t["signal_id"] in set(common))
    by_window: dict[str, dict[str, Any]] = {}
    for row in rows:
        item = by_window.setdefault(
            row["window"], {"trades": 0, "live": 0.0, "original": 0.0, "delta": 0.0}
        )
        item["trades"] += 1
        item["live"] += nxt[row["signal_id"]]["pnl"]
        item["original"] += orig[row["signal_id"]]["pnl"]
        item["delta"] += row["delta_pnl"]
    for item in by_window.values():
        for key in ("live", "original", "delta"):
            item[key] = r2(item[key])

    entry_ticks = [row["entry_diff_ticks"] for row in rows]
    return {
        "common": len(common),
        "live_net": r2(live_net),
        "original_net": r2(orig_net),
        "delta": r2(live_net - orig_net),
        "entry_ticks": {
            "mean": r2(stats.mean(entry_ticks)),
            "median": r2(stats.median(entry_ticks)),
            "live_worse_count": sum(1 for value in entry_ticks if value < 0),
            "n": len(entry_ticks),
        },
        "buckets": {key: r2(value) for key, value in buckets.items()},
        "bucket_counts": dict(counts),
        "bucket_check": r2(sum(buckets.values())),
        "residual": r2(sum(row["residual"] for row in rows)),
        "by_window": by_window,
        "worst": sorted(rows, key=lambda row: row["delta_pnl"])[:8],
        "best": sorted(rows, key=lambda row: -row["delta_pnl"])[:5],
        "per_trade": rows,
    }


def risk_audit(
    ledger: dict[str, Any], db_trades: list[dict[str, Any]], db_extra: dict[str, Any]
) -> dict[str, Any]:
    nxt = ledger["variants"]["viva_8c"]["trades"]
    db = {t["signal_id"]: t for t in db_trades}

    # DB: equity antes de cada trade, reconstruida desde el capital inicial.
    ordered = sorted(db.values(), key=lambda t: t["entry_ts"])
    equity_before = {}
    running = INITIAL_CAPITAL
    for trade in ordered:
        equity_before[trade["signal_id"]] = running
        running += trade["pnl"]
    db_risk = [
        trade["risk_amount"] / equity_before[trade["signal_id"]] * 100 for trade in ordered
    ]
    equity_curve = [INITIAL_CAPITAL] + [row["equity"] for row in db_extra["equity"]]
    db_dd = max_drawdown(equity_curve)

    # Harness next_open: sizing sobre capital inicial fijo.
    next_risk = [t["risk_amount"] / INITIAL_CAPITAL * 100 for t in nxt]
    planned_ratio = [
        t["risk_amount"] / t["meta"]["planned_risk_amount"]
        for t in nxt
        if t["meta"].get("planned_risk_amount")
    ]
    next_curve = [INITIAL_CAPITAL]
    for trade in sorted(nxt, key=lambda t: t["exit_ts"]):
        next_curve.append(next_curve[-1] + trade["pnl"])
    next_dd = max_drawdown(next_curve)

    def dist(values: list[float], thresholds: list[float]) -> dict[str, Any]:
        return {
            "n": len(values),
            "mean": r3(stats.mean(values)),
            "median": r3(stats.median(values)),
            "min": r3(min(values)),
            "max": r3(max(values)),
            "p90": r3(sorted(values)[int(0.9 * len(values))]),
            "p95": r3(sorted(values)[int(0.95 * len(values))]),
            **{f"count_gt_{int(th * 100)}pct": sum(1 for v in values if v > th) for th in thresholds},
        }

    def r3(value: float) -> float:
        return round(float(value), 3)

    qty_db = Counter(t["qty"] for t in db.values())
    qty_next = Counter(t["qty"] for t in nxt)
    qty_orig = Counter(t["qty"] for t in ledger["variants"]["original"]["trades"])

    x2 = load(X2)
    return {
        "capital": INITIAL_CAPITAL,
        "risk_target_pct": 1.0,
        "risk_target_usd": 0.01 * INITIAL_CAPITAL,
        "theoretical": {
            "max_loss_300_ticks_x8": r2(MAX_LOSS_300_8),
            "pct_of_capital": r2(100 * MAX_LOSS_300_8 / INITIAL_CAPITAL),
            "daily_loss_limit_usd": r2(DAILY_LOSS_LIMIT),
            "single_max_loss_exceeds_daily_limit": MAX_LOSS_300_8 > DAILY_LOSS_LIMIT,
            "excess_usd": r2(MAX_LOSS_300_8 - DAILY_LOSS_LIMIT),
        },
        "db_native_signal_price": {
            "trades": len(db),
            "qty_distribution": dict(sorted(qty_db.items())),
            "contracts": sum(t["qty"] for t in db.values()),
            "risk_pct": dist(db_risk, [1.0, 1.5, 2.0]),
            "max_risk_usd": r2(max(t["risk_amount"] for t in db.values())),
            "max_loss_usd": r2(min(t["pnl"] for t in db.values())),
            "max_mae_usd": r2(min(t["mae_usd"] for t in db.values())),
            "max_open_drawdown_usd": r2(max(t["open_drawdown"] for t in db.values())),
            "gap_stop_trades": sum(
                1 for t in db.values() if json.loads(t["meta"]).get("gap_stop")
            ),
            "gap_target_trades": sum(
                1 for t in db.values() if json.loads(t["meta"]).get("gap_target")
            ),
            "drawdown": {key: r2(value) for key, value in db_dd.items()},
            "over_1pct_trades": sum(1 for value in db_risk if value > 1.0001),
            "under_075pct_trades": sum(1 for value in db_risk if value < 0.75),
        },
        "harness_next_open": {
            "trades": len(nxt),
            "qty_distribution": dict(sorted(qty_next.items())),
            "contracts": sum(t["qty"] for t in nxt),
            "risk_pct": dist(next_risk, [1.0, 1.5, 2.0]),
            "realized_vs_planned": {
                "mean": r3(stats.mean(planned_ratio)),
                "median": r3(stats.median(planned_ratio)),
                "p90": r3(sorted(planned_ratio)[int(0.9 * len(planned_ratio))]),
                "max": r3(max(planned_ratio)),
                "count_gt_1_1": sum(1 for value in planned_ratio if value > 1.1),
                "count_gt_1_25": sum(1 for value in planned_ratio if value > 1.25),
                "count_gt_1_5": sum(1 for value in planned_ratio if value > 1.5),
            },
            "max_risk_usd": r2(max(t["risk_amount"] for t in nxt)),
            "max_loss_usd": r2(min(t["pnl"] for t in nxt)),
            "max_mae_usd": r2(min(t["mae_usd"] for t in nxt)),
            "max_open_drawdown_usd": r2(max(t["open_drawdown"] for t in nxt)),
            "drawdown_1x": {key: r2(value) for key, value in next_dd.items()},
        },
        "original": {
            "qty_distribution": dict(sorted(qty_orig.items())),
            "trades": len(ledger["variants"]["original"]["trades"]),
        },
        "drawdown_2x": {
            "net": x2["aggregate_2x"]["live_next_open"]["net"],
            "dd": x2["aggregate_2x"]["live_next_open"]["dd"],
            "pct_of_capital": r2(
                100 * x2["aggregate_2x"]["live_next_open"]["dd"] / INITIAL_CAPITAL
            ),
            "source": rel(X2),
            "source_sha256": sha256(X2),
            "exceeds_2000": x2["aggregate_2x"]["live_next_open"]["dd"] > 2000,
        },
    }


def _scenario(
    trades: list[dict[str, Any]],
    sp: dict[str, dict[str, Any]],
    qfun,
    filt=None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    rows = []
    for trade in trades:
        if filt is not None and not filt(trade):
            continue
        qty = qfun(trade)
        value = pnl(qty, trade["entry_price"], trade["exit_price"], sgn(trade))
        rows.append((trade, qty, value))

    net = sum(value for _, _, value in rows)
    curve = [INITIAL_CAPITAL]
    for _, _, value in sorted(rows, key=lambda item: item[0]["exit_ts"]):
        curve.append(curve[-1] + value)
    dd = max_drawdown(curve)["dd"]
    by_window = {
        window: sum(value for trade, _, value in rows if trade["window"] == window)
        for window in ("W1", "W2", "W3", "W4", "W5", "W6")
    }
    risks = [
        abs(trade["entry_price"] - trade["stop"]) / TICK * TICK_VALUE * qty
        / INITIAL_CAPITAL
        * 100
        for trade, qty, _ in rows
    ]
    payload = {
        "n": len(rows),
        "net": r2(net),
        "dd": r2(dd),
        "oos": r2(by_window["W5"] + by_window["W6"]),
        "ex_w4": r2(net - by_window["W4"]),
        "w4_share_pct": r2(100 * by_window["W4"] / net) if net else None,
        "by_window": {key: r2(value) for key, value in by_window.items()},
        "max_risk_pct": r3(max(risks)) if risks else None,
        "over_1pct": sum(1 for value in risks if value > 1.0001),
        "max_loss_usd": r2(min(value for _, _, value in rows)),
        "qty_total": sum(qty for _, qty, _ in rows),
        "qty_distribution": {
            str(key): value for key, value in sorted(Counter(q for _, q, _ in rows).items())
        },
    }
    if extra:
        payload.update(extra)
    return payload


def counterfactuals(ledger: dict[str, Any]) -> dict[str, Any]:
    trades = ledger["variants"]["viva_8c"]["trades"]
    sp = {t["signal_id"]: t for t in ledger["variants"]["viva_signal_price"]["trades"]}

    def size_at_fill(trade: dict[str, Any]) -> int:
        ticks = abs(trade["entry_price"] - trade["stop"]) / TICK
        return max(1, min(8, int(250 / (ticks * TICK_VALUE)))) if ticks else 1

    def stop_or(trade: dict[str, Any], threshold: float) -> bool:
        meta = trade["meta"]
        span = (meta["orb_high"] - meta["orb_low"]) / TICK
        ratio = meta["stop_ticks"] / span if span else 0.0
        return ratio >= threshold

    def slip_guard(limit: float):
        return lambda trade: (
            (trade["entry_price"] - sp[trade["signal_id"]]["entry_price"])
            * sgn(trade)
            / TICK
            <= limit
        )

    base = _scenario(trades, sp, lambda trade: trade["qty"])

    def with_delta(payload: dict[str, Any]) -> dict[str, Any]:
        payload["delta_net"] = r2(payload["net"] - base["net"])
        payload["delta_dd"] = r2(payload["dd"] - base["dd"])
        return payload

    slip_thresholds = []
    for limit in (4, 8, 12, 16, 24, 32, 48):
        item = with_delta(
            _scenario(
                trades,
                sp,
                lambda trade: trade["qty"],
                slip_guard(limit),
                {"threshold_ticks": limit},
            )
        )
        slip_thresholds.append(item)

    stop_thresholds = []
    for threshold in (0.20, 0.25, 0.30):
        item = with_delta(
            _scenario(
                trades,
                sp,
                lambda trade: trade["qty"],
                lambda trade, th=threshold: stop_or(trade, th),
                {"threshold_ratio": threshold},
            )
        )
        stop_thresholds.append(item)

    size = with_delta(_scenario(trades, sp, size_at_fill))
    cap_five = with_delta(_scenario(trades, sp, lambda trade: min(trade["qty"], 5)))
    config_only = with_delta(
        _scenario(
            trades,
            sp,
            lambda trade: min(trade["qty"], 5),
            lambda trade: stop_or(trade, 0.25),
        )
    )
    size_plus_stop = with_delta(
        _scenario(trades, sp, size_at_fill, lambda trade: stop_or(trade, 0.25))
    )
    full_package = with_delta(
        _scenario(
            trades,
            sp,
            lambda trade: min(size_at_fill(trade), 5),
            lambda trade: stop_or(trade, 0.25),
        )
    )

    return {
        "method": (
            "Recomposicion aritmetica sobre los 72 trades ya simulados con next_open: "
            "solo cambia qty y seleccion; no se re-simulan precios, stops, targets ni el "
            "camino. No es un backtest y no captura re-entradas ni cambios de seleccion "
            "fuera de los trades existentes."
        ),
        "base": base,
        "entry_slip_guard": {
            "thresholds": slip_thresholds,
            "selected": next(item for item in slip_thresholds if item["threshold_ticks"] == 8),
        },
        "min_stop_or": {
            "thresholds": stop_thresholds,
            "selected": next(item for item in stop_thresholds if item["threshold_ratio"] == 0.25),
        },
        "size_at_fill": size,
        "cap_five": cap_five,
        "combined": {
            "config_only": config_only,
            "size_plus_stop": size_plus_stop,
            "full_package": full_package,
        },
        "limits": [
            "La seleccion se limita a los trades existentes; no modela re-entradas ni slots liberados.",
            "El umbral 8 ticks y el 0,25 se eligen sobre la misma muestra: sobreajuste in-sample.",
            "No cambia el feed ni el coste; el 2x no se recalcula.",
            "El sizing al fill usa el stop existente; no reajusta el stop ni el target.",
        ],
    }


def provenance(db_extra: dict[str, Any]) -> dict[str, Any]:
    live_payload = load(LIVE)
    lock_payload = load(LOCK)
    head_raw = subprocess.run(
        ["git", "show", "HEAD:profiles/live_8765/config.json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    head_payload = json.loads(head_raw)

    live_flat = flatten(live_payload)
    head_flat = flatten(head_payload)
    live_vs_head = [
        {"path": key, "head": head_flat.get(key, "<ausente>"), "live": live_flat.get(key, "<ausente>")}
        for key in sorted(set(live_flat) | set(head_flat))
        if live_flat.get(key) != head_flat.get(key)
    ]

    kv = db_extra["kv"].get("experiment.paper", {})
    return {
        "live": {
            "path": rel(LIVE),
            "sha256": sha256(LIVE),
            "canonical_sha256": config_canonical(live_payload),
            "mtime": datetime.fromtimestamp(LIVE.stat().st_mtime, timezone.utc).isoformat(),
            "tracked_in_git": True,
            "head_sha256": hashlib.sha256(head_raw.encode("utf-8")).hexdigest(),
            "head_canonical_sha256": config_canonical(head_payload),
        },
        "lock": {
            "path": rel(LOCK),
            "sha256": sha256(LOCK),
            "canonical_sha256": config_canonical(lock_payload["settings"]),
            "frozen_at": lock_payload.get("frozen_at"),
            "protocol_version": lock_payload.get("protocol_version"),
            "status": lock_payload.get("status"),
        },
        "materialization": {
            "path": rel(ORIGINAL_CANON),
            "sha256": sha256(ORIGINAL_CANON),
            "canonical_sha256": config_canonical(load(ORIGINAL_CANON)),
        },
        "db_experiment": {
            "config_sha256": kv.get("config_sha256"),
            "code_sha256": kv.get("code_sha256"),
            "dataset_id": kv.get("dataset_id"),
            "series_id": kv.get("series_id"),
            "sessions": kv.get("sessions"),
            "matches_live_canonical": kv.get("config_sha256")
            == config_canonical(live_payload),
            "matches_lock_canonical": kv.get("config_sha256")
            == config_canonical(lock_payload["settings"]),
        },
        "live_vs_head": {
            "differences": len(live_vs_head),
            "keys": live_vs_head,
            "live_is_committed": sha256(LIVE) == hashlib.sha256(head_raw.encode("utf-8")).hexdigest(),
        },
        "lock_vs_materialization_canonical_equal": config_canonical(lock_payload["settings"])
        == config_canonical(load(ORIGINAL_CANON)),
        "live_vs_lock_canonical_equal": config_canonical(live_payload)
        == config_canonical(lock_payload["settings"]),
    }


def build() -> dict[str, Any]:
    ledger = load(LEDGER)
    db_trades, db_extra = load_db()
    gap = fill_gap(ledger)
    recon = db_vs_signal_price(ledger, db_trades)
    commons = common_signals(ledger)
    risk = risk_audit(ledger, db_trades, db_extra)
    cf = counterfactuals(ledger)
    prov = provenance(db_extra)

    checks = {
        "ledger_72_72_38": (
            len(ledger["variants"]["viva_8c"]["trades"]) == 72
            and len(ledger["variants"]["viva_signal_price"]["trades"]) == 72
            and len(ledger["variants"]["original"]["trades"]) == 38
        ),
        "db_72_trades": len(db_trades) == 72,
        "db_harness_1to1": recon["matched"] == 72 and recon["residual"] == 0,
        "fill_gap_identity": gap["gap"] == 3069.04 and gap["residual"] == 0,
        "db_sizing_333_22": recon["delta"] == 333.22 and recon["residual"] == 0,
        "commons_32_identity": commons["common"] == 32
        and commons["delta"] == -2680.74
        and commons["residual"] == 0,
        "dd_1x_2054_46": risk["harness_next_open"]["drawdown_1x"]["dd"] == 2054.46,
        "cf_base_1481_62": cf["base"]["net"] == 1481.62,
        "cf_slip8_2518_52": cf["entry_slip_guard"]["selected"]["net"] == 2518.52,
        "cf_size_1938_84": cf["size_at_fill"]["net"] == 1938.84,
        "cf_stop25_1739_34": cf["min_stop_or"]["selected"]["net"] == 1739.34,
        "cf_full_2041_30": cf["combined"]["full_package"]["net"] == 2041.30,
        "dd_db_1330_82": risk["db_native_signal_price"]["drawdown"]["dd"] == 1330.82,
        "live_hash_1b981d": prov["live"]["sha256"].startswith("1b981d24"),
        "lock_hash_55d898": prov["lock"]["sha256"].startswith("55d89872"),
        "db_matches_live_config": prov["db_experiment"]["matches_live_canonical"] is True,
    }
    if not all(checks.values()):
        failed = [name for name, ok in checks.items() if not ok]
        raise AssertionError(f"checks fallidos: {failed}")

    return {
        "schema": "reconciliacion-riesgo-comunes-20261205-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "ledger": rel(LEDGER),
            "ledger_sha256": sha256(LEDGER),
            "db": rel(DB),
            "db_sha256": sha256(DB),
            "windows": ledger["scope"]["windows"],
            "sessions": ledger["scope"]["sessions"],
            "first": ledger["scope"]["first"],
            "last": ledger["scope"]["last"],
            "fill_model_main": "next_open",
            "holdout_used": False,
        },
        "constraints": {
            "read_only": True,
            "live_config_written": False,
            "db_opened_read_only": True,
            "api_called": False,
            "backtest_run": False,
            "process_8765_touched": False,
            "commit": False,
        },
        "checks": checks,
        "fill_gap": gap,
        "db_vs_signal_price": recon,
        "common_32": commons,
        "risk": risk,
        "counterfactuals": cf,
        "provenance": prov,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="compara con el JSON existente")
    args = parser.parse_args()

    payload = build()
    raw = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")

    if args.check:
        if not OUT_JSON.exists():
            print("FALTA el JSON; ejecuta sin --check")
            return 2
        current = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        for key in (
            "fill_gap",
            "db_vs_signal_price",
            "common_32",
            "risk",
            "counterfactuals",
            "provenance",
        ):
            if json.dumps(current.get(key), sort_keys=True) != json.dumps(
                payload.get(key), sort_keys=True
            ):
                print(f"DRIFT en {key}")
                return 1
        print("OK: reconciliacion, riesgo y procedencia coinciden con el JSON sellado")
        return 0

    OUT.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_bytes(raw)

    gap = payload["fill_gap"]
    recon = payload["db_vs_signal_price"]
    commons = payload["common_32"]
    risk = payload["risk"]
    print("=== FILL GAP ===")
    print(
        f"gap {gap['gap']:+.2f} = precio {gap['price_effect']:+.2f} "
        f"({gap['price_share_pct']:.1f}%) + sizing {gap['sizing_effect']:+.2f} "
        f"({gap['sizing_share_pct']:.1f}%); residuo {gap['residual']:+.2f}"
    )
    print(
        f"qty cambiado en {gap['qty_changed_trades']} trades; slippage mediano "
        f"{gap['entry_slippage_ticks']['median']:+.1f} ticks"
    )
    print("=== DB vs SIGNAL_PRICE ===")
    print(
        f"delta {recon['delta']:+.2f} = sizing {recon['sizing_effect']:+.2f} "
        f"+ ejecucion {recon['execution_effect']:+.2f}; residuo {recon['residual']:+.2f}"
    )
    print(
        f"contratos {recon['contracts_db']} vs {recon['contracts_harness']}; "
        f"puntos exactos {recon['exact_points']}/72; tick diffs {recon['tick_diffs']}"
    )
    print("=== 32 COMUNES ===")
    print(
        f"delta {commons['delta']:+.2f}; buckets "
        + ", ".join(f"{k} {v:+.2f}" for k, v in commons["buckets"].items())
    )
    print(f"residuo {commons['residual']:+.2f}; por ventana {commons['by_window']}")
    print("=== RIESGO ===")
    for name in ("db_native_signal_price", "harness_next_open"):
        block = risk[name]
        print(
            f"{name}: riesgo % medio {block['risk_pct']['mean']:.3f}, max "
            f"{block['risk_pct']['max']:.3f}, >1% {block['risk_pct']['count_gt_100pct']}, "
            f">2% {block['risk_pct']['count_gt_200pct']}, DD {block['drawdown_1x']['dd'] if 'drawdown_1x' in block else block['drawdown']['dd']:.2f}"
        )
    print(
        f"next realized/planned max {risk['harness_next_open']['realized_vs_planned']['max']:.3f}; "
        f">1.5x {risk['harness_next_open']['realized_vs_planned']['count_gt_1_5']}"
    )
    print(f"teorico 300x8 {risk['theoretical']['max_loss_300_ticks_x8']:.2f} USD")
    print("=== PROVENANCE ===")
    print(
        f"live {payload['provenance']['live']['sha256'][:8]} canonico "
        f"{payload['provenance']['live']['canonical_sha256'][:8]}; "
        f"lock {payload['provenance']['lock']['sha256'][:8]} canonico "
        f"{payload['provenance']['lock']['canonical_sha256'][:8]}"
    )
    print(
        f"db experiment config {payload['provenance']['db_experiment']['config_sha256'][:8]}; "
        f"live==db {payload['provenance']['db_experiment']['matches_live_canonical']}"
    )
    print(f"JSON: {rel(OUT_JSON)} ({len(raw)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
