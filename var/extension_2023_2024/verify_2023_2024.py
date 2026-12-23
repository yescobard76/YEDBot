#!/usr/bin/env python3
"""Verificación independiente de la medición 2023-2024.

No importa el motor de backtest ni el medidor. Reconstruye cada operación
desde el CSV raw, aplica los costes y compara con el reporte.
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "var/extension_2023_2024"
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2024.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
LOCK = ROOT / "docs/protocolo_backtest.lock.json"
DATA_CONFIG = ROOT / "data/config.json"
PRE = OUT / "PREREGISTRO_MEDICION_2023_2024_REPO_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_MEDICION_2023_2024_REPO_20261213.md.sha256"
RESULTS = OUT / "medicion_2023_2024_repo.json"
TRADES = OUT / "trades_2023_2024_repo.csv"
REPORT = OUT / "REPORTE_MEDICION_2023_2024_REPO.md"
REPORT_VERIFY = OUT / "VERIFICACION_MEDICION_2023_2024_REPO.txt"
START = "2023-01-10"
END = "2025-01-08"
EARLY = {"2023-07-03", "2023-11-24", "2024-07-03", "2024-11-29", "2024-12-24"}
ROLLS = {
    "2023-03-09", "2023-06-08", "2023-09-07", "2023-12-07",
    "2024-03-07", "2024-06-13", "2024-09-12", "2024-12-12",
}
TICK = 0.25
TICK_VALUE = 0.50
POINT_VALUE = 2.0
COMMISSION = 0.94
SLIP = 1
SLIP_2X = 2
LIVE_CLOSE_MIN = 15 * 60 + 5 + 60
ORIG_CLOSE_MIN = 15 * 60 + 55
ET = ZoneInfo("America/New_York")
PERIODS = ("full", "2023-2024", "2023", "2024", "2025")
INITIAL = 25_000.0
COSTS = ("1x", "2x")
LINES: list[str] = []
ERRORS: list[str] = []


def check(cond: bool, text: str) -> None:
    LINES.append(("PASS " if cond else "FAIL ") + text)
    if not cond:
        ERRORS.append(text)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def et_dt(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, tz=ET)


def et_minutes(ts: int) -> int:
    dt = et_dt(ts)
    return dt.hour * 60 + dt.minute


def load_bars() -> dict[int, tuple[float, float, float, float]]:
    bars: dict[int, tuple[float, float, float, float]] = {}
    with DATA.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row.get("symbol") != "MNQ":
                continue
            dt = datetime.fromisoformat(row["timestamp"])
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            bars[int(dt.timestamp())] = (
                float(row["open"]),
                float(row["high"]),
                float(row["low"]),
                float(row["close"]),
            )
    return bars


def touches(level: float, bar: tuple[float, float, float, float] | None, direction: str) -> bool:
    if bar is None:
        return False
    if direction == "long":
        return bar[2] - 1e-9 <= level
    return bar[1] + 1e-9 >= level


def strict_fill(level: float, direction: str, start: int, end: int, bars) -> bool:
    ts = start
    while ts <= end:
        if touches(level, bars.get(ts), direction):
            return True
        ts += 60
    return False


def replay_exit(
    entry_ts: int,
    stop: float,
    target: float,
    direction: str,
    bars: dict[int, tuple[float, float, float, float]],
    close_min: int = LIVE_CLOSE_MIN,
) -> tuple[str, float, int, bool, bool]:
    """Reconstruye la salida con las velas MNQ raw.

    Reproduce el orden del motor: SL/TP en la vela, después cierre de sesión.
    Si SL y TP coinciden, gana SL. Gap de stop: open. Gap de target: open
    favorable. Con cierre 16:05 no hay vela a las 16:05: el motor cierra con
    la última vela RTH (15:59) y sale a las 16:00.
    """
    ts = entry_ts
    prev_ts = None
    prev_bar = None
    while True:
        bar = bars.get(ts)
        if bar is None:
            if prev_bar is not None and close_min > et_minutes(prev_ts):
                return "session_close", prev_bar[3], ts, False, False
            raise RuntimeError(f"falta vela en {ts}")
        if direction == "long":
            hit_stop = bar[2] <= stop
            hit_target = bar[1] >= target
            gap_stop = bar[0] < stop
            gap_target = bar[0] > target
        else:
            hit_stop = bar[1] >= stop
            hit_target = bar[2] <= target
            gap_stop = bar[0] > stop
            gap_target = bar[0] < target
        if hit_stop or hit_target:
            if hit_stop:
                return (
                    "stop_loss",
                    bar[0] if gap_stop else stop,
                    ts,
                    gap_stop,
                    gap_target and hit_target,
                )
            return (
                "take_profit",
                bar[0] if gap_target else target,
                ts,
                gap_stop,
                gap_target,
            )
        if et_minutes(ts) >= close_min:
            return "session_close", bar[3], ts + 60, False, False
        prev_ts = ts
        prev_bar = bar
        ts += 60
        if et_dt(ts).date() != et_dt(entry_ts).date():
            raise RuntimeError(f"salida fuera de sesión {entry_ts}")


def metrics(rows: list[dict], pnl_key: str, r_key: str) -> dict:
    ordered = sorted(
        rows,
        key=lambda row: (int(row["exit_ts"]), int(row["entry_ts"]), str(row["trade_id"])),
    )
    pnls = [float(row[pnl_key]) for row in ordered]
    rs = [float(row[r_key]) for row in ordered]
    n = len(pnls)
    gp = round(sum(p for p in pnls if p > 0), 2)
    gl = round(-sum(p for p in pnls if p < 0), 2)
    pf = round(gp / gl, 4) if gl > 0 else None
    wins = sum(1 for p in pnls if p > 0)
    losses = sum(1 for p in pnls if p < 0)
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
        "breakeven": n - wins - losses,
        "win_rate": round(wins / n * 100, 2) if n else None,
        "gross_profit": gp,
        "gross_loss": gl,
        "net": round(sum(pnls), 2),
        "profit_factor": pf,
        "avg_r": round(sum(rs) / n, 4) if n else None,
        "total_r": round(sum(rs), 4),
        "max_dd_r": round(dd, 4),
        "worst_loss_streak": worst,
    }


def close(a: float | None, b: float | None, tol: float) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


def main() -> int:
    if not RESULTS.exists() or not TRADES.exists() or not REPORT.exists():
        print("FAIL faltan resultados, trades o reporte")
        return 1
    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    results = payload.get("variants") or {}
    settings = {name: (results.get(name) or {}).get("settings") or {} for name in ("live_new", "original")}

    check(payload.get("schema") == "extension-2023-2024-measurement-v1", "schema de medición")
    check(sha256(PRE) == PRE_HASH.read_text(encoding="utf-8").split()[0], "hash del pre-registro")
    check(payload["prereg"]["sha256"] == sha256(PRE), "pre-registro citado")
    check(sha256(DATA) == payload["inputs"]["data"]["sha256"], "hash del CSV")
    check(sha256(LIVE) == payload["inputs"]["live"]["sha256"], "hash de la config viva")
    check(sha256(LOCK) == payload["inputs"]["lock"]["sha256"], "hash del lock")
    check(sha256(DATA_CONFIG) == payload["inputs"]["original"]["sha256"], "hash de la original del repo")
    check(payload["inputs"]["original"]["path"] == "data/config.json", "original = data/config.json")
    check(payload["inputs"]["original"]["sha256"] == "9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f", "original 9bf4")
    check(payload["inputs"]["lock"]["role"] == "protocol-version", "lock solo versión")
    check(sha256(LIVE) == payload["hashes"]["live_after"], "config viva intacta después")
    check(sha256(DATA_CONFIG) == payload["hashes"]["data_config_after"], "data/config intacto después")
    check(payload["hashes"]["configs_unchanged"] is True, "configs_unchanged=true")
    check(payload["inputs"]["data"]["sha256"] == "8a3c1395d7fc04541ed788b94e595c50aa78d6bdaa0c10fba34894ab46452aa0", "CSV 8a3c")
    check(payload["inputs"]["live"]["sha256"] == "f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421", "live f520")
    check(payload["inputs"]["lock"]["sha256"] == "55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c", "lock 55d8")

    cfg = json.loads(LIVE.read_text(encoding="utf-8"))
    check(cfg.get("mode") == "paper", "8765 mode=paper")
    check(cfg.get("live", {}).get("live_enabled") is False, "8765 live_enabled=false")
    check(sha256(LIVE) == "f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421", "8765 config no tocada")

    live_s = settings["live_new"]
    orig_s = settings["original"]
    live_r, orig_r = live_s.get("risk", {}), orig_s.get("risk", {})
    live_x, orig_x = live_s.get("execution", {}), orig_s.get("execution", {})
    live_t, orig_t = live_s.get("strategy", {}), orig_s.get("strategy", {})
    live_m, orig_m = live_s.get("smt", {}), orig_s.get("smt", {})

    check((live_r.get("risk_per_trade_pct"), live_r.get("max_daily_loss_pct"), live_r.get("max_trades_per_day")) == (2.0, 6.0, 5), "live 2/6/5")
    check((live_r.get("max_contracts"), live_r.get("max_sl_ticks")) == (15, 350), "live 15/350")
    check(live_r.get("trade_window_end") == "15:45" and live_r.get("session_close_time") == "16:05", "live 15:45/16:05")
    check(live_t.get("entry_reference") == "or_mid" and live_t.get("tp_rr") == 3.0, "live or_mid/TP3")
    check(live_t.get("entry_trigger") == "touch" and live_t.get("retest_tolerance_ticks") == 24 and live_t.get("setup_validity_minutes") == 210, "live touch/24/210")
    check(live_m.get("require_recovery") is False and live_t.get("require_recovery_close") is True, "live SMT sin recuperación")
    check((orig_r.get("risk_per_trade_pct"), orig_r.get("max_daily_loss_pct"), orig_r.get("max_trades_per_day")) == (1.0, 3.0, 3), "original 1/3/3")
    check((orig_r.get("max_contracts"), orig_r.get("max_sl_ticks")) == (10, 300), "original 10/300")
    check(orig_t.get("setup_validity_minutes") == 210 and orig_t.get("retest_tolerance_ticks") == 24, "original 210/24")
    check(orig_t.get("tp_rr") == 3.0, "original TP3")
    check(orig_r.get("trade_window_end") == "15:30" and orig_r.get("session_close_time") == "15:55", "original 15:30/15:55")
    check(orig_t.get("entry_reference") == "or_mid" and orig_t.get("entry_trigger") == "close", "original or_mid/close")
    check(orig_m.get("require_recovery") is True and orig_t.get("require_recovery_close") is True, "original SMT con recuperación")
    check(live_x.get("fill_model") == "next_open" and orig_x.get("fill_model") == "next_open", "ambas next_open")
    check(live_x.get("commission_per_contract_side") == COMMISSION and orig_x.get("commission_per_contract_side") == COMMISSION, "comisión 0,94")
    check(live_x.get("slippage_ticks") == SLIP and orig_x.get("slippage_ticks") == SLIP, "slip 1×")
    check(live_x.get("tick_size") == TICK and live_x.get("tick_value") == TICK_VALUE and live_x.get("point_value") == POINT_VALUE, "tick/point MNQ")
    check(live_s.get("mode") == "paper" and live_s.get("live", {}).get("live_enabled") is False, "live_new paper")

    block = payload["block"]
    check(block["start"] == START and block["end"] == END, "bloque 2023-01-10..2025-01-08")
    check(block["sessions"] == 489, "489 sesiones evaluables")
    check(block["data_sessions"] == 502, "502 sesiones de datos")
    check(block["excluded"] == 13, "13 exclusiones (8 rolls + 5 early)")
    check(block["rolls"] == sorted(ROLLS), "rolls declarados")
    check(block["early_closes"] == sorted(EARLY), "early closes declarados")
    check(sum(block["year_counts"].values()) == 489, "suma de años 489")
    check(block["year_counts"]["2023"] + block["year_counts"]["2024"] == 484, "2023-2024 = 484")
    check(block["year_counts"]["2025"] == 5, "tramo 2025 = 5")
    check(block["holdout"] is False and block["w1_w6"] is False, "sin H1 ni W1-W6")
    check(payload["protocol"]["period_primary"] == "2023-2024", "periodo primario 2023-2024")
    check(payload["protocol"]["original_source"] == "data/config.json", "original = data/config.json")
    check(payload["protocol"]["session_close_time"] == "16:05", "live cierre 16:05")
    check(payload["protocol"]["original_session_close_time"] == "15:55", "original cierre 15:55")

    bars = load_bars()
    check(len(bars) > 100_000, "barras raw cargadas")
    rows = list(csv.DictReader(TRADES.open(newline="", encoding="utf-8")))
    check(len(rows) > 0, "CSV de trades no vacío")
    check(all(row["variant"] in ("live_new", "original") for row in rows), "variantes válidas")

    audited_by: dict[tuple[str, str, str], list[dict]] = {}
    gross_by: dict[str, list[dict]] = {}
    nofill_by: dict[str, list[dict]] = {}
    for row in rows:
        t = int(row["entry_ts"])
        x = int(row["exit_ts"])
        session = et_dt(t).date().isoformat()
        check(START <= session <= END, f"{row['trade_id']}: sesión en bloque")
        check(session not in ROLLS and session not in EARLY, f"{row['trade_id']}: sin roll/early")
        check(session != "2025-01-09", f"{row['trade_id']}: sin 2025-01-09")
        direction = row["direction"]
        bar = bars.get(t)
        check(bar is not None, f"{row['trade_id']}: vela de entrada existe")
        if bar is None:
            continue
        raw_entry = bar[0]
        expected_entry = round((raw_entry + (TICK if direction == "long" else -TICK)) / TICK) * TICK
        check(close(float(row["entry_price_engine"]), expected_entry, 1e-6), f"{row['trade_id']}: entrada next_open+slip")
        close_min = LIVE_CLOSE_MIN if row["variant"] == "live_new" else ORIG_CLOSE_MIN
        reason, raw_exit, replayed_exit, gap_stop, gap_target = replay_exit(
            t, float(row["stop"]), float(row["target"]), direction, bars, close_min
        )
        check(reason == row["exit_reason"], f"{row['trade_id']}: motivo de salida {reason}")
        check(replayed_exit == x, f"{row['trade_id']}: ts de salida {replayed_exit}")
        check(close(float(row["raw_exit"]), raw_exit, 1e-6), f"{row['trade_id']}: precio de salida raw")
        check((str(row["gap_stop"]).strip().lower() in ("true", "1")) == gap_stop, f"{row['trade_id']}: gap stop")
        check((str(row["gap_target"]).strip().lower() in ("true", "1")) == gap_target, f"{row['trade_id']}: gap target")
        qty = int(row["qty"])
        sign = 1 if direction == "long" else -1
        gross = round((raw_exit - raw_entry) * POINT_VALUE * qty * sign, 2)
        fees = round(COMMISSION * 2 * qty, 2)
        pnl1 = round(gross - fees - SLIP * TICK_VALUE * 2 * qty, 2)
        pnl2 = round(gross - fees - SLIP_2X * TICK_VALUE * 2 * qty, 2)
        check(close(float(row["gross"]), gross, 0.01), f"{row['trade_id']}: bruto")
        check(close(float(row["fees"]), fees, 0.01), f"{row['trade_id']}: comisión")
        check(close(float(row["pnl_1x"]), pnl1, 0.01), f"{row['trade_id']}: P&L 1×")
        check(close(float(row["pnl_2x"]), pnl2, 0.01), f"{row['trade_id']}: P&L 2×")
        check(close(float(row["pnl_2x"]), float(row["pnl_1x"]) - qty * 1.0, 0.01), f"{row['trade_id']}: extra 2× = 1 USD/contrato")
        risk = round(qty * abs(expected_entry - float(row["stop"])) / TICK * TICK_VALUE, 2)
        check(close(float(row["risk_amount"]), risk, 0.02), f"{row['trade_id']}: risk_amount")
        check(close(float(row["r_1x"]), pnl1 / risk if risk else 0.0, 0.0001), f"{row['trade_id']}: R 1×")
        check(close(float(row["r_2x"]), pnl2 / risk if risk else 0.0, 0.0001), f"{row['trade_id']}: R 2×")
        fillable = strict_fill(float(row["signal_entry"]), direction, t, x, bars)
        expected_group = "fillable" if fillable else "never_fillable_before_exit"
        check(row["group"] == expected_group, f"{row['trade_id']}: grupo estricto")
        check(int(row["qty"]) <= int(live_r["max_contracts"] if row["variant"] == "live_new" else orig_r["max_contracts"]), f"{row['trade_id']}: max contratos")
        check(float(row["stop_ticks_signal"]) <= float(live_r["max_sl_ticks"] if row["variant"] == "live_new" else orig_r["max_sl_ticks"]), f"{row['trade_id']}: max stop")
        window = 15 * 60 + 45 if row["variant"] == "live_new" else 15 * 60 + 30
        check(10 * 60 <= et_minutes(t) <= window, f"{row['trade_id']}: ventana de entrada")
        if row["group"] == "fillable":
            audited_by.setdefault((row["variant"], row["year"], "1x"), []).append(
                {**row, "_pnl": pnl1, "_r": pnl1 / risk if risk else 0.0}
            )
            audited_by.setdefault((row["variant"], row["year"], "2x"), []).append(
                {**row, "_pnl": pnl2, "_r": pnl2 / risk if risk else 0.0}
            )
            gross_by.setdefault(row["variant"], []).append(
                {**row, "_pnl": pnl1, "_r": pnl1 / risk if risk else 0.0}
            )
        else:
            nofill_by.setdefault(row["variant"], []).append(row)

    # Reglas de frecuencia y de racha: se comprueban sobre las filas auditadas.
    for variant in ("live_new", "original"):
        group_rows = [row for row in rows if row["variant"] == variant and row["group"] == "fillable"]
        by_day: dict[str, int] = {}
        for row in group_rows:
            day = et_dt(int(row["entry_ts"])).date().isoformat()
            by_day[day] = by_day.get(day, 0) + 1
        limit = 5 if variant == "live_new" else 3
        check(all(n <= limit for n in by_day.values()), f"{variant}: máximo de operaciones/día")
        check(len({row["trade_id"] for row in group_rows}) == len(group_rows), f"{variant}: ids únicos")

    # Reglas de riesgo sobre el libro completo del motor, no solo el auditado.
    # El equity y el día salen del P&L del motor; el riesgo, del fill y el stop.
    for variant in ("live_new", "original"):
        vr = results[variant]
        all_rows = [row for row in rows if row["variant"] == variant]
        all_rows.sort(key=lambda r: (int(r["entry_ts"]), int(r["exit_ts"]), str(r["trade_id"])))
        risk_pct = float(vr["settings"]["risk"]["risk_per_trade_pct"])
        loss_pct = float(vr["settings"]["risk"]["max_daily_loss_pct"])
        max_trades = int(vr["settings"]["risk"]["max_trades_per_day"])
        max_contracts = int(vr["settings"]["risk"]["max_contracts"])
        max_sl = float(vr["settings"]["risk"]["max_sl_ticks"])
        cooldown = int(vr["settings"]["risk"]["cooldown_minutes"]) * 60
        max_concurrent = int(vr["settings"]["risk"].get("max_concurrent_positions", 1))
        for row in all_rows:
            entry = int(row["entry_ts"])
            day = row["session"]
            same_day_prior = [
                r for r in all_rows
                if r["session"] == day
                and r["trade_id"] != row["trade_id"]
                and int(r["exit_ts"]) <= entry
            ]
            prior_sessions_pnl = sum(
                float(r["engine_pnl"]) for r in all_rows if r["session"] < day
            )
            day_pnl = sum(float(r["engine_pnl"]) for r in same_day_prior)
            day_start_equity = INITIAL + prior_sessions_pnl
            equity = day_start_equity + day_pnl
            check(
                float(row["risk_amount"]) <= equity * risk_pct / 100.0 + 0.02,
                f"{variant} {row['trade_id']}: riesgo <= {risk_pct}% del equity",
            )
            check(
                day_pnl >= -day_start_equity * loss_pct / 100.0 - 0.02,
                f"{variant} {row['trade_id']}: pérdida diaria <= {loss_pct}%",
            )
            check(
                len(same_day_prior) < max_trades,
                f"{variant} {row['trade_id']}: máximo {max_trades} operaciones/día (motor)",
            )
            check(
                int(row["qty"]) <= max_contracts,
                f"{variant} {row['trade_id']}: máximo {max_contracts} contratos (motor)",
            )
            check(
                float(row["stop_ticks_signal"]) <= max_sl,
                f"{variant} {row['trade_id']}: stop <= {max_sl:.0f} ticks (motor)",
            )
            if same_day_prior:
                last_exit = max(int(r["exit_ts"]) for r in same_day_prior)
                check(
                    entry - last_exit >= cooldown,
                    f"{variant} {row['trade_id']}: cooldown {cooldown // 60} min",
                )
                check(
                    max_concurrent >= 1 and entry > last_exit,
                    f"{variant} {row['trade_id']}: sin solapamiento (max {max_concurrent})",
                )

    for variant in ("live_new", "original"):
        vr = results[variant]
        gross_rows = gross_by.get(variant, [])
        check(vr["gross"]["ops"] == len([r for r in rows if r["variant"] == variant]), f"{variant}: ops brutas")
        check(vr["no_fill"]["trades"] == len(nofill_by.get(variant, [])), f"{variant}: no-fills")
        for period in PERIODS:
            for cost in COSTS:
                subset = [
                    row for (v, year, c), data in audited_by.items()
                    if v == variant
                    and c == cost
                    and (
                        period == "full"
                        or (period == "2023-2024" and year in ("2023", "2024"))
                        or year == period
                    )
                    for row in data
                ]
                m = metrics(subset, "_pnl", "_r")
                expected = vr["audited"][period][cost]
                for key, tol in (
                    ("ops", 0),
                    ("wins", 0),
                    ("net", 0.02),
                    ("profit_factor", 0.01),
                    ("avg_r", 0.001),
                    ("max_dd_r", 0.001),
                    ("worst_loss_streak", 0),
                ):
                    check(close(m[key], expected[key], tol), f"{variant}/{period}/{cost}: {key} {m[key]} == {expected[key]}")

    l1 = results["live_new"]["audited"]["2023-2024"]["1x"]
    l2 = results["live_new"]["audited"]["2023-2024"]["2x"]
    o1 = results["original"]["audited"]["2023-2024"]["1x"]
    o2 = results["original"]["audited"]["2023-2024"]["2x"]
    beats = l1["profit_factor"] is not None and o1["profit_factor"] is not None and l1["profit_factor"] > o1["profit_factor"]
    survives = l2["profit_factor"] is not None and l2["profit_factor"] > 1.0
    check(payload["decision"]["keep_live_new"] == (beats and survives), "decisión keep_live_new")
    check(payload["decision"]["beats_pf_1x"] == beats, "decisión beats 1×")
    check(payload["decision"]["survives_pf_2x"] == survives, "decisión aguanta 2×")
    if l2["profit_factor"] <= 1.0 and o2["profit_factor"] <= 1.0:
        check("Ninguna" in payload["decision"]["text"], "declara que ninguna aguanta 2×")

    check(REPORT.exists() and "Medición 2023-2024" in REPORT.read_text(encoding="utf-8"), "reporte presente")
    check(len(rows) == sum(1 for _ in csv.DictReader(TRADES.open(newline="", encoding="utf-8"))), "CSV de trades completo")

    total = len(LINES)
    passed = sum(1 for line in LINES if line.startswith("PASS"))
    LINES.append("")
    LINES.append(f"RESUMEN: {passed}/{total} PASS; {len(ERRORS)} FAIL")
    if ERRORS:
        LINES.append("FALLOS:")
        LINES.extend(f"- {error}" for error in ERRORS)
    REPORT_VERIFY.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    print("\n".join(LINES[-8:]))
    return 0 if not ERRORS else 1


if __name__ == "__main__":
    raise SystemExit(main())
