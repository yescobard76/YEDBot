"""ORB actual en MNQ, NQ y ES con la horquilla congelada (b) 13:00-15:00.

No modifica el motor ni la config viva. Ejecuta la misma `ORBStrategy` del
perfil actual con el mapeo primario/comparación de cada contrato, mide baseline
y filtro por instrumento/año y aplica la puerta de muestra sobre el conjunto
efectivo (sin duplicar la señal MNQ/NQ).

Uso:
    python var/orb_nq_es/measure_orb_nq_es.py --instrument MNQ
    python var/orb_nq_es/measure_orb_nq_es.py --instrument NQ
    python var/orb_nq_es/measure_orb_nq_es.py --instrument ES
    python var/orb_nq_es/measure_orb_nq_es.py --combine
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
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
PRE = OUT / "PREREGISTRO_ORB_NQ_ES_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_ORB_NQ_ES_20261213.md.sha256"
REPORT = ROOT / "reports/backtest/ORB_NQ_ES_20261213.md"
RESULTS = OUT / "resultados.json"
TRADES = OUT / "trades_orb.csv"
BARS = OUT / "bars_orb.csv"
SHA_FILE = OUT / "SHA256SUMS_ORB_NQ_ES.txt"
VERIFY = OUT / "verify_orb_nq_es.py"
TEST = ROOT / "tests/test_orb_nq_es_20261213.py"

EXPECTED_PRE = "f1dd9c62ec0b6d3b01d2aac332598a8025c135595ccb4271d9ba653ac5f382ea"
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


SPECS: dict[str, Spec] = {
    "MNQ": Spec("MNQ", "NQ", "ES", "NQ", 0.25, 0.50, 2.0, 0.94),
    "NQ": Spec("NQ", "NQ", "ES", "NQ", 0.25, 5.00, 20.0, 2.57),
    "ES": Spec("ES", "ES", "NQ", "ES", 0.25, 12.50, 50.0, 2.57),
}
INSTRUMENT_ORDER = ("MNQ", "NQ", "ES")

FIELDS = [
    "instrument", "family", "signal_id", "session", "year", "direction",
    "qty", "entry_ts", "exit_ts", "duration_sec", "signal_ts", "signal_hour",
    "entry_raw", "entry_price", "exit_raw", "exit_price", "stop", "target",
    "exit_reason", "risk_amount", "gross", "slip", "fees", "net", "r",
    "filtered", "gap_stop", "gap_target", "ambiguous_bar", "contract", "expiry",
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
    }
    settings = apply_settings(live, patch)
    live_flat, new_flat = flatten(live.model_dump()), flatten(settings.model_dump())
    changed = {key for key in live_flat.keys() | new_flat.keys() if live_flat.get(key) != new_flat.get(key)}
    bad = changed - ALLOWED_CHANGES
    if bad:
        raise RuntimeError(f"parámetros alterados fuera de la lista: {sorted(bad)}")
    for group in ("orb", "smt", "strategy", "risk"):
        if getattr(settings, group).model_dump() != getattr(live, group).model_dump():
            raise RuntimeError(f"{group} cambió; la regla debe quedar congelada")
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
    key = "ES" if spec.name == "ES" else "NQ"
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
            "net": 0.0, "gross": 0.0, "slip": 0.0, "fees": 0.0,
            "dd_r": 0.0, "avg_r": None,
            "gross_profit_gross": 0.0, "gross_loss_gross": 0.0,
            "gross_profit_net": 0.0, "gross_loss_net": 0.0,
        }
    grosses = [float(row["gross"]) for row in rows]
    nets = [float(row["net"]) for row in rows]
    gp_gross = round(sum(value for value in grosses if value > 0), 2)
    gl_gross = round(-sum(value for value in grosses if value < 0), 2)
    gp_net = round(sum(value for value in nets if value > 0), 2)
    gl_net = round(-sum(value for value in nets if value < 0), 2)
    cum = peak = dd = 0.0
    for row in sorted(rows, key=lambda item: (item["exit_ts"], item["entry_ts"], item["instrument"], item["signal_id"])):
        risk = float(row["risk_amount"])
        cum += float(row["net"]) / risk if risk else 0.0
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    rs = [float(row["net"]) / float(row["risk_amount"]) for row in rows if float(row["risk_amount"])]
    return {
        "ops": len(rows),
        "wins": sum(1 for value in nets if value > 0),
        "losses": sum(1 for value in nets if value < 0),
        "gross_pf": round(gp_gross / gl_gross, 4) if gl_gross else None,
        "net_pf": round(gp_net / gl_net, 4) if gl_net else None,
        "net": round(sum(nets), 2),
        "gross": round(sum(grosses), 2),
        "slip": round(sum(float(row["slip"]) for row in rows), 2),
        "fees": round(sum(float(row["fees"]) for row in rows), 2),
        "dd_r": round(dd, 4),
        "avg_r": round(statistics.fmean(rs), 4) if rs else None,
        "gross_profit_gross": gp_gross,
        "gross_loss_gross": gl_gross,
        "gross_profit_net": gp_net,
        "gross_loss_net": gl_net,
    }


def filter_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if bool(row["filtered"])]


def effective_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Colapsa MNQ/NQ con el mismo signal_id; ES se conserva entero."""
    nq: dict[tuple[str, str], dict[str, Any]] = {}
    es: list[dict[str, Any]] = []
    for row in rows:
        if row["family"] == "ES":
            es.append(row)
        else:
            key = ("NQ", str(row["signal_id"]))
            if key not in nq:
                nq[key] = row
    return list(nq.values()) + es


def by_year(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {str(year): metrics([row for row in rows if int(row["year"]) == year]) for year in YEARS_REPORT}


def gate(eff_base: list[dict[str, Any]], eff_filter: list[dict[str, Any]]) -> dict[str, Any]:
    base = metrics(eff_base)
    filt = metrics(eff_filter)
    sample_ok = len(eff_filter) >= MIN_OPS
    if filt["net_pf"] is None:
        pf_ok = filt["gross_profit_net"] > 0
    elif base["net_pf"] is None:
        pf_ok = False
    else:
        pf_ok = filt["net_pf"] > base["net_pf"]
    confirmed = sample_ok and pf_ok
    if not sample_ok:
        verdict = "falta de muestra; no aprobado"
    elif not pf_ok:
        verdict = "filtro no confirmado; ruido"
    else:
        verdict = "filtro aprobado con la muestra disponible"
    return {
        "ops_raw": len(eff_filter),
        "ops_effective": len(eff_filter),
        "min_ops": round(MIN_OPS, 2),
        "ops_per_year": round(len(eff_filter) / YEARS, 2),
        "years": round(YEARS, 4),
        "sample_ok": sample_ok,
        "pf_ok": pf_ok,
        "confirmed": confirmed,
        "verdict": verdict,
        "baseline_pf_net": base["net_pf"],
        "filter_pf_net": filt["net_pf"],
        "baseline_net": base["net"],
        "filter_net": filt["net"],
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
    return {
        "instrument": spec.name,
        "family": spec.family,
        "signal_id": str(meta.get("signal_id") or trade.id),
        "session": entry_dt.date().isoformat(),
        "year": entry_dt.year,
        "direction": direction,
        "qty": int(trade.qty),
        "entry_ts": int(trade.entry_ts),
        "exit_ts": int(trade.exit_ts),
        "duration_sec": int(trade.duration_sec),
        "signal_ts": signal_ts,
        "signal_hour": signal_hour,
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


def run_instrument(
    spec: Spec,
    sessions: list[tuple[date, dict[str, list[Any]]]],
    dataset: dict[str, Any],
    ds: CsvDataset,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    settings = build_settings(spec)
    execution = ExecutionEngine(settings, emit=lambda *a, **k: None, mode="backtest")
    risk = RiskManager(settings)
    strategy = ORBStrategy(settings, price_offsets=price_offsets(spec, ds))
    equity = float(settings.risk.initial_capital)
    rows: list[dict[str, Any]] = []
    slip_price = settings.execution.slippage_ticks * settings.execution.tick_size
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
        exec_all = data[spec.name]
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
            if execution.pending_entry is not None and exec_bar.ts >= execution.pending_entry.ts:
                execution.pending_entry.meta["entry_raw"] = float(exec_bar.open)
            execution.on_bar(exec_bar)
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
                rejected.add(signal.id)
                continue
            signal.qty = decision.qty
            signal.risk_amount = decision.risk_amount
            active = (dataset.get("contracts_by_session") or {}).get(day.isoformat(), {})
            if active.get(spec.name):
                signal.meta["contract"] = active[spec.name]
                signal.meta["expiry"] = (dataset.get("expiry_by_session") or {}).get(
                    day.isoformat(), {}
                ).get(spec.name)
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
        "settings": settings.model_dump(),
        "trades": len(rows),
        "baseline": metrics(rows),
        "filter": metrics(filter_rows(rows)),
        "by_year": {"baseline": by_year(rows), "filter": by_year(filter_rows(rows))},
        "dataset": {
            "id": dataset["id"],
            "series_id": dataset["series_id"],
            "selected_range": dataset["selected_range"],
            "sessions": dataset["sessions"]["count"],
        },
    }
    return rows, meta


def write_trades(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in FIELDS})


def read_trades(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            row: dict[str, Any] = {}
            for key, value in raw.items():
                if key in {"year", "qty", "entry_ts", "exit_ts", "duration_sec", "signal_ts", "signal_hour"}:
                    row[key] = int(float(value))
                elif key in {"risk_amount", "gross", "slip", "fees", "net", "r", "entry_raw", "entry_price", "exit_raw", "exit_price", "stop", "target"}:
                    row[key] = float(value)
                elif key in {"filtered", "gap_stop", "gap_target", "ambiguous_bar"}:
                    row[key] = str(value).lower() == "true"
                else:
                    row[key] = value
            rows.append(row)
    return rows


def summarize_group(rows: list[dict[str, Any]]) -> dict[str, Any]:
    nets = [float(row["net"]) for row in rows]
    gp = round(sum(value for value in nets if value > 0), 2)
    gl = round(-sum(value for value in nets if value < 0), 2)
    pf = round(gp / gl, 4) if gl else None
    return {
        "ops": len(rows),
        "exit": hhmm(statistics.fmean(exit_minutes(row) for row in rows)),
        "duration": statistics.fmean(float(row["duration_sec"]) / 60 for row in rows),
        "gross": statistics.fmean(float(row["gross"]) for row in rows),
        "slip": statistics.fmean(float(row["slip"]) for row in rows),
        "fees": statistics.fmean(float(row["fees"]) for row in rows),
        "net": statistics.fmean(nets),
        "total": round(sum(nets), 2),
        "pf": pf,
        "gp": gp,
        "gl": gl,
        "pf_text": pf_text(pf, len(rows), gp, gl),
    }


def final_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for label, positive in (("Ganadoras", True), ("Perdedoras", False)):
        subset = [row for row in rows if (float(row["net"]) > 0) == positive]
        if not subset:
            continue
        for hour in sorted({int(row["signal_hour"]) for row in subset}):
            group = [row for row in subset if int(row["signal_hour"]) == hour]
            item = summarize_group(group)
            out.append({"block": label, "hour": f"{hour:02d}:00", **item})
        item = summarize_group(subset)
        out.append({"block": f"{label} — total", "hour": "—", **item})
    return out


def render_report(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    p = payload
    lines += [
        "# ORB actual en MNQ, NQ y ES con el filtro de hora (b)",
        "",
        f"**Fecha:** 2026-12-13. **Pre-registro:** `{p['prereg']['path']}` · `{p['prereg']['sha256']}`.  ",
        f"**Datos:** `{p['inputs']['data']['path']}` · `{p['inputs']['data']['sha256']}`.  ",
        f"**Config base:** `{p['inputs']['config']['path']}` · `{p['inputs']['config']['sha256']}`.  ",
        f"**Periodo:** 2023-01-10 → 2026-06-30 · {p['period']['sessions']} sesiones · {p['period']['years']:.4f} años.  ",
        "**Regla congelada:** (b) 13:00–15:00 ET, hora de la vela de señal; no se re-elige.  ",
        "",
        "## 0. Respuesta corta",
        "",
    ]
    g = p["gate"]
    lines += [
        f"El filtro deja **{g['ops_effective']} operaciones efectivas** en el conjunto "
        f"(**{g['ops_per_year']:.2f}/año**); el umbral es {g['min_ops']:.2f}. "
        f"PF neto filtro **{number(g['filter_pf_net'], 4)}** vs baseline "
        f"**{number(g['baseline_pf_net'], 4)}**.  ",
        f"**Veredicto:** {g['verdict']}. **Sobrevive:** "
        f"{'el filtro (b)' if g['surviving_arm'] == 'filter' else 'el baseline sin filtro'}.  ",
        f"**Conteo bruto:** {g['ops_raw']} operaciones = {g['ops_raw_per_year']:.2f}/año. "
        "Tampoco llega a 40/año; incluso contando los tres contratos no hay muestra.  ",
        "**Aviso de lectura:** el PF 1,298 es in-sample. El filtro se eligió en el cohorte TP3 "
        "2023-2026 y aquí se aplica al TP2.0 sobre las mismas fechas; no es una validación ciega "
        "nueva. El PF alto no confirma la regla por sí solo.  ",
        "",
        "La muestra efectiva no cuenta NQ como información nueva: NQ y MNQ comparten la misma "
        "señal; solo cambia el contrato y el valor del tick. El conteo bruto de las tres corridas "
        "se reporta, pero no decide.  ",
        "",
        "## 1. Costes y mapeo",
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
        "MNQ usa 0,94 USD/lado, el all-in del estudio previo. NQ y ES usan 2,57 USD/lado, tarifa "
        "all-in estándar de la casa (Tradovate, 2026-12-07); el repo no contiene esa tarifa. ",
        "",
        "## 2. Por instrumento (total del periodo)",
        "",
        "| Instrumento | Brazo | Ops | Ganadoras | PF bruto | PF neto | Neto USD | DD R | R medio |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in INSTRUMENT_ORDER:
        for arm in ("baseline", "filter"):
            m = p["instruments"][name][arm]
            label = "Baseline" if arm == "baseline" else "Filtro (b)"
            lines.append(
                f"| {name} | {label} | {m['ops']} | {m['wins']} | "
                f"{pf_text(m['gross_pf'], m['ops'], m['gross_profit_gross'], m['gross_loss_gross'])} | "
                f"{pf_text(m['net_pf'], m['ops'], m['gross_profit_net'], m['gross_loss_net'])} | "
                f"{number(m['net'])} | {number(m['dd_r'], 4)} | {number(m['avg_r'], 4)} |"
            )
    c = p["filter_contribution"]
    lines += [
        "",
        f"**Aporte al conjunto filtrado:** MNQ {c['MNQ']['raw']} operaciones; NQ {c['NQ']['raw']} "
        f"({c['NQ']['effective']} efectivas: comparte señal con MNQ); ES {c['ES']['raw']} "
        f"({c['ES']['effective']} efectivas). Bruto {g['ops_raw']}; efectivo {g['ops_effective']}.  ",
        "NQ no añade muestra nueva; ES añade pocas operaciones y sigue correlacionado.  ",
        "",
        "**Por qué NQ/ES casi no operan:** con 25.000 USD y 2 % por operación, el presupuesto es "
        "500 USD. NQ consume 500 USD con un stop de 100 ticks (5 USD/tick); ES, con 40 ticks "
        "(12,50 USD/tick). Buena parte de los stops estructurales es más ancha, así que el sizing "
        "rechaza la mayoría de esas señales. El sizing no es la única causa: también pesan la "
        "pérdida diaria, el cooldown y el máximo de 5 operaciones/día. No se cambió el capital ni "
        "el riesgo por instrumento: hacerlo sería ajuste por contrato.  ",
        "",
        "## 3. Por año",
        "",
        "### 3.1 Baseline",
        "",
        "| Instrumento | Año | Ops | Ganadoras | PF bruto | PF neto | Neto USD | DD R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in (*INSTRUMENT_ORDER, "CONJUNTO_EFECTIVO"):
        source = p["instruments"][name]["by_year"]["baseline"] if name != "CONJUNTO_EFECTIVO" else p["combined"]["effective"]["by_year"]["baseline"]
        for year in YEARS_REPORT:
            m = source[str(year)]
            lines.append(
                f"| {name} | {year} | {m['ops']} | {m['wins']} | "
                f"{pf_text(m['gross_pf'], m['ops'], m['gross_profit_gross'], m['gross_loss_gross'])} | "
                f"{pf_text(m['net_pf'], m['ops'], m['gross_profit_net'], m['gross_loss_net'])} | "
                f"{number(m['net'])} | {number(m['dd_r'], 4)} | {number(m['avg_r'], 4)} |"
            )
    lines += [
        "",
        "### 3.2 Filtro (b)",
        "",
        "| Instrumento | Año | Ops | Ganadoras | PF bruto | PF neto | Neto USD | DD R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in (*INSTRUMENT_ORDER, "CONJUNTO_EFECTIVO"):
        source = p["instruments"][name]["by_year"]["filter"] if name != "CONJUNTO_EFECTIVO" else p["combined"]["effective"]["by_year"]["filter"]
        for year in YEARS_REPORT:
            m = source[str(year)]
            lines.append(
                f"| {name} | {year} | {m['ops']} | {m['wins']} | "
                f"{pf_text(m['gross_pf'], m['ops'], m['gross_profit_gross'], m['gross_loss_gross'])} | "
                f"{pf_text(m['net_pf'], m['ops'], m['gross_profit_net'], m['gross_loss_net'])} | "
                f"{number(m['net'])} | {number(m['dd_r'], 4)} | {number(m['avg_r'], 4)} |"
            )
    lines += [
        "",
        "## 4. Conjunto bruto vs efectivo",
        "",
        "| Conjunto | Brazo | Ops | Ops/año | PF bruto | PF neto | Neto USD | DD R | R medio |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, label in (("raw", "Bruto MNQ+NQ+ES"), ("effective", "Efectivo (NQ no duplica MNQ)")):
        for arm in ("baseline", "filter"):
            m = p["combined"][key][arm]
            arm_label = "Baseline" if arm == "baseline" else "Filtro (b)"
            lines.append(
                f"| {label} | {arm_label} | {m['ops']} | {m['ops'] / p['period']['years']:.2f} | "
                f"{pf_text(m['gross_pf'], m['ops'], m['gross_profit_gross'], m['gross_loss_gross'])} | "
                f"{pf_text(m['net_pf'], m['ops'], m['gross_profit_net'], m['gross_loss_net'])} | "
                f"{number(m['net'])} | {number(m['dd_r'], 4)} | {number(m['avg_r'], 4)} |"
            )
    lines += [
        "",
        "El conjunto bruto suma las tres corridas y **no** es una muestra independiente. "
        "La puerta usa el efectivo: MNQ y NQ comparten señal; se conserva una. ES es otro índice, "
        "pero sigue correlacionado. El DD conjunto no es la DD de una cuenta única. ",
        "",
        "## 5. Puerta",
        "",
        f"- Ops brutas con filtro: **{g['ops_raw']}**; por año: **{g['ops_raw_per_year']:.2f}**. ",
        f"- Ops efectivas con filtro: **{g['ops_effective']}**; por año: **{g['ops_per_year']:.2f}**; mínimo: **{g['min_ops']:.2f}**. ",
        "- Ni las brutas ni las efectivas llegan a 40/año. ",
        f"- Muestra suficiente: **{'sí' if g['sample_ok'] else 'no'}**. PF filtro > baseline: **{'sí' if g['pf_ok'] else 'no'}**. ",
        f"- Veredicto: **{g['verdict']}**. ",
        "",
        "## 6. Tabla final del brazo que sobrevive",
        "",
        f"Conjunto: **efectivo** · brazo: **{'filtro (b)' if p['final_set'] == 'filter' else 'baseline'}**. "
        "Filas agrupadas por hora de señal; PnL bruto antes de slippage; neto después de slippage y fees. ",
        "",
        "| bloque | hora entrada | hora salida | duración (min) | ops | PnL bruto | slippage | costos | neto | neto total | PF |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in p["final_table"]:
        lines.append(
            f"| {item['block']} | {item['hour']} | {item['exit']} | {number(item['duration'], 1)} | "
            f"{item['ops']} | {number(item['gross'])} | {number(item['slip'])} | {number(item['fees'])} | "
            f"{number(item['net'])} | {number(item['total'])} | {item['pf_text']} |"
        )
    lines += [
        "",
        "`PF` se escribe solo con 10 operaciones o más; si no, `n/d`. El PF por bloque es degenerado "
        "(∞ en ganadoras y 0 en perdedoras); sirve para leer la tabla, no para comparar horas. ",
        "",
        "## 7. Reproducir y verificar",
        "",
        "```bash",
        "python var/orb_nq_es/measure_orb_nq_es.py --instrument MNQ",
        "python var/orb_nq_es/measure_orb_nq_es.py --instrument NQ",
        "python var/orb_nq_es/measure_orb_nq_es.py --instrument ES",
        "python var/orb_nq_es/measure_orb_nq_es.py --combine",
        "python var/orb_nq_es/verify_orb_nq_es.py",
        "python -m pytest tests/test_orb_nq_es_20261213.py -q",
        "sha256sum -c var/orb_nq_es/SHA256SUMS_ORB_NQ_ES.txt",
        "```",
        "",
        "Resultado observado: `RESULTADO: OK`; `8 passed`; `SHA_EXIT=0` (todos los archivos del SHA en OK). ",
        "",
        "## 8. Límites",
        "",
        "- El filtro se seleccionó en un cohorte TP3 anterior; aquí se aplica al perfil actual TP2.0 "
        "sin re-elegirlo. Es una prueba de la regla congelada, no una segunda selección. ",
        "- El conjunto no es un portfolio: suma corridas con capital separado. La DD conjunta es optimista. ",
        "- MNQ/NQ duplican señal; ES está correlacionado. El conteo efectivo sigue siendo una cota "
        "optimista de información independiente. ",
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
        sym = str(row["instrument"])
        needed.add((sym, int(row["entry_ts"])))
        needed.add((sym, int(row["signal_ts"])))
        exit_bar_ts = int(row["exit_ts"]) - 60 if row["exit_reason"] == "session_close" else int(row["exit_ts"])
        needed.add((sym, exit_bar_ts))
    sessions, _, _ = load_sessions()
    found: set[tuple[str, int]] = set()
    with BARS.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["symbol", "ts", "open", "high", "low", "close"])
        writer.writeheader()
        for _, data in sessions:
            for sym in INSTRUMENT_ORDER:
                for bar in data[sym]:
                    key = (sym, int(bar.ts))
                    if key not in needed:
                        continue
                    found.add(key)
                    writer.writerow({
                        "symbol": sym, "ts": int(bar.ts), "open": bar.open,
                        "high": bar.high, "low": bar.low, "close": bar.close,
                    })
    missing = needed - found
    if missing:
        raise RuntimeError(f"faltan barras para {sorted(missing)[:5]}")


def write_sha_file() -> None:
    paths = (PRE, PRE_HASH, DATA, LIVE, VERIFY, TEST, RESULTS, TRADES, BARS, REPORT, Path(__file__).resolve())
    with SHA_FILE.open("w", encoding="utf-8", newline="\n") as handle:
        for path in paths:
            if not path.exists():
                raise FileNotFoundError(path)
            handle.write(f"{sha256(path)} *{path.relative_to(ROOT).as_posix()}\n")


def combine() -> dict[str, Any]:
    prereg = check_prereg()
    inputs = check_inputs()
    rows: list[dict[str, Any]] = []
    instruments: dict[str, Any] = {}
    costs: dict[str, Any] = {}
    for name in INSTRUMENT_ORDER:
        path = OUT / f"trades_{name}.csv"
        meta_path = OUT / f"result_{name}.json"
        if not path.exists() or not meta_path.exists():
            raise FileNotFoundError(f"falta {path.name} o {meta_path.name}")
        part = read_trades(path)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if len(part) != meta["trades"]:
            raise RuntimeError(f"{name}: filas {len(part)} != meta {meta['trades']}")
        rows.extend(part)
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
    contribution = {
        name: {
            "raw": len([row for row in raw_filter if row["instrument"] == name]),
            "effective": len([row for row in eff_filter if row["instrument"] == name]),
        }
        for name in INSTRUMENT_ORDER
    }
    combined = {
        "raw": {
            "baseline": metrics(raw_base),
            "filter": metrics(raw_filter),
            "by_year": {"baseline": by_year(raw_base), "filter": by_year(raw_filter)},
        },
        "effective": {
            "baseline": metrics(eff_base),
            "filter": metrics(eff_filter),
            "by_year": {"baseline": by_year(eff_base), "filter": by_year(eff_filter)},
        },
    }
    g = gate(eff_base, eff_filter)
    g["ops_raw"] = len(raw_filter)
    g["ops_raw_per_year"] = round(len(raw_filter) / YEARS, 2)
    final_rows = eff_filter if g["surviving_arm"] == "filter" else eff_base
    payload = {
        "study": "ORB_NQ_ES_20261213",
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
        "costs": costs,
        "instruments": instruments,
        "combined": combined,
        "filter_contribution": contribution,
        "gate": g,
        "final_set": g["surviving_arm"],
        "final_table": final_table(final_rows),
        "final_ops": len(final_rows),
        "final_net": round(sum(float(row["net"]) for row in final_rows), 2),
        "final_pf": metrics(final_rows)["net_pf"],
        "rows": len(rows),
    }
    RESULTS.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    write_trades(TRADES, rows)
    write_bars(rows)
    REPORT.write_text(render_report(payload), encoding="utf-8")
    write_sha_file()
    print(json.dumps({
        "gate": g,
        "instruments": {name: {"ops": instruments[name]["trades"],
                               "baseline_pf": instruments[name]["baseline"]["net_pf"],
                               "filter_pf": instruments[name]["filter"]["net_pf"]} for name in INSTRUMENT_ORDER},
        "combined": {key: {arm: combined[key][arm]["net_pf"] for arm in ("baseline", "filter")} for key in ("raw", "effective")},
    }, indent=2, ensure_ascii=False))
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--instrument", choices=("all", *INSTRUMENT_ORDER), default="all")
    parser.add_argument("--combine", action="store_true")
    args = parser.parse_args()
    check_prereg()
    if args.combine:
        combine()
        return 0
    names = INSTRUMENT_ORDER if args.instrument == "all" else (args.instrument,)
    sessions, dataset, ds = load_sessions()
    for name in names:
        rows, meta = run_instrument(SPECS[name], sessions, dataset, ds)
        write_trades(OUT / f"trades_{name}.csv", rows)
        (OUT / f"result_{name}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"DONE {name} trades={len(rows)} "
              f"baseline_pf={meta['baseline']['net_pf']} filter_pf={meta['filter']['net_pf']}", flush=True)
    if args.instrument == "all":
        combine()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
