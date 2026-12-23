"""ORB actual en MNQ, NQ y MES con sizing de riesgo fijo 1R = 400 USD.

MES se deriva de las mismas barras de ES: mismo precio, multiplicador 1/10.
No se descargan datos nuevos ni se sintetizan precios. El estudio incluye un
sanity check MES/ES en qty=1 antes de medir; si los puntos no coinciden, para.

Uso:
    python var/mes_micro/measure_mes_micro.py --sanity
    python var/mes_micro/measure_mes_micro.py --instrument MNQ
    python var/mes_micro/measure_mes_micro.py --instrument NQ
    python var/mes_micro/measure_mes_micro.py --instrument MES
    python var/mes_micro/measure_mes_micro.py --combine
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
import sys
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from server.config import Settings, apply_settings  # noqa: E402
from server.execution import ExecutionEngine  # noqa: E402
from server.market.csv_data import CsvDataset, REQUIRED_SYMBOLS  # noqa: E402
from server.risk import RiskManager  # noqa: E402
from server.strategy.strategy import ORBStrategy  # noqa: E402
from server.timeutil import et_date, et_hm, et_minutes, local_dt  # noqa: E402

DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
PRE = OUT / "PREREGISTRO_MES_MICRO_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_MES_MICRO_20261213.md.sha256"
REPORT = ROOT / "reports/backtest/MES_MICRO_20261213.md"
RESULTS = OUT / "resultados.json"
TRADES = OUT / "trades_mes_all.csv"
DISCARDS = OUT / "discards_mes_all.csv"
BARS = OUT / "bars_mes.csv"
SANITY = OUT / "sanity.json"
SHA_FILE = OUT / "SHA256SUMS_MES_MICRO.txt"
VERIFY = OUT / "verify_mes_micro.py"
TEST = ROOT / "tests/test_mes_micro_20261213.py"
CHECK_RESULTS = OUT / "check_results.txt"

EXPECTED_PRE = "9ed8d090bfe057c3264780d617b9e83cd863944bb486bb9f43badd971ca3c497"
RISK_USD = 400.0
BYPASS_PCT = 10.0  # máximo permitido por RiskSettings; no es el riesgo real
BYPASS_MAX_CONTRACTS = 100  # solo bypass de RiskSettings; la qty fija se sobrescribe
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"

START = date(2023, 1, 10)
END = date(2026, 6, 30)
EXPECTED_SESSIONS = 856
FILTER_HOURS = frozenset({13, 14, 15})
YEARS = (END - START).days / 365.25
MIN_OPS = 40.0 * YEARS
ET = ZoneInfo("America/New_York")
YEARS_REPORT = (2023, 2024, 2025, 2026)


@dataclass(frozen=True)
class Spec:
    name: str
    primary: str
    comparison: str
    family: str
    tick_size: float
    tick_value: float
    point_value: float
    commission: float
    data_symbol: str = ""


SPECS: dict[str, Spec] = {
    "MNQ": Spec("MNQ", "NQ", "ES", "NQ", 0.25, 0.50, 2.0, 0.94),
    "NQ": Spec("NQ", "NQ", "ES", "NQ", 0.25, 5.00, 20.0, 2.57),
    "MES": Spec("MES", "ES", "NQ", "MES", 0.25, 1.25, 5.0, 0.37, "ES"),
}
INSTRUMENT_ORDER = ("MNQ", "NQ", "MES")

FIELDS = [
    "instrument", "family", "signal_id", "session", "year", "direction",
    "qty", "planned_qty", "risk_usd", "entry_ts", "exit_ts", "duration_sec",
    "signal_ts", "signal_hour", "signal_entry", "entry_raw", "entry_price",
    "exit_raw", "exit_price", "stop", "target", "exit_reason", "risk_amount",
    "gross", "slip", "fees", "net", "r", "filtered", "gap_stop",
    "gap_target", "ambiguous_bar", "contract", "expiry",
]

DISCARD_FIELDS = [
    "instrument", "family", "signal_id", "session", "year", "signal_ts",
    "signal_hour", "filtered", "entry_ts", "signal_entry", "stop",
    "stop_ticks", "per_contract", "planned_qty", "reason", "risk_usd",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_prereg() -> dict[str, Any]:
    line = PRE_HASH.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    if Path(rel.strip().lstrip("*")).name != PRE.name:
        raise RuntimeError(f"sidecar apunta a {rel}")
    actual = sha256(PRE)
    if actual != digest or actual != EXPECTED_PRE:
        raise RuntimeError(f"pre-registro alterado: {actual}")
    return {"path": PRE.relative_to(ROOT).as_posix(), "sha256": actual}


def check_inputs() -> dict[str, Any]:
    checks = {"data": (DATA, EXPECTED_DATA), "config": (LIVE, EXPECTED_CONFIG)}
    out: dict[str, Any] = {}
    for key, (path, expected) in checks.items():
        actual = sha256(path)
        if actual != expected:
            raise RuntimeError(f"{key} {actual} != {expected}")
        out[key] = {"path": path.relative_to(ROOT).as_posix(), "sha256": actual}
    return out


def flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            out.update(flatten(item, f"{prefix}.{key}" if prefix else key))
        return out
    return {prefix: value}


ALLOWED_CHANGES = {
    "instrument", "reference_symbol", "comparison_symbol",
    "execution.tick_value", "execution.point_value",
    "execution.commission_per_contract_side", "execution.fill_model",
    "execution.slippage_ticks", "execution.max_slippage_ticks",
    "execution.simulate_partial_fills",
    "feed.provider", "feed.csv_path", "feed.series_mode",
    "feed.exclude_roll_sessions", "feed.start_date", "feed.loop_sessions",
    "risk.risk_per_trade_pct", "risk.max_contracts", "risk.size_at_fill",
}


def build_settings(spec: Spec) -> Settings:
    live = Settings.model_validate_json(LIVE.read_text(encoding="utf-8"))
    patch = {
        "instrument": spec.name,
        "reference_symbol": spec.primary,
        "comparison_symbol": spec.comparison,
        "execution": {
            "tick_size": spec.tick_size,
            "tick_value": spec.tick_value,
            "point_value": spec.point_value,
            "commission_per_contract_side": spec.commission,
            "fill_model": "next_open",
            "slippage_ticks": 1,
            "max_slippage_ticks": 4,
            "simulate_partial_fills": False,
        },
        "feed": {
            "provider": "csv",
            "csv_path": str(DATA),
            "series_mode": "adjusted",
            "exclude_roll_sessions": True,
            "loop_sessions": False,
            "start_date": START.isoformat(),
        },
        "risk": {
            "risk_per_trade_pct": BYPASS_PCT,
            "max_contracts": BYPASS_MAX_CONTRACTS,
            "size_at_fill": True,
        },
    }
    settings = apply_settings(live, patch)
    live_flat, new_flat = flatten(live.model_dump()), flatten(settings.model_dump())
    changed = {key for key in live_flat.keys() | new_flat.keys() if live_flat.get(key) != new_flat.get(key)}
    bad = changed - ALLOWED_CHANGES
    if bad:
        raise RuntimeError(f"parámetros alterados fuera de la lista: {sorted(bad)}")
    for group in ("orb", "smt", "strategy"):
        if getattr(settings, group).model_dump() != getattr(live, group).model_dump():
            raise RuntimeError(f"{group} cambió; la regla debe quedar congelada")
    live_risk, new_risk = live.risk.model_dump(), settings.risk.model_dump()
    for key, value in live_risk.items():
        if key in {"risk_per_trade_pct", "max_contracts", "size_at_fill"}:
            continue
        if new_risk[key] != value:
            raise RuntimeError(f"risk.{key} cambió; solo se permite el tamaño")
    if settings.risk.risk_per_trade_pct != BYPASS_PCT:
        raise RuntimeError(f"bypass de porcentaje {settings.risk.risk_per_trade_pct} != {BYPASS_PCT}")
    if settings.risk.max_contracts != BYPASS_MAX_CONTRACTS:
        raise RuntimeError(f"bypass de contratos {settings.risk.max_contracts} != {BYPASS_MAX_CONTRACTS}")
    if settings.risk.size_at_fill is not True:
        raise RuntimeError("size_at_fill debe estar activo para el presupuesto 1R")
    if abs(settings.strategy.tp_rr - 2.0) > 1e-9:
        raise RuntimeError(f"tp_rr {settings.strategy.tp_rr} != 2.0")
    if settings.feed.csv_path != str(DATA):
        raise RuntimeError("feed.csv_path no coincide")
    return settings


def load_sessions() -> tuple[list[tuple[date, dict[str, list[Any]]]], dict[str, Any], CsvDataset]:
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
    sessions = [
        (day, data)
        for day, data in sorted(by_day.items())
        if START <= day <= END
        and data["NQ"]
        and len(data["NQ"]) == len(data["MNQ"]) == len(data["ES"])
    ]
    if len(sessions) != EXPECTED_SESSIONS:
        raise RuntimeError(f"sesiones {len(sessions)} != {EXPECTED_SESSIONS}")
    if sessions[0][0] != START or sessions[-1][0] != END:
        raise RuntimeError(f"rango {sessions[0][0]}..{sessions[-1][0]}")
    if any(day > END for day, _ in sessions):
        raise RuntimeError("hay sesiones después de 2026-06-30")
    manifest = ds.manifest
    first_ts = min(b.ts for _, data in sessions for b in data["NQ"])
    last_ts = max(b.ts for _, data in sessions for b in data["NQ"])
    dataset = {
        "kind": "csv",
        "id": ds.dataset_id,
        "series_id": ds.series_id,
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
            "available": len(manifest.get("all_sessions") or []),
            "excluded": len(manifest.get("excluded_sessions") or []),
            "dates": [day.isoformat() for day, _ in sessions],
        },
    }
    return sessions, dataset, ds


def price_offsets(spec: Spec, ds: CsvDataset) -> dict[str, float]:
    """Offset acumulado de la serie adjusted para el símbolo primario."""
    manifest = ds.manifest
    rolls = manifest.get("rolls") or []
    contracts_by_session = manifest.get("contracts_by_session") or {}
    if not rolls or not contracts_by_session:
        return {}
    key = "ES" if spec.primary == "ES" else "NQ"
    cumulative = 0.0
    by_contract: dict[str, float] = {}
    for event in reversed(rolls):
        applied = event.get("applied_offsets") or {}
        offset = applied.get(key)
        from_code = (event.get("from") or {}).get(key)
        if offset is None or not from_code:
            return {}
        cumulative += float(offset)
        by_contract[from_code] = cumulative
    return {
        day: by_contract[contracts[key]]
        for day, contracts in contracts_by_session.items()
        if contracts.get(key) in by_contract
    }


def hhmm(minutes: float) -> str:
    total = int(round(minutes))
    return f"{total // 60:02d}:{total % 60:02d}"


def entry_minutes(row: dict[str, Any]) -> float:
    value = datetime.fromtimestamp(int(row["entry_ts"]), ET)
    return value.hour * 60 + value.minute + value.second / 60


def exit_minutes(row: dict[str, Any]) -> float:
    value = datetime.fromtimestamp(int(row["exit_ts"]), ET)
    return value.hour * 60 + value.minute + value.second / 60


def number(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "n/d"
    text = f"{value:,.{digits}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def pf_text(value: float | None, ops: int, gross_profit: float, gross_loss: float) -> str:
    if ops == 0:
        return "n/d"
    if ops < 10:
        return "n/d"
    if value is not None:
        return number(value, 4)
    if gross_loss == 0 and gross_profit > 0:
        return "∞"
    return "n/d"


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {
            "ops": 0, "wins": 0, "losses": 0,
            "gross_pf": None, "net_pf": None,
            "gross_pf_r": None, "net_pf_r": None,
            "net": 0.0, "net_r": 0.0, "gross": 0.0, "gross_r": 0.0,
            "slip": 0.0, "fees": 0.0,
            "dd_r": 0.0, "avg_r": None, "risk_avg": 0.0, "qty_avg": 0.0,
            "gross_profit_gross": 0.0, "gross_loss_gross": 0.0,
            "gross_profit_net": 0.0, "gross_loss_net": 0.0,
            "gross_profit_gross_r": 0.0, "gross_loss_gross_r": 0.0,
            "gross_profit_net_r": 0.0, "gross_loss_net_r": 0.0,
        }
    grosses = [float(row["gross"]) for row in rows]
    nets = [float(row["net"]) for row in rows]
    risks = [float(row["risk_amount"]) for row in rows]
    gross_r = [gross / risk for gross, risk in zip(grosses, risks) if risk]
    net_r = [net / risk for net, risk in zip(nets, risks) if risk]
    gp_gross = round(sum(value for value in grosses if value > 0), 2)
    gl_gross = round(-sum(value for value in grosses if value < 0), 2)
    gp_net = round(sum(value for value in nets if value > 0), 2)
    gl_net = round(-sum(value for value in nets if value < 0), 2)
    gp_gross_r = round(sum(value for value in gross_r if value > 0), 4)
    gl_gross_r = round(-sum(value for value in gross_r if value < 0), 4)
    gp_net_r = round(sum(value for value in net_r if value > 0), 4)
    gl_net_r = round(-sum(value for value in net_r if value < 0), 4)
    cum = peak = dd = 0.0
    for row in sorted(rows, key=lambda item: (item["exit_ts"], item["entry_ts"], item["instrument"], item["signal_id"])):
        risk = float(row["risk_amount"])
        cum += float(row["net"]) / risk if risk else 0.0
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {
        "ops": len(rows),
        "wins": sum(1 for value in nets if value > 0),
        "losses": sum(1 for value in nets if value < 0),
        "gross_pf": round(gp_gross / gl_gross, 4) if gl_gross else None,
        "net_pf": round(gp_net / gl_net, 4) if gl_net else None,
        "gross_pf_r": round(gp_gross_r / gl_gross_r, 4) if gl_gross_r else None,
        "net_pf_r": round(gp_net_r / gl_net_r, 4) if gl_net_r else None,
        "net": round(sum(nets), 2),
        "net_r": round(sum(net_r), 4),
        "gross": round(sum(grosses), 2),
        "gross_r": round(sum(gross_r), 4),
        "slip": round(sum(float(row["slip"]) for row in rows), 2),
        "fees": round(sum(float(row["fees"]) for row in rows), 2),
        "dd_r": round(dd, 4),
        "avg_r": round(statistics.fmean(net_r), 4) if net_r else None,
        "risk_avg": round(statistics.fmean(risks), 2) if risks else 0.0,
        "qty_avg": round(statistics.fmean(float(row["qty"]) for row in rows), 2) if rows else 0.0,
        "gross_profit_gross": gp_gross,
        "gross_loss_gross": gl_gross,
        "gross_profit_net": gp_net,
        "gross_loss_net": gl_net,
        "gross_profit_gross_r": gp_gross_r,
        "gross_loss_gross_r": gl_gross_r,
        "gross_profit_net_r": gp_net_r,
        "gross_loss_net_r": gl_net_r,
    }


def discard_counts(discards: list[dict[str, Any]], arm: str = "baseline") -> dict[str, Any]:
    rows = discards if arm == "baseline" else [row for row in discards if bool(row["filtered"])]
    by_year = {
        str(year): sum(1 for row in rows if int(row["year"]) == year)
        for year in YEARS_REPORT
    }
    return {
        "total": len(rows),
        "by_year": by_year,
        "qty_lt_1": sum(1 for row in rows if row["reason"] == "qty<1"),
        "fill_zero": sum(1 for row in rows if row["reason"] == "fill_zero"),
    }


def filter_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if bool(row["filtered"])]


def effective_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Colapsa MNQ/NQ con el mismo signal_id; MES se conserva entero."""
    nq: dict[tuple[str, str], dict[str, Any]] = {}
    mes: list[dict[str, Any]] = []
    for row in rows:
        if row["family"] == "MES":
            mes.append(row)
        else:
            key = ("NQ", str(row["signal_id"]))
            if key not in nq:
                nq[key] = row
    return list(nq.values()) + mes


def by_year(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {str(year): metrics([row for row in rows if int(row["year"]) == year]) for year in YEARS_REPORT}


def gate(eff_base: list[dict[str, Any]], eff_filter: list[dict[str, Any]]) -> dict[str, Any]:
    base = metrics(eff_base)
    filt = metrics(eff_filter)
    sample_ok = len(eff_filter) >= MIN_OPS
    if filt["net_pf_r"] is None:
        pf_ok = filt["gross_profit_net_r"] > 0
    elif base["net_pf_r"] is None:
        pf_ok = False
    else:
        pf_ok = filt["net_pf_r"] > base["net_pf_r"]
    if filt["avg_r"] is None:
        avg_ok = False
    elif base["avg_r"] is None:
        avg_ok = False
    else:
        avg_ok = filt["avg_r"] > base["avg_r"]
    edge_ok = pf_ok and avg_ok
    confirmed = sample_ok and edge_ok
    if not sample_ok:
        verdict = "falta de muestra; no aprobado"
    elif not edge_ok:
        verdict = "filtro no confirmado; ruido"
    else:
        verdict = "filtro aprobado con la muestra disponible"
    return {
        "ops_effective": len(eff_filter),
        "min_ops": round(MIN_OPS, 2),
        "ops_per_year": round(len(eff_filter) / YEARS, 2),
        "years": round(YEARS, 4),
        "sample_ok": sample_ok,
        "pf_ok": pf_ok,
        "avg_r_ok": avg_ok,
        "edge_ok": edge_ok,
        "confirmed": confirmed,
        "verdict": verdict,
        "baseline_pf_net_r": base["net_pf_r"],
        "filter_pf_net_r": filt["net_pf_r"],
        "baseline_avg_r": base["avg_r"],
        "filter_avg_r": filt["avg_r"],
        "baseline_pf_net": base["net_pf"],
        "filter_pf_net": filt["net_pf"],
        "baseline_net": base["net"],
        "filter_net": filt["net"],
        "baseline_net_r": base["net_r"],
        "filter_net_r": filt["net_r"],
        "surviving_arm": "filter" if confirmed else "baseline",
    }


def collect_trade(
    spec: Spec,
    settings: Settings,
    trade: Any,
    exit_bar: Any,
    raw_exit_override: float | None = None,
) -> dict[str, Any]:
    meta = dict(trade.meta or {})
    direction = str(trade.direction)
    sign = 1.0 if direction == "long" else -1.0
    raw_entry = float(meta.get("entry_raw") or 0.0)
    if not raw_entry:
        raw_entry = float(trade.entry_price) - sign * settings.execution.slippage_ticks * settings.execution.tick_size
    if raw_exit_override is None:
        reason = str(trade.exit_reason)
        if reason == "stop_loss":
            raw_exit = float(exit_bar.open) if meta.get("gap_stop") else float(trade.stop)
        elif reason == "take_profit":
            raw_exit = float(exit_bar.open) if meta.get("gap_target") else float(trade.target)
        elif reason == "session_close":
            raw_exit = float(exit_bar.close)
        else:
            raw_exit = float(trade.exit_price)
    else:
        raw_exit = float(raw_exit_override)
    entry_slip = max(0.0, sign * (float(trade.entry_price) - raw_entry))
    exit_slip = max(0.0, sign * (raw_exit - float(trade.exit_price)))
    slip_usd = round((entry_slip + exit_slip) * spec.point_value * int(trade.qty), 2)
    gross_before = round(float(trade.gross_pnl) + slip_usd, 2)
    fees = round(float(trade.fees), 2)
    net = round(gross_before - slip_usd - fees, 2)
    if abs(net - float(trade.pnl)) > 0.02:
        raise RuntimeError(f"{meta.get('signal_id')}: net {net} != pnl {trade.pnl}")
    entry_dt = datetime.fromtimestamp(int(trade.entry_ts), ET)
    signal_ts = int(trade.entry_ts) - 60
    signal_hour = datetime.fromtimestamp(signal_ts, ET).hour
    risk = float(trade.risk_amount)
    signal_entry = float(meta.get("signal_entry") or trade.entry_price)
    planned_qty = int(meta.get("planned_qty") or trade.qty)
    return {
        "instrument": spec.name,
        "family": spec.family,
        "signal_id": str(meta.get("signal_id") or trade.id),
        "session": entry_dt.date().isoformat(),
        "year": entry_dt.year,
        "direction": direction,
        "qty": int(trade.qty),
        "planned_qty": planned_qty,
        "risk_usd": RISK_USD,
        "entry_ts": int(trade.entry_ts),
        "exit_ts": int(trade.exit_ts),
        "duration_sec": int(trade.duration_sec),
        "signal_ts": signal_ts,
        "signal_hour": signal_hour,
        "signal_entry": round(signal_entry, 4),
        "entry_raw": round(raw_entry, 4),
        "entry_price": float(trade.entry_price),
        "exit_raw": round(raw_exit, 4),
        "exit_price": float(trade.exit_price),
        "stop": float(trade.stop),
        "target": float(trade.target),
        "exit_reason": str(trade.exit_reason),
        "risk_amount": risk,
        "gross": gross_before,
        "slip": slip_usd,
        "fees": fees,
        "net": net,
        "r": round(net / risk, 6) if risk else 0.0,
        "filtered": signal_hour in FILTER_HOURS,
        "gap_stop": bool(meta.get("gap_stop")),
        "gap_target": bool(meta.get("gap_target")),
        "ambiguous_bar": bool(meta.get("ambiguous_bar")),
        "contract": str(trade.contract or meta.get("contract") or ""),
        "expiry": str(trade.expiry or meta.get("expiry") or ""),
    }


def discard_row(
    spec: Spec,
    signal: Any,
    entry_ts: int,
    stop_ticks: float,
    reason: str,
    planned_qty: int,
) -> dict[str, Any]:
    entry_dt = datetime.fromtimestamp(int(entry_ts), ET)
    signal_ts = int(entry_ts) - 60
    signal_hour = datetime.fromtimestamp(signal_ts, ET).hour
    return {
        "instrument": spec.name,
        "family": spec.family,
        "signal_id": str(signal.id),
        "session": entry_dt.date().isoformat(),
        "year": entry_dt.year,
        "signal_ts": signal_ts,
        "signal_hour": signal_hour,
        "filtered": signal_hour in FILTER_HOURS,
        "entry_ts": int(entry_ts),
        "signal_entry": round(float(signal.entry_price), 4),
        "stop": round(float(signal.stop), 4),
        "stop_ticks": round(float(stop_ticks), 4),
        "per_contract": round(float(stop_ticks) * spec.tick_value, 2),
        "planned_qty": int(planned_qty),
        "reason": reason,
        "risk_usd": RISK_USD,
    }


class FixedRiskSizer:
    """Size at fill with the signal's 1R budget, capped by the signal qty."""

    def __init__(self, execution: ExecutionEngine) -> None:
        self.execution = execution

    def size(self, equity: float, stop_ticks: float) -> tuple[int, float, str]:
        sig = self.execution.pending_entry
        if sig is None:
            return 0, 0.0, "sin señal pendiente"
        tick = self.execution.tick
        tick_value = self.execution.settings.execution.tick_value
        budget = float(sig.risk_amount) or (
            sig.qty * abs(sig.entry_price - sig.stop) / tick * tick_value
        )
        per_contract = stop_ticks * tick_value
        max_qty = math.floor(budget / per_contract) if per_contract > 0 else 0
        qty = min(sig.qty, max_qty)
        if qty < 1:
            return 0, 0.0, "Capital/riesgo insuficiente"
        return qty, round(qty * per_contract, 2), ""


class FixedRiskExecution(ExecutionEngine):
    """Research engine: enforce the 1R fill budget at entry."""

    def __init__(self, settings: Settings, **kwargs: Any) -> None:
        super().__init__(settings, **kwargs)
        self._risk = FixedRiskSizer(self)


def run_instrument(
    spec: Spec,
    sessions: list[tuple[date, dict[str, list[Any]]]],
    dataset: dict[str, Any],
    ds: CsvDataset,
    force_qty: int | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    settings = build_settings(spec)
    execution = FixedRiskExecution(settings, emit=lambda *a, **k: None, mode="backtest")
    risk = RiskManager(settings)
    strategy = ORBStrategy(settings, price_offsets=price_offsets(spec, ds))
    equity = float(settings.risk.initial_capital)
    rows: list[dict[str, Any]] = []
    discards: list[dict[str, Any]] = []
    tick_size = settings.execution.tick_size
    tick_value = settings.execution.tick_value
    slip_price = settings.execution.slippage_ticks * tick_size
    tz = settings.orb.timezone

    def collect(exit_bar: Any, start: int, day_pnl: list[float], day_trades: list[int],
                losses: list[int], last_exit: list[int | None], raw_exit: float | None = None) -> None:
        nonlocal equity
        for trade in execution.closed_trades[start:]:
            row = collect_trade(spec, settings, trade, exit_bar, raw_exit)
            rows.append(row)
            equity += float(trade.pnl)
            day_pnl[0] += float(trade.pnl)
            day_trades[0] += 1
            last_exit[0] = int(trade.exit_ts)
            losses[0] = losses[0] + 1 if float(trade.pnl) < 0 else 0

    for day_index, (day, data) in enumerate(sessions, start=1):
        if day_index % 50 == 0:
            print(f"[{spec.name}] sesión {day_index}/{len(sessions)} · trades={len(rows)}", flush=True)
        primary_all = data[spec.primary]
        comparison_all = data[spec.comparison]
        exec_symbol = spec.data_symbol or spec.name
        exec_all = data[exec_symbol]
        if not primary_all or len(primary_all) != len(exec_all) or len(primary_all) != len(comparison_all):
            raise RuntimeError(f"{day} desalineado para {spec.name}")
        day_start_equity = equity
        day_pnl = [0.0]
        day_trades = [0]
        losses = [0]
        last_exit: list[int | None] = [None]
        rejected: set[str] = set()
        seen: set[str] = set()

        for i, primary_bar in enumerate(primary_all):
            exec_bar = exec_all[i]
            before = len(execution.closed_trades)
            pending_before = execution.pending_entry
            zeros_before = len(execution.size_at_fill_zero)
            if pending_before is not None and exec_bar.ts >= pending_before.ts:
                pending_before.meta["entry_raw"] = float(exec_bar.open)
            execution.on_bar(exec_bar)
            for zero in execution.size_at_fill_zero[zeros_before:]:
                source = pending_before if pending_before is not None and pending_before.id == zero["signal_id"] else None
                if source is None:
                    raise RuntimeError(f"fill zero sin señal: {zero}")
                discards.append(
                    discard_row(
                        spec,
                        source,
                        int(zero["ts"]),
                        float(zero["stop_ticks_fill"]),
                        "fill_zero",
                        int(zero.get("planned_qty") or source.qty),
                    )
                )
            collect(exec_bar, before, day_pnl, day_trades, losses, last_exit)

            if (
                settings.risk.close_at_session_end
                and execution.position is not None
                and et_hm(primary_bar.ts, tz) >= settings.risk.session_close_time
            ):
                pos = execution.position
                raw = float(exec_bar.close)
                close_price = raw - slip_price if pos.direction == "long" else raw + slip_price
                before = len(execution.closed_trades)
                execution.close(close_price, int(primary_bar.ts) + 60, "session_close")
                collect(exec_bar, before, day_pnl, day_trades, losses, last_exit, raw_exit=raw)

            if execution.position is not None or execution.pending_entry is not None:
                continue
            if day_trades[0] >= settings.risk.max_trades_per_day:
                continue
            ts = int(primary_bar.ts) + 60
            minute = et_minutes(ts, tz)
            if minute < 600 or minute > 945:
                continue
            if i + 1 >= len(primary_all):
                continue
            assess = strategy.evaluate(primary_all[:i + 1], comparison_all[:i + 1], True)
            signal = assess.signal
            if signal is None or signal.id in rejected or signal.id in seen:
                continue
            if force_qty is not None:
                # Sanity MES/ES: qty=1 y presupuesto amplio para que ninguna
                # operación se cancele por tamaño; se comparan precios/puntos.
                signal.qty = force_qty
                signal.risk_amount = 1e9
            else:
                decision = risk.evaluate(
                    signal,
                    equity=equity,
                    open_positions=0,
                    day_pnl=day_pnl[0],
                    day_start_equity=day_start_equity,
                    trades_today=day_trades[0],
                    now_ts=ts,
                    last_exit_ts=last_exit[0],
                    consecutive_losses=losses[0],
                    has_pending_entry=False,
                )
                if not decision.ok:
                    # El bypass del 10 % puede quedarse corto en ES con stops muy
                    # anchos. Eso sigue siendo un descarte por tamaño de 1R, no una
                    # operación perdida sin contador.
                    if "Capital/riesgo insuficiente" in decision.reason:
                        stop_ticks = abs(float(signal.entry_price) - float(signal.stop)) / tick_size
                        discards.append(discard_row(spec, signal, ts, stop_ticks, "qty<1", 0))
                    rejected.add(signal.id)
                    continue
                stop_ticks = abs(float(signal.entry_price) - float(signal.stop)) / tick_size
                per_contract = stop_ticks * tick_value
                qty = int(math.floor(RISK_USD / per_contract + 1e-9)) if per_contract > 0 else 0
                if qty < 1:
                    discards.append(discard_row(spec, signal, ts, stop_ticks, "qty<1", 0))
                    rejected.add(signal.id)
                    continue
                signal.qty = qty
                # El presupuesto del fill es 1R nominal. Si se usara el riesgo
                # efectivo del signal (qty*stop), un fill que solo amplía el stop
                # dentro de 400 USD podría cancelar una operación que sí cabe en 1R.
                signal.risk_amount = RISK_USD
            active = (dataset.get("contracts_by_session") or {}).get(day.isoformat(), {})
            if active.get(exec_symbol):
                signal.meta["contract"] = active[exec_symbol]
                signal.meta["expiry"] = (dataset.get("expiry_by_session") or {}).get(
                    day.isoformat(), {}
                ).get(exec_symbol)
            execution.arm(signal)
            seen.add(signal.id)

        if execution.position is not None:
            pos = execution.position
            raw = float(exec_all[-1].close)
            close_price = raw - slip_price if pos.direction == "long" else raw + slip_price
            before = len(execution.closed_trades)
            execution.close(close_price, int(exec_all[-1].ts) + 60, "session_close")
            collect(exec_all[-1], before, day_pnl, day_trades, losses, last_exit, raw_exit=raw)

    meta = {
        "instrument": spec.name,
        "primary": spec.primary,
        "comparison": spec.comparison,
        "family": spec.family,
        "risk_usd": RISK_USD,
        "settings": settings.model_dump(),
        "trades": len(rows),
        "baseline": metrics(rows),
        "filter": metrics(filter_rows(rows)),
        "by_year": {"baseline": by_year(rows), "filter": by_year(filter_rows(rows))},
        "discards": {
            "total": len(discards),
            "baseline": discard_counts(discards, "baseline"),
            "filter": discard_counts(discards, "filter"),
            "by_reason": {
                "qty<1": sum(1 for row in discards if row["reason"] == "qty<1"),
                "fill_zero": sum(1 for row in discards if row["reason"] == "fill_zero"),
            },
        },
        "dataset": {
            "id": dataset["id"],
            "series_id": dataset["series_id"],
            "selected_range": dataset["selected_range"],
            "sessions": dataset["sessions"]["count"],
        },
    }
    return rows, discards, meta


ES_REF = Spec("ES", "ES", "NQ", "ES", 0.25, 12.50, 50.0, 2.57, "ES")


def sanity_check(
    sessions: list[tuple[date, dict[str, list[Any]]]],
    dataset: dict[str, Any],
    ds: CsvDataset,
) -> dict[str, Any]:
    mes_rows, _, _ = run_instrument(SPECS["MES"], sessions, dataset, ds, force_qty=1)
    es_rows, _, _ = run_instrument(ES_REF, sessions, dataset, ds, force_qty=1)
    mes = {str(row["signal_id"]): row for row in mes_rows}
    es = {str(row["signal_id"]): row for row in es_rows}
    errors: list[str] = []
    evidence: list[dict[str, Any]] = []
    if set(mes) != set(es):
        errors.append(f"ids MES {len(mes)} != ES {len(es)}; solo MES={sorted(set(mes)-set(es))[:3]}; solo ES={sorted(set(es)-set(mes))[:3]}")
    compared = 0
    for key in sorted(set(mes) & set(es)):
        a, b = mes[key], es[key]
        compared += 1
        for field in ("entry_ts", "exit_ts", "duration_sec", "signal_ts", "signal_hour", "direction", "exit_reason"):
            if a[field] != b[field]:
                errors.append(f"{key}/{field}: {a[field]} != {b[field]}")
        for field in ("entry_raw", "entry_price", "exit_raw", "exit_price", "stop", "target"):
            if abs(float(a[field]) - float(b[field])) > 1e-6:
                errors.append(f"{key}/{field}: {a[field]} != {b[field]}")
        for field in ("gap_stop", "gap_target"):
            if bool(a[field]) != bool(b[field]):
                errors.append(f"{key}/{field}")
        sign = 1.0 if a["direction"] == "long" else -1.0
        pa = sign * (float(a["exit_raw"]) - float(a["entry_raw"]))
        pb = sign * (float(b["exit_raw"]) - float(b["entry_raw"]))
        if abs(pa - pb) > 0.01:
            errors.append(f"{key}/points: {pa} != {pb}")
        if abs(float(a["gross"]) * 10.0 - float(b["gross"])) > 0.02:
            errors.append(f"{key}/gross ratio: {a['gross']}*10 != {b['gross']}")
        evidence.append({
            "signal_id": key, "signal_ts": a["signal_ts"],
            "entry_ts": a["entry_ts"], "exit_ts": a["exit_ts"],
            "direction": a["direction"], "entry_raw": a["entry_raw"],
            "entry_price": a["entry_price"], "exit_raw": a["exit_raw"],
            "exit_price": a["exit_price"], "stop": a["stop"], "target": a["target"],
            "signal_entry": a["signal_entry"], "exit_reason": a["exit_reason"],
            "gap_stop": a["gap_stop"], "gap_target": a["gap_target"],
            "mes_points": pa, "es_points": pb,
            "mes_gross": a["gross"], "es_gross": b["gross"],
        })
        if len(errors) >= 20:
            break
    payload = {
        "ok": not errors,
        "mes_ops": len(mes_rows),
        "es_ops": len(es_rows),
        "compared": compared,
        "rows": evidence,
        "errors": errors,
        "note": "MES y ES con qty=1; precios y puntos deben coincidir; MES gross = ES gross / 10",
    }
    SANITY.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    if errors:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        raise SystemExit(f"SANITY FAIL: {errors[0]}")
    print(f"SANITY OK: {compared} operaciones MES/ES con los mismos tiempos y puntos")
    return payload


def write_trades(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in FIELDS})


def write_discards(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=DISCARD_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in DISCARD_FIELDS})


def read_discards(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            row: dict[str, Any] = {}
            for key, value in raw.items():
                if key in {"year", "signal_ts", "signal_hour", "entry_ts", "planned_qty"}:
                    row[key] = int(float(value))
                elif key in {"signal_entry", "stop", "stop_ticks", "per_contract", "risk_usd"}:
                    row[key] = float(value)
                elif key == "filtered":
                    row[key] = str(value).lower() == "true"
                else:
                    row[key] = value
            rows.append(row)
    return rows


def read_trades(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            row: dict[str, Any] = {}
            for key, value in raw.items():
                if key in {"year", "qty", "planned_qty", "entry_ts", "exit_ts", "duration_sec", "signal_ts", "signal_hour"}:
                    row[key] = int(float(value))
                elif key in {"risk_usd", "risk_amount", "gross", "slip", "fees", "net", "r", "signal_entry", "entry_raw", "entry_price", "exit_raw", "exit_price", "stop", "target"}:
                    row[key] = float(value)
                elif key in {"filtered", "gap_stop", "gap_target", "ambiguous_bar"}:
                    row[key] = str(value).lower() == "true"
                else:
                    row[key] = value
            rows.append(row)
    return rows


def final_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Tabla por operación: ganadoras primero, perdedoras después, por entrada."""
    out: list[dict[str, Any]] = []
    for label, positive in (("Ganadoras", True), ("Perdedoras", False)):
        subset = [row for row in rows if (float(row["net"]) > 0) == positive]
        subset.sort(key=lambda row: (entry_minutes(row), int(row["entry_ts"]), str(row["instrument"]), str(row["signal_id"])))
        for row in subset:
            risk = float(row["risk_amount"])
            out.append({
                "block": label,
                "instrument": str(row["instrument"]),
                "entry": hhmm(entry_minutes(row)),
                "exit": hhmm(exit_minutes(row)),
                "duration": float(row["duration_sec"]) / 60.0,
                "qty": int(row["qty"]),
                "gross": float(row["gross"]),
                "gross_r": float(row["gross"]) / risk if risk else 0.0,
                "slip": float(row["slip"]),
                "fees": float(row["fees"]),
                "net": float(row["net"]),
                "net_r": float(row["net"]) / risk if risk else 0.0,
            })
    return out


def render_report(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    p = payload
    g = p["gate"]
    obs = CHECK_RESULTS.read_text(encoding="utf-8").strip() if CHECK_RESULTS.exists() else "pendiente de ejecución"
    sanity = json.loads(SANITY.read_text(encoding="utf-8")) if SANITY.exists() else {"ok": False, "compared": 0}
    lines += [
        "# MES derivado de ES con riesgo fijo 1R = 400 USD: MNQ, NQ y MES",
        "",
        f"**Fecha:** 2026-12-13. **Pre-registro:** `{p['prereg']['path']}` · `{p['prereg']['sha256']}`.  ",
        f"**Datos:** `{p['inputs']['data']['path']}` · `{p['inputs']['data']['sha256']}`.  ",
        f"**Config base:** `{p['inputs']['config']['path']}` · `{p['inputs']['config']['sha256']}`.  ",
        f"**Periodo:** 2023-01-10 → 2026-06-30 · {p['period']['sessions']} sesiones · {p['period']['years']:.4f} años.  ",
        "**Regla congelada:** (b) 13:00–15:00 ET, hora de la vela de señal; no se re-elige.  ",
        "",
        "## 0. Respuesta corta",
        "",
        f"Con **1R = 400 USD** y la misma regla, el conjunto filtrado efectivo queda en "
        f"**{g['ops_effective']} operaciones** (**{g['ops_per_year']:.2f}/año**); el umbral es "
        f"**{g['min_ops']:.2f}**. **Veredicto:** {g['verdict']}. **Sobrevive:** "
        f"{'el filtro (b)' if g['surviving_arm'] == 'filter' else 'el baseline sin filtro'}.  ",
        f"**Cuidado:** el filtro pasa la puerta **relativa**, pero su PF neto R es "
        f"**{number(g['filter_pf_net_r'], 4)}** (<1) y su neto R es **{number(g['filter_net_r'], 4)}**. "
        "No es un edge rentable en absoluto; solo mejora a un baseline peor.  ",
        f"**Descartes por tamaño:** {p['discards']['total']} brutos ({p['discards']['effective']} efectivos); "
        f"`qty<1` {p['discards']['by_reason']['qty<1']}, `fill_zero` {p['discards']['by_reason']['fill_zero']}.  ",
        f"**Conteo bruto filtrado:** {g['ops_raw']} = {g['ops_raw_per_year']:.2f}/año; "
        f"{'sí' if g['ops_raw_per_year'] >= 40 else 'no'} llega a 40/año.  ",
        f"**¿Llega al umbral?** **{'sí' if g['sample_ok'] else 'no'}**: {g['ops_effective']} vs "
        f"{g['min_ops']:.2f}. **¿El filtro sigue por encima del baseline en PF y R medio?** "
        f"**{'sí' if g['pf_ok'] and g['avg_r_ok'] else 'no'}**.  ",
        "**Aviso de lectura:** el filtro se eligió en el cohorte TP3 2023-2026 y aquí se aplica al "
        "TP2.0 sobre las mismas fechas. No es una validación ciega nueva; el PF alto no confirma la "
        "regla por sí solo.  ",
        "",
        "**Advertencia de correlación, no en letra pequeña:** MES y MNQ están correlacionados "
        "(S&P y Nasdaq). MES sube el conteo de operaciones, pero **no sube igual la información "
        "nueva**. Si el conjunto cruza el umbral sobre todo por MES, no se vende como muestra "
        "independiente. La muestra efectiva conserva MES entero, pero no cuenta NQ como información "
        "nueva: MNQ y NQ comparten la señal. El bruto se reporta, pero no decide.  ",
        f"**Por instrumento (baseline → filtro):** MNQ {p['instruments']['MNQ']['baseline']['ops']}→"
        f"{p['instruments']['MNQ']['filter']['ops']} ops, PF R {number(p['instruments']['MNQ']['baseline']['net_pf_r'], 4)}→"
        f"{number(p['instruments']['MNQ']['filter']['net_pf_r'], 4)}; NQ {p['instruments']['NQ']['baseline']['ops']}→"
        f"{p['instruments']['NQ']['filter']['ops']}, {number(p['instruments']['NQ']['baseline']['net_pf_r'], 4)}→"
        f"{number(p['instruments']['NQ']['filter']['net_pf_r'], 4)}; MES {p['instruments']['MES']['baseline']['ops']}→"
        f"{p['instruments']['MES']['filter']['ops']}, {number(p['instruments']['MES']['baseline']['net_pf_r'], 4)}→"
        f"{number(p['instruments']['MES']['filter']['net_pf_r'], 4)}.  ",
        f"**MES no aporta el edge:** aporta {p['filter_contribution']['MES']['effective']} de {g['ops_effective']} ops efectivas "
        f"({100.0 * p['filter_contribution']['MES']['effective'] / g['ops_effective']:.1f}%), pero su PF neto R cae de "
        f"{number(p['instruments']['MES']['baseline']['net_pf_r'], 4)} a "
        f"{number(p['instruments']['MES']['filter']['net_pf_r'], 4)}. El conjunto pasa sobre todo por "
        "conteo de MES; la mejora de PF viene de MNQ.  ",
        "",
        "## 1. Sizing, costes y mapeo",
        "",
        "**1R = 400 USD por operación**, igual para los tres contratos. Se justifica con el riesgo "
        "efectivo medio del perfil actual en MNQ: 391,77 USD (298 operaciones), redondeado a 400.  ",
        "",
        "```",
        "stop_ticks = |entrada − stop| / tick",
        "riesgo_por_contrato = stop_ticks × tick_value",
        "qty = floor(400 / riesgo_por_contrato)",
        "si qty < 1: no se toma; se cuenta como descartada por tamaño",
        "```",
        "",
        "El stop no cambia. La cantidad se redondea hacia abajo; el riesgo efectivo es "
        "`qty × stop_ticks × tick_value` y puede ser **menor que 400 USD** porque el contrato es "
        "indivisible. No hay tope de contratos que recorte 1R: `max_contracts` queda desactivado y el "
        "porcentaje solo sirve de bypass; la cantidad se sobrescribe con la fórmula.  ",
        "",
        "Con 1R = 400, NQ necesita un stop de **≤ 80 ticks** (5 USD/tick); MES, **≤ 320 ticks** "
        "(1,25 USD/tick); MNQ, **≤ 800 ticks**. ES queda fuera: no financia su stop con 1R. "
        "Es un límite del contrato, no una regla nueva.  ",
        "",
        "| Instrumento | Primario | Comparación | Tick | Valor tick | Valor punto | Comisión/lado |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for name in INSTRUMENT_ORDER:
        spec = p["costs"][name]
        lines.append(
            f"| {name} | {spec['primary']} | {spec['comparison']} | {spec['tick_size']} | "
            f"{number(spec['tick_value'])} | {number(spec['point_value'])} | {number(spec['commission'])} |"
        )
    lines += [
        "",
        "Comisión all-in por contrato y lado; slippage 1 tick por lado; entrada al open siguiente. ",
        "MNQ usa 0,94 USD/lado, el all-in del estudio previo. NQ usa 2,57 USD/lado (tarifa "
        "all-in estándar de la casa, Tradovate 2026-12-07; no está en el repo). MES usa **0,37 "
        "USD/lado**, tarifa micro estándar de la casa; no está en el repo. MES ejecuta sobre el "
        "mismo precio de ES, con multiplicador 1/10; no se inventan precios. ",
        "",
        "## 1b. Fuente MES y sanity check",
        "",
        "**MES se construye del CSV de ES que ya tenemos.** Los micros siguen el mismo precio que "
        "su contrato grande: se usan las mismas barras `adjusted`, los mismos timestamps y los "
        "mismos contratos/vencimientos de ES. No se descargan datos nuevos, no se interpolan precios "
        "y no se crea una serie sintética. El multiplicador es **1/10**: 5,00 USD por punto en vez "
        "de 50,00; tick 0,25 = **1,25 USD**; comisión **0,37 USD por lado**. **No es dato inventado:** "
        "es el mismo precio de ES con otro tamaño de contrato. ",
        "",
        f"**Sanity obligatorio MES/ES (qty=1):** {sanity.get('compared', 0)} operaciones comparadas; "
        f"MES {sanity.get('mes_ops', 0)} / ES {sanity.get('es_ops', 0)}. Resultado: "
        f"**{'OK' if sanity.get('ok') else 'FALLO'}**. Se compararon tiempos de entrada/salida, "
        "dirección, precios, stop, objetivo, motivo de salida y puntos por contrato. El PnL bruto "
        "MES debe ser ES/10. Si hubiera una diferencia de puntos, el estudio se habría detenido: "
        "sería un error de construcción, no una diferencia de mercado. ",
        "",
        "## 2. Por instrumento (total del periodo)",
        "",
        "| Instrumento | Brazo | Ops | Ganadoras | Descartadas | PF bruto R | PF bruto USD | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio | Riesgo medio |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in INSTRUMENT_ORDER:
        for arm in ("baseline", "filter"):
            m = p["instruments"][name][arm]
            dm = p["instruments"][name]["discards"][arm]
            label = "Baseline" if arm == "baseline" else "Filtro (b)"
            lines.append(
                f"| {name} | {label} | {m['ops']} | {m['wins']} | {dm['total']} | "
                f"{pf_text(m['gross_pf_r'], m['ops'], m['gross_profit_gross_r'], m['gross_loss_gross_r'])} | "
                f"{pf_text(m['gross_pf'], m['ops'], m['gross_profit_gross'], m['gross_loss_gross'])} | "
                f"{pf_text(m['net_pf_r'], m['ops'], m['gross_profit_net_r'], m['gross_loss_net_r'])} | "
                f"{pf_text(m['net_pf'], m['ops'], m['gross_profit_net'], m['gross_loss_net'])} | "
                f"{number(m['net'])} | {number(m['net_r'], 4)} | {number(m['dd_r'], 4)} | "
                f"{number(m['avg_r'], 4)} | {number(m['risk_avg'])} |"
            )
    c = p["filter_contribution"]
    lines += [
        "",
        f"**Aporte al conjunto filtrado:** MNQ {c['MNQ']['raw']} ops; NQ {c['NQ']['raw']} "
        f"({c['NQ']['effective']} efectivas: comparte señal con MNQ); MES {c['MES']['raw']} "
        f"({c['MES']['effective']} efectivas; otro subyacente). Bruto {g['ops_raw']}; efectivo {g['ops_effective']}.  ",
        "**Nota de PF:** en NQ y MES el PF neto USD puede diferir del PF neto R porque el riesgo "
        "efectivo cambia por operación; la puerta decide con R, no con USD.  ",
        "",
        f"**Descartes por instrumento:** MNQ {c['MNQ']['discards_raw']} brutos "
        f"({c['MNQ']['discards_effective']} efectivos); NQ {c['NQ']['discards_raw']} "
        f"({c['NQ']['discards_effective']}); MES {c['MES']['discards_raw']} "
        f"({c['MES']['discards_effective']}).  ",
        "**Qué cambia con MES:** ES se sustituye por MES, que sí financia su stop con 1R=400. "
        "MES sube el conteo, sobre todo en el filtro, pero **su filtro pierde**; la advertencia de "
        "correlación con MNQ sigue vigente. El filtro de hora no cambia los descartes: se cuentan "
        "por la hora de la señal.  ",
        "",
        "## 3. Por año",
        "",
        "### 3.1 Baseline",
        "",
        "| Instrumento | Año | Ops | Ganadoras | Descartadas | PF bruto R | PF bruto USD | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in (*INSTRUMENT_ORDER, "CONJUNTO_EFECTIVO"):
        source = p["instruments"][name]["by_year"]["baseline"] if name != "CONJUNTO_EFECTIVO" else p["combined"]["effective"]["by_year"]["baseline"]
        dsource = p["instruments"][name]["discards"]["baseline"]["by_year"] if name != "CONJUNTO_EFECTIVO" else p["combined"]["effective"]["discards"]["baseline"]["by_year"]
        for year in YEARS_REPORT:
            m = source[str(year)]
            lines.append(
                f"| {name} | {year} | {m['ops']} | {m['wins']} | {dsource[str(year)]} | "
                f"{pf_text(m['gross_pf_r'], m['ops'], m['gross_profit_gross_r'], m['gross_loss_gross_r'])} | "
                f"{pf_text(m['gross_pf'], m['ops'], m['gross_profit_gross'], m['gross_loss_gross'])} | "
                f"{pf_text(m['net_pf_r'], m['ops'], m['gross_profit_net_r'], m['gross_loss_net_r'])} | "
                f"{pf_text(m['net_pf'], m['ops'], m['gross_profit_net'], m['gross_loss_net'])} | "
                f"{number(m['net'])} | {number(m['net_r'], 4)} | {number(m['dd_r'], 4)} | {number(m['avg_r'], 4)} |"
            )
    lines += [
        "",
        "### 3.2 Filtro (b)",
        "",
        "| Instrumento | Año | Ops | Ganadoras | Descartadas | PF bruto R | PF bruto USD | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in (*INSTRUMENT_ORDER, "CONJUNTO_EFECTIVO"):
        source = p["instruments"][name]["by_year"]["filter"] if name != "CONJUNTO_EFECTIVO" else p["combined"]["effective"]["by_year"]["filter"]
        dsource = p["instruments"][name]["discards"]["filter"]["by_year"] if name != "CONJUNTO_EFECTIVO" else p["combined"]["effective"]["discards"]["filter"]["by_year"]
        for year in YEARS_REPORT:
            m = source[str(year)]
            lines.append(
                f"| {name} | {year} | {m['ops']} | {m['wins']} | {dsource[str(year)]} | "
                f"{pf_text(m['gross_pf_r'], m['ops'], m['gross_profit_gross_r'], m['gross_loss_gross_r'])} | "
                f"{pf_text(m['gross_pf'], m['ops'], m['gross_profit_gross'], m['gross_loss_gross'])} | "
                f"{pf_text(m['net_pf_r'], m['ops'], m['gross_profit_net_r'], m['gross_loss_net_r'])} | "
                f"{pf_text(m['net_pf'], m['ops'], m['gross_profit_net'], m['gross_loss_net'])} | "
                f"{number(m['net'])} | {number(m['net_r'], 4)} | {number(m['dd_r'], 4)} | {number(m['avg_r'], 4)} |"
            )
    lines += [
        "",
        "## 4. Conjunto bruto vs efectivo",
        "",
        "| Conjunto | Brazo | Ops | Ops/año | Descartadas | PF bruto R | PF bruto USD | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, label in (("raw", "Bruto MNQ+NQ+MES"), ("effective", "Efectivo (NQ no duplica MNQ; MES entero)")):
        for arm in ("baseline", "filter"):
            m = p["combined"][key][arm]
            dm = p["combined"][key]["discards"][arm]
            arm_label = "Baseline" if arm == "baseline" else "Filtro (b)"
            lines.append(
                f"| {label} | {arm_label} | {m['ops']} | {m['ops'] / p['period']['years']:.2f} | {dm['total']} | "
                f"{pf_text(m['gross_pf_r'], m['ops'], m['gross_profit_gross_r'], m['gross_loss_gross_r'])} | "
                f"{pf_text(m['gross_pf'], m['ops'], m['gross_profit_gross'], m['gross_loss_gross'])} | "
                f"{pf_text(m['net_pf_r'], m['ops'], m['gross_profit_net_r'], m['gross_loss_net_r'])} | "
                f"{pf_text(m['net_pf'], m['ops'], m['gross_profit_net'], m['gross_loss_net'])} | "
                f"{number(m['net'])} | {number(m['net_r'], 4)} | {number(m['dd_r'], 4)} | {number(m['avg_r'], 4)} |"
            )
    lines += [
        "",
        "El conjunto bruto suma las tres corridas y **no** es una muestra independiente. "
        "La puerta usa el efectivo: MNQ y NQ comparten señal; se conserva una. MES es otro "
        "subyacente y se conserva entero, pero está correlacionado con MNQ (S&P/Nasdaq). El DD "
        "conjunto no es la DD de una cuenta única. ",
        "",
        "## 5. Puerta",
        "",
        f"- 1R nominal: **400 USD**; riesgo efectivo medio: ver tablas. ",
        f"- Ops brutas con filtro: **{g['ops_raw']}**; por año: **{g['ops_raw_per_year']:.2f}**. ",
        f"- Ops efectivas con filtro: **{g['ops_effective']}**; por año: **{g['ops_per_year']:.2f}**; mínimo: **{g['min_ops']:.2f}**. ",
        f"- PF neto R filtro: **{number(g['filter_pf_net_r'], 4)}** vs baseline **{number(g['baseline_pf_net_r'], 4)}**; "
        f"PF >: **{'sí' if g['pf_ok'] else 'no'}**. ",
        f"- R medio filtro: **{number(g['filter_avg_r'], 4)}** vs baseline **{number(g['baseline_avg_r'], 4)}**; "
        f"R >: **{'sí' if g['avg_r_ok'] else 'no'}**. ",
        f"- Muestra suficiente: **{'sí' if g['sample_ok'] else 'no'}**. Veredicto: **{g['verdict']}**. ",
        ("- La muestra efectiva llega al umbral; la puerta se decide por PF y R medio, no por el "
         "conteo solo. " if g["sample_ok"] else
         "- La muestra efectiva no llega al umbral; no se aprueba por PF alto con muestra corta. "),
        f"- Brazo que sobrevive: **{'filtro (b)' if g['surviving_arm'] == 'filter' else 'baseline'}**. ",
        f"- **No es rentable en absoluto:** PF neto R filtro **{number(g['filter_pf_net_r'], 4)}** "
        f"(<1) y neto R **{number(g['filter_net_r'], 4)}**. La puerta es relativa al baseline; "
        "no convierte una pérdida en ganancia. ",
        f"- **MES no aporta el edge:** {c['MES']['effective']} de {g['ops_effective']} ops efectivas; "
        f"su PF neto R cae de {number(p['instruments']['MES']['baseline']['net_pf_r'], 4)} a "
        f"{number(p['instruments']['MES']['filter']['net_pf_r'], 4)}. El conteo pasa por MES; "
        "la mejora de PF viene de MNQ. ",
        "",
        "## 6. Tabla de operaciones del conjunto con MES",
        "",
        f"Conjunto: **efectivo** · brazo: **{'filtro (b)' if p['final_set'] == 'filter' else 'baseline'}** · "
        f"ops: **{p['final_ops']}**. **Ganadoras primero, perdedoras después**, cada bloque por hora "
        "de entrada. PnL bruto antes de slippage; neto después de slippage y costos. ",
        "",
        "| bloque | instrumento | entrada | salida | duración (min) | contratos | PnL bruto USD | PnL bruto R | slippage USD | costos USD | neto USD | neto R |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in p["final_table"]:
        lines.append(
            f"| {item['block']} | {item['instrument']} | {item['entry']} | {item['exit']} | "
            f"{number(item['duration'], 1)} | {item['qty']} | {number(item['gross'])} | "
            f"{number(item['gross_r'], 4)} | {number(item['slip'])} | {number(item['fees'])} | "
            f"{number(item['net'])} | {number(item['net_r'], 4)} |"
        )
    lines += [
        "",
        "Cada fila es una operación del conjunto efectivo. El PnL bruto en R usa el riesgo efectivo "
        "del fill como denominador; el neto descuenta slippage y costos. La tabla no es un portfolio: "
        "las corridas usan capital separado y pueden solaparse. ",
        "",
        "## 7. Reproducir y verificar",
        "",
        "```bash",
        "python var/mes_micro/measure_mes_micro.py --sanity",
        "python var/mes_micro/measure_mes_micro.py --instrument MNQ",
        "python var/mes_micro/measure_mes_micro.py --instrument NQ",
        "python var/mes_micro/measure_mes_micro.py --instrument MES",
        "python var/mes_micro/measure_mes_micro.py --combine",
        "python var/mes_micro/verify_mes_micro.py",
        "python -m pytest tests/test_mes_micro_20261213.py -q",
        "sha256sum -c var/mes_micro/SHA256SUMS_MES_MICRO.txt",
        "```",
        "",
        f"Resultado observado: {obs}  ",
        "",
        "## 8. Límites",
        "",
        "- El filtro se seleccionó en un cohorte TP3 anterior; aquí se aplica al perfil actual TP2.0 "
        "sin re-elegirlo. Es una prueba de la regla congelada, no una segunda selección. ",
        "- 1R = 400 USD es un presupuesto, no un riesgo exacto: el contrato entero deja el riesgo "
        "efectivo por debajo en muchas operaciones. ",
        "- NQ puede seguir descartando por tamaño; es un resultado del contrato, no un bug. MES "
        "tiene un tick de 1,25 USD y financia stops hasta 320 ticks. ",
        "- El conjunto no es un portfolio: suma corridas con capital separado. La DD conjunta es optimista. ",
        "- MNQ/NQ duplican señal; MES y MNQ están correlacionados (S&P/Nasdaq). El conteo efectivo "
        "sigue siendo una cota optimista de información independiente, sobre todo si el umbral se "
        "cruza por MES. Aquí se cruza por MES: 99 de 168 efectivas. ",
        "- El motor usa velas de 1 minuto; no modela cola, latencia variable ni impacto. ",
        "- Backtest retrospectivo; no es forward, holdout nuevo ni LIVE. No se abrió 2026-07. ",
        "- No se modificó ningún archivo de `server/` ni `profiles/live_8765/`; el hash de config sigue siendo `7061d5fd…`. El estudio no abrió ni escribió la DB ni el 8765; la DB pudo cambiar por el proceso vivo ajeno a este estudio. No hay commits. ",
        "",
    ]
    return "\n".join(lines)


def write_bars(rows: list[dict[str, Any]]) -> None:
    """Exporta las barras efectivas (adjusted) que tocan las operaciones."""
    needed: set[tuple[str, int]] = set()
    for row in rows:
        name = str(row["instrument"])
        needed.add((name, int(row["entry_ts"])))
        needed.add((name, int(row["signal_ts"])))
        exit_bar_ts = int(row["exit_ts"]) - 60 if row["exit_reason"] == "session_close" else int(row["exit_ts"])
        needed.add((name, exit_bar_ts))
    sessions, _, _ = load_sessions()
    found: set[tuple[str, int]] = set()
    with BARS.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["symbol", "ts", "open", "high", "low", "close"])
        writer.writeheader()
        for _, data in sessions:
            for name in INSTRUMENT_ORDER:
                sym = SPECS[name].data_symbol or name
                for bar in data[sym]:
                    key = (name, int(bar.ts))
                    if key not in needed:
                        continue
                    found.add(key)
                    writer.writerow({
                        "symbol": name, "ts": int(bar.ts), "open": bar.open,
                        "high": bar.high, "low": bar.low, "close": bar.close,
                    })
    missing = needed - found
    if missing:
        raise RuntimeError(f"faltan barras para {sorted(missing)[:5]}")


def write_sha_file() -> None:
    paths = [PRE, PRE_HASH, DATA, LIVE, VERIFY, TEST, RESULTS, TRADES, DISCARDS, BARS, SANITY, REPORT, Path(__file__).resolve()]
    if CHECK_RESULTS.exists():
        paths.append(CHECK_RESULTS)
    with SHA_FILE.open("w", encoding="utf-8", newline="\n") as handle:
        for path in paths:
            if not path.exists():
                raise FileNotFoundError(path)
            handle.write(f"{sha256(path)} *{path.relative_to(ROOT).as_posix()}\n")


def combine() -> dict[str, Any]:
    prereg = check_prereg()
    inputs = check_inputs()
    rows: list[dict[str, Any]] = []
    discards: list[dict[str, Any]] = []
    instruments: dict[str, Any] = {}
    costs: dict[str, Any] = {}
    for name in INSTRUMENT_ORDER:
        path = OUT / f"trades_{name}.csv"
        discards_path = OUT / f"discards_{name}.csv"
        meta_path = OUT / f"result_{name}.json"
        if not path.exists() or not discards_path.exists() or not meta_path.exists():
            raise FileNotFoundError(f"falta {path.name}, {discards_path.name} o {meta_path.name}")
        part = read_trades(path)
        part_discards = read_discards(discards_path)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if len(part) != meta["trades"]:
            raise RuntimeError(f"{name}: filas {len(part)} != meta {meta['trades']}")
        if len(part_discards) != meta["discards"]["total"]:
            raise RuntimeError(f"{name}: descartes {len(part_discards)} != meta {meta['discards']['total']}")
        rows.extend(part)
        discards.extend(part_discards)
        instruments[name] = meta
        spec = SPECS[name]
        costs[name] = {
            "instrument": name, "primary": spec.primary, "comparison": spec.comparison,
            "tick_size": spec.tick_size, "tick_value": spec.tick_value,
            "point_value": spec.point_value, "commission": spec.commission,
        }
    raw_base = rows
    raw_filter = filter_rows(rows)
    eff_base = effective_rows(rows)
    eff_filter = filter_rows(eff_base)
    eff_discards = effective_rows(discards)
    contribution = {
        name: {
            "raw": len([row for row in raw_filter if row["instrument"] == name]),
            "effective": len([row for row in eff_filter if row["instrument"] == name]),
            "discards_raw": len([row for row in discards if row["instrument"] == name]),
            "discards_effective": len([row for row in eff_discards if row["instrument"] == name]),
        }
        for name in INSTRUMENT_ORDER
    }
    combined = {
        "raw": {
            "baseline": metrics(raw_base),
            "filter": metrics(raw_filter),
            "by_year": {"baseline": by_year(raw_base), "filter": by_year(raw_filter)},
            "discards": {
                "baseline": discard_counts(discards),
                "filter": discard_counts(discards, "filter"),
            },
        },
        "effective": {
            "baseline": metrics(eff_base),
            "filter": metrics(eff_filter),
            "by_year": {"baseline": by_year(eff_base), "filter": by_year(eff_filter)},
            "discards": {
                "baseline": discard_counts(eff_discards),
                "filter": discard_counts(eff_discards, "filter"),
            },
        },
    }
    g = gate(eff_base, eff_filter)
    g["ops_raw"] = len(raw_filter)
    g["ops_raw_per_year"] = round(len(raw_filter) / YEARS, 2)
    g["discards_raw"] = len(discards)
    g["discards_effective"] = len(eff_discards)
    final_rows = eff_filter if g["surviving_arm"] == "filter" else eff_base
    final_metrics = metrics(final_rows)
    payload = {
        "study": "MES_MICRO_20261213",
        "prereg": prereg,
        "inputs": inputs,
        "period": {
            "start": START.isoformat(), "end": END.isoformat(),
            "sessions": EXPECTED_SESSIONS, "years": round(YEARS, 4),
            "min_ops": round(MIN_OPS, 2),
        },
        "filter": {
            "arm": "b", "hours": sorted(FILTER_HOURS),
            "definition": "hora ET de la vela de señal = entry_ts - 60",
        },
        "sizing": {
            "risk_usd": RISK_USD,
            "formula": "qty = floor(400 / (stop_ticks * tick_value)); qty<1 se descarta",
            "bypass_pct": BYPASS_PCT,
            "bypass_max_contracts": BYPASS_MAX_CONTRACTS,
            "r_denominator": "riesgo efectivo del fill",
        },
        "costs": costs,
        "sanity": json.loads(SANITY.read_text(encoding="utf-8")) if SANITY.exists() else {"ok": False, "compared": 0},
        "source_mes": {
            "prices": "ES adjusted, mismos timestamps y contratos; sin precios nuevos",
            "multiplier": "1/10 de ES",
            "tick_value": 1.25, "point_value": 5.0, "commission_per_side": 0.37,
        },
        "instruments": instruments,
        "combined": combined,
        "filter_contribution": contribution,
        "gate": g,
        "final_set": g["surviving_arm"],
        "final_table": final_table(final_rows),
        "final_ops": len(final_rows),
        "final_net": final_metrics["net"],
        "final_net_r": final_metrics["net_r"],
        "final_pf": final_metrics["net_pf_r"],
        "final_pf_usd": final_metrics["net_pf"],
        "rows": len(rows),
        "discards": {
            "total": len(discards),
            "effective": len(eff_discards),
            "by_reason": {
                "qty<1": sum(1 for row in discards if row["reason"] == "qty<1"),
                "fill_zero": sum(1 for row in discards if row["reason"] == "fill_zero"),
            },
        },
    }
    RESULTS.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    write_trades(TRADES, rows)
    write_discards(DISCARDS, discards)
    write_bars(rows)
    REPORT.write_text(render_report(payload), encoding="utf-8")
    write_sha_file()
    print(json.dumps({
        "gate": g,
        "discards": payload["discards"],
        "instruments": {name: {"ops": instruments[name]["trades"],
                               "discards": instruments[name]["discards"]["total"],
                               "baseline_pf_r": instruments[name]["baseline"]["net_pf_r"],
                               "filter_pf_r": instruments[name]["filter"]["net_pf_r"]} for name in INSTRUMENT_ORDER},
        "combined": {key: {arm: combined[key][arm]["net_pf_r"] for arm in ("baseline", "filter")} for key in ("raw", "effective")},
    }, indent=2, ensure_ascii=False))
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--instrument", choices=("all", *INSTRUMENT_ORDER), default="all")
    parser.add_argument("--combine", action="store_true")
    parser.add_argument("--sanity", action="store_true")
    args = parser.parse_args()
    check_prereg()
    if args.sanity:
        sessions, dataset, ds = load_sessions()
        sanity_check(sessions, dataset, ds)
        return 0
    if args.combine:
        combine()
        return 0
    names = INSTRUMENT_ORDER if args.instrument == "all" else (args.instrument,)
    sessions, dataset, ds = load_sessions()
    for name in names:
        rows, discards, meta = run_instrument(SPECS[name], sessions, dataset, ds)
        write_trades(OUT / f"trades_{name}.csv", rows)
        write_discards(OUT / f"discards_{name}.csv", discards)
        (OUT / f"result_{name}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"DONE {name} trades={len(rows)} discards={len(discards)} "
              f"baseline_pf_r={meta['baseline']['net_pf_r']} filter_pf_r={meta['filter']['net_pf_r']}", flush=True)
    if args.instrument == "all":
        combine()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
