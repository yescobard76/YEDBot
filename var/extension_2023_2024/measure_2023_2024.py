"""Mide `live_new` contra `original` en el bloque 2023-2024.

Read-only sobre la config viva, la DB, el 8765, el forward y H1.
Escribe solo en `var/extension_2023_2024/`.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
import sys
import time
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

DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2024.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
LOCK = ROOT / "docs/protocolo_backtest.lock.json"
DATA_CONFIG = ROOT / "data/config.json"
PRE = OUT / "PREREGISTRO_MEDICION_2023_2024_REPO_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_MEDICION_2023_2024_REPO_20261213.md.sha256"
RESULTS = OUT / "medicion_2023_2024_repo.json"
TRADES = OUT / "trades_2023_2024_repo.csv"
REPORT = OUT / "REPORTE_MEDICION_2023_2024_REPO.md"
SHA_FILE = OUT / "SHA256SUMS_MEDICION_2023_2024_REPO.txt"

DATA_SHA = "8a3c1395d7fc04541ed788b94e595c50aa78d6bdaa0c10fba34894ab46452aa0"
LIVE_SHA = "f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421"
LOCK_SHA = "55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c"
DATA_CONFIG_SHA = "9bf4f9c7e1dce51bcb27e59f421d5adc28f342574f8ce2469d5250405e29479f"
START = date(2023, 1, 10)
END = date(2025, 1, 8)
EXPECTED_SESSIONS = 489
EARLY_CLOSE = {
    "2023-07-03",
    "2023-11-24",
    "2024-07-03",
    "2024-11-29",
    "2024-12-24",
}
ROLL_SESSIONS = {
    "2023-03-09",
    "2023-06-08",
    "2023-09-07",
    "2023-12-07",
    "2024-03-07",
    "2024-06-13",
    "2024-09-12",
    "2024-12-12",
}
TICK = 0.25
TICK_VALUE = 0.50
POINT_VALUE = 2.0
COMMISSION = 0.94
SLIP_TICKS = 1
SLIP_2X_TICKS = 2
INITIAL = 25_000.0
LIVE_CLOSE = "16:05"
ORIGINAL_CLOSE = "15:55"
ET = ZoneInfo("America/New_York")
PERIODS = ("full", "2023-2024", "2023", "2024", "2025")
COSTS = ("1x", "2x")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_prereg() -> dict[str, Any]:
    line = PRE_HASH.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    rel = rel.strip().lstrip("*")
    if Path(rel).as_posix() != PRE.relative_to(ROOT).as_posix():
        raise RuntimeError(f"sidecar apunta a {rel}, se esperaba {PRE}")
    actual = sha256(PRE)
    if actual != digest:
        raise RuntimeError("pre-registro alterado: el hash no coincide")
    return {"path": PRE.relative_to(ROOT).as_posix(), "sha256": actual}


def load_bars() -> dict[int, tuple[float, float, float, float]]:
    bars: dict[int, tuple[float, float, float, float]] = {}
    with DATA.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row.get("symbol") != "MNQ":
                continue
            dt = datetime.fromisoformat(row["timestamp"])
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            ts = int(dt.timestamp())
            bars[ts] = (
                float(row["open"]),
                float(row["high"]),
                float(row["low"]),
                float(row["close"]),
            )
    if not bars:
        raise RuntimeError("el CSV no tiene barras MNQ")
    return bars


def et_dt(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, tz=ET)


def et_minutes(ts: int) -> int:
    dt = et_dt(ts)
    return dt.hour * 60 + dt.minute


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


def load_sessions(settings: Settings) -> tuple[list[tuple[date, dict[str, list[Any]]]], dict[str, Any]]:
    """Carga todas las sesiones sin el límite de 250 días del runner.

    El límite existe para el endpoint; aquí se reconstruye el dataset completo
    con la misma clase CsvDataset y se filtran roll y cierres tempranos.
    """
    ds = CsvDataset.load(
        DATA,
        REQUIRED_SYMBOLS,
        series_mode="raw",
        exclude_roll_sessions=True,
        allow_holdout=False,
    )
    by_day: dict[date, dict[str, list[Any]]] = {}
    for tick in ds.bars:
        day = et_date(tick["NQ"].ts)
        bucket = by_day.setdefault(day, {s: [] for s in REQUIRED_SYMBOLS})
        for symbol in REQUIRED_SYMBOLS:
            bucket[symbol].append(tick[symbol])
    all_sessions = [
        (day, data)
        for day, data in sorted(by_day.items())
        if len(data["NQ"]) == len(data["MNQ"]) == len(data["ES"]) and data["NQ"]
    ]
    sessions = [(day, data) for day, data in all_sessions if day.isoformat() not in EARLY_CLOSE]
    if len(sessions) != EXPECTED_SESSIONS:
        raise RuntimeError(f"sesiones {len(sessions)} != {EXPECTED_SESSIONS}")
    if sessions[0][0] != START or sessions[-1][0] != END:
        raise RuntimeError(f"rango {sessions[0][0]}..{sessions[-1][0]}, se esperaba {START}..{END}")
    bad_roll = [d.isoformat() for d, _ in sessions if d.isoformat() in ROLL_SESSIONS]
    if bad_roll:
        raise RuntimeError(f"sesiones de roll presentes: {bad_roll}")
    if any(d.isoformat() == "2025-01-09" for d, _ in sessions):
        raise RuntimeError("2025-01-09 no debe estar")

    first_ts = min(b.ts for _, data in sessions for b in data["NQ"])
    last_ts = max(b.ts for _, data in sessions for b in data["NQ"])
    selected_contracts = {
        symbol: sorted(ds.contracts.get(symbol, [])) for symbol in REQUIRED_SYMBOLS
    }
    manifest = ds.manifest
    hash_meta = {
        "kind": "csv-selected",
        "contracts": selected_contracts,
        "series_id": ds.series_id,
        "series_mode": ds.series_mode,
        "roll_sessions": manifest.get("roll_sessions") or [],
        "excluded_sessions": (manifest.get("excluded_sessions") or []) + sorted(EARLY_CLOSE),
    }
    selected_id = _hash_sessions(sessions, hash_meta)
    dataset = {
        "kind": "csv",
        "id": ds.dataset_id,
        "series_id": ds.series_id,
        "selected_id": selected_id,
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
            "available": len(manifest.get("all_sessions") or []),
            "excluded": len(ROLL_SESSIONS) + len(EARLY_CLOSE),
            "dates": [day.isoformat() for day, _ in sessions],
        },
    }
    return sessions, dataset


def build_configs() -> tuple[Settings, Settings, dict[str, Any]]:
    live_raw = Settings.model_validate_json(LIVE.read_text(encoding="utf-8"))
    original_raw = Settings.model_validate_json(DATA_CONFIG.read_text(encoding="utf-8"))
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    common_patch = {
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
            "series_mode": "raw",
            "exclude_roll_sessions": True,
            "loop_sessions": False,
            "start_date": "",
            "replay_speed": 1.0,
        },
    }
    live = apply_settings(live_raw, common_patch)
    original = apply_settings(original_raw, common_patch)
    # El 16:05 se aplica: no hay velas a las 16:05, el motor cierra en la
    # última vela RTH (15:59) a las 16:00. No se sustituye por 15:55.
    if live.risk.session_close_time != LIVE_CLOSE:
        raise AssertionError("live_new no quedó a las 16:05")
    if original.risk.session_close_time != ORIGINAL_CLOSE:
        raise AssertionError("original no quedó a las 15:55")
    return live, original, lock


def validate_configs(live: Settings, original: Settings) -> None:
    if (live.risk.risk_per_trade_pct, live.risk.max_daily_loss_pct, live.risk.max_trades_per_day) != (2.0, 6.0, 5):
        raise AssertionError("live_new riesgo 2/6/5")
    if (live.risk.max_contracts, live.risk.max_sl_ticks) != (15, 350):
        raise AssertionError("live_new 15/350")
    if live.risk.trade_window_end != "15:45" or live.risk.session_close_time != LIVE_CLOSE:
        raise AssertionError("live_new ventana 15:45/16:05")
    if live.strategy.entry_reference != "or_mid" or live.strategy.tp_rr != 3.0:
        raise AssertionError("live_new or_mid/TP3")
    if live.smt.require_recovery is not False:
        raise AssertionError("live_new SMT sin recuperación")
    if live.strategy.entry_trigger != "touch" or live.strategy.setup_validity_minutes != 210 or live.strategy.retest_tolerance_ticks != 24:
        raise AssertionError("live_new touch/210/24")
    if (original.risk.risk_per_trade_pct, original.risk.max_daily_loss_pct, original.risk.max_trades_per_day) != (1.0, 3.0, 3):
        raise AssertionError("original riesgo 1/3/3")
    if (original.risk.max_contracts, original.risk.max_sl_ticks) != (10, 300):
        raise AssertionError("original 10/300")
    if original.strategy.setup_validity_minutes != 210 or original.strategy.retest_tolerance_ticks != 24:
        raise AssertionError("original 210/24")
    if original.risk.trade_window_end != "15:30" or original.risk.session_close_time != ORIGINAL_CLOSE:
        raise AssertionError("original ventana 15:30/15:55")
    if original.strategy.entry_reference != "or_mid" or original.strategy.entry_trigger != "close":
        raise AssertionError("original or_mid/close")
    if original.smt.require_recovery is not True:
        raise AssertionError("original SMT con recuperación")


def double_pnl(pnl: float, qty: int) -> float:
    """P&L con 2 ticks/lado en vez de 1, misma comisión.

    El tick vale 0,50 por contrato. El extra es 1 tick × 2 lados × 0,50 =
    1,00 USD por contrato.
    """
    return round(float(pnl) - float(qty) * TICK_VALUE * (SLIP_2X_TICKS - SLIP_TICKS) * 2, 2)


def normalize_trade(
    trade: dict[str, Any],
    bars: dict[int, tuple[float, float, float, float]],
    variant: str,
) -> dict[str, Any]:
    meta = trade.get("meta") or {}
    entry_ts = int(trade["entry_ts"])
    exit_ts = int(trade["exit_ts"])
    entry_bar = bars.get(entry_ts)
    exit_reason = str(trade["exit_reason"])
    exit_bar_ts = exit_ts if exit_reason != "session_close" else exit_ts - 60
    exit_bar = bars.get(exit_bar_ts)
    if entry_bar is None or exit_bar is None:
        raise RuntimeError(f"{variant} {trade.get('id')}: falta vela de entrada o salida")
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
        raise RuntimeError(f"{variant} {trade.get('id')}: exit_reason {exit_reason}")

    gross = round((raw_exit - raw_entry) * POINT_VALUE * qty * sign, 2)
    fees = round(COMMISSION * 2 * qty, 2)
    slip_1x = round(SLIP_TICKS * TICK_VALUE * 2 * qty, 2)
    slip_2x = round(SLIP_2X_TICKS * TICK_VALUE * 2 * qty, 2)
    pnl_1x = round(gross - fees - slip_1x, 2)
    pnl_2x = round(gross - fees - slip_2x, 2)
    entry_engine = float(trade["entry_price"])
    expected_entry = round((raw_entry + sign * TICK * SLIP_TICKS) / TICK) * TICK
    if abs(entry_engine - expected_entry) > 1e-6:
        raise RuntimeError(
            f"{variant} {trade.get('id')}: entrada {entry_engine} != {expected_entry}"
        )
    risk = round(qty * abs(entry_engine - stop) / TICK * TICK_VALUE, 2)
    if abs(risk - float(trade["risk_amount"])) > 0.02:
        raise RuntimeError(
            f"{variant} {trade.get('id')}: riesgo {risk} != {trade['risk_amount']}"
        )
    r_1x = round(pnl_1x / risk, 6) if risk else 0.0
    r_2x = round(pnl_2x / risk, 6) if risk else 0.0
    fillable = strict_touch(level, direction, entry_ts, exit_ts, bars)
    group = "fillable" if fillable else "never_fillable_before_exit"
    entry_dt = et_dt(entry_ts)
    exit_dt = et_dt(exit_ts)
    return {
        "variant": variant,
        "trade_id": str(trade.get("id")),
        "signal_id": str(meta.get("signal_id") or ""),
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
        "group": group,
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


def period_rows(rows: list[dict[str, Any]], period: str) -> list[dict[str, Any]]:
    if period == "full":
        return rows
    if period == "2023-2024":
        return [row for row in rows if row["year"] in ("2023", "2024")]
    return [row for row in rows if row["year"] == period]


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float) and math.isinf(value):
        return "inf"
    return f"{float(value):,.{digits}f}"


def build_report(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Medición 2023-2024 — `live_new` contra la `original` del repo")
    lines.append("")
    lines.append(
        f"**Generado:** {payload['generated_at']}  \n"
        f"**Pre-registro:** `{payload['prereg']['path']}` (`{payload['prereg']['sha256']}`)  \n"
        f"**Datos:** `{payload['inputs']['data']['path']}` (`{payload['inputs']['data']['sha256']}`)  \n"
        f"**Bloque:** {payload['block']['start']} → {payload['block']['end']}, "
        f"{payload['block']['sessions']} sesiones evaluables; "
        f"8 rolls y 5 cierres tempranos excluidos.  \n"
        "**Libro:** `next_open` únicamente; fill estricto; sin `signal_price`.  \n"
        "**Periodos:** `full` (489 sesiones), `2023-2024` (484), 2023, 2024 y el tramo 2025 (5 sesiones)."
    )
    lines.append("")
    lines.append("## 1. Configuración efectiva")
    lines.append("")
    lines.append(
        "- `live_new`: `profiles/live_8765/config.json` "
        f"(`{payload['inputs']['live']['sha256']}`). Se fuerza `next_open` y el CSV nuevo. "
        "El cierre 16:05 se aplica: sin velas a las 16:05, el motor cierra en la última vela RTH "
        "(15:59) a las 16:00. No se sustituye por 15:55. "
        "`or_retracement_pct=0,382` es inerte con `or_mid`. `size_at_fill=false` (default)."
    )
    lines.append(
        "- `original` del repo: `data/config.json` "
        f"(`{payload['inputs']['original']['sha256']}`), 10/300/210/24, `or_mid`/`close`, TP3, SMT con recuperación. "
        "Es la config del repo tal como está. La corrida anterior usó el lock 5/200/150/12; no es esta original."
    )
    lines.append(
        "- Costes: comisión 0,94 USD/contrato/lado; 1 tick/lado normal, 2 ticks/lado en el brazo doble. "
        "Total 2,88 USD/contrato normal y 3,88 USD/contrato doble."
    )
    lines.append("")
    lines.append("## 2. Resultados por configuración, periodo y coste")
    lines.append("")
    lines.append(
        "| Config | Periodo | Coste | Ops | Ganadoras | PF | R medio | DD máx R | Peor racha | Neto USD | No-fills |"
    )
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for variant in ("live_new", "original"):
        v = payload["variants"][variant]
        no_fill = v["no_fill"]["trades"]
        for period in PERIODS:
            for cost in COSTS:
                m = v["audited"][period][cost]
                lines.append(
                    f"| `{variant}` | {period} | {cost} | {m['ops']} | {m['wins']} | "
                    f"{fmt(m['profit_factor'])} | {fmt(m['avg_r'], 4)} | "
                    f"{fmt(m['max_dd_r'], 4)} | {m['worst_loss_streak']} | "
                    f"{fmt(m['net'])} | {no_fill} |"
                )
    lines.append("")
    lines.append("`full` incluye las 5 sesiones de 2025-01-02..2025-01-08. `2023-2024` son las 484 sesiones de 2023 y 2024; el tramo 2025 se muestra aparte.")
    lines.append("")
    lines.append("## 3. Bruto, no-fills y auditoría")
    lines.append("")
    lines.append("| Config | Ops brutas | No-fills | Ops auditadas | P&L no-fills 1× |")
    lines.append("|---|---:|---:|---:|---:|")
    for variant in ("live_new", "original"):
        v = payload["variants"][variant]
        lines.append(
            f"| `{variant}` | {v['gross']['ops']} | {v['no_fill']['trades']} | "
            f"{v['audited']['full']['1x']['ops']} | {fmt(v['no_fill']['pnl_1x'])} |"
        )
    lines.append("")
    lines.append(
        "Los no-fills no entran en PF, R, DD ni racha. El bruto se conserva como diagnóstico."
    )
    lines.append("")
    lines.append("## 4. Comparación directa (2023-2024)")
    lines.append("")
    l1 = payload["variants"]["live_new"]["audited"]["2023-2024"]["1x"]
    l2 = payload["variants"]["live_new"]["audited"]["2023-2024"]["2x"]
    o1 = payload["variants"]["original"]["audited"]["2023-2024"]["1x"]
    o2 = payload["variants"]["original"]["audited"]["2023-2024"]["2x"]
    lines.append(
        f"- PF 1×: `live_new` {fmt(l1['profit_factor'])} vs `original` {fmt(o1['profit_factor'])}."
    )
    lines.append(
        f"- PF 2×: `live_new` {fmt(l2['profit_factor'])} vs `original` {fmt(o2['profit_factor'])}. "
        "El brazo doble mantiene las mismas operaciones y cantidades; suma 1,00 USD/contrato de deslizamiento."
    )
    lines.append(f"- Decisión: {payload['decision']['text']}")
    lines.append("")
    lines.append("## 5. Estabilidad por año")
    lines.append("")
    for variant in ("live_new", "original"):
        cells = []
        for year in ("2023", "2024", "2025"):
            m = payload["variants"][variant]["audited"][year]["1x"]
            cells.append(f"{year}: {m['ops']} ops, PF {fmt(m['profit_factor'])}")
        lines.append(f"- `{variant}`: " + "; ".join(cells) + ".")
    lines.append("")
    lines.append("## 6. Límites")
    lines.append("")
    lines.append(
        "Backtest retrospectivo, no forward ni holdout nuevo. H1 sigue sellado. "
        "No se cambió la config del 8765, la DB, el forward ni la config viva. "
        "Todas las operaciones y el P&L se verifican desde el CSV raw en "
        "`VERIFICACION_MEDICION_2023_2024_REPO.txt`. "
        "La corrida anterior con el lock 5/200/150/12 se conserva como registro; "
        "esta respuesta usa `data/config.json` 9bf4."
    )
    lines.append("")
    lines.append("## 7. Reproducir")
    lines.append("")
    lines.append("```bash")
    lines.append("python var/extension_2023_2024/measure_2023_2024.py")
    lines.append("python var/extension_2023_2024/verify_2023_2024.py")
    lines.append("python -m pytest tests/test_extension_measurement_2023_2024.py -q")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    started = time.perf_counter()
    generated_at = datetime.now(timezone.utc).isoformat()
    prereg = check_prereg()
    data_before = sha256(DATA)
    live_before = sha256(LIVE)
    lock_before = sha256(LOCK)
    data_config_before = sha256(DATA_CONFIG)
    if data_before != DATA_SHA:
        raise RuntimeError(f"CSV {data_before} != {DATA_SHA}")
    if live_before != LIVE_SHA:
        raise RuntimeError(f"config viva {live_before} != {LIVE_SHA}")
    if lock_before != LOCK_SHA:
        raise RuntimeError(f"lock {lock_before} != {LOCK_SHA}")
    if data_config_before != DATA_CONFIG_SHA:
        raise RuntimeError(f"data/config {data_config_before} != {DATA_CONFIG_SHA}")

    live, original, lock = build_configs()
    validate_configs(live, original)
    sessions, dataset = load_sessions(live)
    bars = load_bars()
    print(f"pre-registro: {prereg['sha256']}", flush=True)
    print(f"datos: {data_before}; sesiones: {len(sessions)}", flush=True)
    print(f"live: {live_before}; original: {data_config_before}; lock: {lock_before}", flush=True)

    all_rows: list[dict[str, Any]] = []
    variant_payload: dict[str, Any] = {}
    for variant, settings in (("live_new", live), ("original", original)):
        print(f"[run] {variant}", flush=True)
        result = _simulate(settings, sessions, "csv", variant, dataset)
        rows = [normalize_trade(trade, bars, variant) for trade in result["trades"]]
        audited = [row for row in rows if row["group"] == "fillable"]
        no_fill = [row for row in rows if row["group"] != "fillable"]
        all_rows.extend(rows)
        audited_by_period = {
            period: {
                cost: metrics(
                    period_rows(audited, period),
                    f"pnl_{cost}",
                    f"r_{cost}",
                )
                for cost in COSTS
            }
            for period in PERIODS
        }
        gross = {
            "ops": len(rows),
            "net_1x": round(sum(float(row["pnl_1x"]) for row in rows), 2),
            "net_2x": round(sum(float(row["pnl_2x"]) for row in rows), 2),
        }
        variant_payload[variant] = {
            "settings": settings.model_dump(),
            "audited": audited_by_period,
            "gross": gross,
            "no_fill": {
                "trades": len(no_fill),
                "pnl_1x": round(sum(float(row["pnl_1x"]) for row in no_fill), 2),
                "pnl_2x": round(sum(float(row["pnl_2x"]) for row in no_fill), 2),
                "ids": [row["signal_id"] or row["trade_id"] for row in no_fill],
            },
            "engine_metrics": result["metrics"],
        }
        print(
            f"  {variant}: brutas {len(rows)}, auditadas {len(audited)}, "
            f"no-fills {len(no_fill)}, neto 1x {gross['net_1x']:.2f}",
            flush=True,
        )

    live_after = sha256(LIVE)
    data_config_after = sha256(DATA_CONFIG)
    if live_after != live_before or data_config_after != data_config_before:
        raise RuntimeError("una configuración cambió durante la medición")

    l1 = variant_payload["live_new"]["audited"]["2023-2024"]["1x"]
    l2 = variant_payload["live_new"]["audited"]["2023-2024"]["2x"]
    o1 = variant_payload["original"]["audited"]["2023-2024"]["1x"]
    o2 = variant_payload["original"]["audited"]["2023-2024"]["2x"]
    beats = l1["profit_factor"] is not None and o1["profit_factor"] is not None and l1["profit_factor"] > o1["profit_factor"]
    survives = l2["profit_factor"] is not None and l2["profit_factor"] > 1.0
    keep_live = bool(beats and survives)
    if keep_live:
        decision_text = (
            f"Se queda `live_new`: PF 1× {fmt(l1['profit_factor'])} > {fmt(o1['profit_factor'])} "
            f"y PF 2× {fmt(l2['profit_factor'])} > 1,00. No es promoción: exige confirmación y holdout nuevo."
        )
        discard = "Descartar la `original` como referencia de mejora; `live_new` pasa a confirmación, no a live."
    elif not beats and not survives:
        decision_text = (
            f"Se descarta `live_new`: PF 1× {fmt(l1['profit_factor'])} ≤ {fmt(o1['profit_factor'])} "
            f"y PF 2× {fmt(l2['profit_factor'])} ≤ 1,00. Se queda `original`."
        )
        discard = "Descartar `live_new` como candidata; conservar `original`."
    elif not beats:
        decision_text = (
            f"Se descarta `live_new`: PF 1× {fmt(l1['profit_factor'])} ≤ {fmt(o1['profit_factor'])}; "
            f"aunque PF 2× sea {fmt(l2['profit_factor'])}, no supera a la original. Se queda `original`."
        )
        discard = "Descartar `live_new` por falta de mejora; conservar `original`."
    else:
        decision_text = (
            f"Se descarta `live_new`: PF 1× {fmt(l1['profit_factor'])} > {fmt(o1['profit_factor'])}, "
            f"pero PF 2× {fmt(l2['profit_factor'])} ≤ 1,00; no aguanta el coste doble. Se queda `original`."
        )
        discard = "Descartar `live_new` por fragilidad al coste; conservar `original`."
    if l2["profit_factor"] is not None and o2["profit_factor"] is not None and l2["profit_factor"] <= 1.0 and o2["profit_factor"] <= 1.0:
        decision_text += " Ninguna de las dos aguanta 2×; no se promociona nada a live."

    payload: dict[str, Any] = {
        "schema": "extension-2023-2024-measurement-v1",
        "generated_at": generated_at,
        "prereg": prereg,
        "inputs": {
            "data": {"path": DATA.relative_to(ROOT).as_posix(), "sha256": data_before},
            "live": {"path": LIVE.relative_to(ROOT).as_posix(), "sha256": live_before},
            "original": {"path": DATA_CONFIG.relative_to(ROOT).as_posix(), "sha256": data_config_before},
            "lock": {"path": LOCK.relative_to(ROOT).as_posix(), "sha256": lock_before, "role": "protocol-version"},
            "script": {"path": Path(__file__).resolve().relative_to(ROOT).as_posix(), "sha256": sha256(Path(__file__).resolve())},
        },
        "block": {
            "start": START.isoformat(),
            "end": END.isoformat(),
            "sessions": len(sessions),
            "data_sessions": len(manifest_all := dataset["all_sessions"]),
            "rolls": sorted(ROLL_SESSIONS),
            "early_closes": sorted(EARLY_CLOSE),
            "excluded": len(ROLL_SESSIONS) + len(EARLY_CLOSE),
            "year_counts": {
                year: sum(1 for day, _ in sessions if str(day.year) == year)
                for year in ("2023", "2024", "2025")
            },
            "holdout": False,
            "w1_w6": False,
        },
        "protocol": {
            "lock_version": lock.get("protocol_version"),
            "original_source": DATA_CONFIG.relative_to(ROOT).as_posix(),
            "original_settings": "10/300/210/24",
            "period_primary": "2023-2024",
            "periods": list(PERIODS),
            "fill_model": "next_open",
            "fill_strict": True,
            "commission_per_contract_side": COMMISSION,
            "slippage_ticks": SLIP_TICKS,
            "slippage_ticks_2x": SLIP_2X_TICKS,
            "tick_size": TICK,
            "tick_value": TICK_VALUE,
            "point_value": POINT_VALUE,
            "session_close_time": LIVE_CLOSE,
            "original_session_close_time": ORIGINAL_CLOSE,
            "session_close_note": "live_new 16:05 aplicado: última vela RTH 15:59, cierre 16:00; no se sustituye por 15:55",
            "or_retracement_note": "0,382 inerte con entry_reference=or_mid",
        },
        "variants": variant_payload,
        "decision": {
            "keep_live_new": keep_live,
            "beats_pf_1x": bool(beats),
            "survives_pf_2x": bool(survives),
            "text": decision_text,
            "discard": discard,
        },
        "hashes": {
            "live_after": live_after,
            "data_config_after": data_config_after,
            "configs_unchanged": live_after == live_before and data_config_after == data_config_before,
        },
    }
    payload["report_text"] = build_report(payload)
    RESULTS.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    with TRADES.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    REPORT.write_text(payload["report_text"], encoding="utf-8")
    with SHA_FILE.open("w", encoding="utf-8", newline="\n") as handle:
        for path in (PRE, DATA, LIVE, LOCK, DATA_CONFIG, Path(__file__).resolve(), RESULTS, TRADES, REPORT):
            handle.write(f"{sha256(path)} *{path.relative_to(ROOT).as_posix()}\n")
    print("\nRESUMEN")
    for variant in ("live_new", "original"):
        for cost in COSTS:
            m = variant_payload[variant]["audited"]["2023-2024"][cost]
            print(
                f"{variant} {cost}: ops={m['ops']} PF={m['profit_factor']} "
                f"R={m['avg_r']} DD_R={m['max_dd_r']} racha={m['worst_loss_streak']}"
            )
    print(payload["decision"]["text"])
    print(f"JSON: {RESULTS}")
    print(f"CSV: {TRADES}")
    print(f"MD: {REPORT}")
    print(f"tiempo: {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
