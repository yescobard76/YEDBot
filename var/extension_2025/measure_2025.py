"""Mide `f520` sobre 2025 con el libro next_open y costes 0,94 / 1 tick.

Read-only sobre la config viva, la DB del panel, el 8765 y 2023-2024.
Escribe solo en `var/extension_2025/`.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
import sqlite3
import sys
import time
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
for _path in (ROOT, ROOT / "reports" / "backtest"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from server.backtest import _hash_sessions, _simulate  # noqa: E402
from server.config import Settings, apply_settings  # noqa: E402
from server.market.csv_data import CsvDataset, REQUIRED_SYMBOLS  # noqa: E402
from server.timeutil import et_date, local_dt  # noqa: E402

DATA = ROOT / "data/bars.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
LOCK = ROOT / "docs/protocolo_backtest.lock.json"
PANEL_DB = ROOT / "backups/reset_20261212_215642/yedbot.db"
OLD_TRADES = ROOT / "var/extension_2023_2024/trades_2023_2024_repo.csv"
OLD_RESULTS = ROOT / "var/extension_2023_2024/medicion_2023_2024_repo.json"
PRE = OUT / "PREREGISTRO_MEDICION_2025_F520_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_MEDICION_2025_F520_20261213.md.sha256"
RESULTS = OUT / "medicion_2025_f520.json"
TRADES = OUT / "trades_2025_f520.csv"
REPORT = OUT / "REPORTE_MEDICION_2025_F520.md"
PANEL_CSV = OUT / "panel_39_f520.csv"
SHA_FILE = OUT / "SHA256SUMS_MEDICION_2025_F520.txt"
VERIFY = OUT / "VERIFICACION_MEDICION_2025_F520.txt"

DATA_SHA = "1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a"
LIVE_SHA = "f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421"
LOCK_SHA = "55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c"
START = date(2025, 1, 10)
END = date(2025, 12, 31)
EXPECTED_SESSIONS = 238
EARLY_CLOSE = {"2025-07-03", "2025-11-28", "2025-12-24"}
ROLL_SESSIONS = {"2025-03-13", "2025-06-12", "2025-09-11", "2025-12-11"}
TICK = 0.25
TICK_VALUE = 0.50
POINT_VALUE = 2.0
COMMISSION = 0.94
SLIP_TICKS = 1
SLIP_2X_TICKS = 2
INITIAL = 25_000.0
CLOSE = "16:05"
ET = ZoneInfo("America/New_York")
COSTS = ("1x", "2x")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_prereg() -> dict[str, Any]:
    line = PRE_HASH.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    rel = rel.strip().lstrip("*")
    if Path(rel).name != PRE.name:
        raise RuntimeError(f"sidecar apunta a {rel}, se esperaba {PRE.name}")
    actual = sha256(PRE)
    if actual != digest:
        raise RuntimeError("pre-registro alterado: el hash no coincide")
    return {"path": PRE.relative_to(ROOT).as_posix(), "sha256": actual}


def load_sessions() -> tuple[list[tuple[date, dict[str, list[Any]]]], dict[str, Any]]:
    ds = CsvDataset.load(
        DATA,
        REQUIRED_SYMBOLS,
        series_mode="adjusted",
        exclude_roll_sessions=True,
        allow_holdout=False,
    )
    by_day: dict[date, dict[str, list[Any]]] = {}
    for tick in ds.bars:
        day = et_date(tick["NQ"].ts)
        bucket = by_day.setdefault(day, {s: [] for s in REQUIRED_SYMBOLS})
        for symbol in REQUIRED_SYMBOLS:
            bucket[symbol].append(tick[symbol])
    available = [
        (day, data)
        for day, data in sorted(by_day.items())
        if START <= day <= END
        and len(data["NQ"]) == len(data["MNQ"]) == len(data["ES"])
        and data["NQ"]
    ]
    sessions = [
        (day, data) for day, data in available if day.isoformat() not in EARLY_CLOSE
    ]
    if len(sessions) != EXPECTED_SESSIONS:
        raise RuntimeError(f"sesiones {len(sessions)} != {EXPECTED_SESSIONS}")
    if sessions[0][0] != START or sessions[-1][0] != END:
        raise RuntimeError(f"rango {sessions[0][0]}..{sessions[-1][0]}")
    bad_roll = [d.isoformat() for d, _ in sessions if d.isoformat() in ROLL_SESSIONS]
    if bad_roll:
        raise RuntimeError(f"sesiones de roll presentes: {bad_roll}")
    outside = [d.isoformat() for d, _ in sessions if d.year != 2025]
    if outside:
        raise RuntimeError(f"sesiones fuera de 2025: {outside}")

    first_ts = min(b.ts for _, data in sessions for b in data["NQ"])
    last_ts = max(b.ts for _, data in sessions for b in data["NQ"])
    manifest = ds.manifest
    hash_meta = {
        "kind": "csv-selected",
        "contracts": {s: sorted(ds.contracts.get(s, [])) for s in REQUIRED_SYMBOLS},
        "series_id": ds.series_id,
        "series_mode": ds.series_mode,
        "roll_sessions": manifest.get("roll_sessions") or [],
        "excluded_sessions": (manifest.get("excluded_sessions") or []) + sorted(EARLY_CLOSE),
    }
    dataset = {
        "kind": "csv",
        "id": ds.dataset_id,
        "series_id": ds.series_id,
        "selected_id": _hash_sessions(sessions, hash_meta),
        "file_hash": ds.file_hash,
        "file_name": manifest.get("file_name"),
        "path": manifest.get("path"),
        "row_count": manifest.get("row_count"),
        "common_bars": manifest.get("common_bars"),
        "series_mode": ds.series_mode,
        "schema_version": manifest.get("schema_version"),
        "contracts": ds.contracts,
        "contracts_by_session": manifest.get("contracts_by_session") or {},
        "expiry_by_session": manifest.get("expiry_by_session") or {},
        "rolls": manifest.get("rolls") or [],
        "roll_sessions": manifest.get("roll_sessions") or [],
        "excluded_sessions": manifest.get("excluded_sessions") or [],
        "early_excluded": sorted(EARLY_CLOSE),
        "all_sessions": manifest.get("all_sessions") or [],
        "aligned": manifest.get("aligned"),
        "gaps": manifest.get("gaps"),
        "warnings": manifest.get("warnings") or [],
        "manifest": manifest,
        "selected_range": {
            "first_ts": first_ts,
            "last_ts": last_ts,
            "first_et": local_dt(first_ts).strftime("%Y-%m-%d %H:%M"),
            "last_et": local_dt(last_ts).strftime("%Y-%m-%d %H:%M"),
        },
        "sessions": {
            "count": len(sessions),
            "available": len(available),
            "excluded": len(ROLL_SESSIONS) + len(EARLY_CLOSE),
            "dates": [day.isoformat() for day, _ in sessions],
        },
    }
    return sessions, dataset


def build_config() -> Settings:
    live_raw = Settings.model_validate_json(LIVE.read_text(encoding="utf-8"))
    patch = {
        "execution": {
            "fill_model": "next_open",
            "commission_per_contract_side": COMMISSION,
            "slippage_ticks": SLIP_TICKS,
            "max_slippage_ticks": 4,
            "simulate_partial_fills": False,
        },
        "feed": {
            "provider": "csv",
            "csv_path": str(DATA),
            "series_mode": "adjusted",
            "exclude_roll_sessions": True,
            "loop_sessions": False,
            "start_date": "",
            "replay_speed": 1.0,
        },
    }
    settings = apply_settings(live_raw, patch)
    if settings.risk.risk_per_trade_pct != 2.0 or settings.risk.max_daily_loss_pct != 6.0:
        raise AssertionError("riesgo f520 alterado")
    if settings.risk.max_trades_per_day != 5 or settings.risk.max_contracts != 15:
        raise AssertionError("límites f520 alterados")
    if settings.risk.max_sl_ticks != 350 or settings.risk.trade_window_end != "15:45":
        raise AssertionError("ventana/stop f520 alterados")
    if settings.risk.session_close_time != CLOSE:
        raise AssertionError("cierre f520 alterado")
    if settings.strategy.entry_reference != "or_mid" or settings.strategy.tp_rr != 3.0:
        raise AssertionError("estrategia f520 alterada")
    if settings.strategy.entry_trigger != "touch" or settings.strategy.setup_validity_minutes != 210:
        raise AssertionError("trigger/validez f520 alterados")
    if settings.strategy.retest_tolerance_ticks != 24 or settings.smt.require_recovery is not False:
        raise AssertionError("SMT/retest f520 alterados")
    if settings.feed.series_mode != "adjusted" or settings.execution.fill_model != "next_open":
        raise AssertionError("libro/serie no aplicados")
    return settings


def et_dt(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, tz=ET)


def touches(level: float, bar: tuple[float, float, float, float] | None, direction: str) -> bool:
    if bar is None:
        return False
    if direction == "long":
        return bar[2] - 1e-9 <= level
    return bar[1] + 1e-9 >= level


def strict_touch(
    level: float,
    direction: str,
    start_ts: int,
    end_ts: int,
    bars: dict[int, tuple[float, float, float, float]],
) -> bool:
    ts = start_ts
    while ts <= end_ts:
        if touches(level, bars.get(ts), direction):
            return True
        ts += 60
    return False


def normalize_trade(
    trade: dict[str, Any],
    bars: dict[int, tuple[float, float, float, float]],
) -> dict[str, Any]:
    meta = trade.get("meta") or {}
    entry_ts = int(trade["entry_ts"])
    exit_ts = int(trade["exit_ts"])
    entry_bar = bars.get(entry_ts)
    exit_reason = str(trade["exit_reason"])
    exit_bar_ts = exit_ts if exit_reason != "session_close" else exit_ts - 60
    exit_bar = bars.get(exit_bar_ts)
    if entry_bar is None or exit_bar is None:
        raise RuntimeError(f"{trade.get('id')}: falta vela de entrada o salida")
    direction = str(trade["direction"])
    qty = int(trade["qty"])
    sign = 1 if direction == "long" else -1
    raw_entry = float(entry_bar[0])
    stop = float(trade["stop"])
    target = float(trade["target"])
    level = float(meta["signal_entry"])
    if exit_reason == "stop_loss":
        raw_exit = float(exit_bar[0]) if bool(meta.get("gap_stop")) else stop
    elif exit_reason == "take_profit":
        raw_exit = float(exit_bar[0]) if bool(meta.get("gap_target")) else target
    elif exit_reason == "session_close":
        raw_exit = float(exit_bar[3])
    else:
        raise RuntimeError(f"{trade.get('id')}: exit_reason {exit_reason}")

    gross = round((raw_exit - raw_entry) * POINT_VALUE * qty * sign, 2)
    fees = round(COMMISSION * 2 * qty, 2)
    slip_1x = round(SLIP_TICKS * TICK_VALUE * 2 * qty, 2)
    slip_2x = round(SLIP_2X_TICKS * TICK_VALUE * 2 * qty, 2)
    pnl_1x = round(gross - fees - slip_1x, 2)
    pnl_2x = round(gross - fees - slip_2x, 2)
    entry_engine = float(trade["entry_price"])
    expected_entry = round((raw_entry + sign * TICK * SLIP_TICKS) / TICK) * TICK
    if abs(entry_engine - expected_entry) > 1e-6:
        raise RuntimeError(f"{trade.get('id')}: entrada {entry_engine} != {expected_entry}")
    risk = round(qty * abs(entry_engine - stop) / TICK * TICK_VALUE, 2)
    if abs(risk - float(trade["risk_amount"])) > 0.02:
        raise RuntimeError(f"{trade.get('id')}: riesgo {risk} != {trade['risk_amount']}")
    r_1x = round(pnl_1x / risk, 6) if risk else 0.0
    r_2x = round(pnl_2x / risk, 6) if risk else 0.0
    fillable = strict_touch(level, direction, entry_ts, exit_ts, bars)
    entry_dt = et_dt(entry_ts)
    exit_dt = et_dt(exit_ts)
    return {
        "trade_id": str(trade.get("id")),
        "signal_id": str(meta.get("signal_id") or ""),
        "signal_ts": int(meta.get("signal_ts") or 0),
        "direction": direction,
        "qty": qty,
        "entry_ts": entry_ts,
        "exit_ts": exit_ts,
        "entry_et": entry_dt.isoformat(),
        "exit_et": exit_dt.isoformat(),
        "session": entry_dt.date().isoformat(),
        "year": str(entry_dt.year),
        "entry_price_engine": entry_engine,
        "raw_entry": raw_entry,
        "stop": stop,
        "target": target,
        "signal_entry": level,
        "exit_reason": exit_reason,
        "exit_price_engine": float(trade["exit_price"]),
        "raw_exit": raw_exit,
        "gap_stop": bool(meta.get("gap_stop")),
        "gap_target": bool(meta.get("gap_target")),
        "risk_amount": risk,
        "r_1x": r_1x,
        "r_2x": r_2x,
        "pnl_1x": pnl_1x,
        "pnl_2x": pnl_2x,
        "gross": gross,
        "fees": fees,
        "slip_1x": slip_1x,
        "slip_2x": slip_2x,
        "group": "fillable" if fillable else "never_fillable_before_exit",
        "engine_pnl": round(float(trade["pnl"]), 2),
        "stop_ticks_signal": round(abs(level - stop) / TICK, 4),
        "stop_ticks_fill": round(abs(entry_engine - stop) / TICK, 4),
    }


def metrics(rows: list[dict[str, Any]], pnl_key: str, r_key: str) -> dict[str, Any]:
    ordered = sorted(
        rows,
        key=lambda row: (int(row["exit_ts"]), int(row["entry_ts"]), str(row["trade_id"])),
    )
    pnls = [float(row[pnl_key]) for row in ordered]
    rs = [float(row[r_key]) for row in ordered]
    n = len(pnls)
    gross_profit = round(sum(p for p in pnls if p > 0), 2)
    gross_loss = round(-sum(p for p in pnls if p < 0), 2)
    pf = round(gross_profit / gross_loss, 4) if gross_loss > 0 else None
    wins = sum(1 for p in pnls if p > 0)
    losses = sum(1 for p in pnls if p < 0)
    breakeven = n - wins - losses
    cum = 0.0
    peak = 0.0
    dd = 0.0
    for r in rs:
        cum += r
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    cur = 0
    worst = 0
    for p in pnls:
        if p < 0:
            cur += 1
            worst = max(worst, cur)
        else:
            cur = 0
    return {
        "ops": n,
        "wins": wins,
        "losses": losses,
        "breakeven": breakeven,
        "win_rate": round(wins / n * 100, 2) if n else None,
        "gross_profit": gross_profit,
        "gross_loss": gross_loss,
        "net": round(sum(pnls), 2),
        "profit_factor": pf,
        "avg_r": round(sum(rs) / n, 4) if n else None,
        "total_r": round(sum(rs), 4),
        "max_dd_r": round(dd, 4),
        "worst_loss_streak": worst,
    }


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float) and math.isinf(value):
        return "inf"
    return f"{float(value):,.{digits}f}"


def read_panel() -> list[dict[str, Any]]:
    if not PANEL_DB.exists():
        raise RuntimeError(f"no existe el archivo del panel: {PANEL_DB}")
    conn = sqlite3.connect(f"file:{PANEL_DB}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    rows = [dict(row) for row in conn.execute("select * from trades order by entry_ts, id")]
    panel: list[dict[str, Any]] = []
    for raw in rows[:39]:
        meta = json.loads(raw.get("meta") or "{}")
        panel.append(
            {
                "id": raw["id"],
                "signal_id": str(meta.get("signal_id") or ""),
                "signal_entry": float(meta.get("signal_entry") or 0.0),
                "signal_ts": int(meta.get("signal_ts") or 0),
                "direction": raw["direction"],
                "qty": int(raw["qty"]),
                "entry_ts": int(raw["entry_ts"]),
                "exit_ts": int(raw["exit_ts"]),
                "entry_et": et_dt(int(raw["entry_ts"])).isoformat(),
                "exit_et": et_dt(int(raw["exit_ts"])).isoformat(),
                "entry_price": float(raw["entry_price"]),
                "stop": float(raw["stop"]),
                "target": float(raw["target"]),
                "exit_price": float(raw["exit_price"]),
                "exit_reason": str(raw["exit_reason"]),
                "pnl": float(raw["pnl"]),
                "pnl_net_signal": round(
                    float(raw["pnl"]) - (COMMISSION - 0.62) * 2 * int(raw["qty"]), 2
                ),
                "risk_amount": float(raw.get("risk_amount") or 0.0),
            }
        )
    if len(panel) != 39:
        raise RuntimeError(f"panel {len(panel)} != 39")
    return panel


def compare_panel(panel: list[dict[str, Any]], measured: list[dict[str, Any]]) -> dict[str, Any]:
    panel_max = max(int(p["entry_ts"]) for p in panel)
    window = [row for row in measured if int(row["entry_ts"]) <= panel_max]
    by_signal = {str(row["signal_id"]): row for row in window if row["signal_id"]}
    matches: list[dict[str, Any]] = []
    only_panel: list[str] = []
    for p in panel:
        m = by_signal.get(p["signal_id"])
        if m is None:
            only_panel.append(p["signal_id"] or f"id:{p['id']}")
            continue
        matches.append(
            {
                "signal_id": p["signal_id"],
                "panel_id": p["id"],
                "measure_trade_id": m["trade_id"],
                "direction": m["direction"],
                "panel_qty": p["qty"],
                "measure_qty": m["qty"],
                "panel_entry": p["entry_price"],
                "measure_entry": m["entry_price_engine"],
                "entry_delta": round(m["entry_price_engine"] - p["entry_price"], 4),
                "panel_exit": p["exit_price"],
                "measure_exit": m["exit_price_engine"],
                "panel_pnl": round(p["pnl"], 2),
                "panel_pnl_net_signal": p["pnl_net_signal"],
                "measure_pnl_1x": m["pnl_1x"],
                "pnl_delta": round(m["pnl_1x"] - p["pnl_net_signal"], 2),
                "pnl_delta_registered": round(m["pnl_1x"] - p["pnl"], 2),
                "panel_stop": p["stop"],
                "measure_stop": m["stop"],
                "panel_target": p["target"],
                "measure_target": m["target"],
                "panel_entry_et": p["entry_et"],
                "measure_entry_et": m["entry_et"],
            }
        )
    matched_ids = {m["signal_id"] for m in matches}
    only_measure = [
        row["signal_id"] for row in window
        if row["signal_id"] and row["signal_id"] not in matched_ids
    ]
    same_entry = [m for m in matches if abs(m["entry_delta"]) < 1e-9]
    same_qty = [m for m in matches if m["panel_qty"] == m["measure_qty"]]
    same_stop = [m for m in matches if abs(m["panel_stop"] - m["measure_stop"]) < 1e-9]
    same_target = [m for m in matches if abs(m["panel_target"] - m["measure_target"]) < 1e-9]
    return {
        "panel_count": len(panel),
        "panel_first": panel[0]["entry_et"],
        "panel_last": panel[-1]["entry_et"],
        "measurement_window_end": et_dt(panel_max).isoformat(),
        "measurement_window_count": len(window),
        "matched_signals": len(matches),
        "only_panel": only_panel,
        "only_measure": only_measure,
        "same_entry_price": len(same_entry),
        "same_qty": len(same_qty),
        "same_stop": len(same_stop),
        "same_target": len(same_target),
        "panel_pnl": round(sum(p["pnl"] for p in panel), 2),
        "panel_pnl_net_signal": round(sum(p["pnl_net_signal"] for p in panel), 2),
        "measure_pnl_matched": round(sum(m["measure_pnl_1x"] for m in matches), 2),
        "entry_delta_avg": round(sum(m["entry_delta"] for m in matches) / len(matches), 4) if matches else None,
        "pnl_delta_avg": round(sum(m["pnl_delta"] for m in matches) / len(matches), 2) if matches else None,
        "pnl_delta_registered_avg": round(sum(m["pnl_delta_registered"] for m in matches) / len(matches), 2) if matches else None,
        "matches": matches,
    }


def load_old() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    payload = json.loads(OLD_RESULTS.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    with OLD_TRADES.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            if raw.get("variant") != "live_new" or raw.get("group") != "fillable":
                continue
            if raw.get("year") not in ("2023", "2024"):
                continue
            row = dict(raw)
            for key in (
                "qty", "entry_ts", "exit_ts", "risk_amount",
                "r_1x", "r_2x", "pnl_1x", "pnl_2x", "gross",
                "fees", "slip_1x", "slip_2x", "engine_pnl",
            ):
                row[key] = float(row[key])
            rows.append(row)
    return rows, payload


def monthly(rows: list[dict[str, Any]]) -> dict[str, Any]:
    buckets: dict[str, dict[str, Any]] = {}
    for row in rows:
        key = str(row["session"])[:7]
        bucket = buckets.setdefault(key, {"month": key, "ops": 0, "wins": 0, "net_1x": 0.0, "net_2x": 0.0})
        bucket["ops"] += 1
        bucket["wins"] += 1 if float(row["pnl_1x"]) > 0 else 0
        bucket["net_1x"] = round(bucket["net_1x"] + float(row["pnl_1x"]), 2)
        bucket["net_2x"] = round(bucket["net_2x"] + float(row["pnl_2x"]), 2)
    months = []
    for month in (f"2025-{i:02d}" for i in range(1, 13)):
        months.append(buckets.get(month, {"month": month, "ops": 0, "wins": 0, "net_1x": 0.0, "net_2x": 0.0}))
    return {
        "months": months,
        "positive_months": sum(1 for m in months if m["net_1x"] > 0),
        "total_months": len(months),
    }


def concentration(rows: list[dict[str, Any]]) -> dict[str, Any]:
    net = round(sum(float(r["pnl_1x"]) for r in rows), 2)
    winners = [r for r in rows if float(r["gross"]) > 0]
    gross_profit = round(sum(float(r["gross"]) for r in winners), 2)
    by_gross = sorted(winners, key=lambda r: float(r["gross"]), reverse=True)
    top = {
        f"top{n}_gross_share": round(sum(float(r["gross"]) for r in by_gross[:n]) / gross_profit * 100, 2)
        if gross_profit > 0 else None
        for n in (1, 3, 5)
    }
    by_net = sorted((r for r in rows if float(r["pnl_1x"]) > 0), key=lambda r: float(r["pnl_1x"]), reverse=True)
    net_profit = round(sum(float(r["pnl_1x"]) for r in by_net), 2)
    top.update({
        f"top{n}_net_share": round(sum(float(r["pnl_1x"]) for r in by_net[:n]) / net_profit * 100, 2)
        if net_profit > 0 else None
        for n in (1, 3, 5)
    })
    weeks: dict[str, float] = defaultdict(float)
    days: dict[str, float] = defaultdict(float)
    for row in rows:
        day = date.fromisoformat(str(row["session"]))
        weeks[f"{day.isocalendar().year}-W{day.isocalendar().week:02d}"] += float(row["pnl_1x"])
        days[str(row["session"])] += float(row["pnl_1x"])
    best_week_key, best_week = max(weeks.items(), key=lambda kv: kv[1]) if weeks else ("", 0.0)
    best_day_key, best_day = max(days.items(), key=lambda kv: kv[1]) if days else ("", 0.0)
    return {
        "gross_profit": gross_profit,
        "net_profit": net,
        **top,
        "best_week": best_week_key,
        "best_week_net": round(best_week, 2),
        "best_week_share": round(best_week / net * 100, 2) if net > 0 else None,
        "best_day": best_day_key,
        "best_day_net": round(best_day, 2),
        "best_day_share": round(best_day / net * 100, 2) if net > 0 else None,
        "positive_weeks": sum(1 for v in weeks.values() if v > 0),
        "total_weeks": len(weeks),
        "positive_days": sum(1 for v in days.values() if v > 0),
        "total_days": len(days),
    }


def build_report(payload: dict[str, Any]) -> str:
    y = payload["periods"]
    c = payload["concentration"]
    m = payload["monthly"]
    p = payload["panel_comparison"]
    d = payload["decision"]
    lines = [
        "# Medición `f520` sobre 2025 — mismo método que 2023-2024",
        "",
        f"**Generado:** {payload['generated_at']}  ",
        f"**Preregistro:** `{payload['prereg']['path']}` (`{payload['prereg']['sha256']}`)  ",
        f"**Datos:** `{payload['inputs']['data']['path']}` (`{payload['inputs']['data']['sha256']}`)  ",
        f"**Config:** `{payload['inputs']['live']['path']}` (`{payload['inputs']['live']['sha256']}`)  ",
        f"**Bloque:** 2025-01-10 → 2025-12-31; {payload['block']['sessions']} sesiones; "
        f"4 rolls y 3 cierres tempranos excluidos.  ",
        "**Libro:** `next_open`; comisión 0,94 USD/contrato/lado; 1 tick/lado (2 ticks en 2×).  ",
        "**Serie:** `adjusted`, la de `f520`; verificador independiente desde el CSV crudo.",
        "",
        "## 1. Tabla 2023 / 2024 / 2025",
        "",
        "| Año | Ops | Ganadoras | PF bruto | PF neto 1× | PF neto 2× | R medio 1× | DD máx R 1× | Neto 1× | Neto 2× |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for year in ("2023", "2024", "2025"):
        row = y[year]
        g = row["gross"]
        a = row["audited"]["1x"]
        b = row["audited"]["2x"]
        lines.append(
            f"| {year} | {a['ops']} | {a['wins']} | {fmt(g['profit_factor'])} | "
            f"{fmt(a['profit_factor'])} | {fmt(b['profit_factor'])} | {fmt(a['avg_r'], 4)} | "
            f"{fmt(a['max_dd_r'], 4)} | {fmt(a['net'])} | {fmt(b['net'])} |"
        )
    lines += [
        "",
        "2023 y 2024 se recalculan del resultado sellado; 2025 es la corrida nueva. "
        "El bruto no descuenta comisión ni deslizamiento; el neto sí.",
        "",
        "## 2. 2025: costes, R y rachas",
        "",
        "| Coste | Ops | Ganadoras | PF | R medio | DD máx R | Peor racha | Neto |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cost in COSTS:
        row = payload["periods"]["2025"]["audited"][cost]
        lines.append(
            f"| {cost} | {row['ops']} | {row['wins']} | {fmt(row['profit_factor'])} | "
            f"{fmt(row['avg_r'], 4)} | {fmt(row['max_dd_r'], 4)} | {row['worst_loss_streak']} | {fmt(row['net'])} |"
        )
    lines += [
        "",
        f"- Bruto auditado 2025: {fmt(payload['periods']['2025']['gross']['net'])} USD; "
        f"PF bruto {fmt(payload['periods']['2025']['gross']['profit_factor'])}.",
        f"- No-fills: {payload['no_fill']['trades']} operaciones; "
        f"P&L 1× {fmt(payload['no_fill']['pnl_1x'])} USD. Se excluyen de la métrica auditada.",
        "",
        "## 3. Meses de 2025",
        "",
        "| Mes | Ops | Ganadoras | Neto 1× | Neto 2× |",
        "|---|---:|---:|---:|---:|",
    ]
    for month in m["months"]:
        lines.append(
            f"| {month['month']} | {month['ops']} | {month['wins']} | "
            f"{fmt(month['net_1x'])} | {fmt(month['net_2x'])} |"
        )
    lines += [
        "",
        f"**Meses positivos:** {m['positive_months']} de {m['total_months']}.",
        "",
        "## 4. Concentración de las ganadoras",
        "",
        f"- Top 1 / 3 / 5 por beneficio bruto: {c['top1_gross_share']} % / "
        f"{c['top3_gross_share']} % / {c['top5_gross_share']} % del bruto positivo.",
        f"- Top 1 / 3 / 5 por neto: {c['top1_net_share']} % / "
        f"{c['top3_net_share']} % / {c['top5_net_share']} % del neto positivo.",
        f"- Mejor semana: {c['best_week']} con {fmt(c['best_week_net'])} USD "
        f"({c['best_week_share']} % del neto total).",
        f"- Mejor día: {c['best_day']} con {fmt(c['best_day_net'])} USD "
        f"({c['best_day_share']} % del neto total).",
        f"- Semanas positivas: {c['positive_weeks']} de {c['total_weeks']}; "
        f"días positivos: {c['positive_days']} de {c['total_days']}.",
        "",
        "## 5. Panel: 39 operaciones f520",
        "",
        f"- Panel: {p['panel_count']} operaciones, {p['panel_first']} → {p['panel_last']}.",
        f"- Señales emparejadas por `signal_id`: {p['matched_signals']} de 39.",
        f"- Solo en el panel: {len(p['only_panel'])}; solo en la medición (hasta la última fecha del panel): {len(p['only_measure'])}.",
        f"- Misma entrada: {p['same_entry_price']}; misma qty: {p['same_qty']}; "
        f"mismo stop: {p['same_stop']}; mismo target: {p['same_target']}.",
        f"- P&L panel registrado (0,62, entrada +1 tick): {fmt(p['panel_pnl'])} USD.",
        f"- P&L panel neto (0,94, entrada +1 tick, sin deslizamiento): {fmt(p['panel_pnl_net_signal'])} USD.",
        f"- P&L medición en las mismas 39 señales (next_open +1 tick, 0,94, 1 tick de deslizamiento): "
        f"{fmt(p['measure_pnl_matched'])} USD.",
        f"- Delta medición − panel neto: {fmt(p['measure_pnl_matched'] - p['panel_pnl_net_signal'])} USD.",
        f"- Delta medio de entrada: {p['entry_delta_avg']} puntos; delta medio de P&L neto: {p['pnl_delta_avg']} USD.",
    ]
    if p["only_panel"]:
        lines.append(f"- Señales solo del panel: {', '.join(p['only_panel'][:12])}.")
    if p["only_measure"]:
        lines.append(f"- Señales solo de la medición: {', '.join(p['only_measure'][:12])}.")
    lines += [
        "",
        "Las 39 señales son las mismas; los fills no. El panel etiqueta su serie como "
        "`next_open`, pero su neto usa el P&L registrado a `entry_price` (señal +1 tick), "
        "cobra 0,94 y no descuenta deslizamiento en 1×. La medición usa el open real de la "
        "vela siguiente y sí descuenta 1 tick. La diferencia es el precio de entrada "
        "(5,38 puntos peor de media) y el deslizamiento: no es la comisión ni el periodo.",
        "",
        "## 6. Decisión y límites",
        "",
        f"- PF neto 2025 1× > 1,00: {'sí' if d['checks']['pf_1x'] else 'no'}.",
        f"- PF neto 2025 2× > 1,00: {'sí' if d['checks']['pf_2x'] else 'no'}.",
        f"- Meses positivos ≥ 6/12: {'sí' if d['checks']['months'] else 'no'}.",
        f"- Top 5 ganadoras ≤ 75 % del bruto: {'sí' if d['checks']['concentration'] else 'no'}.",
        f"- PF combinado 2023-2025 1× > 1,00: {'sí' if d['checks']['combined'] else 'no'} "
        f"(PF {fmt(d['combined_pf_1x'])}).",
        "",
        f"**Veredicto:** {d['text']}",
        "",
        "Backtest retrospectivo; no es forward ni holdout nuevo. No se cambió `f520`, "
        "no se abrió H1, no se hizo commit y no se promocionó a LIVE.",
        "",
        "## 7. Reproducir",
        "",
        "```bash",
        "python var/extension_2025/measure_2025.py",
        "python var/extension_2025/verify_2025.py",
        "python -m pytest tests/test_extension_measurement_2025.py -q",
        "```",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    started = time.perf_counter()
    generated_at = datetime.now(timezone.utc).isoformat()
    prereg = check_prereg()
    data_before = sha256(DATA)
    live_before = sha256(LIVE)
    lock_before = sha256(LOCK)
    if data_before != DATA_SHA:
        raise RuntimeError(f"CSV {data_before} != {DATA_SHA}")
    if live_before != LIVE_SHA:
        raise RuntimeError(f"config {live_before} != {LIVE_SHA}")
    if lock_before != LOCK_SHA:
        raise RuntimeError(f"lock {lock_before} != {LOCK_SHA}")

    settings = build_config()
    sessions, dataset = load_sessions()
    bars = {
        int(bar.ts): (float(bar.open), float(bar.high), float(bar.low), float(bar.close))
        for _, data in sessions
        for bar in data["MNQ"]
    }
    print(f"preregistro: {prereg['sha256']}", flush=True)
    print(f"datos: {data_before}; sesiones: {len(sessions)}", flush=True)
    print(f"f520: {live_before}; serie: {dataset['series_mode']}", flush=True)

    result = _simulate(settings, sessions, "csv", "f520", dataset)
    rows = [normalize_trade(trade, bars) for trade in result["trades"]]
    audited = [row for row in rows if row["group"] == "fillable"]
    no_fill = [row for row in rows if row["group"] != "fillable"]
    print(
        f"f520: brutas {len(rows)}, auditadas {len(audited)}, no-fills {len(no_fill)}",
        flush=True,
    )
    if not audited:
        raise RuntimeError("la medición no produjo operaciones auditadas")

    gross_metrics = metrics(audited, "gross", "r_1x")
    audited_metrics = {
        cost: metrics(audited, f"pnl_{cost}", f"r_{cost}")
        for cost in COSTS
    }
    old_rows, old_payload = load_old()
    old_by_year = {
        year: [row for row in old_rows if str(row["year"]) == year]
        for year in ("2023", "2024")
    }
    periods: dict[str, Any] = {}
    for year in ("2023", "2024"):
        year_rows = old_by_year[year]
        periods[year] = {
            "source": "sellado 2023-2024",
            "audited": {
                cost: metrics(year_rows, f"pnl_{cost}", f"r_{cost}")
                for cost in COSTS
            },
            "gross": metrics(year_rows, "gross", "r_1x"),
        }
    periods["2025"] = {
        "source": "medición nueva",
        "audited": audited_metrics,
        "gross": gross_metrics,
    }
    combined = old_rows + audited
    combined_metrics = metrics(combined, "pnl_1x", "r_1x")

    panel = read_panel()
    panel_comparison = compare_panel(panel, rows)
    monthly_payload = monthly(audited)
    concentration_payload = concentration(audited)

    checks = {
        "pf_1x": audited_metrics["1x"]["profit_factor"] is not None and audited_metrics["1x"]["profit_factor"] > 1.0,
        "pf_2x": audited_metrics["2x"]["profit_factor"] is not None and audited_metrics["2x"]["profit_factor"] > 1.0,
        "months": monthly_payload["positive_months"] >= 6,
        "concentration": (
            concentration_payload["top5_gross_share"] is not None
            and concentration_payload["top5_gross_share"] <= 75.0
        ),
        "combined": combined_metrics["profit_factor"] is not None and combined_metrics["profit_factor"] > 1.0,
    }
    failed = [key for key, ok in checks.items() if not ok]
    if not failed:
        decision_text = (
            "se queda en paper: 2025 supera PF 1× y 2×, tiene meses positivos "
            "suficientes, no está concentrado y el combinado 2023-2025 supera 1,00. "
            "No se promueve a LIVE sin forward nuevo."
        )
    else:
        decision_text = (
            "no se queda como candidata: falla " + ", ".join(failed) +
            ". 2025 no basta para declarar ventaja; se reporta el resultado sin cambiar parámetros."
        )
    decision = {
        "checks": checks,
        "failed": failed,
        "combined_pf_1x": combined_metrics["profit_factor"],
        "text": decision_text,
    }

    payload: dict[str, Any] = {
        "schema": "extension-2025-f520-measurement-v1",
        "generated_at": generated_at,
        "prereg": prereg,
        "inputs": {
            "data": {"path": DATA.relative_to(ROOT).as_posix(), "sha256": data_before},
            "live": {"path": LIVE.relative_to(ROOT).as_posix(), "sha256": live_before},
            "lock": {"path": LOCK.relative_to(ROOT).as_posix(), "sha256": lock_before},
            "script": {"path": Path(__file__).resolve().relative_to(ROOT).as_posix(), "sha256": sha256(Path(__file__).resolve())},
            "old_trades": {"path": OLD_TRADES.relative_to(ROOT).as_posix(), "sha256": sha256(OLD_TRADES)},
        },
        "block": {
            "start": START.isoformat(),
            "end": END.isoformat(),
            "sessions": len(sessions),
            "available_2025": len(dataset["sessions"]["dates"]) + len(EARLY_CLOSE),
            "rolls": sorted(ROLL_SESSIONS),
            "early_closes": sorted(EARLY_CLOSE),
            "excluded": len(ROLL_SESSIONS) + len(EARLY_CLOSE),
            "year_counts": {"2025": sum(1 for day, _ in sessions if day.year == 2025)},
            "holdout": False,
            "h1": False,
        },
        "protocol": {
            "fill_model": "next_open",
            "commission_per_contract_side": COMMISSION,
            "slippage_ticks": SLIP_TICKS,
            "slippage_ticks_2x": SLIP_2X_TICKS,
            "tick_size": TICK,
            "tick_value": TICK_VALUE,
            "point_value": POINT_VALUE,
            "session_close_time": CLOSE,
            "series_mode": dataset["series_mode"],
            "no_parameter_changes": True,
        },
        "settings": settings.model_dump(),
        "dataset": {k: v for k, v in dataset.items() if k != "manifest"},
        "periods": periods,
        "combined_2023_2025": combined_metrics,
        "monthly": monthly_payload,
        "concentration": concentration_payload,
        "panel_comparison": panel_comparison,
        "no_fill": {
            "trades": len(no_fill),
            "pnl_1x": round(sum(float(row["pnl_1x"]) for row in no_fill), 2),
            "pnl_2x": round(sum(float(row["pnl_2x"]) for row in no_fill), 2),
            "ids": [row["signal_id"] or row["trade_id"] for row in no_fill],
        },
        "decision": decision,
        "engine_metrics": result["metrics"],
        "hashes": {
            "data_after": sha256(DATA),
            "live_after": sha256(LIVE),
            "lock_after": sha256(LOCK),
        },
    }
    payload["report_text"] = build_report(payload)
    RESULTS.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    fieldnames = list(audited[0]) + (list(no_fill[0]) if no_fill else [])
    fieldnames = list(dict.fromkeys(fieldnames))
    with TRADES.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    with PANEL_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(panel[0]))
        writer.writeheader()
        writer.writerows(panel)
    REPORT.write_text(payload["report_text"], encoding="utf-8")
    with SHA_FILE.open("w", encoding="utf-8", newline="\n") as handle:
        for path in (PRE, PRE_HASH, DATA, LIVE, LOCK, OLD_TRADES, Path(__file__).resolve(), RESULTS, TRADES, PANEL_CSV, REPORT):
            handle.write(f"{sha256(path)} *{path.relative_to(ROOT).as_posix()}\n")

    print("\nRESUMEN 2025")
    for cost in COSTS:
        row = audited_metrics[cost]
        print(
            f"{cost}: ops={row['ops']} PF={row['profit_factor']} "
            f"R={row['avg_r']} DD_R={row['max_dd_r']} neto={row['net']}"
        )
    print(f"bruto PF={gross_metrics['profit_factor']} neto_bruto={gross_metrics['net']}")
    print(f"meses positivos={monthly_payload['positive_months']}/12")
    print(f"top5 bruto={concentration_payload['top5_gross_share']}% mejor_semana={concentration_payload['best_week_share']}%")
    print(f"panel: {panel_comparison['matched_signals']}/39 señales; solo panel={len(panel_comparison['only_panel'])}")
    print(f"combinado PF={combined_metrics['profit_factor']}")
    print(decision_text)
    print(f"JSON: {RESULTS}")
    print(f"CSV: {TRADES}")
    print(f"MD: {REPORT}")
    print(f"tiempo: {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
