#!/usr/bin/env python3
"""Contabilidad forward del filtro de entrada 13:00–15:59 ET.

Solo lee la DB paper del 8765 y escribe tres artefactos en este directorio:
``trades_forward.csv``, ``status.json`` y el informe regenerable. No escribe en
la DB, no arranca el motor y no cambia la configuración viva.

La regla está congelada en ``reports/backtest/FORWARD_HORA_FILTRO_PREREG.md``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sqlite3
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
DB_PATH = ROOT / "profiles/live_8765/yedbot.db"
CONFIG_PATH = ROOT / "profiles/live_8765/config.json"
CSV_PATH = OUT_DIR / "trades_forward.csv"
STATUS_JSON = OUT_DIR / "status.json"
STATUS_MD = ROOT / "reports/backtest/FORWARD_HORA_FILTRO_STATUS.md"
PREREG = ROOT / "reports/backtest/FORWARD_HORA_FILTRO_PREREG.md"
PREREG_SEAL = OUT_DIR / "PREREG_SHA256.txt"

CONFIG_SHA256 = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
ET = ZoneInfo("America/New_York")
CHICAGO = ZoneInfo("America/Chicago")
CUTOFF = datetime(2026, 12, 14, 0, 0, tzinfo=ET)
DEADLINE = datetime(2029, 6, 30, 0, 0, tzinfo=ET)
FILTER_START_MINUTE = 13 * 60          # 13:00 ET
FILTER_END_MINUTE = 16 * 60            # 16:00 ET, semiabierta: 13:00–15:59
MIN_FILTERED = 40
PF_GATE = 1.335
HISTORICAL_FILTERED_OPS = 69
HISTORICAL_YEARS = 3.472
EXPECTED_NEW_FEED_DATE = date(2028, 12, 21)

CSV_FIELDS = [
    "trade_id", "signal_id", "fecha_entrada_et", "entrada_chicago", "entrada_et",
    "pasa_filtro", "pnl_bruto_usd", "slippage_usd", "costos_usd", "neto_usd",
    "r_neto", "qty", "exit_reason",
]


class TrackerError(RuntimeError):
    """La fuente no se puede leer con la identidad congelada."""


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def finite(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def parse_meta(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            value = json.loads(raw)
            return value if isinstance(value, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def point_value_from_config(path: Path) -> float:
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
        value = float((settings.get("execution") or {}).get("point_value", 2.0))
    except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise TrackerError(f"config ilegible: {exc}") from exc
    if not math.isfinite(value) or value <= 0:
        raise TrackerError("point_value inválido")
    return value


def read_source(
    db_path: Path,
    config_path: Path,
    *,
    now: datetime,
    config_sha: str = CONFIG_SHA256,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Lee la DB en modo ro y devuelve (elegibles, metadatos de fuente)."""
    if sha256_file(config_path) != config_sha:
        raise TrackerError("SHA de config distinto del congelado")
    if not db_path.exists():
        raise TrackerError(f"DB ausente: {db_path}")
    cutoff_ts = int(CUTOFF.timestamp())
    now_ts = int(now.timestamp())
    point_value = point_value_from_config(config_path)
    try:
        config_json = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TrackerError(f"config ilegible: {exc}") from exc
    feed = config_json.get("feed") if isinstance(config_json.get("feed"), dict) else {}
    uri = f"file:{db_path.as_posix()}?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        try:
            cols = {str(row[1]) for row in conn.execute("PRAGMA table_info(trades)")}
            required = {
                "id", "mode", "signal_id", "qty", "entry_ts", "entry_price",
                "exit_ts", "pnl", "gross_pnl", "fees", "risk_amount",
                "exit_reason", "meta",
            }
            missing = required - cols
            if missing:
                raise TrackerError(f"trades sin columnas: {', '.join(sorted(missing))}")
            source = conn.execute(
                "SELECT id, mode, signal_id, qty, entry_ts, entry_price, exit_ts, "
                "pnl, gross_pnl, fees, risk_amount, exit_reason, meta "
                "FROM trades WHERE mode = 'paper' ORDER BY entry_ts, id"
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        raise TrackerError(f"DB no legible en solo lectura: {exc}") from exc

    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    max_entry_ts = 0
    max_exit_ts = 0
    paper_count = 0
    current_config_count = 0
    for raw in source:
        paper_count += 1
        meta = parse_meta(raw["meta"])
        entry_ts = int(raw["entry_ts"] or 0)
        exit_ts = int(raw["exit_ts"] or 0)
        max_entry_ts = max(max_entry_ts, entry_ts)
        max_exit_ts = max(max_exit_ts, exit_ts)
        if meta.get("config_sha256") != config_sha:
            continue
        current_config_count += 1
        if entry_ts < cutoff_ts:
            continue
        if exit_ts <= 0 or exit_ts > now_ts or entry_ts > now_ts:
            continue
        pnl = finite(raw["pnl"])
        gross = finite(raw["gross_pnl"])
        fees = finite(raw["fees"])
        risk = finite(raw["risk_amount"])
        entry_price = finite(raw["entry_price"])
        qty = int(raw["qty"] or 0)
        if None in (pnl, gross, fees, risk, entry_price) or risk <= 0 or qty <= 0:
            continue
        trade_id = str(raw["id"] or "").strip()
        if not trade_id or trade_id in seen:
            continue
        signal_id = str(raw["signal_id"] or "").strip()
        entry_dt_et = datetime.fromtimestamp(entry_ts, ET)
        entry_dt_ct = entry_dt_et.astimezone(CHICAGO)
        minute = entry_dt_et.hour * 60 + entry_dt_et.minute
        signal_entry = finite(meta.get("signal_entry"))
        slip = (
            round(abs(entry_price - signal_entry) * point_value * qty, 2)
            if signal_entry is not None else None
        )
        seen.add(trade_id)
        rows.append({
            "trade_id": trade_id,
            "signal_id": signal_id,
            "fecha_entrada_et": entry_dt_et.date().isoformat(),
            "entrada_chicago": entry_dt_ct.strftime("%H:%M:%S"),
            "entrada_et": entry_dt_et.strftime("%H:%M:%S"),
            "pasa_filtro": FILTER_START_MINUTE <= minute < FILTER_END_MINUTE,
            "pnl_bruto_usd": round(gross, 2),
            "slippage_usd": slip,
            "costos_usd": round(fees, 2),
            "neto_usd": round(pnl, 2),
            "r_neto": round(pnl / risk, 4),
            "qty": qty,
            "exit_reason": str(raw["exit_reason"] or ""),
            "_entry_ts": entry_ts,
            "_exit_ts": exit_ts,
        })
    rows.sort(key=lambda r: (r["_entry_ts"], r["trade_id"]))
    source_meta = {
        "db": str(db_path.relative_to(ROOT)) if db_path.is_relative_to(ROOT) else str(db_path),
        "config": str(config_path.relative_to(ROOT)) if config_path.is_relative_to(ROOT) else str(config_path),
        "config_sha256": config_sha,
        "paper_trades": paper_count,
        "current_config_trades": current_config_count,
        "max_entry_et": datetime.fromtimestamp(max_entry_ts, ET).isoformat() if max_entry_ts else None,
        "max_exit_et": datetime.fromtimestamp(max_exit_ts, ET).isoformat() if max_exit_ts else None,
        "cutoff_ts": cutoff_ts,
        "feed_forward_window": bool(feed.get("forward_window")),
        "feed_provider": str(feed.get("provider") or ""),
        "feed_csv_path": str(feed.get("csv_path") or ""),
        "read_only": True,
    }
    return rows, source_meta


def metrics(rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    items = list(rows)
    pnls = [float(r["neto_usd"]) for r in items]
    gross_win = sum(v for v in pnls if v > 0)
    gross_loss = -sum(v for v in pnls if v < 0)
    pf = round(gross_win / gross_loss, 4) if gross_loss > 0 else None
    return {
        "ops": len(items),
        "wins": sum(1 for v in pnls if v > 0),
        "losses": sum(1 for v in pnls if v < 0),
        "net_usd": round(sum(pnls), 2),
        "pf_net": pf,
        "avg_r": round(sum(float(r["r_neto"]) for r in items) / len(items), 4) if items else None,
    }


def score(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Única mirada al deadline; ``rows`` ya está cortado por exit_ts."""
    filtered = [r for r in rows if r["pasa_filtro"]]
    discarded = [r for r in rows if not r["pasa_filtro"]]
    if len(filtered) < MIN_FILTERED:
        return None
    fm = metrics(filtered)
    dm = metrics(discarded)
    passed = (
        fm["pf_net"] is not None
        and dm["pf_net"] is not None
        and fm["pf_net"] >= PF_GATE
        and fm["pf_net"] > dm["pf_net"]
    )
    return {
        "scoring_cutoff_et": DEADLINE.isoformat(),
        "look_trades": len(rows),
        "filtered": fm,
        "discarded": dm,
        "pf_gate": PF_GATE,
        "passed": bool(passed),
    }


def state_for(
    rows: list[dict[str, Any]],
    *,
    now: datetime,
    source_meta: dict[str, Any],
) -> dict[str, Any]:
    deadline_ts = int(DEADLINE.timestamp())
    scoring_rows = [r for r in rows if int(r["_exit_ts"]) <= deadline_ts]
    report_rows = scoring_rows if now >= DEADLINE else rows
    filtered = [r for r in report_rows if r["pasa_filtro"]]
    discarded = [r for r in report_rows if not r["pasa_filtro"]]
    missing = max(0, MIN_FILTERED - len(filtered))
    scored = score(scoring_rows) if now >= DEADLINE else None
    source_forward = bool(source_meta.get("feed_forward_window")) or bool(rows)
    if now < CUTOFF:
        state = "pre_cutoff"
        headline = "Antes del corte; no hay evidencia forward."
    elif now >= DEADLINE:
        if scored is None:
            state = "insufficient_sample"
            headline = "Deadline alcanzado con menos de 40 filtradas: falta de muestra."
        else:
            state = "approved" if scored["passed"] else "closed"
            headline = "Aprobado." if scored["passed"] else "Cerrado por no alcanzar la puerta."
    elif len(rows) == 0 and not source_forward:
        state = "source_not_forward"
        headline = "La fuente es replay histórico y no genera entradas posteriores al corte."
    elif len(rows) == 0:
        state = "no_eligible"
        headline = "No hay operaciones elegibles después del corte."
    elif len(filtered) >= MIN_FILTERED:
        state = "accumulating"
        headline = "40 filtradas alcanzadas; el veredicto se congela en el deadline."
    else:
        state = "accumulating"
        headline = f"Acumulando: faltan {missing} filtradas para el mínimo."
    source_null = len(rows) == 0 and source_meta.get("max_entry_et") is not None
    return {
        "status": state,
        "headline": headline,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "cutoff_et": CUTOFF.isoformat(),
        "deadline_et": DEADLINE.isoformat(),
        "filter_window_et": "13:00–15:59",
        "threshold_pf": PF_GATE,
        "minimum_filtered": MIN_FILTERED,
        "missing_filtered": missing,
        "eligible_ops": len(rows),
        "eligible_at_deadline": len(scoring_rows),
        "filtered": metrics(filtered),
        "discarded": metrics(discarded),
        "score": scored,
        "scoring_rule_date": DEADLINE.date().isoformat(),
        "source_forward": source_forward,
        "expected_scoring_date": DEADLINE.date().isoformat() if source_forward else None,
        "expected_note": (
            "La fuente actual es un replay histórico: no genera entradas >= corte, "
            "así que no hay fecha de puntuación con este test. Por regla, la única "
            "mirada sería el 2029-06-30, pero no habría muestra."
            if source_null and not source_forward
            else "La única mirada es el 2029-06-30; si hay menos de 40, falta de muestra."
        ),
        "historical_new_feed_estimate": {
            "filtered_ops": HISTORICAL_FILTERED_OPS,
            "years": HISTORICAL_YEARS,
            "date": EXPECTED_NEW_FEED_DATE.isoformat(),
            "note": "Solo si se alimenta un test nuevo posterior al corte; no es esta fuente.",
        },
        "source": source_meta,
        "no_lookahead": {
            "only_closed_before_now": True,
            "only_entry_after_cutoff": True,
            "one_row_per_trade_id": True,
        },
    }


def csv_bytes(rows: list[dict[str, Any]]) -> bytes:
    buffer = []
    for r in rows:
        buffer.append({
            "trade_id": r["trade_id"],
            "signal_id": r["signal_id"],
            "fecha_entrada_et": r["fecha_entrada_et"],
            "entrada_chicago": r["entrada_chicago"],
            "entrada_et": r["entrada_et"],
            "pasa_filtro": "true" if r["pasa_filtro"] else "false",
            "pnl_bruto_usd": f"{r['pnl_bruto_usd']:.2f}",
            "slippage_usd": "" if r["slippage_usd"] is None else f"{r['slippage_usd']:.2f}",
            "costos_usd": f"{r['costos_usd']:.2f}",
            "neto_usd": f"{r['neto_usd']:.2f}",
            "r_neto": f"{r['r_neto']:.4f}",
            "qty": str(r["qty"]),
            "exit_reason": r["exit_reason"],
        })
    import io
    handle = io.StringIO(newline="")
    writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(buffer)
    return handle.getvalue().encode("utf-8")


def markdown(status: dict[str, Any]) -> str:
    f = status["filtered"]
    d = status["discarded"]
    def pf(value: Any) -> str:
        return "n/d" if value is None else f"{value:.4f}"
    lines = [
        "# Forward del filtro 13:00–15:59 ET — estado",
        "",
        f"**Estado:** **{status['status']}**. {status['headline']}  ",
        f"**Generado:** {status['generated_at_utc']}  "
        f"**Fuente forward:** {'sí' if status['source_forward'] else 'no (replay histórico)'}  ",
        f"**Corte:** {status['cutoff_et']} · **Deadline:** {status['deadline_et']}  ",
        f"**Fuente:** `{status['source']['db']}` · config `{status['source']['config_sha256']}`  ",
        "",
        "| Grupo | Ops | Ganadoras | PF neto | Neto USD | R medio |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Filtro 13:00–15:59 | {f['ops']} | {f['wins']} | {pf(f['pf_net'])} | {f['net_usd']:.2f} | {f['avg_r'] if f['avg_r'] is not None else 'n/d'} |",
        f"| Horas descartadas | {d['ops']} | {d['wins']} | {pf(d['pf_net'])} | {d['net_usd']:.2f} | {d['avg_r'] if d['avg_r'] is not None else 'n/d'} |",
        "",
        f"**Elegibles:** {status['eligible_ops']} · **Elegibles al deadline:** {status['eligible_at_deadline']} · **Faltan para 40 filtradas:** {status['missing_filtered']}  ",
        f"**Umbral:** PF filtrado >= {status['threshold_pf']} y mayor que el descartado.  \n"
        f"**Puntuación:** única mirada el {status['scoring_rule_date']}; no antes.  ",
    ]
    if status["score"]:
        s = status["score"]
        lines += [
            "",
            f"**Mirada del deadline:** {s['scoring_cutoff_et']} · {s['look_trades']} operaciones comparadas.  ",
            f"**Resultado de la mirada:** {'APRUEBA' if s['passed'] else 'NO APRUEBA'}  ",
        ]
    lines += [
        "",
        f"**Fecha esperada con esta fuente:** {status['expected_note']}  ",
        f"**Estimación solo con fuente nueva:** {status['historical_new_feed_estimate']['date']} "
        f"({status['historical_new_feed_estimate']['note']}).  ",
        "",
        "La tabla se regenera desde `trades_forward.csv`; el pre-registro no se reescribe.  ",
    ]
    return "\n".join(lines) + "\n"


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def write_if_changed(path: Path, data: bytes) -> None:
    if path.exists() and path.read_bytes() == data:
        return
    atomic_write(path, data)


def run(
    *,
    db_path: Path = DB_PATH,
    config_path: Path = CONFIG_PATH,
    out_dir: Path = OUT_DIR,
    status_md: Path = STATUS_MD,
    now: datetime | None = None,
    config_sha: str = CONFIG_SHA256,
) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    rows, source_meta = read_source(db_path, config_path, now=now, config_sha=config_sha)
    status = state_for(rows, now=now, source_meta=source_meta)
    csv_path = out_dir / "trades_forward.csv"
    status_json = out_dir / "status.json"
    write_if_changed(csv_path, csv_bytes(rows))
    write_if_changed(status_json, (json.dumps(status, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
    write_if_changed(status_md, markdown(status).encode("utf-8"))
    return status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Contabilidad forward del filtro 13:00–15:59 ET.")
    parser.add_argument("--db", type=Path, default=DB_PATH, help="DB SQLite de solo lectura.")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="Directorio de salida.")
    args = parser.parse_args(argv)
    try:
        status = run(db_path=args.db, out_dir=args.out_dir)
    except (TrackerError, OSError, ValueError) as exc:
        print(f"FORWARD_TRACKER_FAIL: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": status["status"],
        "eligible_ops": status["eligible_ops"],
        "filtered_ops": status["filtered"]["ops"],
        "missing_filtered": status["missing_filtered"],
        "expected_note": status["expected_note"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
