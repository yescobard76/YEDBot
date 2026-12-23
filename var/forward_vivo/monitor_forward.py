"""Monitor de solo lectura para la compuerta forward del test vivo.

Lee `profiles/live_8765/yedbot.db` en modo ro, separa las filas pre-arreglo y
escribe `var/forward_vivo/estado.csv` y `var/forward_vivo/resumen.txt`. No
escribe en la DB, no toca config, motor, 8765 ni OOS.

Uso:
    python var/forward_vivo/monitor_forward.py
    python var/forward_vivo/monitor_forward.py --db /tmp/test.db --out /tmp/out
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
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from server.timeutil import et_date, et_minutes  # noqa: E402

DB = ROOT / "profiles/live_8765/yedbot.db"
OUT = ROOT / "var/forward_vivo"
PREREG = OUT / "preregistro.json"
SEAL = OUT / "preregistro.sha256"
ACTIVATION = OUT / "activacion.json"
CONFIG = ROOT / "profiles/live_8765/config.json"
LEGACY_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
NEW_CONFIG = "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
LEGACY_ROWID_MAX = 254
MIN_NEW = 40
LOOK_AT = "2027-06-14T23:59:59Z"
CUTOFF = "2026-12-14T02:10:00Z"
TICK = {"size": 0.25, "value": 0.5, "point": 2.0}
FIELDS = [
    "rowid", "id", "signal_id", "direction", "qty", "entry_ts", "entry_utc",
    "entry_et", "exit_ts", "exit_utc", "exit_et", "duration_sec", "signal_ts",
    "delay_sec", "cross_day", "outside_window", "signal_entry", "entry_price",
    "slippage_ticks", "slippage_usd", "gross_pnl", "fees", "pnl", "risk_amount",
    "r", "config_sha256", "status", "included",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def configure(prereg: dict[str, Any]) -> None:
    """Toma los límites del preregistro: una sola fuente de verdad."""
    global LEGACY_CONFIG, NEW_CONFIG, LEGACY_ROWID_MAX, MIN_NEW, LOOK_AT, CUTOFF
    requires = prereg["requires"]
    LEGACY_CONFIG = str(requires["legacy_config_sha256"])
    NEW_CONFIG = str(requires["config_sha256_after_fill"])
    LEGACY_ROWID_MAX = int(requires["legacy_rowid_max"])
    MIN_NEW = int(prereg["sample"]["minimum_new_ops"])
    LOOK_AT = str(prereg["sample"]["single_look_at_utc"])
    CUTOFF = str(prereg["cutoff_wall_utc"])
    activation = load_activation()
    if activation:
        CUTOFF = str(activation.get("cutoff_effective_utc") or CUTOFF)


def load_activation(path: Path = ACTIVATION) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def config_applied(path: Path = CONFIG) -> bool:
    """True solo si la config viva es exactamente la que exige el preregistro."""
    try:
        return sha256(path) == NEW_CONFIG
    except OSError:
        return False


def load_tick(path: Path = CONFIG) -> dict[str, float]:
    try:
        execution = json.loads(path.read_text(encoding="utf-8"))["execution"]
    except (OSError, ValueError, KeyError):
        return dict(TICK)
    return {
        "size": float(execution.get("tick_size") or TICK["size"]),
        "value": float(execution.get("tick_value") or TICK["value"]),
        "point": float(execution.get("point_value") or TICK["point"]),
    }


def load_prereg(path: Path = PREREG, seal: Path = SEAL) -> tuple[dict[str, Any], list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    warnings: list[str] = []
    if seal.exists() and sha256(path) != seal.read_text(encoding="utf-8").strip().split()[0]:
        warnings.append("ROJO: el SHA del preregistro no coincide con el sello")
    return data, warnings


def connect_ro(path: Path) -> sqlite3.Connection:
    if not path.exists():
        raise FileNotFoundError(path)
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def classify(rowid: int, config: str) -> str:
    reasons: list[str] = []
    if rowid <= LEGACY_ROWID_MAX:
        reasons.append("old_rowid")
    if config == LEGACY_CONFIG:
        reasons.append("old_config_7061")
    elif config != NEW_CONFIG:
        reasons.append("old_config_other")
    if not reasons:
        return "new"
    return "+".join(reasons)


def iso_utc(ts: int | None) -> str:
    if not ts:
        return ""
    return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")


def row_payload(row: sqlite3.Row, tick: dict[str, float] | None = None) -> dict[str, Any]:
    tick = tick or TICK
    meta = json.loads(row["meta"] or "{}")
    entry_ts = int(row["entry_ts"])
    exit_ts = int(row["exit_ts"]) if row["exit_ts"] else None
    trigger_ts = int(meta.get("trigger_ts") or 0)
    config = str(meta.get("config_sha256") or "")
    status = classify(int(row["rowid"]), config)
    entry_day = et_date(entry_ts).isoformat()
    signal_day = et_date(trigger_ts).isoformat() if trigger_ts else ""
    delay = entry_ts - trigger_ts if trigger_ts else None
    risk = float(row["risk_amount"] or 0.0)
    pnl = float(row["pnl"] or 0.0)
    fees = float(row["fees"] or 0.0)
    gross = row["gross_pnl"]
    gross = float(gross) if gross is not None else pnl + fees
    qty = int(row["qty"] or 0)
    signal_entry = float(meta.get("signal_entry") or 0.0)
    entry_price = float(row["entry_price"] or 0.0)
    short = str(row["direction"] or "").lower() == "short"
    slip_ticks = None
    if signal_entry and entry_price:
        delta = (signal_entry - entry_price) if short else (entry_price - signal_entry)
        slip_ticks = delta / tick["size"]
    slip_usd = slip_ticks * tick["value"] * qty if slip_ticks is not None else None
    r_value = float(row["r_multiple"]) if row["r_multiple"] is not None else 0.0
    if not math.isfinite(r_value):
        r_value = pnl / risk if risk else 0.0
    return {
        "rowid": int(row["rowid"]),
        "id": row["id"],
        "signal_id": row["signal_id"],
        "direction": row["direction"],
        "qty": qty,
        "entry_ts": entry_ts,
        "entry_utc": iso_utc(entry_ts),
        "entry_et": entry_day,
        "exit_ts": exit_ts or "",
        "exit_utc": iso_utc(exit_ts),
        "exit_et": et_date(exit_ts).isoformat() if exit_ts else "",
        "duration_sec": (exit_ts - entry_ts) if exit_ts else "",
        "signal_ts": trigger_ts or "",
        "delay_sec": delay if delay is not None else "",
        "cross_day": int(bool(trigger_ts) and entry_day != signal_day),
        "outside_window": int(
            et_minutes(entry_ts) < 9 * 60 or et_minutes(entry_ts) > 15 * 60 + 45
        ),
        "signal_entry": round(signal_entry, 2) if signal_entry else "",
        "entry_price": round(entry_price, 2) if entry_price else "",
        "slippage_ticks": round(slip_ticks, 2) if slip_ticks is not None else "",
        "slippage_usd": round(slip_usd, 2) if slip_usd is not None else "",
        "gross_pnl": round(gross, 2),
        "fees": round(fees, 2),
        "pnl": round(pnl, 2),
        "risk_amount": round(risk, 2),
        "r": round(r_value, 4),
        "config_sha256": config,
        "status": status,
        "included": int(status == "new"),
    }


def pf(values: list[float]) -> float | None:
    gp = sum(v for v in values if v > 0)
    gl = -sum(v for v in values if v < 0)
    if gl <= 0:
        return float("inf") if gp > 0 else 0.0
    return round(gp / gl, 4)


def dd_r(values: list[float]) -> float:
    peak = 0.0
    cur = 0.0
    worst = 0.0
    for value in values:
        cur += value
        peak = max(peak, cur)
        worst = max(worst, peak - cur)
    return round(worst, 4)


def fmt_money(value: float | None) -> str:
    if value is None:
        return "n/d"
    text = f"{value:,.2f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pf(value: float | None) -> str:
    if value is None:
        return "n/d"
    if math.isinf(value):
        return "∞"
    return f"{value:.4f}".replace(".", ",")


def analyse(
    con: sqlite3.Connection,
    prereg: dict[str, Any],
    seal_warnings: list[str],
    tick: dict[str, float] | None = None,
) -> dict[str, Any]:
    configure(prereg)
    rows = con.execute(
        "SELECT rowid, * FROM trades WHERE mode='paper' ORDER BY rowid"
    ).fetchall()
    payloads = [row_payload(row, tick) for row in rows]
    new = [row for row in payloads if row["included"] == 1]
    old = [row for row in payloads if row["included"] == 0]
    pnls = [row["pnl"] for row in new]
    gross = [row["gross_pnl"] for row in new]
    doubles = [row["pnl"] - row["fees"] for row in new]
    rs = [row["r"] for row in new]
    missing = max(0, MIN_NEW - len(new))
    applied = config_applied()
    warnings = list(seal_warnings)
    if not applied:
        warnings.append("ROJO: la config viva no es la nueva bb8d; el arreglo no está aplicado")
    elif len(new) == 0:
        warnings.append(
            "ROJO: sin operaciones nuevas todavía; la compuerta no ha empezado a contar"
        )
    post_cut_legacy = [
        row for row in payloads
        if row["rowid"] > LEGACY_ROWID_MAX and "old_config_7061" in row["status"]
    ]
    unexpected = [
        row for row in payloads
        if row["rowid"] > LEGACY_ROWID_MAX and "old_config_other" in row["status"]
    ]
    if unexpected:
        warnings.append(
            f"ROJO: {len(unexpected)} fila(s) posteriores al corte con config desconocida; no cuentan"
        )
    delayed = [row for row in new if row["delay_sec"] != "" and int(row["delay_sec"]) > 300]
    crossed = [row for row in new if row["cross_day"] == 1]
    if delayed:
        warnings.append(f"ROJO: {len(delayed)} operación(es) nuevas con fill >5 min de la señal")
    if crossed:
        warnings.append(f"ROJO: {len(crossed)} operación(es) nuevas con cruce de día")
    if not warnings and len(new) >= MIN_NEW:
        warnings.append("VERDE: muestra nueva completa; no es PASS hasta la mirada")
    elif not warnings:
        warnings.append(f"VERDE: sin alertas de fill; faltan {missing} operaciones para 40")
    state = "ROJO" if any(w.startswith("ROJO") for w in warnings) else "VERDE"
    return {
        "rows": payloads,
        "new": new,
        "old": old,
        "state": state,
        "warnings": warnings,
        "applied": applied,
        "config_sha256": sha256(CONFIG) if CONFIG.exists() else None,
        "cutoff": CUTOFF,
        "metrics": {
            "n": len(new),
            "missing": missing,
            "net_usd": round(sum(pnls), 2) if new else None,
            "gross_usd": round(sum(gross), 2) if new else None,
            "pf_usd": pf(pnls) if new else None,
            "pf_gross": pf(gross) if new else None,
            "pf_double": pf(doubles) if new else None,
            "net_r": round(sum(rs), 4) if new else None,
            "pf_r": pf(rs) if new else None,
            "dd_r": dd_r(rs) if new else None,
            "avg_r": round(sum(rs) / len(rs), 4) if rs else None,
            "delayed_gt_5m": len(delayed),
            "cross_day": len(crossed),
            "look_at": LOOK_AT,
            "expected_ops": prereg["sample"]["expected_ops_at_look"],
        },
        "old_counts": {
            "total": len(old),
            "config_7061": sum(1 for row in old if "old_config_7061" in row["status"]),
            "rowid_le_254": sum(1 for row in old if "old_rowid" in row["status"]),
            "post_cut_legacy": len(post_cut_legacy),
            "last_old_signal_et": (
                et_date(max(int(row["signal_ts"]) for row in old if row["signal_ts"])).isoformat()
                if any(row["signal_ts"] for row in old)
                else ""
            ),
        },
    }


def atomic_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def render_summary(result: dict[str, Any]) -> str:
    m = result["metrics"]
    old = result["old_counts"]
    lines = [
        f"ESTADO: {result['state']}",
        f"CONFIG: {'APLICADA ' + result['config_sha256'][:8] if result.get('applied') else 'NO APLICADA'}",
        f"CORTE: {result.get('cutoff', CUTOFF)} | MIRADA ÚNICA: {m['look_at']}",
        f"NUEVAS: {m['n']} / {MIN_NEW} | FALTAN: {m['missing']}",
        f"NETO USD: {fmt_money(m['net_usd'])} | PF USD: {fmt_pf(m['pf_usd'])} | PF BRUTO: {fmt_pf(m['pf_gross'])}",
        f"PF COSTES DOBLES: {fmt_pf(m['pf_double'])} | NETO R: {fmt_pf(m['net_r'])} | PF R: {fmt_pf(m['pf_r'])} | DD R: {fmt_pf(m['dd_r'])}",
        f"R MEDIO: {fmt_pf(m['avg_r'])} | FILL >5 MIN: {m['delayed_gt_5m']} | CRUCES DE DÍA: {m['cross_day']}",
        f"ANTIGUAS EXCLUIDAS: {old['total']} (config 7061: {old['config_7061']}; rowid<=254: {old['rowid_le_254']}; post-corte 7061: {old['post_cut_legacy']})",
        f"TRAMO NUEVO: desde {old['last_old_signal_et'] or 'n/d'} (el replay descarta señales ya operadas por id)",
        f"ESPERADAS A LA MIRADA: {m['expected_ops']} (8,3/mes al ritmo actual)",
        "AVISOS:",
    ]
    lines.extend(f"- {warning}" for warning in result["warnings"])
    return "\n".join(lines) + "\n"


def write_outputs(result: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    buf = []
    for row in result["rows"]:
        buf.append(row)
    header = ",".join(FIELDS)
    lines = [header]
    for row in buf:
        lines.append(",".join(str(row[field]) for field in FIELDS))
    atomic_text(out_dir / "estado.csv", "\n".join(lines) + "\n")
    atomic_text(out_dir / "resumen.txt", render_summary(result))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=DB)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--prereg", type=Path, default=PREREG)
    parser.add_argument("--seal", type=Path, default=SEAL)
    args = parser.parse_args()
    prereg, seal_warnings = load_prereg(args.prereg, args.seal)
    con = connect_ro(args.db)
    try:
        con.execute("BEGIN")
        result = analyse(con, prereg, seal_warnings, load_tick())
        con.rollback()
    finally:
        con.close()
    write_outputs(result, args.out)
    print(render_summary(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
