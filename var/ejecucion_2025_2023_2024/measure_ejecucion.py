"""Estudio de ejecución sobre señales ya selladas: next_open, límite señal, límite +1 tick.

Read-only sobre las mediciones selladas, el CSV y el 8765.
Escribe solo en `var/ejecucion_2025_2023_2024/`.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
for _path in (ROOT, ROOT / "reports" / "backtest"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from server.market.csv_data import CsvDataset, REQUIRED_SYMBOLS  # noqa: E402

DATA_2025 = ROOT / "data/bars.csv"
DATA_OLD = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2024.csv"
TRADES_2025 = ROOT / "var/extension_2025/trades_2025_f520.csv"
RESULT_2025 = ROOT / "var/extension_2025/medicion_2025_f520.json"
TRADES_OLD = ROOT / "var/extension_2023_2024/trades_2023_2024_repo.csv"
RESULT_OLD = ROOT / "var/extension_2023_2024/medicion_2023_2024_repo.json"
LIVE = ROOT / "profiles/live_8765/config.json"
PRE = OUT / "PREREGISTRO_EJECUCION_V3_QTY_SELLADO.md"
PRE_HASH = OUT / "PREREGISTRO_EJECUCION_V3_QTY_SELLADO.md.sha256"
SIGNAL_2025 = OUT / "signal_times_2025.csv"
SIGNAL_OLD = OUT / "signal_times_2023_2024.csv"
RESULTS = OUT / "medicion_ejecucion.json"
TRADES = OUT / "trades_ejecucion.csv"
REPORT = OUT / "REPORTE_EJECUCION.md"
SHA_FILE = OUT / "SHA256SUMS_EJECUCION.txt"

SHA = {
    DATA_2025: "1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a",
    DATA_OLD: "8a3c1395d7fc04541ed788b94e595c50aa78d6bdaa0c10fba34894ab46452aa0",
    TRADES_2025: "150586a65b67360e55c9990b91ad6e0854b4fe14652a3d69260f778873761493",
    RESULT_2025: "acb4e4d275240b8619568e9d46bca962ed5c9e1ac18fde6b92addf193efc756e",
    TRADES_OLD: "c68a3ac54b88b25bc212fae2b66021309e1b0e90ba77e5ef6b8e19199e61ba2b",
    RESULT_OLD: "2d322ad65ece634c2c3d275c6f344ea3d0bdacf99df44995706600b884464b66",
    LIVE: "f520edebd61680e4d997b752ca10425b64bb103b74800ae104048d92e1ff2421",
}
TICK = 0.25
COMMISSION = 0.94
SLIP = 0.50  # 1 tick por lado: 0,25 entrada + 0,25 salida
POINT_VALUE = 2.0
ARMS = ("next_open", "limit_signal", "limit_signal_plus_tick")
ARM_LABEL = {
    "next_open": "Open de la vela siguiente",
    "limit_signal": "Límite al precio de señal",
    "limit_signal_plus_tick": "Límite a señal + 1 tick",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_prereg() -> dict[str, Any]:
    line = PRE_HASH.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    rel = rel.strip().lstrip("*")
    if Path(rel).name != PRE.name:
        raise RuntimeError(f"sidecar apunta a {rel}")
    actual = sha256(PRE)
    if actual != digest:
        raise RuntimeError("preregistro alterado")
    return {"path": PRE.relative_to(ROOT).as_posix(), "sha256": actual}


def load_bars(path: Path, *, adjusted: bool) -> dict[int, tuple[float, float, float, float]]:
    ds = CsvDataset.load(
        path,
        REQUIRED_SYMBOLS,
        series_mode="adjusted" if adjusted else "raw",
        exclude_roll_sessions=True,
        allow_holdout=False,
    )
    return {
        int(tick["MNQ"].ts): (
            float(tick["MNQ"].open),
            float(tick["MNQ"].high),
            float(tick["MNQ"].low),
            float(tick["MNQ"].close),
        )
        for tick in ds.bars
    }


def load_signal_times() -> dict[str, int]:
    out: dict[str, int] = {}
    for path in (SIGNAL_2025, SIGNAL_OLD):
        if not path.exists():
            raise RuntimeError(f"falta {path}")
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                sid = str(row["signal_id"])
                ts = int(float(row["trigger_ts"]))
                if not ts:
                    raise RuntimeError(f"señal sin trigger: {sid}")
                out[sid] = ts
    return out


def read_rows(path: Path, *, old: bool) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            if old:
                if raw.get("variant") != "live_new" or raw.get("group") != "fillable":
                    continue
                if raw.get("year") not in ("2023", "2024"):
                    continue
            row = {
                "signal_id": raw["signal_id"],
                "direction": raw["direction"],
                "qty": int(float(raw["qty"])),
                "entry_ts": int(float(raw["entry_ts"])),
                "exit_ts": int(float(raw["exit_ts"])),
                "signal_entry": float(raw["signal_entry"]),
                "raw_exit": float(raw["raw_exit"]),
                "raw_entry": float(raw["raw_entry"]),
                "pnl_1x": float(raw["pnl_1x"]),
                "group": raw.get("group", "fillable"),
                "signal_ts": 0,
            }
            rows.append(row)
    return rows


def panel_ids() -> set[str]:
    payload = json.loads(RESULT_2025.read_text(encoding="utf-8"))
    return {str(m["signal_id"]) for m in payload["panel_comparison"]["matches"]}


def fill_limit(
    bars: dict[int, tuple[float, float, float, float]],
    row: dict[str, Any],
    limit: float,
) -> tuple[int, float] | None:
    """Primer llenado en las 5 barras desde signal_ts+60, o None."""
    sign = 1 if row["direction"] == "long" else -1
    signal_ts = int(row["signal_ts"])
    exit_ts = int(row["exit_ts"])
    if not signal_ts:
        raise RuntimeError(f"sin signal_ts: {row['signal_id']}")
    for idx in range(5):
        ts = signal_ts + 60 + idx * 60
        if ts >= exit_ts:
            return None
        bar = bars.get(ts)
        if bar is None:
            continue
        o, h, l, _ = bar
        if sign == 1:
            if o <= limit:
                return ts, o
            if l <= limit:
                return ts, limit
        else:
            if o >= limit:
                return ts, o
            if h >= limit:
                return ts, limit
    return None


def compute_pnl(row: dict[str, Any], entry_eff: float, qty: int) -> float:
    sign = 1 if row["direction"] == "long" else -1
    out = (float(row["raw_exit"]) - entry_eff) * POINT_VALUE * qty * sign
    return round(out - COMMISSION * 2 * qty, 2)


def arm_rows(
    cohort: list[dict[str, Any]],
    bars: dict[int, tuple[float, float, float, float]],
    arm: str,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in cohort:
        sign = 1 if row["direction"] == "long" else -1
        if arm == "next_open":
            fill_base = float(row["raw_entry"])
            entry_eff = round(fill_base + sign * SLIP, 4)
            fill_ts = int(row["entry_ts"])
            qty = int(row["qty"])
            filled = True
        else:
            limit = float(row["signal_entry"]) + (sign * TICK if arm == "limit_signal_plus_tick" else 0.0)
            hit = fill_limit(bars, row, limit)
            if hit is None:
                out.append(
                    {
                        "signal_id": row["signal_id"],
                        "arm": arm,
                        "direction": row["direction"],
                        "qty": 0,
                        "signal_entry": row["signal_entry"],
                        "limit": limit,
                        "filled": False,
                        "fill_ts": None,
                        "fill_base": None,
                        "entry_eff": None,
                        "pnl": 0.0,
                    }
                )
                continue
            fill_ts, fill_base = hit
            entry_eff = round(fill_base + sign * SLIP, 4)
            qty = int(row["qty"])
            filled = True
        pnl = compute_pnl(row, entry_eff, qty)
        out.append(
            {
                "signal_id": row["signal_id"],
                "arm": arm,
                "direction": row["direction"],
                "qty": qty,
                "signal_entry": row["signal_entry"],
                "limit": None if arm == "next_open" else limit,
                "filled": filled,
                "fill_ts": fill_ts,
                "fill_base": fill_base,
                "entry_eff": entry_eff,
                "pnl": pnl,
            }
        )
    return out


def metrics(rows: list[dict[str, Any]], baseline: float | None = None) -> dict[str, Any]:
    filled = [r for r in rows if r["filled"]]
    pnls = [float(r["pnl"]) for r in filled]
    gp = round(sum(p for p in pnls if p > 0), 2)
    gl = round(-sum(p for p in pnls if p < 0), 2)
    pf = round(gp / gl, 4) if gl > 0 else None
    net = round(sum(p for p in pnls), 2)
    return {
        "signals": len(rows),
        "filled": len(filled),
        "fill_rate": round(len(filled) / len(rows) * 100, 2) if rows else None,
        "wins": sum(1 for p in pnls if p > 0),
        "losses": sum(1 for p in pnls if p < 0),
        "net": net,
        "profit_factor": pf,
        "gross_profit": gp,
        "gross_loss": gl,
        "avg_fill": round(sum(float(r["fill_base"]) for r in filled) / len(filled), 4) if filled else None,
        "avg_entry": round(sum(float(r["entry_eff"]) for r in filled) / len(filled), 4) if filled else None,
        "delta_vs_baseline": round(net - baseline, 2) if baseline is not None else None,
    }


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):,.{digits}f}"


def build_report(payload: dict[str, Any]) -> str:
    panel = payload["cohorts"]["2025_panel"]
    lines = [
        "# Estudio de ejecución — f520 sobre señales selladas",
        "",
        f"**Generado:** {payload['generated_at']}  ",
        f"**Preregistro:** `{payload['prereg']['path']}` (`{payload['prereg']['sha256']}`)  ",
        "**Regla:** mismas señales, mismo qty, stop, target y salida; solo cambia la entrada. "
        "Límite válido 5 barras desde `signal_ts+60`; sin toque no hay operación.",
        "",
        f"## 1. 2025 panel ({panel['arms']['next_open']['signals']} señales; hueco 3.932,32 USD)",
        "",
        "| Brazo | Señales | Llenadas | Llenado % | Neto | PF | vs next_open | Recupera |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    base = panel["arms"]["next_open"]["net"]
    gap = panel["panel_net"] - base
    for arm in ARMS:
        m = panel["arms"][arm]
        rec = m["net"] - base
        pct = rec / gap * 100 if gap else None
        lines.append(
            f"| {ARM_LABEL[arm]} | {m['signals']} | {m['filled']} | {fmt(m['fill_rate'])} | "
            f"{fmt(m['net'])} | {fmt(m['profit_factor'])} | {fmt(rec)} | {fmt(pct)} % |"
        )
    lines += [""]
    for arm in ARMS:
        m = panel["arms"][arm]
        lines.append(
            f"- Precio medio {ARM_LABEL[arm]}: fill {fmt(m['avg_fill'], 4)}; "
            f"entrada efectiva (0,50 en la dirección de cada operación) {fmt(m['avg_entry'], 4)}."
        )
    lines += [
        "",
        f"- Panel neto (entrada +1 tick, sin deslizamiento): **{fmt(panel['panel_net'])} USD**.",
        f"- `next_open` medido: **{fmt(base)} USD**.",
        f"- Hueco a recuperar: **{fmt(gap)} USD**.",
        f"- Mejor límite: **{panel['best_arm']}**, recupera **{fmt(panel['recovery_usd'])} USD** "
        f"({fmt(panel['recovery_pct'])} %) y llena **{fmt(panel['best_fill_rate'])} %**.",
        f"- Lectura preregistrada: **{panel['verdict']}**.",
        "",
        "## 2. 2025 completo (52 auditadas)",
        "",
        "| Brazo | Señales | Llenadas | Llenado % | Neto | PF | vs next_open |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    full = payload["cohorts"]["2025_full"]
    b2 = full["arms"]["next_open"]["net"]
    for arm in ARMS:
        m = full["arms"][arm]
        lines.append(
            f"| {ARM_LABEL[arm]} | {m['signals']} | {m['filled']} | {fmt(m['fill_rate'])} | "
            f"{fmt(m['net'])} | {fmt(m['profit_factor'])} | {fmt(m['net'] - b2)} |"
        )
    lines += [
        "",
        "- Precio medio de entrada efectiva: "
        + "; ".join(f"{ARM_LABEL[a]} {fmt(full['arms'][a]['avg_entry'], 4)}" for a in ARMS)
        + ".",
        "",
        "## 3. 2023-2024 (176 auditadas)",
        "",
        "| Brazo | Señales | Llenadas | Llenado % | Neto | PF | vs next_open |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    old = payload["cohorts"]["2023_2024"]
    b3 = old["arms"]["next_open"]["net"]
    for arm in ARMS:
        m = old["arms"][arm]
        lines.append(
            f"| {ARM_LABEL[arm]} | {m['signals']} | {m['filled']} | {fmt(m['fill_rate'])} | "
            f"{fmt(m['net'])} | {fmt(m['profit_factor'])} | {fmt(m['net'] - b3)} |"
        )
    lines += [
        "",
        "- Precio medio de entrada efectiva: "
        + "; ".join(f"{ARM_LABEL[a]} {fmt(old['arms'][a]['avg_entry'], 4)}" for a in ARMS)
        + ".",
        "",
        "## 4. Cierre de la línea ORB",
        "",
        "- `original`: PF 1,14 (sellado 2023-2024).",
        "- `f520` combinado 2023-2025: PF 0,9876.",
        "- `f520` 2025 aislado: PF 1,0971, pero concentrado en una semana (la mejor semana = 130,8 % del neto).",
        "- Este estudio: en las 39 señales del panel, el mejor límite es "
        f"**{panel['best_arm']}**, llena **{fmt(panel['arms'][panel['best_arm']]['filled'])}/{panel['arms'][panel['best_arm']]['signals']}** "
        f"({fmt(panel['best_fill_rate'])} %), deja **{fmt(panel['arms'][panel['best_arm']]['net'])} USD** y "
        f"recupera **{fmt(panel['recovery_usd'])} USD** ({fmt(panel['recovery_pct'])} %) del hueco de "
        f"**{fmt(panel['gap'])} USD**. Veredicto con qty sellado: **{panel['verdict']}**. "
        f"El 2025 completo deja {fmt(full['arms']['limit_signal']['net'])} USD con límite "
        f"frente a {fmt(full['arms']['next_open']['net'])} USD del open; 2023-2024 deja "
        f"{fmt(old['arms']['limit_signal']['net'])} USD frente a "
        f"{fmt(old['arms']['next_open']['net'])} USD. "
        "Sensibilidad solo informativa: con qty planificado (v2, otro sizing) el límite "
        "daba 8.868,28 USD y 83,33 % en las 39, pero -1.493,22 USD en el 2025 completo. "
        "Ese 83,33 % no es un efecto de entrada y no cambia el veredicto. "
        "No se proponen variantes nuevas de parámetros.",
        "",
        "## 5. Límites",
        "",
        "Backtest retrospectivo, sin tick data, sin H1, sin LIVE, sin cambios de config. "
        "El qty sellado se mantiene idéntico en los tres brazos; no se reajusta el sizing. "
        "La salida sellada se conserva; no se re-simulan stops/targets. El 83,33 % de la v2 "
        "incluía qty planificado y se cita solo como sensibilidad. En 2023-2024 el `trigger_ts` "
        "viene de la reejecución de la misma configuración sellada; no se reconstruyó con un segundo motor.",
        "",
        "## 6. Reproducir",
        "",
        "```bash",
        "python var/ejecucion_2025_2023_2024/measure_ejecucion.py",
        "python var/ejecucion_2025_2023_2024/verify_ejecucion.py",
        "python -m pytest tests/test_ejecucion_2025_2023_2024.py -q",
        "```",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    started = time.perf_counter()
    prereg = check_prereg()
    for path, expected in SHA.items():
        actual = sha256(path)
        if actual != expected:
            raise RuntimeError(f"{path} {actual} != {expected}")

    bars_2025 = load_bars(DATA_2025, adjusted=True)
    bars_old = load_bars(DATA_OLD, adjusted=False)
    rows_2025 = read_rows(TRADES_2025, old=False)
    rows_old = read_rows(TRADES_OLD, old=True)
    signals = load_signal_times()
    for row in rows_2025 + rows_old:
        signal_ts = signals.get(row["signal_id"])
        if not signal_ts:
            raise RuntimeError(f"sin tiempo de señal: {row['signal_id']}")
        row["signal_ts"] = signal_ts
    ids = panel_ids()
    cohort_2025_panel = [r for r in rows_2025 if r["signal_id"] in ids]
    cohort_2025_full = [r for r in rows_2025 if r["group"] == "fillable"]
    if len(cohort_2025_panel) != 39 or len(cohort_2025_full) != 52 or len(rows_old) != 176:
        raise RuntimeError(
            f"cohortes {len(cohort_2025_panel)}/{len(cohort_2025_full)}/{len(rows_old)} != 39/52/176"
        )

    panel_db = ROOT / "backups/reset_20261212_215642/yedbot.db"
    conn = sqlite3.connect(f"file:{panel_db}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    panel_rows = [dict(r) for r in conn.execute("select * from trades order by entry_ts, id")][:39]
    panel_triggers = {}
    for raw in panel_rows:
        meta = json.loads(raw.get("meta") or "{}")
        panel_triggers[str(meta.get("signal_id"))] = int(meta.get("trigger_ts") or 0)
    for row in cohort_2025_panel:
        if signals[row["signal_id"]] != panel_triggers.get(row["signal_id"]):
            raise RuntimeError(f"trigger no coincide con panel: {row['signal_id']}")

    result_2025 = json.loads(RESULT_2025.read_text(encoding="utf-8"))
    panel_net = float(result_2025["panel_comparison"]["panel_pnl_net_signal"])
    base_panel = round(sum(r["pnl_1x"] for r in cohort_2025_panel), 2)
    if abs(base_panel - result_2025["panel_comparison"]["measure_pnl_matched"]) > 0.02:
        raise RuntimeError(f"base panel {base_panel} != medición sellada")
    base_full = float(result_2025["periods"]["2025"]["audited"]["1x"]["net"])
    base_old = -2169.18

    cohorts: dict[str, Any] = {}
    all_trade_rows: list[dict[str, Any]] = []
    for name, cohort, bars, baseline in (
        ("2025_panel", cohort_2025_panel, bars_2025, base_panel),
        ("2025_full", cohort_2025_full, bars_2025, base_full),
        ("2023_2024", rows_old, bars_old, base_old),
    ):
        arms: dict[str, Any] = {}
        for arm in ARMS:
            detailed = arm_rows(cohort, bars, arm)
            if arm == "next_open":
                for row, det in zip(cohort, detailed):
                    if abs(det["pnl"] - row["pnl_1x"]) > 0.02:
                        raise RuntimeError(
                            f"{name} {row['signal_id']} next_open {det['pnl']} != {row['pnl_1x']}"
                        )
            arms[arm] = metrics(detailed, baseline)
            for det in detailed:
                all_trade_rows.append({"cohort": name, **det})
        cohorts[name] = {"arms": arms}
        print(f"{name}: " + ", ".join(f"{a}={arms[a]['filled']}/{arms[a]['signals']}" for a in ARMS), flush=True)

    panel = cohorts["2025_panel"]
    panel["panel_net"] = panel_net
    gap = panel_net - panel["arms"]["next_open"]["net"]
    best_arm = max(("limit_signal", "limit_signal_plus_tick"), key=lambda a: panel["arms"][a]["net"])
    recovery = panel["arms"][best_arm]["net"] - panel["arms"]["next_open"]["net"]
    recovery_pct = recovery / gap * 100 if gap else None
    best_fill = panel["arms"][best_arm]["fill_rate"]
    recoverable = bool(recovery_pct is not None and recovery_pct >= 50 and best_fill >= 50)
    panel["best_arm"] = best_arm
    panel["recovery_usd"] = round(recovery, 2)
    panel["recovery_pct"] = round(recovery_pct, 2) if recovery_pct is not None else None
    panel["best_fill_rate"] = best_fill
    panel["verdict"] = (
        "se recupera" if recoverable else "no se recupera"
    )
    panel["recoverable"] = recoverable
    panel["base_panel"] = base_panel
    panel["gap"] = round(gap, 2)

    payload: dict[str, Any] = {
        "schema": "ejecucion-senales-selladas-v3",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "prereg": prereg,
        "inputs": {
            "data_2025": {"path": DATA_2025.relative_to(ROOT).as_posix(), "sha256": SHA[DATA_2025]},
            "data_old": {"path": DATA_OLD.relative_to(ROOT).as_posix(), "sha256": SHA[DATA_OLD]},
            "trades_2025": {"path": TRADES_2025.relative_to(ROOT).as_posix(), "sha256": SHA[TRADES_2025]},
            "trades_old": {"path": TRADES_OLD.relative_to(ROOT).as_posix(), "sha256": SHA[TRADES_OLD]},
            "signal_times_2025": {"path": SIGNAL_2025.relative_to(ROOT).as_posix(), "sha256": sha256(SIGNAL_2025)},
            "signal_times_old": {"path": SIGNAL_OLD.relative_to(ROOT).as_posix(), "sha256": sha256(SIGNAL_OLD)},
            "script": {"path": Path(__file__).resolve().relative_to(ROOT).as_posix(), "sha256": sha256(Path(__file__).resolve())},
        },
        "rules": {
            "tick": TICK,
            "commission_per_contract_side": COMMISSION,
            "slippage_ticks": 1,
            "limit_window_bars": 5,
            "window_start": "signal_ts + 60",
            "signal_bar": "trigger_ts (meta real de la señal)",
            "same_stop_target_exit": True,
            "qty_rule": "qty sellado, idéntico en los tres brazos",
            "no_lookahead": True,
            "panel_net": panel_net,
            "gap": round(gap, 2),
        },
        "cohorts": cohorts,
        "trades": all_trade_rows,
    }
    payload["report_text"] = build_report(payload)
    RESULTS.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    fieldnames = [
        "cohort", "arm", "signal_id", "direction", "qty", "signal_entry", "limit",
        "filled", "fill_ts", "fill_base", "entry_eff", "pnl",
    ]
    with TRADES.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(all_trade_rows)
    REPORT.write_text(payload["report_text"], encoding="utf-8")
    with SHA_FILE.open("w", encoding="utf-8", newline="\n") as handle:
        for path in (PRE, PRE_HASH, DATA_2025, DATA_OLD, TRADES_2025, RESULT_2025, TRADES_OLD, RESULT_OLD, LIVE, Path(__file__).resolve(), RESULTS, TRADES, REPORT):
            handle.write(f"{sha256(path)} *{path.relative_to(ROOT).as_posix()}\n")

    print("\nRESUMEN 2025 PANEL")
    for arm in ARMS:
        m = panel["arms"][arm]
        print(f"{arm}: {m['filled']}/{m['signals']} ({m['fill_rate']}%) neto={m['net']} PF={m['profit_factor']}")
    print(f"hueco={gap:.2f} recupera={recovery:.2f} ({recovery_pct:.2f}%) mejor={best_arm} fill={best_fill}%")
    print(panel["verdict"])
    print(f"JSON: {RESULTS}")
    print(f"CSV: {TRADES}")
    print(f"MD: {REPORT}")
    print(f"tiempo: {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
