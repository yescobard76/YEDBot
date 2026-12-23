"""Verificador independiente de TP3 vs TP2 vs TP3,5.

No importa el medidor ni el motor. Lee el CSV de barras, el CSV de operaciones
y el JSON de resultados, y reconstruye cada salida, P&L, R y agregado desde
cero. También comprueba que TP3 reproduce la pasada sellada del motor.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
PRE = OUT / "PREREGISTRO_TP2_VS_TP3_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_TP2_VS_TP3_20261213.md.sha256"
BARS_CSV = OUT / "bars_usadas.csv"
SCAN_CSV = OUT / "scan_tp3_trades.csv"
TRADES_CSV = OUT / "trades_por_brazo.csv"
RESULTS = OUT / "resultados.json"
REPORT = OUT / "VERIFICACION_TP2_VS_TP3.txt"

EXPECTED_PREREG_SHA = "b2da581abfbbf7242d0a39de858f3aa442d9f4779cb7848ee93ccb906d5d95be"
EXPECTED_DATA_SHA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_CONFIG_SHA = "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
TICK = 0.25
TICK_VALUE = 0.50
POINT = 2.0
COMMISSION = 0.94
SLIP = 1
SLIP_2X = 2
ET = ZoneInfo("America/New_York")
ARMS = {"tp3": 3.0, "tp2": 2.0, "tp35": 3.5}
ARM_ORDER = ("tp3", "tp2", "tp35")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def et_date(ts: int) -> str:
    return datetime.fromtimestamp(ts, ET).date().isoformat()


def et_minutes(ts: int) -> int:
    dt = datetime.fromtimestamp(ts, ET)
    return dt.hour * 60 + dt.minute


def check_prereg() -> dict[str, Any]:
    line = PRE_HASH.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    if Path(rel.strip().lstrip("*")).name != PRE.name:
        raise AssertionError(f"sidecar apunta a {rel}")
    actual = sha256(PRE)
    if actual != digest or actual != EXPECTED_PREREG_SHA:
        raise AssertionError(f"pre-registro alterado: {actual}")
    return {"path": PRE.relative_to(ROOT).as_posix(), "sha256": actual}


def load_bars() -> tuple[dict[int, dict[str, float]], dict[str, int]]:
    bars: dict[int, dict[str, float]] = {}
    last_by_day: dict[str, int] = {}
    with BARS_CSV.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            ts = int(float(row["ts"]))
            bars[ts] = {
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
            }
            day = et_date(ts)
            last_by_day[day] = max(last_by_day.get(day, 0), ts)
    if not bars:
        raise AssertionError("CSV de barras vacío")
    return bars, last_by_day


def load_rows(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            row: dict[str, Any] = {}
            for key, value in raw.items():
                if key in {"entry_ts", "exit_ts", "qty", "planned_qty", "duration_sec"}:
                    row[key] = int(float(value))
                elif key in {
                    "entry_price", "exit_price", "stop", "target", "pnl", "pnl_1x",
                    "pnl_2x", "gross", "gross_pnl", "fees", "slip_1x", "slip_2x",
                    "r_multiple", "risk_amount", "r_1x", "r_2x", "mfe_r", "mae_r",
                    "mfe_usd", "mae_usd", "signal_entry", "planned_risk_amount",
                    "engine_pnl", "engine_gross_pnl", "raw_entry", "raw_exit",
                    "price_offset", "entry_unrounded", "risk_unrounded",
                }:
                    row[key] = float(value)
                elif key in {"gap_stop", "gap_target", "ambiguous_bar"}:
                    row[key] = str(value).lower() == "true"
                else:
                    row[key] = value
            rows.append(row)
    return rows


def target_for(row: dict[str, Any], arm_r: float) -> float:
    sign = 1 if row["direction"] == "long" else -1
    offset = float(row.get("price_offset") or 0.0)
    entry = float(row.get("entry_unrounded") or row["signal_entry"])
    risk = float(row.get("risk_unrounded") or 0.0)
    if risk <= 0:
        risk = abs(float(row["signal_entry"]) - float(row["stop"]))
    return round(entry + sign * arm_r * risk - offset, 2) + offset


def reconstruct(row: dict[str, Any], bars: dict[int, dict[str, float]], last_by_day: dict[str, int]) -> dict[str, Any]:
    sign = 1 if row["direction"] == "long" else -1
    entry_ts = int(row["entry_ts"])
    entry_bar = bars[entry_ts]
    entry_price = round(round((entry_bar["open"] + sign * TICK) / TICK) * TICK, 2)
    target = target_for(row, ARMS[row["arm"]])
    stop = float(row["stop"])
    last_ts = last_by_day[row["session"]]
    ts = entry_ts
    exit_ts: int | None = None
    reason: str | None = None
    raw_exit: float | None = None
    gap_stop = gap_target = False
    while ts <= last_ts:
        bar = bars.get(ts)
        if bar is None:
            raise AssertionError(f"{row['signal_id']}: falta vela {ts}")
        if sign == 1:
            hit_stop = bar["low"] <= stop
            hit_target = bar["high"] >= target
            gap_stop = bar["open"] < stop
            gap_target = bar["open"] > target
        else:
            hit_stop = bar["high"] >= stop
            hit_target = bar["low"] <= target
            gap_stop = bar["open"] > stop
            gap_target = bar["open"] < target
        if hit_stop:
            raw_exit = bar["open"] if gap_stop else stop
            exit_ts = ts
            reason = "stop_loss"
            break
        if hit_target:
            raw_exit = bar["open"] if gap_target else target
            exit_ts = ts
            reason = "take_profit"
            break
        if et_minutes(ts) >= 15 * 60 + 55:
            raw_exit = bar["close"]
            exit_ts = ts + 60
            reason = "session_close"
            break
        ts += 60
    if raw_exit is None or exit_ts is None or reason is None:
        bar = bars[last_ts]
        raw_exit = bar["close"]
        exit_ts = last_ts + 60
        reason = "session_close"
    qty = int(row["qty"])
    gross = round((raw_exit - entry_bar["open"]) * POINT * qty * sign, 2)
    fees = round(COMMISSION * 2 * qty, 2)
    slip_1x = round(SLIP * TICK_VALUE * 2 * qty, 2)
    slip_2x = round(SLIP_2X * TICK_VALUE * 2 * qty, 2)
    pnl_1x = round(gross - fees - slip_1x, 2)
    pnl_2x = round(gross - fees - slip_2x, 2)
    risk = float(row["risk_amount"])
    return {
        "entry_price": entry_price,
        "target": target,
        "exit_ts": exit_ts,
        "exit_reason": reason,
        "raw_exit": round(raw_exit, 4),
        "gap_stop": gap_stop,
        "gap_target": gap_target,
        "gross": gross,
        "fees": fees,
        "slip_1x": slip_1x,
        "slip_2x": slip_2x,
        "pnl_1x": pnl_1x,
        "pnl_2x": pnl_2x,
        "r_1x": round(pnl_1x / risk, 6) if risk else 0.0,
        "r_2x": round(pnl_2x / risk, 6) if risk else 0.0,
    }


def metrics(rows: list[dict[str, Any]], pnl_key: str = "pnl_1x", r_key: str = "r_1x") -> dict[str, Any]:
    pnls = [float(row[pnl_key]) for row in rows]
    rs = [float(row[r_key]) for row in rows]
    grosses = [float(row["gross"]) for row in rows]
    gp = round(sum(n for n in pnls if n > 0), 2)
    gl = round(-sum(n for n in pnls if n < 0), 2)
    raw_gp = round(sum(n for n in grosses if n > 0), 2)
    raw_gl = round(-sum(n for n in grosses if n < 0), 2)
    cum = peak = dd = 0.0
    for row in sorted(rows, key=lambda r: (int(r["exit_ts"]), int(r["entry_ts"]), str(r["signal_id"]))):
        cum += float(row[r_key])
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    reached = [row for row in rows if float(row["mfe_r"]) >= 1.0]
    giveback = [max(0.0, float(row["mfe_r"]) - float(row[r_key])) for row in reached]
    reasons = Counter(str(row["exit_reason"]) for row in rows)
    return {
        "ops": len(rows),
        "wins": sum(1 for n in pnls if n > 0),
        "losses": sum(1 for n in pnls if n < 0),
        "gross_pf": round(raw_gp / raw_gl, 4) if raw_gl else None,
        "net": round(sum(pnls), 2),
        "profit_factor": round(gp / gl, 4) if gl else None,
        "avg_r": round(sum(rs) / len(rs), 4) if rs else None,
        "max_dd_r": round(dd, 4),
        "take_profit": reasons.get("take_profit", 0),
        "stop_loss": reasons.get("stop_loss", 0),
        "session_close": reasons.get("session_close", 0),
        "time": reasons.get("time", 0),
        "reached_1r": len(reached),
        "reached_15r": sum(1 for row in rows if float(row["mfe_r"]) >= 1.5),
        "reached_2r": sum(1 for row in rows if float(row["mfe_r"]) >= 2.0),
        "giveback_1r_to_loss": sum(1 for row in reached if float(row[pnl_key]) < 0),
        "giveback_1r_total_r": round(sum(giveback), 4),
        "giveback_1r_mean_r": round(sum(giveback) / len(giveback), 4) if giveback else None,
    }


def compare(got: Any, expected: Any, tol: float = 1e-9) -> bool:
    if isinstance(got, (int, float)) and isinstance(expected, (int, float)):
        return abs(float(got) - float(expected)) <= tol
    return got == expected


def main() -> int:
    failures: list[str] = []
    checks: list[str] = []

    def ok(msg: str) -> None:
        checks.append(msg)
        print(f"[OK] {msg}")

    def fail(msg: str) -> None:
        failures.append(msg)
        print(f"[FALLO] {msg}")

    try:
        prereg = check_prereg()
        ok(f"pre-registro sellado {prereg['sha256']}")
    except Exception as exc:  # noqa: BLE001
        fail(f"pre-registro: {exc}")

    if sha256(DATA) != EXPECTED_DATA_SHA:
        fail("hash de datos distinto")
    else:
        ok("hash de datos")
    if sha256(LIVE) != EXPECTED_CONFIG_SHA:
        fail("hash de config distinto")
    else:
        ok("hash de config")

    try:
        bars, last_by_day = load_bars()
        rows = load_rows(TRADES_CSV)
        scan = load_rows(SCAN_CSV)
        payload = json.loads(RESULTS.read_text(encoding="utf-8"))
        ok(f"barras={len(bars)} filas={len(rows)} scan={len(scan)}")
    except Exception as exc:  # noqa: BLE001
        fail(f"lectura: {exc}")
        REPORT.write_text("\n".join(checks + ["", "FALLOS:", *failures]), encoding="utf-8")
        return 1

    by_arm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_arm[str(row["arm"])].append(row)
    if set(by_arm) != set(ARM_ORDER):
        fail(f"brazos {sorted(by_arm)} != {list(ARM_ORDER)}")
    else:
        ok("tres brazos presentes")
    if len(scan) != len(by_arm["tp3"]):
        fail(f"scan {len(scan)} != TP3 {len(by_arm['tp3'])}")
    else:
        ok(f"TP3 y scan con {len(scan)} operaciones")

    # Cohortes idénticos: misma señal, entrada, qty, stop y nivel de señal.
    by_signal: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        by_signal[str(row["signal_id"])][str(row["arm"])] = row
    cohort_bad: list[str] = []
    for signal_id, arms in by_signal.items():
        if set(arms) != set(ARM_ORDER):
            cohort_bad.append(f"{signal_id}: brazos {sorted(arms)}")
            continue
        base = arms["tp3"]
        for arm in ("tp2", "tp35"):
            for key in ("entry_ts", "direction", "qty", "stop", "signal_entry", "session"):
                if base[key] != arms[arm][key]:
                    cohort_bad.append(f"{signal_id}/{arm}/{key}")
    if cohort_bad:
        fail(f"cohorte distinto: {cohort_bad[:5]}")
    else:
        ok(f"cohorte idéntico en {len(by_signal)} señales")

    # Reconstrucción operación por operación.
    bad: list[str] = []
    for row in rows:
        arm = str(row["arm"])
        try:
            rec = reconstruct(row, bars, last_by_day)
        except Exception as exc:  # noqa: BLE001
            bad.append(f"{arm}/{row['signal_id']}: {exc}")
            continue
        if not compare(rec["entry_price"], row["entry_price"], 1e-6):
            bad.append(f"{arm}/{row['signal_id']}: entry {rec['entry_price']} != {row['entry_price']}")
        if not compare(rec["target"], row["target"], 1e-6):
            bad.append(f"{arm}/{row['signal_id']}: target {rec['target']} != {row['target']}")
        if rec["exit_ts"] != int(row["exit_ts"]):
            bad.append(f"{arm}/{row['signal_id']}: exit_ts {rec['exit_ts']} != {row['exit_ts']}")
        if rec["exit_reason"] != row["exit_reason"]:
            bad.append(f"{arm}/{row['signal_id']}: reason {rec['exit_reason']} != {row['exit_reason']}")
        if not compare(rec["raw_exit"], row["raw_exit"], 1e-4):
            bad.append(f"{arm}/{row['signal_id']}: raw_exit {rec['raw_exit']} != {row['raw_exit']}")
        for key in ("gross", "fees", "slip_1x", "slip_2x", "pnl_1x", "pnl_2x", "r_1x", "r_2x"):
            if not compare(rec[key], row[key], 0.011 if key.startswith("pnl") or key == "gross" else 1e-6):
                bad.append(f"{arm}/{row['signal_id']}: {key} {rec[key]} != {row[key]}")
        if bool(rec["gap_stop"]) != bool(row["gap_stop"]):
            bad.append(f"{arm}/{row['signal_id']}: gap_stop")
        if bool(rec["gap_target"]) != bool(row["gap_target"]):
            bad.append(f"{arm}/{row['signal_id']}: gap_target")
    if bad:
        fail(f"reconstrucción: {bad[:6]}")
    else:
        ok(f"reconstrucción exacta de {len(rows)} operaciones")

    # TP3 contra la pasada sellada del motor.
    scan_by_id = {str(row["signal_id"]): row for row in scan}
    tp3_by_id = {str(row["signal_id"]): row for row in by_arm["tp3"]}
    scan_bad: list[str] = []
    for signal_id, expected in scan_by_id.items():
        got = tp3_by_id.get(signal_id)
        if got is None:
            scan_bad.append(f"{signal_id}: falta")
            continue
        for key in ("entry_ts", "exit_ts", "direction", "qty", "stop", "target", "entry_price", "exit_price", "exit_reason"):
            if expected[key] != got[key]:
                scan_bad.append(f"{signal_id}/{key}: {expected[key]} != {got[key]}")
        if abs(float(expected["pnl"]) - float(got["engine_pnl"])) > 0.02:
            scan_bad.append(f"{signal_id}/pnl: {expected['pnl']} != {got['engine_pnl']}")
        if abs(float(expected["mfe_r"]) - float(got["mfe_r"])) > 0.02:
            scan_bad.append(f"{signal_id}/mfe_r: {expected['mfe_r']} != {got['mfe_r']}")
    if scan_bad:
        fail(f"TP3 contra scan: {scan_bad[:6]}")
    else:
        ok(f"TP3 reproduce el scan en {len(scan)} operaciones")

    # Métricas agregadas contra el JSON.
    for arm in ARM_ORDER:
        for label, pnl_key, r_key in (("full", "pnl_1x", "r_1x"), ("full_2x", "pnl_2x", "r_2x")):
            got = metrics(by_arm[arm], pnl_key, r_key)
            expected = payload["summary"][arm][label]
            keys = (
                "ops", "wins", "losses", "gross_pf", "net", "profit_factor", "avg_r", "max_dd_r",
                "take_profit", "stop_loss", "session_close", "time", "reached_1r",
                "reached_15r", "reached_2r", "giveback_1r_to_loss",
                "giveback_1r_total_r", "giveback_1r_mean_r",
            )
            bad_keys = [
                key for key in keys
                if not compare(got[key], expected[key], 0.011 if key in ("net", "giveback_1r_total_r") else 1e-6)
            ]
            if bad_keys:
                fail(f"{arm}/{label}: {', '.join(bad_keys)}")
            else:
                ok(f"{arm}/{label}: métricas reconstruidas")
        for year in ("2023", "2024", "2025", "2026"):
            subset = [row for row in by_arm[arm] if str(row["year"]) == year]
            expected = payload["summary"][arm][year]
            if not subset:
                if expected["ops"] != 0:
                    fail(f"{arm}/{year}: ops {expected['ops']} != 0")
                else:
                    ok(f"{arm}/{year}: sin operaciones")
                continue
            got = metrics(subset)
            bad_keys = [
                key for key in ("ops", "wins", "gross_pf", "net", "profit_factor", "avg_r", "max_dd_r")
                if not compare(got[key], expected[key], 0.011 if key == "net" else 1e-6)
            ]
            if bad_keys:
                fail(f"{arm}/{year}: {', '.join(bad_keys)}")
            else:
                ok(f"{arm}/{year}: métricas reconstruidas")

    if payload["rules"]["same_entries"] is not True:
        fail("el JSON no declara mismas entradas")
    if payload["block"]["sessions"] != 856:
        fail(f"sesiones JSON {payload['block']['sessions']} != 856")
    if int(payload["block"].get("evaluated_sessions") or 0) > 856:
        fail("sesiones evaluadas > 856")
    if payload["block"]["holdout"] is not False or payload["block"]["h1"] is not False:
        fail("holdout/H1 no están en false")

    lines = [
        "Verificación independiente — TP3 vs TP2 vs TP3,5",
        "",
        f"Preregistro: {EXPECTED_PREREG_SHA}",
        f"Datos: {EXPECTED_DATA_SHA}",
        f"Config: {EXPECTED_CONFIG_SHA}",
        f"Operaciones verificadas: {len(rows)} ({len(by_arm['tp3'])} por brazo)",
        "",
        "CHEQUEOS:",
        *checks,
        "",
        "FALLOS:" if failures else "RESULTADO: OK",
        *failures,
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\nRESULTADO:", "FALLO" if failures else "OK")
    if failures:
        print("\n".join(f"- {item}" for item in failures[:20]))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
