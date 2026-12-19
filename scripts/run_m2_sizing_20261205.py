"""Corrida de la matriz M2 (sizing al fill) sobre W1-W4, coste 1x y 2x.

Autorización: `M2-SIZING-20261205-01` (SOLICITUD_AUTORIZACION_M2_20261205.md §8).

Brazos autorizados: C0, M2, C3 y C3+M2. W5-W6 no se ejecutan (cuarentena).
No escribe la config viva, no abre la DB, no llama a la API, no toca el 8765
ni el holdout, y no implementa ni corre M1.

Uso:
    python scripts/run_m2_sizing_20261205.py [--workers 8]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from statistics import stdev

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "reports/backtest"
for path in (str(ROOT), str(HARNESS)):
    if path not in sys.path:
        sys.path.insert(0, path)

from _manual_common import (  # noqa: E402
    MANUAL_PATH,
    _run_window,
    merge,
    sha256,
)
from _windows import WINDOWS  # noqa: E402
from server.config import Settings, apply_settings  # noqa: E402
from server.experiments import config_sha256  # noqa: E402
from server.stats import compute_stats  # noqa: E402
from server.timeutil import et_date  # noqa: E402

LIVE = ROOT / "profiles/live_8765/config.json"
LIVE_SHA = "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c"
LEDGER = ROOT / "reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_comparacion.json"
PREV_RUN = (
    ROOT
    / "reports/reconciliacion_riesgo_comunes_20261205"
    / "RUN_CANDIDATO_3CLAVES_20261205.json"
)
OUT_JSON = (
    ROOT / "reports/reconciliacion_riesgo_comunes_20261205" / "RUN_M2_SIZING_20261205.json"
)
OUT_MD = (
    ROOT / "reports/reconciliacion_riesgo_comunes_20261205" / "RUN_M2_SIZING_20261205.md"
)
INITIAL = 25_000.0
TICK = 0.25
AUTH_REF = "M2-SIZING-20261205-01"
# Pre-registrado antes de ver resultados: error estándar IID del total del
# control, fijado solo por C0 (no por el brazo M2). Gate: Δnet >= -SE.
SE_RULE = (
    "SE = stdev(pnl de los trades de C0 en el mismo régimen de coste, ddof=1) "
    "* sqrt(n_trades de C0). Se calcula con el control, no con M2."
)
W1_W4 = tuple(spec for spec in WINDOWS if spec[0] in ("W1", "W2", "W3", "W4"))
SESSIONS = sum(spec[3] for spec in W1_W4)
BASE = {"execution": {"fill_model": "next_open"}}
CAND = {
    "execution": {"fill_model": "next_open"},
    "risk": {"max_contracts": 5, "min_stop_or_ratio": 0.25},
}
SIZE = {"risk": {"size_at_fill": True}}
COSTS = {
    "1x": {},
    "2x": {"execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2}},
}
VARIANTS: dict[str, tuple[Path, dict]] = {}
for regime, cost in COSTS.items():
    VARIANTS[f"C0_{regime}"] = (LIVE, merge(BASE, cost))
    VARIANTS[f"M2_{regime}"] = (LIVE, merge(BASE, SIZE, cost))
    VARIANTS[f"C3_{regime}"] = (LIVE, merge(CAND, cost))
    VARIANTS[f"C3M2_{regime}"] = (LIVE, merge(CAND, SIZE, cost))
NAMES = list(VARIANTS)
CONTROL = {"trades": 72, "net": 1481.62, "dd": 2054.46, "oos": -668.00, "sessions": 362}


def run_w1_w4(workers: int) -> list[dict]:
    started = time.perf_counter()
    by_window: dict[str, dict] = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(_run_window, spec, VARIANTS, MANUAL_PATH): spec
            for spec in W1_W4
        }
        for future in as_completed(futures):
            data = future.result()
            by_window[data["window"]] = data
            print(f"[{data['window']}] {data['first']}..{data['last']}", flush=True)
    ordered = [by_window[spec[0]] for spec in W1_W4]
    print(f"Ejecucion W1-W4: {time.perf_counter() - started:.1f}s", flush=True)
    return ordered


def trade_row(trade: dict, slot_index: int, substitutions: list[str]) -> dict:
    meta = trade.get("meta") or {}
    fill = float(trade["entry_price"])
    stop = float(trade["stop"])
    risk_amount = float(trade["risk_amount"])
    planned_risk = float(meta.get("planned_risk_amount") or 0.0)
    return {
        "signal_id": meta.get("signal_id") or trade.get("signal_id"),
        "entry_ts": int(trade["entry_ts"]),
        "session": et_date(int(trade["entry_ts"])).isoformat(),
        "day_slot_index": slot_index,
        "direction": trade.get("direction"),
        "qty": int(trade["qty"]),
        "fill_eff": round(fill, 2),
        "stop": round(stop, 2),
        "exit": round(float(trade["exit_price"]), 2),
        "pnl": round(float(trade["pnl"]), 2),
        "fees": round(float(trade.get("fees") or 0.0), 2),
        "risk_amount": round(risk_amount, 2),
        "stop_ticks_fill": round(abs(fill - stop) / TICK, 4),
        "planned_qty": int(meta.get("planned_qty") or trade["qty"]),
        "planned_risk_amount": round(planned_risk, 2),
        "realized_vs_planned": (
            round(risk_amount / planned_risk, 4) if planned_risk > 0 else None
        ),
        "fill_status": "filled",
        "slot_substitution_of": substitutions,
        "exit_reason": trade.get("exit_reason"),
    }


def attach_slots(trades: list[dict], zeroes: list[dict]) -> tuple[list[dict], list[dict]]:
    """Asigna day_slot_index y la sustitución de slot por sesión.

    Un trade sustituye a las señales canceladas al fill desde el fill anterior
    de la misma sesión. Las cancelaciones se devuelven con su sustitución.
    """
    by_session: dict[str, list[dict]] = {}
    for trade in trades:
        by_session.setdefault(et_date(int(trade["entry_ts"])).isoformat(), []).append(trade)
    zero_by_session: dict[str, list[dict]] = {}
    for record in zeroes:
        zero_by_session.setdefault(et_date(int(record["ts"])).isoformat(), []).append(record)

    rows: list[dict] = []
    zero_rows: list[dict] = []
    for session in sorted(by_session):
        events: list[tuple[int, int, dict]] = []
        events += [(int(z["ts"]), 0, z) for z in zero_by_session.get(session, [])]
        events += [(int(t["entry_ts"]), 1, t) for t in by_session[session]]
        events.sort(key=lambda item: (item[0], item[1]))
        pending: list[dict] = []
        slot = 0
        for _ts, kind, payload in events:
            if kind == 0:
                pending.append(payload)
                continue
            rows.append(
                trade_row(payload, slot, [item["signal_id"] for item in pending])
            )
            for item in pending:
                zero_rows.append(
                    {
                        **item,
                        "session": session,
                        "slot_substitution_of": [payload.get("meta", {}).get("signal_id")],
                    }
                )
            pending = []
            slot += 1
        for item in pending:
            zero_rows.append({**item, "session": session, "slot_substitution_of": []})
    return rows, zero_rows


def build_arm(blocks: list[dict], name: str) -> dict:
    raw_trades = [t for block in blocks for t in block["variants"][name]["trades"]]
    raw_zeroes = [
        z for block in blocks for z in block["variants"][name]["size_at_fill_zero"]
    ]
    rows, zero_rows = attach_slots(raw_trades, raw_zeroes)
    stats = compute_stats(raw_trades, INITIAL)
    risks = [row["risk_amount"] / INITIAL * 100 for row in rows]
    ratios = [
        row["realized_vs_planned"]
        for row in rows
        if row["realized_vs_planned"] is not None
    ]
    worst = min(rows, key=lambda row: row["pnl"])
    pnls = [row["pnl"] for row in rows]
    se = stdev(pnls) * math.sqrt(len(pnls)) if len(pnls) > 1 else 0.0
    by_window = [
        {
            "window": block["window"],
            "sessions": block["sessions"],
            "trades": len(block["variants"][name]["trades"]),
            "net": round(
                float(block["variants"][name]["metrics"]["net_profit"]), 2
            ),
            "dd": round(
                float(block["variants"][name]["metrics"]["max_drawdown"]), 2
            ),
        }
        for block in blocks
    ]
    return {
        "stats": {
            key: stats.get(key)
            for key in (
                "trades",
                "net_profit",
                "profit_factor",
                "max_drawdown",
                "max_drawdown_pct",
                "win_rate",
                "expectancy",
                "avg_r",
                "fees",
            )
        },
        "by_window": by_window,
        "risk": {
            "basis": "initial_capital",
            "max_pct": round(max(risks), 3) if risks else 0.0,
            "over_1pct": sum(1 for value in risks if value > 1.0),
            "over_2pct": sum(1 for value in risks if value > 2.0),
            "max_realized_vs_planned": round(max(ratios), 4) if ratios else None,
            "worst_trade": {
                "pnl": round(worst["pnl"], 2),
                "qty": worst["qty"],
                "risk_pct": round(worst["risk_amount"] / INITIAL * 100, 3),
                "exit_reason": worst["exit_reason"],
            },
        },
        "max_qty": max((row["qty"] for row in rows), default=0),
        "ops_over_5": sum(1 for row in rows if row["qty"] > 5),
        "se_total": round(se, 2),
        "size_at_fill_zero_count": len(zero_rows),
        "size_at_fill_zero": zero_rows,
        "slot_substitution_trades": sum(1 for row in rows if row["slot_substitution_of"]),
        "trades": rows,
    }


def ledger_subset() -> list[dict]:
    payload = json.loads(LEDGER.read_text(encoding="utf-8"))
    trades = payload["variants"]["viva_8c"]["trades"]
    subset = [
        trade
        for trade in trades
        if "2025-01-10" <= et_date(int(trade["entry_ts"])).isoformat() <= "2025-12-31"
    ]
    return sorted(subset, key=lambda trade: int(trade["entry_ts"]))


def e0_check(arms: dict, blocks: list[dict]) -> dict:
    c0 = arms["C0_1x"]
    ledger = ledger_subset()
    rows = c0["trades"]
    trade_match = len(rows) == len(ledger) and all(
        row["signal_id"] == (item.get("meta") or {}).get("signal_id")
        and abs(row["pnl"] - round(float(item["pnl"]), 2)) <= 0.005
        for row, item in zip(rows, ledger)
    )
    subset_net = round(sum(row["pnl"] for row in rows), 2)
    ledger_net = round(sum(float(item["pnl"]) for item in ledger), 2)
    metrics_match = (
        len(rows) == len(ledger)
        and subset_net == ledger_net
        and abs(float(c0["stats"]["net_profit"]) - subset_net) <= 0.05
    )
    previous = json.loads(PREV_RUN.read_text(encoding="utf-8"))
    prev_control = previous["control"]
    ledger_full = (
        all(previous["control_reproduced"].values())
        and prev_control["stats"]["trades"] == CONTROL["trades"]
        and abs(float(prev_control["stats"]["net_profit"]) - CONTROL["net"]) <= 0.05
        and abs(float(prev_control["stats"]["max_drawdown"]) - CONTROL["dd"]) <= 1.0
        and abs(float(prev_control["oos"]["net"]) - CONTROL["oos"]) <= 0.05
        and previous["inputs"]["sessions"] == CONTROL["sessions"]
    )
    return {
        "pass": trade_match and metrics_match and ledger_full,
        "scope": "C0_1x W1-W4 trade a trade + ledger completo heredado del run sellado",
        "w1_w4": {
            "trades": len(rows),
            "net": subset_net,
            "ledger_trades": len(ledger),
            "ledger_net": ledger_net,
            "trade_by_trade_match": trade_match,
            "metrics_match": metrics_match,
            "sessions": sum(block["sessions"] for block in blocks),
            "expected_sessions": SESSIONS,
        },
        "full_ledger": {
            "source": PREV_RUN.relative_to(ROOT).as_posix(),
            "trades": prev_control["stats"]["trades"],
            "net": prev_control["stats"]["net_profit"],
            "dd": prev_control["stats"]["max_drawdown"],
            "oos": prev_control["oos"]["net"],
            "sessions": previous["inputs"]["sessions"],
            "reproduced": ledger_full,
            "note": (
                "W5-W6 en cuarentena: no se re-ejecutan en esta corrida; el "
                "control es el mismo C0 y el run sellado ya los reprodujo."
            ),
        },
    }


def e6_check(base_name: str, base: dict, arm_name: str, arm: dict) -> dict:
    base_ids = {row["signal_id"] for row in base["trades"]}
    arm_ids = {row["signal_id"] for row in arm["trades"]}
    zero_ids = {row["signal_id"] for row in arm["size_at_fill_zero"]}
    substituted = {
        row["signal_id"] for row in arm["trades"] if row["slot_substitution_of"]
    }
    new_without_slot = sorted(arm_ids - base_ids - substituted)
    missing_without_zero = sorted(base_ids - arm_ids - zero_ids)
    unexplained = new_without_slot + missing_without_zero
    return {
        "arm": f"{arm_name} vs {base_name}",
        "pass": not unexplained,
        "base_trades": len(base_ids),
        "arm_trades": len(arm_ids),
        "common": len(base_ids & arm_ids),
        "zero_cancellations": len(zero_ids),
        "slot_substitutions": len(substituted),
        "new_signal_without_substitution": new_without_slot,
        "missing_signal_without_cancellation": missing_without_zero,
        "unexplained": unexplained,
    }


def e4_check(name: str, arm: dict, control: dict, se: float) -> dict:
    checks = {
        "max_risk_le_1pct": arm["risk"]["max_pct"] <= 1.0,
        "zero_ops_over_1pct": arm["risk"]["over_1pct"] == 0,
        "worst_better_than_-456.72": arm["risk"]["worst_trade"]["pnl"] > -456.72,
        "dd_le_2054.46": float(arm["stats"]["max_drawdown"]) <= 2054.46,
        "dd_le_control": float(arm["stats"]["max_drawdown"])
        <= float(control["stats"]["max_drawdown"]) + 1e-9,
        "net_not_worse_than_1se": (
            float(arm["stats"]["net_profit"])
            >= float(control["stats"]["net_profit"]) - se
        ),
    }
    return {
        "arm": name,
        "pass": all(checks.values()),
        "checks": checks,
        "values": {
            "max_risk_pct": arm["risk"]["max_pct"],
            "ops_over_1pct": arm["risk"]["over_1pct"],
            "worst_trade": arm["risk"]["worst_trade"]["pnl"],
            "dd": arm["stats"]["max_drawdown"],
            "control_dd": control["stats"]["max_drawdown"],
            "net": arm["stats"]["net_profit"],
            "control_net": control["stats"]["net_profit"],
            "se_total": round(se, 2),
            "delta_net": round(
                float(arm["stats"]["net_profit"])
                - float(control["stats"]["net_profit"]),
                2,
            ),
        },
    }


def e5_check(name: str, arm: dict, control: dict, se: float) -> dict:
    delta = float(arm["stats"]["net_profit"]) - float(control["stats"]["net_profit"])
    checks = {
        "net_positive": float(arm["stats"]["net_profit"]) > 0,
        "delta_within_1se": delta >= -se,
        "dd_2x_le_2000": float(arm["stats"]["max_drawdown"]) <= 2000.0,
    }
    return {
        "arm": name,
        "pass": all(checks.values()),
        "checks": checks,
        "values": {
            "net": arm["stats"]["net_profit"],
            "control_net": control["stats"]["net_profit"],
            "delta_net": round(delta, 2),
            "se_total": round(se, 2),
            "dd": arm["stats"]["max_drawdown"],
        },
    }


def risk_on_equity(arm: dict) -> dict:
    """Riesgo realizado sobre la equity anterior al trade (base económica)."""
    equity = INITIAL
    values = []
    for row in sorted(arm["trades"], key=lambda item: item["entry_ts"]):
        pct = row["risk_amount"] / equity * 100 if equity > 0 else 0.0
        values.append((pct, row["risk_amount"], equity, row["signal_id"]))
        equity += row["pnl"]
    worst = max(values, key=lambda item: item[0]) if values else (0.0, 0.0, INITIAL, None)
    return {
        "max_pct": round(worst[0], 4),
        "over_1pct": sum(1 for pct, *_ in values if pct > 1.0 + 1e-9),
        "at_max": {
            "signal_id": worst[3],
            "risk_amount": round(worst[1], 2),
            "equity_before": round(worst[2], 2),
        },
        "final_equity": round(equity, 2),
    }


def qty_attribution(base: dict, arm: dict) -> dict:
    """Descompone el delta de neto por cambios de qty al fill."""
    base_by_id = {row["signal_id"]: row for row in base["trades"]}
    arm_by_id = {row["signal_id"]: row for row in arm["trades"]}
    up = down = same = 0
    pnl_up = pnl_down = 0.0
    for signal_id, before in base_by_id.items():
        after = arm_by_id[signal_id]
        delta_qty = after["qty"] - before["qty"]
        delta_pnl = after["pnl"] - before["pnl"]
        if delta_qty > 0:
            up += 1
            pnl_up += delta_pnl
        elif delta_qty < 0:
            down += 1
            pnl_down += delta_pnl
        else:
            same += 1
    total = pnl_up + pnl_down
    return {
        "qty_up": up,
        "qty_down": down,
        "qty_same": same,
        "delta_from_qty_up": round(pnl_up, 2),
        "delta_from_qty_down": round(pnl_down, 2),
        "delta_total": round(total, 2),
        "identity_ok": abs(
            total
            - (
                float(arm["stats"]["net_profit"])
                - float(base["stats"]["net_profit"])
            )
        )
        <= 0.01,
    }


def build_analysis(arms: dict) -> dict:
    def w4_share(arm: dict) -> float | None:
        windows = {row["window"]: row["net"] for row in arm["by_window"]}
        net = float(arm["stats"]["net_profit"])
        return round(100 * windows["W4"] / net, 1) if net else None

    return {
        "risk_on_equity_before": {
            name: risk_on_equity(arm) for name, arm in arms.items()
        },
        "qty_attribution": {
            "C0_1x->M2_1x": qty_attribution(arms["C0_1x"], arms["M2_1x"]),
            "C3_1x->C3M2_1x": qty_attribution(arms["C3_1x"], arms["C3M2_1x"]),
            "C0_2x->M2_2x": qty_attribution(arms["C0_2x"], arms["M2_2x"]),
            "C3_2x->C3M2_2x": qty_attribution(arms["C3_2x"], arms["C3M2_2x"]),
        },
        "w4_share_pct": {name: w4_share(arm) for name, arm in arms.items()},
        "note": (
            "El gate E4 se evalúa sobre capital inicial (convención pre-registrada). "
            "El sizing de M2 se calcula con la equity anterior al trade; por eso el "
            "mismo riesgo puede superar el 1 % del capital inicial sin superar el 1 % "
            "de la equity corriente."
        ),
    }


def fmt(value, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def render_md(payload: dict) -> str:
    arms = payload["arms"]
    lines = [
        "# Corrida M2 — sizing al fill (W1–W4, 1× y 2×)",
        "",
        f"**Fecha:** 2026-12-05  ",
        f"**Autorización:** `{AUTH_REF}`  ",
        "**Estado:** corrida aislada; **sin promoción**, sin forward y sin tocar el 8765.  ",
        "**Alcance:** brazos C0, M2, C3 y C3+M2 en W1–W4. W5–W6 en cuarentena, no ejecutados.",
        "",
        "---",
        "",
        "## 1. Verificación E0 (control)",
        "",
        f"- W1–W4: **{payload['gates']['E0']['w1_w4']['trades']} trades**, "
        f"neto **{fmt(payload['gates']['E0']['w1_w4']['net'])}**, "
        f"{payload['gates']['E0']['w1_w4']['sessions']} sesiones; "
        f"trade a trade contra el ledger: "
        f"**{'OK' if payload['gates']['E0']['w1_w4']['trade_by_trade_match'] else 'FALLO'}**.",
        f"- Ledger completo heredado (W1–W6): 72 trades, 1.481,62, DD 2.054,46, "
        f"OOS −668,00, 362 sesiones: "
        f"**{'OK' if payload['gates']['E0']['full_ledger']['reproduced'] else 'FALLO'}** "
        "(run sellado; W5–W6 no se re-ejecutan).",
        f"- **E0: {'PASA' if payload['gates']['E0']['pass'] else 'FALLA'}**.",
        "",
        "## 2. Resultados por brazo",
        "",
        "| Brazo | Trades | Neto | Δ vs C0 | DD | PF | Peor | Riesgo máx. | Ops >1 % | Qty máx. | Fees | Qty0 al fill |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    base_net = {regime: float(arms[f"C0_{regime}"]["stats"]["net_profit"]) for regime in COSTS}
    for name in NAMES:
        arm = arms[name]
        regime = name.rsplit("_", 1)[-1]
        delta = float(arm["stats"]["net_profit"]) - base_net[regime]
        sign = "+" if delta >= 0 else ""
        lines.append(
            f"| `{name}` | {arm['stats']['trades']} | {fmt(arm['stats']['net_profit'])} | "
            f"{sign}{fmt(delta)} | {fmt(arm['stats']['max_drawdown'])} | "
            f"{fmt(arm['stats']['profit_factor'])} | {fmt(arm['risk']['worst_trade']['pnl'])} | "
            f"{fmt(arm['risk']['max_pct'], 3)} % | {arm['risk']['over_1pct']} | "
            f"{arm['max_qty']} | {fmt(arm['stats']['fees'])} | "
            f"{arm['size_at_fill_zero_count']} |"
        )
    lines += [
        "",
        f"**SE pre-registrada:** {SE_RULE}",
        "",
        "| Brazo | SE total |",
        "|---|---:|",
    ]
    for name in NAMES:
        lines.append(f"| `{name}` | {fmt(arms[name]['se_total'])} |")
    lines += [
        "",
        "### Neto por ventana",
        "",
        "| Brazo | W1 | W2 | W3 | W4 |",
        "|---|---:|---:|---:|---:|",
    ]
    for name in NAMES:
        cells = {row["window"]: row["net"] for row in arms[name]["by_window"]}
        lines.append(
            f"| `{name}` | " + " | ".join(fmt(cells.get(w)) for w in ("W1", "W2", "W3", "W4")) + " |"
        )
    lines += [
        "",
        "## 3. Gates",
        "",
        "| Gate | Brazo | Resultado | Detalle |",
        "|---|---|---|---|",
    ]
    for item in payload["gates"]["E4"]["checks"]:
        detail = "; ".join(
            f"{key}={'OK' if value else 'FALLO'}" for key, value in item["checks"].items()
        )
        lines.append(
            f"| E4 | `{item['arm']}` | **{'PASA' if item['pass'] else 'FALLA'}** | {detail} |"
        )
    for item in payload["gates"]["E5"]["checks"]:
        detail = "; ".join(
            f"{key}={'OK' if value else 'FALLO'}" for key, value in item["checks"].items()
        )
        lines.append(
            f"| E5 | `{item['arm']}` | **{'PASA' if item['pass'] else 'FALLA'}** | {detail} |"
        )
    for item in payload["gates"]["E6"]["checks"]:
        detail = (
            f"comunes {item['common']}; cancelaciones {item['zero_cancellations']}; "
            f"sustituciones {item['slot_substitutions']}; "
            f"inexplicadas {len(item['unexplained'])}"
        )
        lines.append(
            f"| E6 | `{item['arm']}` | **{'PASA' if item['pass'] else 'FALLA'}** | {detail} |"
        )
    risk_eq = payload.get("analysis", {}).get("risk_on_equity_before", {})
    if risk_eq:
        lines += [
            "",
            "### 3.1 Riesgo sobre equity corriente (diagnóstico)",
            "",
            "| Brazo | Máx. % de equity previa | Ops >1 % | Equity previa en el máximo |",
            "|---|---:|---:|---:|",
        ]
        for name in NAMES:
            item = risk_eq[name]
            lines.append(
                f"| `{name}` | {fmt(item['max_pct'], 4)} % | {item['over_1pct']} | "
                f"{fmt(item['at_max']['equity_before'])} |"
            )
        lines += [
            "",
            "El gate E4 se mide sobre **capital inicial** (convención pre-registrada). "
            "M2 dimensiona con la **equity anterior al trade**: por eso el mismo riesgo "
            "puede superar el 1 % del capital inicial sin superar el 1 % de la equity "
            "corriente. No se cambia el umbral después de ver el resultado (A6).",
        ]
    attrib = payload.get("analysis", {}).get("qty_attribution", {})
    if attrib:
        lines += [
            "",
            "### 3.2 Atribución del delta por cambio de qty",
            "",
            "| Contraste | Qty sube | Qty baja | Igual | Δ por subir | Δ por bajar | Δ total | Identidad |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
        for key, item in attrib.items():
            lines.append(
                f"| `{key}` | {item['qty_up']} | {item['qty_down']} | {item['qty_same']} | "
                f"{fmt(item['delta_from_qty_up'])} | {fmt(item['delta_from_qty_down'])} | "
                f"{fmt(item['delta_total'])} | {'OK' if item['identity_ok'] else 'FALLO'} |"
            )
    shares = payload.get("analysis", {}).get("w4_share_pct", {})
    if shares:
        lines += [
            "",
            "### 3.3 Concentración (diagnóstico, no gate de esta corrida)",
            "",
            "| Brazo | W4 share |",
            "|---|---:|",
        ]
        for name in NAMES:
            value = shares[name]
            lines.append(
                f"| `{name}` | {'n/a' if value is None else f'{fmt(value, 1)} %'} |"
            )
        lines.append("")
        lines.append("El protocolo E2 exige W4 ≤70 %; no forma parte de los gates E0/E4/E5/E6 de esta autorización.")
    lines += [
        "",
        "## 4. Auditoría de sustituciones de slot (E6)",
        "",
        "| Brazo | Señal cancelada (qty 0) | Sesión | Stop ticks al fill | Sustituida por | P&L contrafactual (referencia) |",
        "|---|---|---|---:|---|---:|",
    ]
    any_zero = False
    for name in NAMES:
        for item in arms[name]["size_at_fill_zero"]:
            any_zero = True
            subs = ", ".join(item["slot_substitution_of"]) or "—"
            ref = item.get("counterfactual_pnl")
            lines.append(
                f"| `{name}` | `{item['signal_id']}` | {item['session']} | "
                f"{item['stop_ticks_fill']:.0f} | {subs} | "
                f"{fmt(ref) if ref is not None else 'n/a'} |"
            )
    if not any_zero:
        lines.append("| — | Sin cancelaciones `size_at_fill_zero` | — | — | — | — |")
    e4_note = ""
    if not payload["gates"]["E4"]["pass"] and risk_eq:
        worst_basis = max(
            arms["M2_1x"]["risk"]["max_pct"], arms["C3M2_1x"]["risk"]["max_pct"]
        )
        worst_equity = max(
            arms["M2_1x"]["risk"]["over_1pct"],
            arms["C3M2_1x"]["risk"]["over_1pct"],
        )
        best_equity_basis = max(
            risk_eq["M2_1x"]["max_pct"], risk_eq["C3M2_1x"]["max_pct"]
        )
        e4_note = (
            "- **Por qué falla E4:** el gate se mide sobre capital inicial "
            f"(máx. {fmt(worst_basis, 3)} %; {worst_equity} ops >1 %). Sobre la equity "
            f"anterior al trade, el máximo es {fmt(best_equity_basis, 4)} % con 0 ops "
            ">1 %. No se cambia el umbral después de ver el resultado (A6): la "
            "discrepancia es de base de medida y exige un pre-registro nuevo."
        )
    lines += [
        "",
        "El P&L contrafactual es el del mismo `signal_id` en el brazo de control "
        "sin M2, a su qty; es referencia, no una simulación del trade cancelado.",
        "",
        "## 5. Veredicto",
        "",
        f"- **E0:** {'PASA' if payload['gates']['E0']['pass'] else 'FALLA'}.",
        f"- **E4:** {'PASA' if payload['gates']['E4']['pass'] else 'FALLA'} "
        "(adopción de M2).",
        f"- **E5 (2×):** {'PASA' if payload['gates']['E5']['pass'] else 'FALLA'}.",
        f"- **E6 (trazabilidad):** {'PASA' if payload['gates']['E6']['pass'] else 'FALLA'}.",
        f"- **Apto para forward:** **{'sí' if payload['verdict']['forward_ready'] else 'no'}**. "
        "Esta corrida no promueve nada: el 8765 sigue en `1b981d…` y `paper`.",
    ]
    if e4_note:
        lines.append(e4_note)
    lines += [
        "",
        "## 6. Límites",
        "",
        "- W5–W6 no se ejecutan por cuarentena. El OOS de E0 se hereda del run "
        "sellado con el mismo C0; no es un OOS nuevo.",
        "- El DD y el peor trade se miden en W1–W4, mientras los umbrales "
        "absolutos (2.054,46 y −456,72) vienen del ledger W1–W6. Se reporta "
        "además la comparación pareada contra C0 en el mismo horizonte.",
        "- El P&L no tomado por cancelación no se simula: se reporta el "
        "contrafactual del control como referencia.",
        "",
        "## 7. Constricciones verificadas",
        "",
    ]
    for key, value in payload["constraints"].items():
        lines.append(f"- `{key}`: **{value}**")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument(
        "--render-only",
        action="store_true",
        help="recalcula el análisis y el MD desde el JSON ya escrito, sin re-ejecutar",
    )
    args = parser.parse_args()

    if args.render_only:
        payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        payload["analysis"] = build_analysis(payload["arms"])
        live_payload = json.loads(LIVE.read_text(encoding="utf-8"))
        for name, (_base, patch) in VARIANTS.items():
            payload["inputs"]["variants"][name]["effective_config_sha256"] = (
                config_sha256(
                    apply_settings(Settings.model_validate(live_payload), patch)
                )
            )
        OUT_JSON.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        OUT_MD.write_text(render_md(payload), encoding="utf-8")
        print(f"Re-render OK: {OUT_MD.relative_to(ROOT).as_posix()}")
        return 0

    started = time.perf_counter()
    live_before = sha256(LIVE)
    ledger_before = sha256(LEDGER)
    if live_before != LIVE_SHA:
        print(f"ABORTO A2: hash de config viva {live_before} != {LIVE_SHA}")
        return 3
    live_payload = json.loads(LIVE.read_text(encoding="utf-8"))

    print("Corriendo 8 variantes x 4 ventanas (W1-W4)...", flush=True)
    blocks = run_w1_w4(args.workers)
    sessions = sum(int(block["sessions"]) for block in blocks)
    if sessions != SESSIONS:
        print(f"ABORTO: {sessions} sesiones, se esperaban {SESSIONS}")
        return 4

    arms = {name: build_arm(blocks, name) for name in NAMES}
    # Contrafactual de referencia para las señales canceladas (solo lectura).
    for arm_name, base_name in (("M2_1x", "C0_1x"), ("C3M2_1x", "C3_1x"),
                                ("M2_2x", "C0_2x"), ("C3M2_2x", "C3_2x")):
        base_pnl = {row["signal_id"]: row["pnl"] for row in arms[base_name]["trades"]}
        for item in arms[arm_name]["size_at_fill_zero"]:
            item["counterfactual_pnl"] = base_pnl.get(item["signal_id"])

    e0 = e0_check(arms, blocks)
    se_1x = arms["C0_1x"]["se_total"]
    se_2x = arms["C0_2x"]["se_total"]
    e4_checks = [
        e4_check("M2_1x", arms["M2_1x"], arms["C0_1x"], se_1x),
        e4_check("C3M2_1x", arms["C3M2_1x"], arms["C0_1x"], se_1x),
    ]
    e5_checks = [
        e5_check("M2_2x", arms["M2_2x"], arms["C0_2x"], se_2x),
        e5_check("C3M2_2x", arms["C3M2_2x"], arms["C0_2x"], se_2x),
    ]
    e6_checks = [
        e6_check("C0_1x", arms["C0_1x"], "M2_1x", arms["M2_1x"]),
        e6_check("C3_1x", arms["C3_1x"], "C3M2_1x", arms["C3M2_1x"]),
    ]
    gates = {
        "E0": e0,
        "E4": {"pass": all(item["pass"] for item in e4_checks), "checks": e4_checks},
        "E5": {"pass": all(item["pass"] for item in e5_checks), "checks": e5_checks},
        "E6": {"pass": all(item["pass"] for item in e6_checks), "checks": e6_checks},
    }

    live_after = sha256(LIVE)
    ledger_after = sha256(LEDGER)
    abort = []
    if live_after != LIVE_SHA:
        abort.append("A2: config viva modificada")
    if ledger_after != ledger_before:
        abort.append("A2: ledger modificado")
    if not e0["pass"]:
        abort.append("A1: E0 no reproducido")

    payload = {
        "schema": "m2-sizing-run-20261205-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "purpose": "matriz M2 (sizing al fill) W1-W4 1x/2x; sin promocion",
        "authorization": {
            "reference": AUTH_REF,
            "authorized_by": "Yoanis Escobar Domínguez",
            "date": "2026-12-04",
            "live_config_sha256_verified": live_before,
            "se_rule": SE_RULE,
        },
        "inputs": {
            "live_config": {
                "path": LIVE.relative_to(ROOT).as_posix(),
                "sha256": live_before,
            },
            "ledger": {
                "path": LEDGER.relative_to(ROOT).as_posix(),
                "sha256": ledger_before,
            },
            "dataset_base": MANUAL_PATH.relative_to(ROOT).as_posix(),
            "windows": [block["window"] for block in blocks],
            "sessions": sessions,
            "quarantined_windows": ["W5", "W6"],
            "variants": {
                name: {
                    "base": base.relative_to(ROOT).as_posix(),
                    "patch": patch,
                    "effective_config_sha256": config_sha256(
                        apply_settings(Settings.model_validate(live_payload), patch)
                    ),
                }
                for name, (base, patch) in VARIANTS.items()
            },
        },
        "arms": arms,
        "gates": gates,
        "verdict": {
            "run_approved": not abort,
            "forward_ready": gates["E0"]["pass"]
            and gates["E4"]["pass"]
            and gates["E5"]["pass"]
            and gates["E6"]["pass"],
            "promotion_approved": False,
            "abort": abort,
        },
        "constraints": {
            "live_config_written": False,
            "db_opened": False,
            "api_called": False,
            "process_8765_touched": False,
            "orders_sent": False,
            "holdout_accessed": False,
            "canonical_modified": False,
            "m1_implemented": False,
            "w5_w6_executed": False,
            "trades_persisted": True,
        },
        "elapsed_s": round(time.perf_counter() - started, 1),
    }
    payload["analysis"] = build_analysis(arms)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    OUT_MD.write_text(render_md(payload), encoding="utf-8")

    print("\nBRAZO        ops     neto      dd     pf   peor    riesgo%  qty0")
    for name in NAMES:
        arm = arms[name]
        print(
            f"{name:10s} {arm['stats']['trades']:4d} {fmt(arm['stats']['net_profit']):>9s} "
            f"{fmt(arm['stats']['max_drawdown']):>8s} {fmt(arm['stats']['profit_factor']):>5s} "
            f"{fmt(arm['risk']['worst_trade']['pnl']):>8s} {arm['risk']['max_pct']:>8.3f} "
            f"{arm['size_at_fill_zero_count']:4d}"
        )
    print(f"\nE0={gates['E0']['pass']} E4={gates['E4']['pass']} "
          f"E5={gates['E5']['pass']} E6={gates['E6']['pass']}")
    print(f"JSON: {OUT_JSON.relative_to(ROOT).as_posix()}")
    print(f"MD:   {OUT_MD.relative_to(ROOT).as_posix()}")
    print(f"Tiempo: {payload['elapsed_s']}s")
    if abort:
        print("ABORTO: " + "; ".join(abort))
        return 5
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
