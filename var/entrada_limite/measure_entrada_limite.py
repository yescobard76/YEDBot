"""Mide A (mercado en la ruptura) contra B (límite en el nivel de ruptura) en MNQ.

A es una reconstrucción directa de la ruptura, no la entrada viva de retesteo.
B solo existe si el precio vuelve al nivel después de la señal y antes del target.
No hay look-ahead: la primera vela elegible es la primera con ts >= signal.ts.
"""

from __future__ import annotations

import bisect
import csv
import gc
import hashlib
import json
import math
import statistics
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from server.config import Settings, apply_settings  # noqa: E402
from server.market.csv_data import CsvDataset, REQUIRED_SYMBOLS  # noqa: E402
from server.strategy.strategy import ORBStrategy  # noqa: E402
from server.timeutil import et_date, et_minutes, local_dt, timestamp_for  # noqa: E402

DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
REF = ROOT / "var/mes_micro/trades_MNQ.csv"
PRE = OUT / "PREREGISTRO_ENTRADA_LIMITE_20261213.md"
PRE_SHA = OUT / "PREREGISTRO_ENTRADA_LIMITE_20261213.md.sha256"
RESULTS = OUT / "resultados.json"
SIGNALS = OUT / "signals.csv"
TRADES_A = OUT / "trades_A.csv"
TRADES_B = OUT / "trades_B.csv"
REPORT = ROOT / "reports/backtest/ENTRADA_LIMITE_VS_MERCADO_20261213.md"
SHA_FILE = OUT / "SHA256SUMS_ENTRADA_LIMITE.txt"
VERIFY = OUT / "verify_entrada_limite.py"
TEST = ROOT / "tests/test_entrada_limite_20261213.py"
CHECK = OUT / "check_results.txt"
PARTIAL = OUT / "partial_rows.jsonl"
STATE = OUT / "scan_state.json"

EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
EXPECTED_REF = "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"
START = date(2023, 1, 10)
END = date(2026, 6, 30)
EXPECTED_SESSIONS = 856
TICK = 0.25
TICK_VALUE = 0.50
POINT_VALUE = 2.0
COMMISSION = 0.94
RISK_USD = 400.0
SLIP = TICK
SETUP_VALIDITY_MIN = 210
CLOSE_HHMM = "15:55"
WINDOW_END_MIN = 15 * 60 + 45
WINDOW_START_MIN = 9 * 60
YEARS_REPORT = (2023, 2024, 2025, 2026)
ET = ZoneInfo("America/New_York")


@dataclass
class SignalRow:
    signal_id: str
    session: str
    year: int
    direction: str
    signal_ts: int
    breakout_ts: int
    confirm_ts: int
    breakout_level: float
    signal_entry: float
    stop: float
    target: float
    a_entry_ts: int = 0
    a_entry_raw: float = 0.0
    a_entry_eff: float = 0.0
    a_exit_ts: int = 0
    a_exit_raw: float = 0.0
    a_exit_reason: str = ""
    a_qty: int = 0
    a_risk: float = 0.0
    a_gross: float = 0.0
    a_slip: float = 0.0
    a_fees: float = 0.0
    a_net: float = 0.0
    a_r: float = 0.0
    a_exec: bool = False
    b_limit_ts: int = 0
    b_entry_ts: int = 0
    b_entry_raw: float = 0.0
    b_entry_eff: float = 0.0
    b_exit_ts: int = 0
    b_exit_raw: float = 0.0
    b_exit_reason: str = ""
    b_qty: int = 0
    b_risk: float = 0.0
    b_gross: float = 0.0
    b_slip: float = 0.0
    b_fees: float = 0.0
    b_net: float = 0.0
    b_r: float = 0.0
    b_touched: bool = False
    b_exec: bool = False
    b_no_fill_reason: str = ""
    b_no_size: bool = False
    gap_stop_a: bool = False
    gap_target_a: bool = False
    ambiguous_a: bool = False
    gap_stop_b: bool = False
    gap_target_b: bool = False
    ambiguous_b: bool = False

    def a_dict(self) -> dict[str, Any]:
        return {
            "arm": "A", "signal_id": self.signal_id, "session": self.session,
            "year": self.year, "direction": self.direction,
            "signal_ts": self.signal_ts, "breakout_ts": self.breakout_ts,
            "confirm_ts": self.confirm_ts, "breakout_level": self.breakout_level,
            "signal_entry": self.signal_entry, "stop": self.stop, "target": self.target,
            "filled": self.a_exec, "qty": self.a_qty, "entry_ts": self.a_entry_ts,
            "entry_raw": self.a_entry_raw, "entry_eff": self.a_entry_eff,
            "exit_ts": self.a_exit_ts, "exit_raw": self.a_exit_raw,
            "exit_reason": self.a_exit_reason, "risk_amount": self.a_risk,
            "gross": self.a_gross, "slip": self.a_slip, "fees": self.a_fees,
            "net": self.a_net, "r": self.a_r, "gap_stop": self.gap_stop_a,
            "gap_target": self.gap_target_a, "ambiguous_bar": self.ambiguous_a,
        }

    def b_dict(self) -> dict[str, Any]:
        return {
            "arm": "B", "signal_id": self.signal_id, "session": self.session,
            "year": self.year, "direction": self.direction,
            "signal_ts": self.signal_ts, "breakout_ts": self.breakout_ts,
            "confirm_ts": self.confirm_ts, "breakout_level": self.breakout_level,
            "signal_entry": self.signal_entry, "stop": self.stop, "target": self.target,
            "filled": self.b_exec, "touched": self.b_touched, "qty": self.b_qty,
            "entry_ts": self.b_entry_ts, "entry_raw": self.b_entry_raw,
            "entry_eff": self.b_entry_eff, "exit_ts": self.b_exit_ts,
            "exit_raw": self.b_exit_raw, "exit_reason": self.b_exit_reason,
            "risk_amount": self.b_risk, "gross": self.b_gross, "slip": self.b_slip,
            "fees": self.b_fees, "net": self.b_net, "r": self.b_r,
            "gap_stop": self.gap_stop_b, "gap_target": self.gap_target_b,
            "ambiguous_bar": self.ambiguous_b,
            "no_fill_reason": self.b_no_fill_reason, "no_size": self.b_no_size,
        }


@dataclass
class BarRow:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_inputs() -> dict[str, Any]:
    line = PRE_SHA.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    if Path(rel.strip().lstrip("*")).name != PRE.name:
        raise RuntimeError(f"sidecar apunta a {rel}")
    actual = sha(PRE)
    if actual != digest:
        raise RuntimeError(f"pre-registro alterado: {actual}")
    checks = {
        "data": (DATA, EXPECTED_DATA),
        "config": (LIVE, EXPECTED_CONFIG),
        "reference": (REF, EXPECTED_REF),
    }
    out: dict[str, Any] = {"prereg": {"path": PRE.relative_to(ROOT).as_posix(), "sha256": actual}}
    for key, (path, expected) in checks.items():
        got = sha(path)
        if got != expected:
            raise RuntimeError(f"{key} {got} != {expected}")
        out[key] = {"path": path.relative_to(ROOT).as_posix(), "sha256": got}
    return out


def load_sessions() -> tuple[list[tuple[date, list[BarRow], list[BarRow], list[BarRow]]], dict[str, Any]]:
    ds = CsvDataset.load(
        DATA, REQUIRED_SYMBOLS, series_mode="adjusted",
        exclude_roll_sessions=True, allow_holdout=False,
    )
    by_day: dict[date, dict[str, list[Any]]] = {}
    for tick in ds.bars:
        day = et_date(tick["NQ"].ts)
        bucket = by_day.setdefault(day, {s: [] for s in REQUIRED_SYMBOLS})
        for symbol in REQUIRED_SYMBOLS:
            bucket[symbol].append(tick[symbol])
    sessions: list[tuple[date, list[BarRow], list[BarRow], list[BarRow]]] = []
    for day, data in sorted(by_day.items()):
        if not (START <= day <= END):
            continue
        nq, es, mnq = data["NQ"], data["ES"], data["MNQ"]
        if not nq or len(nq) != len(es) or len(nq) != len(mnq):
            raise RuntimeError(f"{day}: series desalineadas")
        sessions.append((
            day,
            [BarRow(int(b.ts), float(b.open), float(b.high), float(b.low), float(b.close), float(getattr(b, "volume", 0.0))) for b in nq],
            [BarRow(int(b.ts), float(b.open), float(b.high), float(b.low), float(b.close), float(getattr(b, "volume", 0.0))) for b in es],
            [BarRow(int(b.ts), float(b.open), float(b.high), float(b.low), float(b.close), float(getattr(b, "volume", 0.0))) for b in mnq],
        ))
    if len(sessions) != EXPECTED_SESSIONS:
        raise RuntimeError(f"sesiones {len(sessions)} != {EXPECTED_SESSIONS}")
    if sessions[0][0] != START or sessions[-1][0] != END:
        raise RuntimeError(f"rango {sessions[0][0]}..{sessions[-1][0]}")
    meta = {
        "dataset_id": ds.dataset_id,
        "series_id": ds.series_id,
        "file_hash": ds.file_hash,
        "sessions": len(sessions),
        "first": sessions[0][0].isoformat(),
        "last": sessions[-1][0].isoformat(),
        "series_mode": ds.series_mode,
        "contracts": ds.contracts,
    }
    return sessions, meta


def build_settings() -> tuple[Settings, Settings]:
    live = Settings.model_validate_json(LIVE.read_text(encoding="utf-8"))
    direct = apply_settings(live, {"strategy": {"entry_reference": "none"}})
    if direct.strategy.entry_reference != "none":
        raise RuntimeError("no se aplicó entry_reference=none")
    if live.model_dump() != Settings.model_validate_json(LIVE.read_text(encoding="utf-8")).model_dump():
        raise RuntimeError("la config viva cambió en memoria")
    return live, direct


def session_close_ts(day: date, tz: str) -> int:
    return timestamp_for(day, CLOSE_HHMM, tz)


def first_signal(
    strategy: ORBStrategy, day: date, nq: list[BarRow], es: list[BarRow], tz: str
) -> Any | None:
    # Solo se evalúan velas cerradas; la señal se arma para el minuto siguiente.
    for i, bar in enumerate(nq):
        now_ts = int(bar.ts) + 60
        minute = et_minutes(now_ts, tz)
        if minute < WINDOW_START_MIN:
            continue
        if minute > WINDOW_END_MIN:
            break
        assess = strategy.evaluate(nq[:i + 1], es[:i + 1], True)  # type: ignore[arg-type]
        signal = assess.signal
        if signal is None:
            continue
        if et_date(int(signal.ts)) != day:
            continue
        if not (WINDOW_START_MIN <= et_minutes(int(signal.ts), tz) <= WINDOW_END_MIN):
            continue
        return signal
    return None


def qty_for(entry_eff: float, stop: float, direction: str) -> tuple[int, float]:
    distance = abs(entry_eff - stop)
    per_contract = distance / TICK * TICK_VALUE
    if per_contract <= 0:
        return 0, 0.0
    qty = int(math.floor(RISK_USD / per_contract + 1e-9))
    return qty, round(qty * per_contract, 2)


def simulate_exit(
    bars: list[BarRow], start_idx: int, direction: str, stop: float, target: float,
    entry_raw: float, close_ts: int,
) -> tuple[int, float, str, bool, bool, bool]:
    """Devuelve exit_ts, exit_raw, motivo, gap_stop, gap_target, ambiguous."""
    sign = 1.0 if direction == "long" else -1.0
    bar = bars[start_idx]
    if sign > 0:
        if bar.open <= stop:
            return bar.ts + 60, bar.open, "stop_loss", True, False, False
        if bar.open >= target:
            return bar.ts + 60, bar.open, "take_profit", False, True, False
    else:
        if bar.open >= stop:
            return bar.ts + 60, bar.open, "stop_loss", True, False, False
        if bar.open <= target:
            return bar.ts + 60, bar.open, "take_profit", False, True, False

    for bidx in range(start_idx, len(bars)):
        bar = bars[bidx]
        if sign > 0:
            hit_stop = bar.low <= stop
            hit_target = bar.high >= target
        else:
            hit_stop = bar.high >= stop
            hit_target = bar.low <= target
        if hit_stop and hit_target:
            return bar.ts + 60, stop, "stop_loss", False, False, True
        if hit_stop:
            return bar.ts + 60, stop, "stop_loss", False, False, False
        if hit_target:
            return bar.ts + 60, target, "take_profit", False, False, False
        if bar.ts >= close_ts:
            return bar.ts + 60, bar.close, "session_close", False, False, False
    last = bars[-1]
    return last.ts + 60, last.close, "session_close", False, False, False


def fill_b_limit(
    bars: list[BarRow], start_idx: int, direction: str, level: float, stop: float,
    target: float, expiry_ts: int, close_ts: int,
) -> tuple[bool, int, str, int, float, float, str]:
    """Devuelve tocado, fill_ts, motivo, entry_ts, entry_raw, entry_eff, no_fill.

    El límite solo existe desde signal.ts. Si el target se toca antes, no hay
    operación. Si límite y target coinciden en la misma vela, no se asume un
    camino favorable: no hay llenado.
    """
    sign = 1.0 if direction == "long" else -1.0
    for idx in range(start_idx, len(bars)):
        bar = bars[idx]
        if bar.ts > expiry_ts:
            return False, 0, "", 0, 0.0, 0.0, "expiró sin tocar"
        if sign > 0:
            hit_limit = bar.low <= level
            hit_target = bar.high >= target
        else:
            hit_limit = bar.high >= level
            hit_target = bar.low <= target
        if hit_target:
            if hit_limit:
                return False, 0, "", 0, 0.0, 0.0, "límite y target en la misma vela"
            return False, 0, "", 0, 0.0, 0.0, "target antes que el límite"
        if not hit_limit:
            continue
        # Límite tocado. El stop no puede estar del lado favorable del límite.
        if (sign > 0 and level <= stop) or (sign < 0 and level >= stop):
            return True, bar.ts, "filled", bar.ts, level, level, "nivel en/tras el stop"
        # Gap a través del nivel: se llena al nivel, nunca mejor.
        return True, bar.ts, "filled", bar.ts, level, level, ""
    return False, 0, "", 0, 0.0, 0.0, "sin datos hasta expiración"


def build_rows(
    session: date, signal: Any, exec_bars: list[BarRow], tz: str
) -> SignalRow | None:
    direction = str(signal.direction)
    sign = 1.0 if direction == "long" else -1.0
    entry_ts = int(signal.ts)
    idx = bisect.bisect_left([b.ts for b in exec_bars], entry_ts)
    if idx >= len(exec_bars):
        return None
    close_ts = session_close_ts(session, tz)
    expiry = min(int(signal.meta.get("breakout_ts", 0)) + 900 + SETUP_VALIDITY_MIN * 60, close_ts)
    level = round(float(signal.breakout_level), 2)
    stop = round(float(signal.stop), 2)
    target = round(float(signal.target), 2)
    row = SignalRow(
        signal_id=str(signal.id), session=session.isoformat(), year=session.year,
        direction=direction, signal_ts=entry_ts,
        breakout_ts=int(signal.meta.get("breakout_ts", 0)),
        confirm_ts=int(signal.meta.get("breakout_ts", 0)) + 900,
        breakout_level=level, signal_entry=round(float(signal.entry_price), 2),
        stop=stop, target=target,
    )

    # A: open de la primera vela con ts >= signal.ts, con 1 tick adverso.
    abar = exec_bars[idx]
    row.a_entry_ts = abar.ts
    row.a_entry_raw = abar.open
    row.a_entry_eff = round(abar.open + sign * SLIP, 2)
    row.a_qty, row.a_risk = qty_for(row.a_entry_eff, stop, direction)
    if row.a_qty >= 1:
        row.a_exec = True
        ex_ts, ex_raw, reason, gap_stop, gap_target, ambiguous = simulate_exit(
            exec_bars, idx, direction, stop, target, row.a_entry_raw, close_ts
        )
        row.a_exit_ts, row.a_exit_raw, row.a_exit_reason = ex_ts, ex_raw, reason
        row.gap_stop_a, row.gap_target_a, row.ambiguous_a = gap_stop, gap_target, ambiguous
        row.a_gross = round(sign * (ex_raw - row.a_entry_raw) * POINT_VALUE * row.a_qty, 2)
        row.a_slip = round(SLIP * POINT_VALUE * row.a_qty * 2, 2)
        row.a_fees = round(COMMISSION * 2 * row.a_qty, 2)
        row.a_net = round(row.a_gross - row.a_slip - row.a_fees, 2)
        row.a_r = round(row.a_net / row.a_risk, 6) if row.a_risk else 0.0

    # B: límite en el nivel de ruptura desde signal.ts hasta expiración.
    touched, fill_ts, _, b_entry_ts, b_raw, b_eff, no_fill = fill_b_limit(
        exec_bars, idx, direction, level, stop, target, expiry, close_ts
    )
    row.b_touched = touched
    row.b_no_fill_reason = no_fill
    if touched and b_eff:
        row.b_limit_ts = fill_ts
        row.b_entry_ts = b_entry_ts
        row.b_entry_raw = b_raw
        row.b_entry_eff = b_eff
        invalid_stop = (sign > 0 and level <= stop) or (sign < 0 and level >= stop)
        if invalid_stop:
            row.b_no_size = True
            row.b_no_fill_reason = "nivel en/tras el stop; no ejecutable"
            row.b_qty = 0
        else:
            row.b_qty, row.b_risk = qty_for(b_eff, stop, direction)
        if row.b_no_size:
            row.b_exec = False
        elif row.b_qty < 1:
            row.b_no_size = True
            row.b_no_fill_reason = "tocado sin tamaño 1R"
        else:
            row.b_exec = True
            bidx = bisect.bisect_left([b.ts for b in exec_bars], b_entry_ts)
            ex_ts, ex_raw, reason, gap_stop, gap_target, ambiguous = simulate_exit(
                exec_bars, bidx, direction, stop, target,
                row.b_entry_raw, close_ts,
            )
            row.b_exit_ts, row.b_exit_raw, row.b_exit_reason = ex_ts, ex_raw, reason
            row.gap_stop_b, row.gap_target_b, row.ambiguous_b = gap_stop, gap_target, ambiguous
            row.b_gross = round(sign * (ex_raw - row.b_entry_raw) * POINT_VALUE * row.b_qty, 2)
            row.b_slip = round(SLIP * POINT_VALUE * row.b_qty, 2)  # solo salida
            row.b_fees = round(COMMISSION * 2 * row.b_qty, 2)
            row.b_net = round(row.b_gross - row.b_slip - row.b_fees, 2)
            row.b_r = round(row.b_net / row.b_risk, 6) if row.b_risk else 0.0
    return row


def metrics(rows: list[dict[str, Any]], r_key: str = "r", net_key: str = "net") -> dict[str, Any]:
    executed = [row for row in rows if bool(row.get("filled"))]
    nets = [float(row[net_key]) for row in executed]
    rs = [float(row[r_key]) for row in executed]
    gp = round(sum(v for v in nets if v > 0), 2)
    gl = round(-sum(v for v in nets if v < 0), 2)
    gpr = round(sum(v for v in rs if v > 0), 4)
    glr = round(-sum(v for v in rs if v < 0), 4)
    cum = peak = dd = 0.0
    for row in sorted(executed, key=lambda r: (int(r["exit_ts"]), int(r["entry_ts"]), str(r["signal_id"]))):
        cum += float(row[r_key])
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {
        "ops": len(executed), "wins": sum(1 for v in nets if v > 0),
        "losses": sum(1 for v in nets if v < 0),
        "net": round(sum(nets), 2), "net_r": round(sum(rs), 4),
        "pf_usd": round(gp / gl, 4) if gl else None,
        "pf_r": round(gpr / glr, 4) if glr else None,
        "gross_profit": gp, "gross_loss": gl,
        "gross_profit_r": gpr, "gross_loss_r": glr,
        "dd_r": round(dd, 4), "avg_r": round(statistics.fmean(rs), 4) if rs else None,
        "slip": round(sum(float(row["slip"]) for row in executed), 2),
        "fees": round(sum(float(row["fees"]) for row in executed), 2),
        "risk_avg": round(statistics.fmean(float(row["risk_amount"]) for row in executed), 2) if executed else 0.0,
        "qty_avg": round(statistics.fmean(float(row["qty"]) for row in executed), 2) if executed else 0.0,
    }


def by_year(rows: list[dict[str, Any]], r_key: str = "r", net_key: str = "net") -> dict[str, Any]:
    return {str(y): metrics([row for row in rows if int(row["year"]) == y], r_key, net_key) for y in YEARS_REPORT}


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "n/d"
    text = f"{float(value):,.{digits}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def hhmm(ts: int | None) -> str:
    if not ts:
        return "—"
    return datetime.fromtimestamp(int(ts), ET).strftime("%H:%M")


def read_reference() -> dict[str, Any]:
    rows: list[dict[str, str]] = []
    with REF.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    qty = sum(int(float(row["qty"])) for row in rows)
    return {
        "path": REF.relative_to(ROOT).as_posix(), "sha256": sha(REF), "ops": len(rows),
        "qty_sum": qty, "tick_save_all": round(qty * TICK_VALUE, 2),
        "net": round(sum(float(row["net"]) for row in rows), 2),
    }


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fields})


def markdown_table(rows: list[dict[str, Any]], arm: str) -> list[str]:
    lines = [
        "| # | signal_id | Dir | Qty | Entrada | Salida | Dur min | Entry | Exit | Bruto USD | Bruto R | Slip | Fees | Neto | R | ¿Llenó? |",
        "|---:|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    ordered: list[dict[str, Any]] = []
    for label, predicate in (
        ("Ganadoras", lambda r: bool(r["filled"]) and float(r["net"]) > 0),
        ("Perdedoras", lambda r: bool(r["filled"]) and float(r["net"]) < 0),
        ("No llenadas", lambda r: not bool(r["filled"])),
    ):
        subset = [row for row in rows if predicate(row)]
        subset.sort(key=lambda r: (hhmm(r["entry_ts"]), r["signal_id"]))
        ordered.extend(subset)
    for idx, row in enumerate(ordered, 1):
        risk = float(row["risk_amount"] or 0)
        gross_r = float(row["gross"]) / risk if risk else 0.0
        filled = "SÍ" if row["filled"] else ("NO" if arm == "B" else "NO")
        if arm == "B" and row.get("no_size"):
            filled = "SÍ*"
        lines.append(
            f"| {idx} | {row['signal_id']} | {row['direction']} | {row['qty']} | "
            f"{hhmm(row['entry_ts'])} | {hhmm(row['exit_ts'])} | "
            f"{((int(row['exit_ts']) - int(row['entry_ts'])) / 60):.0f} | "
            f"{fmt(row['entry_eff'], 2)} | {fmt(row['exit_raw'], 2)} | "
            f"{fmt(row['gross'])} | {fmt(gross_r, 4)} | {fmt(row['slip'])} | "
            f"{fmt(row['fees'])} | {fmt(row['net'])} | {fmt(row['r'], 4)} | {filled} |"
        )
    return lines


def build_report(payload: dict[str, Any]) -> str:
    a = payload["arms"]["A"]
    b = payload["arms"]["B"]
    missed = payload["missed"]
    tick = payload["tick_297"]
    lines = [
        "# Entrada límite contra mercado en la ruptura — MNQ",
        "",
        f"**Tasa de llenado de B: {fmt(payload['fill']['rate'])} % ({payload['fill']['executed']}/{payload['fill']['signals']}).** "
        + ("**Por debajo del 60 %: el coste del test es la pérdida de señales.** " if payload["fill"]["rate"] < 60 else "No es el problema: las no llenadas concentran el beneficio de A; el coste se mide abajo, no se tapa con la tasa. "),
        "",
        f"**Fecha:** 2026-12-13. **Pre-registro:** `{payload['prereg']['path']}` · `{payload['prereg']['sha256']}`.  ",
        f"**Datos:** `{payload['inputs']['data']['path']}` · `{payload['inputs']['data']['sha256']}`.  ",
        f"**Config base:** `{payload['inputs']['config']['path']}` · `{payload['inputs']['config']['sha256']}`.  ",
        f"**Referencia 297:** `{payload['inputs']['reference']['path']}` · `{payload['inputs']['reference']['sha256']}`.  ",
        f"**Periodo:** 2023-01-10 → 2026-06-30 · {payload['period']['sessions']} sesiones · "
        f"{payload['period']['years']:.4f} años.  ",
        "**Aviso:** A es una reconstrucción de mercado en la ruptura, no la entrada viva. La entrada viva "
        "es `or_retracement` 38,2 % con `touch`; este test no mide el P&L del perfil vivo.  ",
        "",
        "## 0. Respuesta corta",
        "",
        f"- Señales directas de ruptura: **{payload['counts']['signals']}** (una por sesión como máximo).",
        f"- B tocadas: **{payload['fill']['touched']}**; B ejecutadas: **{payload['fill']['executed']}**; "
        f"no llenadas: **{payload['fill']['no_fill']}**; tocadas sin tamaño: **{payload['fill']['no_size']}**.",
        f"- **A:** {a['ops']} ops, PF neto R **{fmt(a['pf_r'], 4)}**, PF neto USD **{fmt(a['pf_usd'], 4)}**, "
        f"neto **{fmt(a['net'])} USD**, neto R **{fmt(a['net_r'], 4)}**, DD **{fmt(a['dd_r'], 4)} R**, R medio **{fmt(a['avg_r'], 4)}**.",
        f"- **B:** {b['ops']} ops, PF neto R **{fmt(b['pf_r'], 4)}**, PF neto USD **{fmt(b['pf_usd'], 4)}**, "
        f"neto **{fmt(b['net'])} USD**, neto R **{fmt(b['net_r'], 4)}**, DD **{fmt(b['dd_r'], 4)} R**, R medio **{fmt(b['avg_r'], 4)}**.",
        f"- **Delta B−A en neto total:** **{fmt(payload['delta_total'])} USD**.",
        f"- **B sobre las {b['ops']} que llena:** neto **{fmt(b['net'])} USD**; A sobre esas mismas señales: "
        f"**{fmt(payload['a_on_b_filled']['net'])} USD**; B gana **{fmt(payload['delta_filled'])} USD** en las llenadas.",
        f"- **Señales perdidas por B:** {missed['ops']} en A; su neto A es **{fmt(missed['net'])} USD**, "
        f"PF neto R **{fmt(missed['pf_r'], 4)}**, R medio **{fmt(missed['avg_r'], 4)}**. No se mezclan con el PF de B.",
        f"- **Lectura:** B gana en las que llena, pero pierde el test porque las {missed['ops']} que no llena son las mejores de A. "
        "Eso es selección adversa, no un problema de comisión.",
        f"- **Cuenta del tick sobre 297:** {tick['qty_sum']} contratos; si las 297 llenan, **{fmt(tick['tick_save_all'])} USD**; "
        f"con la tasa de B, **{fmt(tick['tick_save_with_rate'])} USD**. El coste de las no llenadas es el P&L de A que se pierde.",
        "",
        "## 1. Veredicto en tres líneas",
        "",
        f"1. **¿B supera a A en neto total contando las señales perdidas?** "
        f"**{'SÍ' if payload['delta_total'] > 0 else 'NO'}**: B deja **{fmt(b['net'])} USD** frente a "
        f"**{fmt(a['net'])} USD** de A; delta **{fmt(payload['delta_total'])} USD**. B gana "
        f"**{fmt(payload['delta_filled'])} USD** en las {b['ops']} que llena, pero A gana **{fmt(missed['net'])} USD** "
        f"en las {missed['ops']} que B no llena.",
        f"2. **¿Supera la puerta de PF neto R 1,335?** **{'SÍ' if (b['pf_r'] or 0) > 1.335 else 'NO'}**: "
        f"B queda en **{fmt(b['pf_r'], 4)}**.",
        f"3. **¿Merece seguir?** **{'SÍ, solo a forward' if payload['delta_total'] > 0 and (b['pf_r'] or 0) > 1.335 else 'NO'}**. "
+ ("No se aprueba live con este test; no se prueba otra variante." if not (payload['delta_total'] > 0 and (b['pf_r'] or 0) > 1.335) else "Queda como candidato a forward, no como aprobación live."),
        "",
        "## 2. Regla y muestra",
        "",
        "A entra al open de la primera vela con `ts >= signal.ts`, con 1 tick adverso. B pone límite en ORH/ORL, "
        "solo desde `signal.ts`, y llena solo si el precio vuelve al nivel antes del target. Si target y límite "
        "coinciden en la misma vela, no hay llenado: no se asume un camino favorable. Sin toque antes de "
        "`breakout_confirm + 210 min` o de las 15:55, la operación no existe. Misma stop, mismo target absolutos, "
        "misma salida, misma comisión y mismo 1R nominal de 400 USD; la qty se ajusta al stop efectivo de cada entrada.",
        "",
        "**La muestra no es la muestra viva.** Se genera con `entry_reference=none`; la referencia de 297 usa "
        "retesteo 38,2 %. Los 297 se usan solo para la cuenta del tick y como contexto de coste.",
        "",
        "## 3. Por año",
        "",
        "| Año | Señales | B ejecutadas | B llenado % | A PF R | B PF R | A neto USD | B neto USD | A DD R | B DD R |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for year in YEARS_REPORT:
        ya = payload["by_year"]["A"][str(year)]
        yb = payload["by_year"]["B"][str(year)]
        n = sum(1 for row in payload["trades_B"] if int(row["year"]) == year)
        rate = (yb["ops"] / n * 100) if n else 0.0
        lines.append(
            f"| {year} | {n} | {yb['ops']} | {fmt(rate)} | {fmt(ya['pf_r'], 4)} | {fmt(yb['pf_r'], 4)} | "
            f"{fmt(ya['net'])} | {fmt(yb['net'])} | {fmt(ya['dd_r'], 4)} | {fmt(yb['dd_r'], 4)} |"
        )
    lines += [
        "",
        "## 4. Cuenta del tick y señales perdidas",
        "",
        f"- 297 referencias: **{tick['ops']}** operaciones, **{tick['qty_sum']}** contratos; un tick de entrada "
        f"vale **0,50 USD/contrato**. Si todas llenaran: **{fmt(tick['tick_save_all'])} USD**.",
        f"- Con la tasa de llenado de B ({fmt(payload['fill']['rate'])} %): **{fmt(tick['tick_save_with_rate'])} USD** "
        "como aproximación uniforme. En la muestra A/B, el ahorro de un tick de entrada es "
        f"**{fmt(tick['exact_sample']['tick_save_b'])} USD** sobre las {b['ops']} llenadas de B "
        f"({tick['exact_sample']['b_qty']} contratos); A habría pagado {fmt(tick['exact_sample']['tick_save_a'])} USD "
        f"sobre sus {a['ops']} entradas. El tick no compensa las señales perdidas.",
        f"- A en las señales que B no llena: **{missed['ops']}** ops, neto **{fmt(missed['net'])} USD**, "
        f"PF neto R **{fmt(missed['pf_r'], 4)}**. Ese es el coste de oportunidad, no cero.",
        f"- Delta total B−A: **{fmt(payload['delta_total'])} USD**. El ahorro de tick no se presenta como "
        "beneficio si las señales perdidas lo superan.",
        "",
        "## 5. Tabla A — mercado en la ruptura",
        "",
        "Ganadoras primero, perdedoras después, no ejecutadas al final. Hora ET, duración en minutos, bruto y neto en USD; R sobre el riesgo efectivo.",
        "",
        *markdown_table(payload["trades_A"], "A"),
        "",
        "## 6. Tabla B — límite en el nivel de ruptura",
        "",
        "Misma lectura. `SÍ*` = el límite se tocó pero no financiaba 1 contrato con el stop efectivo; no entra en el PF.",
        "",
        *markdown_table(payload["trades_B"], "B"),
        "",
        "## 7. Verificación e integridad",
        "",
        f"- Verificador independiente: `{VERIFY.relative_to(ROOT).as_posix()}`.",
        f"- Tests: `python -m pytest {TEST.relative_to(ROOT).as_posix()} -q`.",
        f"- Resultado de checks: `{CHECK.relative_to(ROOT).as_posix()}`.",
        f"- SHA de integridad: `{SHA_FILE.relative_to(ROOT).as_posix()}`.",
        "- Sin commits, sin LIVE, sin tocar motor, config, base, 8765 ni OOS.",
        "",
        "## 8. Límites",
        "",
        "- OHLC de 1m, no ticks: no se modela cola, prioridad, parciales ni el camino intrabar. Los empates límite/target se resuelven en contra de B.",
        "- El test es por señal, una por sesión; no reejecuta límites diarios, cooldown ni solapamiento de posiciones.",
        "- A no es la entrada viva. Cualquier lectura de “mejor entrada” se limita a esta comparación A/B.",
        "- El nivel de ruptura, el stop y el target vienen del NQ que genera la señal; el fill y las salidas se ejecutan en MNQ, igual que la referencia de 297. No se reconstruye un ORH/ORL propio de MNQ.",
        "- No se probaron variantes de expiración, tolerancia, tick, dirección ni horario. Si no pasa, se cierra.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    started = time.time()
    inputs = check_inputs()
    sessions, dataset = load_sessions()
    live, direct = build_settings()
    tz = live.orb.timezone
    strategy = ORBStrategy(direct)
    rows: list[SignalRow] = []
    no_signal = 0
    start_idx = 1
    if STATE.exists() and PARTIAL.exists():
        state = json.loads(STATE.read_text(encoding="utf-8"))
        if state.get("done"):
            PARTIAL.write_text("", encoding="utf-8")
            STATE.write_text(json.dumps({"next_index": 1}), encoding="utf-8")
        else:
            for line in PARTIAL.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    rows.append(SignalRow(**json.loads(line)))
            start_idx = int(state.get("next_index", 1))
            print(f"[resume] desde sesión {start_idx}; señales={len(rows)}", flush=True)
    else:
        PARTIAL.write_text("", encoding="utf-8")
        STATE.write_text(json.dumps({"next_index": 1}), encoding="utf-8")
    seen_ids = {row.signal_id for row in rows}
    for idx, (day, nq, es, mnq) in enumerate(sessions, 1):
        if idx < start_idx:
            continue
        if idx % 10 == 0:
            print(f"[scan] sesión {idx}/{len(sessions)} · señales={len(rows)}", flush=True)
            gc.collect()
        signal = first_signal(strategy, day, nq, es, tz)
        if signal is None:
            no_signal += 1
            STATE.write_text(json.dumps({"next_index": idx + 1, "signals": len(rows)}), encoding="utf-8")
            continue
        row = build_rows(day, signal, mnq, tz)
        if row is not None and row.signal_id not in seen_ids:
            rows.append(row)
            seen_ids.add(row.signal_id)
            with PARTIAL.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(asdict(row), ensure_ascii=False) + "\n")
        STATE.write_text(json.dumps({"next_index": idx + 1, "signals": len(rows)}), encoding="utf-8")
    if not rows:
        raise RuntimeError("sin señales")
    no_signal = len(sessions) - len(rows)

    a_rows = [r.a_dict() for r in rows]
    b_rows = [r.b_dict() for r in rows]
    b_exec_ids = {r.signal_id for r in rows if r.b_exec}
    a_missed = [r.a_dict() for r in rows if r.signal_id not in b_exec_ids]
    b_filled = [r.b_dict() for r in rows if r.b_exec]
    # A sobre las señales que B sí llena, para descomponer el delta.
    a_filled = [r.a_dict() for r in rows if r.b_exec]
    a_all = a_rows

    signals = len(rows)
    b_touched = sum(1 for r in rows if r.b_touched)
    b_exec = sum(1 for r in rows if r.b_exec)
    b_no_size = sum(1 for r in rows if r.b_no_size)
    b_no_fill = signals - b_touched
    fill_rate = b_exec / signals * 100 if signals else 0.0
    ref = read_reference()
    tick_save_with_rate = ref["tick_save_all"] * fill_rate / 100
    exact_b_qty = sum(r.b_qty for r in rows if r.b_exec)
    exact_a_qty = sum(r.a_qty for r in rows if r.a_exec)
    exact_tick_save = round(exact_b_qty * TICK_VALUE, 2)

    a_metrics = metrics(a_rows)
    b_metrics = metrics(b_rows)
    a_missed_metrics = metrics(a_missed)
    a_filled_metrics = metrics(a_filled)
    payload = {
        "schema": "entrada-limite-vs-mercado-20261213",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "prereg": inputs["prereg"],
        "inputs": inputs,
        "period": {
            "start": START.isoformat(), "end": END.isoformat(),
            "sessions": dataset["sessions"],
            "years": (END - START).days / 365.25,
        },
        "dataset": dataset,
        "counts": {"signals": signals, "sessions_without_signal": no_signal},
        "fill": {
            "signals": signals, "touched": b_touched, "executed": b_exec,
            "no_fill": b_no_fill, "no_size": b_no_size,
            "rate": round(fill_rate, 4), "touch_rate": round(b_touched / signals * 100, 4) if signals else 0.0,
        },
        "arms": {"A": a_metrics, "B": b_metrics},
        "by_year": {"A": by_year(a_rows), "B": by_year(b_rows)},
        "missed": a_missed_metrics,
        "a_on_b_filled": a_filled_metrics,
        "delta_total": round(b_metrics["net"] - a_metrics["net"], 2),
        "delta_filled": round(b_metrics["net"] - a_filled_metrics["net"], 2),
        "tick_297": {
            **ref,
            "tick_save_with_rate": round(tick_save_with_rate, 2),
            "exact_sample": {
                "a_qty": exact_a_qty, "b_qty": exact_b_qty,
                "tick_save_a": round(exact_a_qty * TICK_VALUE, 2),
                "tick_save_b": exact_tick_save,
            },
        },
        "trades_A": a_rows,
        "trades_B": b_rows,
        "rules": {
            "tick": TICK, "tick_value": TICK_VALUE, "point_value": POINT_VALUE,
            "commission_side": COMMISSION, "risk_usd": RISK_USD,
            "slip_entry_a_ticks": 1, "slip_entry_b_ticks": 0, "slip_exit_ticks": 1,
            "expiry": "breakout_confirm + 210m, cap 15:55 ET",
            "fill_rule": "target antes que límite = no fill; límite y target en la misma vela = no fill; gap = fill al nivel",
        },
    }
    STATE.write_text(json.dumps({"done": True, "signals": len(rows)}), encoding="utf-8")
    RESULTS.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    signal_fields = [
        "signal_id", "session", "year", "direction", "signal_ts", "breakout_ts", "confirm_ts",
        "breakout_level", "signal_entry", "stop", "target",
    ]
    write_csv(SIGNALS, [{"signal_id": r.signal_id, "session": r.session, "year": r.year,
                         "direction": r.direction, "signal_ts": r.signal_ts,
                         "breakout_ts": r.breakout_ts, "confirm_ts": r.confirm_ts,
                         "breakout_level": r.breakout_level, "signal_entry": r.signal_entry,
                         "stop": r.stop, "target": r.target} for r in rows], signal_fields)
    a_fields = list(a_rows[0].keys())
    b_fields = list(b_rows[0].keys())
    write_csv(TRADES_A, a_rows, a_fields)
    write_csv(TRADES_B, b_rows, b_fields)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(build_report(payload), encoding="utf-8")
    print(f"[OK] {signals} señales; B {b_exec}/{signals} ({fill_rate:.2f} %); A PF R {a_metrics['pf_r']}; B PF R {b_metrics['pf_r']}; delta {payload['delta_total']}")
    print(f"[OK] archivos en {OUT} y {REPORT}")
    print(f"[time] {time.time() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
