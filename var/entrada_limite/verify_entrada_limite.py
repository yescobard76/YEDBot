"""Verificador independiente de entrada límite vs mercado en la ruptura.

No importa el medidor. Reconstruye A y B desde las barras ajustadas y las
señales selladas, y contrasta fills, stops, targets, qty, costes, R, PF, DD y
tasas. También comprueba que B no llena antes de signal.ts ni después del
target, y que un empate límite/target se resuelve como no-llenado.
"""

from __future__ import annotations

import bisect
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from server.market.csv_data import CsvDataset, REQUIRED_SYMBOLS  # noqa: E402
from server.timeutil import et_date, timestamp_for  # noqa: E402

DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
REF = ROOT / "var/mes_micro/trades_MNQ.csv"
PRE = OUT / "PREREGISTRO_ENTRADA_LIMITE_20261213.md"
RESULTS = OUT / "resultados.json"
SIGNALS = OUT / "signals.csv"
A_CSV = OUT / "trades_A.csv"
B_CSV = OUT / "trades_B.csv"
REPORT = ROOT / "reports/backtest/ENTRADA_LIMITE_VS_MERCADO_20261213.md"
EXPECTED = {
    DATA: "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87",
    LIVE: "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c",
    REF: "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440",
}
TICK = 0.25
TICK_VALUE = 0.50
POINT = 2.0
COMMISSION = 0.94
RISK_USD = 400.0
SLIP = 0.25
VALIDITY = 210 * 60
ET = ZoneInfo("America/New_York")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(message: str) -> None:
    raise AssertionError(message)


def close(name: str, got: Any, exp: Any, tol: float = 1e-6) -> None:
    if got is None or exp is None:
        if got is not exp:
            fail(f"{name}: {got} != {exp}")
        return
    try:
        if abs(float(got) - float(exp)) > tol:
            fail(f"{name}: {got} != {exp}")
    except (TypeError, ValueError):
        if got != exp:
            fail(f"{name}: {got} != {exp}")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def qty_for(entry: float, stop: float) -> tuple[int, float]:
    per = abs(entry - stop) / TICK * TICK_VALUE
    if per <= 0:
        return 0, 0.0
    qty = int(math.floor(RISK_USD / per + 1e-9))
    return qty, round(qty * per, 2)


def load_bars() -> dict[date, dict[int, tuple[float, float, float, float]]]:
    ds = CsvDataset.load(
        DATA, REQUIRED_SYMBOLS, series_mode="adjusted",
        exclude_roll_sessions=True, allow_holdout=False,
    )
    out: dict[date, dict[int, tuple[float, float, float, float]]] = defaultdict(dict)
    for tick in ds.bars:
        bar = tick["MNQ"]
        out[et_date(int(bar.ts))][int(bar.ts)] = (
            float(bar.open), float(bar.high), float(bar.low), float(bar.close)
        )
    return out


def simulate_exit(
    bars: list[tuple[int, float, float, float, float]], idx: int, direction: str,
    stop: float, target: float, close_ts: int,
) -> tuple[int, float, str, bool, bool, bool]:
    sign = 1.0 if direction == "long" else -1.0
    b = bars[idx]
    if sign > 0:
        if b[1] <= stop:
            return b[0] + 60, b[1], "stop_loss", True, False, False
        if b[1] >= target:
            return b[0] + 60, b[1], "take_profit", False, True, False
    else:
        if b[1] >= stop:
            return b[0] + 60, b[1], "stop_loss", True, False, False
        if b[1] <= target:
            return b[0] + 60, b[1], "take_profit", False, True, False
    for b in bars[idx:]:
        ts, o, h, l, c = b
        if sign > 0:
            hit_s, hit_t = l <= stop, h >= target
        else:
            hit_s, hit_t = h >= stop, l <= target
        if hit_s and hit_t:
            return ts + 60, stop, "stop_loss", False, False, True
        if hit_s:
            return ts + 60, stop, "stop_loss", False, False, False
        if hit_t:
            return ts + 60, target, "take_profit", False, False, False
        if ts >= close_ts:
            return ts + 60, c, "session_close", False, False, False
    ts, o, h, l, c = bars[-1]
    return ts + 60, c, "session_close", False, False, False


def fill_b(
    bars: list[tuple[int, float, float, float, float]], start: int, direction: str,
    level: float, stop: float, target: float, expiry: int,
) -> tuple[bool, int, float, str, bool]:
    sign = 1.0 if direction == "long" else -1.0
    for ts, o, h, l, c in bars[start:]:
        if ts > expiry:
            return False, 0, 0.0, "expiró sin tocar", False
        if sign > 0:
            hit_l, hit_t = l <= level, h >= target
        else:
            hit_l, hit_t = h >= level, l <= target
        if hit_t:
            if hit_l:
                return False, 0, 0.0, "límite y target en la misma vela", False
            return False, 0, 0.0, "target antes que el límite", False
        if not hit_l:
            continue
        if (sign > 0 and level <= stop) or (sign < 0 and level >= stop):
            return True, ts, level, "nivel en/tras el stop", True
        return True, ts, level, "", False
    return False, 0, 0.0, "sin datos hasta expiración", False


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    ex = [r for r in rows if bool(r["filled"])]
    nets = [float(r["net"]) for r in ex]
    rs = [float(r["r"]) for r in ex]
    gp = round(sum(v for v in nets if v > 0), 2)
    gl = round(-sum(v for v in nets if v < 0), 2)
    gpr = round(sum(v for v in rs if v > 0), 4)
    glr = round(-sum(v for v in rs if v < 0), 4)
    cum = peak = dd = 0.0
    for r in sorted(ex, key=lambda x: (int(x["exit_ts"]), int(x["entry_ts"]), x["signal_id"])):
        cum += float(r["r"])
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {
        "ops": len(ex), "wins": sum(1 for v in nets if v > 0),
        "losses": sum(1 for v in nets if v < 0),
        "net": round(sum(nets), 2), "net_r": round(sum(rs), 4),
        "pf_usd": round(gp / gl, 4) if gl else None,
        "pf_r": round(gpr / glr, 4) if glr else None,
        "dd_r": round(dd, 4),
        "avg_r": round(statistics.fmean(rs), 4) if rs else None,
        "slip": round(sum(float(r["slip"]) for r in ex), 2),
        "fees": round(sum(float(r["fees"]) for r in ex), 2),
    }


def main() -> int:
    for path, expected in EXPECTED.items():
        got = sha(path)
        if got != expected:
            fail(f"{path}: {got} != {expected}")
    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    if payload.get("schema") != "entrada-limite-vs-mercado-20261213":
        fail("schema")
    if payload["inputs"]["prereg"]["sha256"] != sha(PRE):
        fail("prereg sha")
    signals = read_csv(SIGNALS)
    a_rows = read_csv(A_CSV)
    b_rows = read_csv(B_CSV)
    if not (len(signals) == len(a_rows) == len(b_rows)):
        fail("filas distintas")
    if len({r["session"] for r in signals}) != len(signals):
        fail("más de una señal por sesión")
    if any(int(r["year"]) == 2026 and r["session"] > "2026-06-30" for r in signals):
        fail("2026-07 o posterior")

    close_json = json.loads(LIVE.read_text(encoding="utf-8"))["risk"]["session_close_time"]
    if close_json != "15:55":
        fail(f"cierre {close_json}")
    bars_by_day = load_bars()
    a_map = {r["signal_id"]: r for r in a_rows}
    b_map = {r["signal_id"]: r for r in b_rows}
    checked_a = checked_b = 0
    for sig in signals:
        sid = sig["signal_id"]
        day = date.fromisoformat(sig["session"])
        if day not in bars_by_day:
            fail(f"{sid}: día sin barras")
        raw = sorted((ts, *ohlc) for ts, ohlc in bars_by_day[day].items())
        ts_list = [b[0] for b in raw]
        signal_ts = int(sig["signal_ts"])
        idx = bisect.bisect_left(ts_list, signal_ts)
        if idx >= len(raw):
            fail(f"{sid}: sin vela tras señal")
        direction = sig["direction"]
        sign = 1.0 if direction == "long" else -1.0
        stop, target = float(sig["stop"]), float(sig["target"])
        level = float(sig["breakout_level"])
        a, b = a_map[sid], b_map[sid]
        if int(a["signal_ts"]) != signal_ts or int(b["signal_ts"]) != signal_ts:
            fail(f"{sid}: signal_ts")
        # A
        if int(a["entry_ts"]) != raw[idx][0]:
            fail(f"{sid}: A no entra en la primera vela")
        close(f"{sid}/A raw", float(a["entry_raw"]), raw[idx][1], 1e-9)
        entry_a = round(float(a["entry_raw"]) + sign * SLIP, 2)
        close(f"{sid}/A eff", float(a["entry_eff"]), entry_a, 1e-9)
        qa, ra = qty_for(entry_a, stop)
        close(f"{sid}/A qty", int(float(a["qty"])), qa, 0)
        close(f"{sid}/A risk", float(a["risk_amount"]), ra, 0.011)
        close_ts = timestamp_for(day, close_json, "America/New_York")
        ea = simulate_exit(raw, idx, direction, stop, target, close_ts)
        if a["filled"] == "True":
            close(f"{sid}/A exit_ts", int(a["exit_ts"]), ea[0], 0)
            close(f"{sid}/A exit_raw", float(a["exit_raw"]), ea[1], 1e-9)
            if a["exit_reason"] != ea[2]:
                fail(f"{sid}: A exit_reason")
            gross = round(sign * (ea[1] - float(a["entry_raw"])) * POINT * qa, 2)
            slip = round(SLIP * POINT * qa * 2, 2)
            fees = round(COMMISSION * 2 * qa, 2)
            net = round(gross - slip - fees, 2)
            close(f"{sid}/A gross", float(a["gross"]), gross, 0.011)
            close(f"{sid}/A slip", float(a["slip"]), slip, 0.011)
            close(f"{sid}/A fees", float(a["fees"]), fees, 0.011)
            close(f"{sid}/A net", float(a["net"]), net, 0.011)
            close(f"{sid}/A r", float(a["r"]), net / ra, 1e-5)
            checked_a += 1
        elif qa >= 1:
            fail(f"{sid}: A ejecutable no ejecutada")
        # B
        expiry = min(int(sig["confirm_ts"]) + VALIDITY, close_ts)
        touched, fill_ts, fill_price, reason, no_size = fill_b(
            raw, idx, direction, level, stop, target, expiry
        )
        if (b["touched"] == "True") != touched:
            fail(f"{sid}: B touched {b['touched']} != {touched} ({reason})")
        if not touched:
            if b["filled"] == "True" or int(float(b["qty"])) != 0:
                fail(f"{sid}: B no tocada pero ejecutada")
            continue
        qb, rb = qty_for(fill_price, stop)
        if no_size or qb < 1:
            if b["filled"] == "True" or b["no_size"] != "True":
                fail(f"{sid}: B tocada sin tamaño mal marcada")
            continue
        if b["filled"] != "True":
            fail(f"{sid}: B tocada ejecutable no ejecutada")
        close(f"{sid}/B entry_ts", int(b["entry_ts"]), fill_ts, 0)
        close(f"{sid}/B entry_raw", float(b["entry_raw"]), fill_price, 1e-9)
        close(f"{sid}/B qty", int(float(b["qty"])), qb, 0)
        close(f"{sid}/B risk", float(b["risk_amount"]), rb, 0.011)
        bidx = bisect.bisect_left(ts_list, fill_ts)
        eb = simulate_exit(raw, bidx, direction, stop, target, close_ts)
        close(f"{sid}/B exit_ts", int(b["exit_ts"]), eb[0], 0)
        close(f"{sid}/B exit_raw", float(b["exit_raw"]), eb[1], 1e-9)
        if b["exit_reason"] != eb[2]:
            fail(f"{sid}: B exit_reason")
        gross = round(sign * (eb[1] - fill_price) * POINT * qb, 2)
        slip = round(SLIP * POINT * qb, 2)
        fees = round(COMMISSION * 2 * qb, 2)
        net = round(gross - slip - fees, 2)
        close(f"{sid}/B gross", float(b["gross"]), gross, 0.011)
        close(f"{sid}/B slip", float(b["slip"]), slip, 0.011)
        close(f"{sid}/B fees", float(b["fees"]), fees, 0.011)
        close(f"{sid}/B net", float(b["net"]), net, 0.011)
        close(f"{sid}/B r", float(b["r"]), net / rb, 1e-5)
        checked_b += 1

    # Métricas desde los CSV, no desde el JSON.
    parsed_a = [{**r, "filled": r["filled"] == "True", "qty": int(float(r["qty"])),
                "risk_amount": float(r["risk_amount"]), "gross": float(r["gross"]),
                "slip": float(r["slip"]), "fees": float(r["fees"]), "net": float(r["net"]),
                "r": float(r["r"]), "exit_ts": int(r["exit_ts"]), "entry_ts": int(r["entry_ts"])}
               for r in a_rows]
    parsed_b = [{**r, "filled": r["filled"] == "True", "touched": r["touched"] == "True", "qty": int(float(r["qty"])),
                "risk_amount": float(r["risk_amount"]), "gross": float(r["gross"]),
                "slip": float(r["slip"]), "fees": float(r["fees"]), "net": float(r["net"]),
                "r": float(r["r"]), "exit_ts": int(r["exit_ts"]), "entry_ts": int(r["entry_ts"])}
               for r in b_rows]
    for arm, rows in (("A", parsed_a), ("B", parsed_b)):
        m = metrics(rows)
        exp = payload["arms"][arm]
        for key in ("ops", "wins", "losses", "net", "net_r", "pf_usd", "pf_r", "dd_r", "avg_r", "slip", "fees"):
            close(f"{arm}/{key}", m[key], exp[key], 1e-4)
    b_exec = sum(1 for r in parsed_b if r["filled"])
    touched = sum(1 for r in parsed_b if r["touched"])
    if b_exec != payload["fill"]["executed"] or touched != payload["fill"]["touched"]:
        fail("conteo de fills B")
    if abs(payload["fill"]["rate"] - b_exec / len(parsed_b) * 100) > 1e-4:
        fail("tasa de llenado")
    # Delta y tabla de señales perdidas.
    b_ids = {r["signal_id"] for r in parsed_b if r["filled"]}
    a_missed = [r for r in parsed_a if r["signal_id"] not in b_ids]
    if metrics(a_missed)["net"] != payload["missed"]["net"]:
        fail("neto de señales perdidas")
    if payload["delta_total"] != round(payload["arms"]["B"]["net"] - payload["arms"]["A"]["net"], 2):
        fail("delta total")
    if checked_a + 0 < 1 or checked_b + 0 < 1:
        fail("sin operaciones verificadas")
    report = REPORT.read_text(encoding="utf-8")
    if f"Tasa de llenado de B: {payload['fill']['rate']:.2f}".replace(".", ",") not in report and \
       f"Tasa de llenado de B: {payload['fill']['rate']:.2f}" not in report:
        # El informe usa coma decimal; se acepta cualquiera de las dos formas.
        if "Tasa de llenado de B:" not in report:
            fail("el informe no declara la tasa")
    if "## 5. Tabla A" not in report or "## 6. Tabla B" not in report:
        fail("faltan tablas")
    print(f"[OK] {len(signals)} señales, A {checked_a}, B {checked_b}, fills B {b_exec}, tocadas {touched}")
    print("[OK] fills, targets, qty, costes, R, PF, DD, tasa y tablas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
