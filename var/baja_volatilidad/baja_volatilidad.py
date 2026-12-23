"""Baja volatilidad: hipótesis derivada de MNQ y validación NQ/MES.

Umbral congelado: 0,0365940473251325 (mediana MNQ del estudio previo).
Variante: vol_60m < umbral. No se combina con la hora, no se ajusta por
instrumento y no se prueba otra rejilla.

Uso:
    python var/baja_volatilidad/baja_volatilidad.py
"""

from __future__ import annotations

import bisect
import csv
import hashlib
import json
import statistics
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
PRE = OUT / "PREREGISTRO_BAJA_VOLATILIDAD_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_BAJA_VOLATILIDAD_20261213.md.sha256"
REPORT = ROOT / "reports/backtest/BAJA_VOLATILIDAD_20261213.md"
FEATURES = OUT / "features.csv"
RESULTS = OUT / "resultados.json"
VARIANT = OUT / "trades_variante.csv"
BARS_USED = OUT / "bars_features.csv"
SANITY = OUT / "sanity.json"
SHA_FILE = OUT / "SHA256SUMS_BAJA_VOLATILIDAD.txt"
VERIFY = OUT / "verify_baja_volatilidad.py"
TEST = ROOT / "tests/test_baja_volatilidad_20261213.py"
CHECK_RESULTS = OUT / "check_results.txt"

EXPECTED_PRE = "f37de2c36533fa10ef1a13f72c5769b361ac5401aa62cd58923077fb623563d2"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
THRESHOLD = 0.0365940473251325
FILTER_HOURS = frozenset({13, 14, 15})
END = date(2026, 6, 30)
ET = ZoneInfo("America/New_York")
MIN_BARS = 30
YEARS = (2023, 2024, 2025, 2026)

SPECS: dict[str, dict[str, Any]] = {
    "MNQ": {"data": "MNQ", "trades": ROOT / "var/mes_micro/trades_MNQ.csv",
            "sha": "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"},
    "NQ": {"data": "NQ", "trades": ROOT / "var/mes_micro/trades_NQ.csv",
           "sha": "7d9773afa4364b2f07922e3e7a1ff9e7d983bbe0bb5a6897bb69001547bb4da6"},
    "MES": {"data": "ES", "trades": ROOT / "var/mes_micro/trades_MES.csv",
            "sha": "320bc3aa3a006a579ae58bf8fd8d6b7670cd1ca3e9aa0ddef6631386a998b0d1"},
}
ORDER = ("MNQ", "NQ", "MES")


@dataclass(frozen=True)
class Bar:
    ts: int
    dt: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_prereg() -> dict[str, Any]:
    line = PRE_HASH.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    if Path(rel.strip().lstrip("*")).name != PRE.name:
        raise RuntimeError(f"sidecar apunta a {rel}")
    actual = sha(PRE)
    if actual != digest or actual != EXPECTED_PRE:
        raise RuntimeError(f"pre-registro alterado: {actual}")
    return {"path": PRE.relative_to(ROOT).as_posix(), "sha256": actual}


def check_inputs() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, (path, expected) in {
        "data": (DATA, EXPECTED_DATA), "config": (LIVE, EXPECTED_CONFIG),
        **{f"trades_{name}": (spec["trades"], spec["sha"]) for name, spec in SPECS.items()},
    }.items():
        actual = sha(path)
        if actual != expected:
            raise RuntimeError(f"{key} {actual} != {expected}")
        out[key] = {"path": path.relative_to(ROOT).as_posix(), "sha256": actual}
    return out


def load_bars() -> tuple[dict[str, list[Bar]], dict[str, dict[date, list[Bar]]]]:
    bars: dict[str, list[Bar]] = defaultdict(list)
    with DATA.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            sym = raw["symbol"]
            if sym not in {"MNQ", "NQ", "ES"}:
                continue
            dt = datetime.fromisoformat(raw["timestamp"])
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=ET)
            dt = dt.astimezone(ET)
            bars[sym].append(Bar(int(dt.timestamp()), dt, float(raw["open"]), float(raw["high"]),
                                 float(raw["low"]), float(raw["close"]), float(raw["volume"])))
    by_day: dict[str, dict[date, list[Bar]]] = {}
    for sym, rows in bars.items():
        rows.sort(key=lambda b: b.ts)
        day_map: dict[date, list[Bar]] = defaultdict(list)
        for b in rows:
            day_map[b.dt.date()].append(b)
        by_day[sym] = day_map
    return bars, by_day


def load_trades(name: str) -> list[dict[str, Any]]:
    path = SPECS[name]["trades"]
    rows: list[dict[str, Any]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            if raw["instrument"] != name:
                continue
            entry_ts = int(float(raw["entry_ts"]))
            exit_ts = int(float(raw["exit_ts"]))
            entry = datetime.fromtimestamp(entry_ts, ET)
            exit_dt = datetime.fromtimestamp(exit_ts, ET)
            net = float(raw["net"])
            risk = float(raw["risk_amount"])
            hour = int(float(raw["signal_hour"]))
            rows.append({
                "instrument": name, "signal_id": raw["signal_id"],
                "session": entry.date().isoformat(), "year": int(float(raw["year"])),
                "signal_hour": hour, "entry_hour": entry.hour,
                "entry_ts": entry_ts, "exit_ts": exit_ts, "entry_dt": entry, "exit_dt": exit_dt,
                "duration_min": float(raw["duration_sec"]) / 60.0, "qty": int(float(raw["qty"])),
                "gross": float(raw["gross"]), "slip": float(raw["slip"]), "fees": float(raw["fees"]),
                "net": net, "risk": risk, "r": net / risk if risk else 0.0,
                "filtered": hour in FILTER_HOURS,
            })
    expected = {"MNQ": 297, "NQ": 23, "MES": 433}[name]
    if len(rows) != expected:
        raise RuntimeError(f"{name}: {len(rows)} trades != {expected}")
    if max(r["entry_dt"].date() for r in rows) > END:
        raise RuntimeError(f"{name}: entrada posterior a 2026-06-30")
    return sorted(rows, key=lambda r: r["entry_ts"])


def enrich(rows: list[dict[str, Any]], bars: list[Bar]) -> list[dict[str, Any]]:
    ts = [b.ts for b in bars]
    for r in rows:
        day = r["entry_dt"].date()
        lo = bisect.bisect_left(ts, r["entry_ts"] - 3600)
        hi = bisect.bisect_left(ts, r["entry_ts"])
        prev = [b for b in bars[lo:hi] if b.dt.date() == day]
        r["prev_bars"] = len(prev)
        if len(prev) >= MIN_BARS:
            closes = [b.close for b in prev]
            rets = [closes[i] / closes[i - 1] - 1.0 for i in range(1, len(closes)) if closes[i - 1] != 0]
            r["vol_60m"] = statistics.pstdev(rets) * 100.0 if len(rets) >= MIN_BARS - 1 else None
        else:
            r["vol_60m"] = None
        r["in_variant"] = r["vol_60m"] is not None and r["vol_60m"] < THRESHOLD
    return rows


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"ops": 0, "wins": 0, "net": 0.0, "net_r": 0.0, "pf_r": None, "pf_usd": None,
                "dd_r": 0.0, "avg_r": 0.0}
    nets = [r["net"] for r in rows]
    rs = [r["r"] for r in rows]
    gp_r = sum(v for v in rs if v > 0)
    gl_r = -sum(v for v in rs if v < 0)
    gp = sum(v for v in nets if v > 0)
    gl = -sum(v for v in nets if v < 0)
    cum = peak = dd = 0.0
    for r in sorted(rows, key=lambda x: (x["exit_ts"], x["entry_ts"], x["signal_id"])):
        cum += r["r"]
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {"ops": len(rows), "wins": sum(1 for v in nets if v > 0),
            "net": round(sum(nets), 2), "net_r": round(sum(rs), 4),
            "pf_r": round(gp_r / gl_r, 4) if gl_r else None,
            "pf_usd": round(gp / gl, 4) if gl else None,
            "dd_r": round(dd, 4), "avg_r": round(statistics.fmean(rs), 4)}


def by_year(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {str(y): metrics([r for r in rows if int(r["year"]) == y]) for y in YEARS}


def terciles(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    usable = [r for r in rows if r.get("vol_60m") is not None]
    usable.sort(key=lambda r: (r["vol_60m"], r["signal_id"]))
    n = len(usable)
    if n == 0:
        return []
    k = n // 3
    if k == 0:
        return [{"label": "único", "rows": usable}]
    chunks = [usable[:k], usable[k:2 * k], usable[2 * k:]]
    return [{"label": label, "rows": chunk} for label, chunk in zip(("bajo", "medio", "alto"), chunks) if chunk]


def direction(low_pf: float | None, high_pf: float | None) -> str:
    if low_pf is None or high_pf is None:
        return "n/d"
    if low_pf > high_pf:
        return "low_better"
    if high_pf > low_pf:
        return "high_better"
    return "flat"


def final_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for label, positive in (("Ganadoras", True), ("Perdedoras", False)):
        part = [r for r in rows if (r["net"] > 0) == positive]
        part.sort(key=lambda r: (int(r["entry_hour"]) * 60 + int(r["entry_dt"].minute),
                                int(r["entry_ts"]), str(r["signal_id"])))
        for r in part:
            risk = r["risk"]
            out.append({
                "block": label, "instrument": "MNQ", "entry": f"{r['entry_dt'].hour:02d}:{r['entry_dt'].minute:02d}",
                "exit": f"{r['exit_dt'].hour:02d}:{r['exit_dt'].minute:02d}",
                "duration": r["duration_min"], "qty": r["qty"], "gross": r["gross"],
                "gross_r": r["gross"] / risk if risk else 0.0, "slip": r["slip"],
                "fees": r["fees"], "net": r["net"], "net_r": r["net"] / risk if risk else 0.0,
            })
    return out


def write_features(rows: list[dict[str, Any]]) -> None:
    fields = ["instrument", "signal_id", "session", "year", "signal_hour", "entry_hour", "entry_ts",
              "exit_ts", "qty", "gross", "slip", "fees", "net", "risk_amount", "r",
              "prev_bars", "vol_60m", "in_variant"]
    with FEATURES.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow({"instrument": r["instrument"], "signal_id": r["signal_id"],
                             "session": r["session"], "year": r["year"], "signal_hour": r["signal_hour"],
                             "entry_hour": r["entry_hour"], "entry_ts": r["entry_ts"], "exit_ts": r["exit_ts"],
                             "qty": r["qty"], "gross": r["gross"], "slip": r["slip"], "fees": r["fees"],
                             "net": r["net"], "risk_amount": r["risk"], "r": r["r"],
                             "prev_bars": r["prev_bars"], "vol_60m": r["vol_60m"],
                             "in_variant": str(r["in_variant"]).lower()})


def write_bars(all_rows: dict[str, list[dict[str, Any]]], bars: dict[str, list[Bar]], by_day: dict[str, dict[date, list[Bar]]]) -> None:
    needed: set[tuple[str, int]] = set()
    for name, rows in all_rows.items():
        for r in rows:
            for b in by_day[SPECS[name]["data"]].get(r["entry_dt"].date(), []):
                if r["entry_ts"] - 3600 <= b.ts < r["entry_ts"]:
                    needed.add((name, b.ts))
    with BARS_USED.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["symbol", "ts", "timestamp_et", "open", "high", "low", "close", "volume"])
        writer.writeheader()
        for name in ORDER:
            for b in bars[SPECS[name]["data"]]:
                if (name, b.ts) in needed:
                    writer.writerow({"symbol": name, "ts": b.ts, "timestamp_et": b.dt.isoformat(),
                                     "open": b.open, "high": b.high, "low": b.low, "close": b.close, "volume": b.volume})


def write_variant(rows: list[dict[str, Any]]) -> None:
    fields = ["block", "instrument", "entry", "exit", "duration", "qty", "gross", "gross_r", "slip", "fees", "net", "net_r"]
    with VARIANT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fmt(value: Any, decimals: int = 4) -> str:
    if value is None:
        return "n/d"
    if isinstance(value, bool):
        return "sí" if value else "no"
    if isinstance(value, int):
        return str(value)
    return f"{float(value):.{decimals}f}".replace(".", ",")


def pf_text(value: float | None) -> str:
    return "n/d" if value is None else fmt(value)


def render_report(payload: dict[str, Any]) -> str:
    p = payload
    m = p["mnq"]
    nq, mes = p["validation"]["NQ"], p["validation"]["MES"]
    obs = CHECK_RESULTS.read_text(encoding="utf-8").strip() if CHECK_RESULTS.exists() else "pendiente de ejecución"
    lines = [
        "# Baja volatilidad: MNQ y validación NQ/MES",
        "",
        f"**Fecha:** 2026-12-13. **Pre-registro:** `{p['prereg']['path']}` · `{p['prereg']['sha256']}`.  ",
        f"**Datos:** `{p['inputs']['data']['path']}` · `{p['inputs']['data']['sha256']}`.  ",
        f"**Trades MNQ:** `{p['inputs']['trades_MNQ']['path']}` · `{p['inputs']['trades_MNQ']['sha256']}`.  ",
        f"**Trades NQ:** `{p['inputs']['trades_NQ']['path']}` · `{p['inputs']['trades_NQ']['sha256']}`.  ",
        f"**Trades MES:** `{p['inputs']['trades_MES']['path']}` · `{p['inputs']['trades_MES']['sha256']}`.  ",
        f"**Umbral congelado:** `vol_60m < {THRESHOLD}`; una sola dirección y ninguna rejilla.  ",
        "",
        "## 0. Honestidad",
        "",
        "1. **La dirección baja volatilidad sale de la misma muestra MNQ; no cuenta como validación.**  ",
        "2. **Se admite como dirección de trabajo solo porque el gradiente previo fue monótono en tres tramos iguales**, no porque ganara un punto concreto.  ",
        "3. Esta es la **prueba 2** de la familia volatilidad. La prueba 1 (`vol_60m > mediana`) falló.  ",
        "",
        "## 1. MNQ: variante de baja volatilidad",
        "",
        f"**Umbral:** `vol_60m < {THRESHOLD}`. No se combina con la hora.  ",
        "",
        "| Brazo | Ops | Ganadoras | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, x in (("Baseline 297", m["baseline"]), ("Hora 13-15 (69)", m["hour_filter"]), ("Variante baja vol", m["variant"])):
        lines.append(f"| {label} | {x['ops']} | {x['wins']} | {pf_text(x['pf_r'])} | {pf_text(x['pf_usd'])} | {fmt(x['net'], 2)} | {fmt(x['net_r'])} | {fmt(x['dd_r'])} | {fmt(x['avg_r'])} |")
    lines += [
        "",
        f"**Supera baseline 0,9693:** **{fmt(m['beats_baseline'])}**. **Supera hora 1,3816:** **{fmt(m['beats_hour'])}**.  ",
        "",
        "## 2. MNQ por año",
        "",
        "| Año | Ops | Ganadoras | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for year in YEARS:
        x = m["by_year"][str(year)]
        lines.append(f"| {year} | {x['ops']} | {x['wins']} | {pf_text(x['pf_r'])} | {pf_text(x['pf_usd'])} | {fmt(x['net'], 2)} | {fmt(x['net_r'])} | {fmt(x['dd_r'])} | {fmt(x['avg_r'])} |")
    lines += [
        "",
        "Dos de cuatro años pierden (2024 y 2026) y 2026 solo tiene 9 operaciones; no hay consistencia anual.  ",
        "",
        "## 3. Validación NQ y MES: mismo umbral, sin ajustar",
        "",
        "| Instrumento | Brazo | Ops | Ganadoras | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, x in (("NQ", nq), ("MES", mes)):
        for label, arm in (("Baseline", x["baseline"]), ("Variante baja vol", x["variant"])):
            lines.append(f"| {name} | {label} | {arm['ops']} | {arm['wins']} | {pf_text(arm['pf_r'])} | {pf_text(arm['pf_usd'])} | {fmt(arm['net'], 2)} | {fmt(arm['net_r'])} | {fmt(arm['dd_r'])} | {fmt(arm['avg_r'])} |")
    lines += [
        "",
        "Terciles de volatilidad del propio instrumento (no se usa su mediana para el umbral):",
        "",
        "| Instrumento | Tramo | Ops | PF neto R | Neto R | R medio |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for name, x in (("NQ", nq), ("MES", mes)):
        for b in x["terciles"]:
            arm = b["metrics"]
            lines.append(f"| {name} | {b['label']} | {arm['ops']} | {pf_text(arm['pf_r'])} | {fmt(arm['net_r'])} | {fmt(arm['avg_r'])} |")
    lines += [
        "",
        "Variante por año en la validación (conteos visibles):",
        "",
        "| Instrumento | Año | Ops | PF neto R | Neto USD | Neto R | DD R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, x in (("NQ", nq), ("MES", mes)):
        for year in YEARS:
            arm = x["variant_by_year"][str(year)]
            lines.append(f"| {name} | {year} | {arm['ops']} | {pf_text(arm['pf_r'])} | {fmt(arm['net'], 2)} | {fmt(arm['net_r'])} | {fmt(arm['dd_r'])} | {fmt(arm['avg_r'])} |")
    lines += [
        "",
        f"**Dirección NQ:** **{nq['direction']}**, monótona: **{nq['monotonic']}**; **MES:** **{mes['direction']}**, monótona: **{mes['monotonic']}**.  ",
        f"**¿Se repite `low_better` en ambos?** **{fmt(p['validation']['direction_repeats'])}**.  ",
        f"**¿La dirección muere (`high_better` en ambos)?** **{fmt(p['validation']['direction_kills'])}**.  ",
        "NQ tiene 23 operaciones; sus terciles son 7/7/9 y **no son monótonos** (0,6147 / 0,3164 / 2,6481). "
        "MES tiene 433; terciles 144/144/145 y **sí son monótonos** hacia alta volatilidad (0,6499 / 0,8278 / 0,8884).  ",
        "",
        "## 4. Veredicto en tres líneas",
        "",
        f"1. **¿La variante supera baseline y hora en MNQ?** PF **{fmt(m['variant']['pf_r'])}** vs "
        f"**{fmt(m['baseline']['pf_r'])}** y **{fmt(m['hour_filter']['pf_r'])}**; baseline **{fmt(m['beats_baseline'])}**, "
        f"hora **{fmt(m['beats_hour'])}**; en conjunto **{fmt(m['beats_both'])}**.  ",
        f"2. **¿La dirección se repite en NQ y MES?** NQ **{nq['direction']}** (no monótona), MES **{mes['direction']}** (monótona a alta); "
        f"repetición **{fmt(p['validation']['direction_repeats'])}**.  ",
        f"3. **¿Merece seguir?** **{p['status']}**. {p['status_reason']}  ",
        "",
        "## 5. Tabla de operaciones de la variante MNQ",
        "",
        f"**{m['variant']['ops']}** operaciones; ganadoras primero, perdedoras después; por hora real de entrada.  ",
        "",
        "| bloque | instrumento | entrada | salida | duración (min) | contratos | PnL bruto USD | PnL bruto R | slippage USD | costos USD | neto USD | neto R |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in p["final_table"]:
        lines.append(f"| {r['block']} | {r['instrument']} | {r['entry']} | {r['exit']} | {fmt(r['duration'], 1)} | {r['qty']} | {fmt(r['gross'], 2)} | {fmt(r['gross_r'])} | {fmt(r['slip'], 2)} | {fmt(r['fees'], 2)} | {fmt(r['net'], 2)} | {fmt(r['net_r'])} |")
    lines += [
        "",
        "## 6. Reproducir y verificar",
        "",
        "```bash",
        "python var/baja_volatilidad/baja_volatilidad.py",
        "python var/baja_volatilidad/verify_baja_volatilidad.py",
        "python -m pytest tests/test_baja_volatilidad_20261213.py -q",
        "sha256sum -c var/baja_volatilidad/SHA256SUMS_BAJA_VOLATILIDAD.txt",
        "```",
        "",
        f"Resultado observado: {obs}  ",
        "",
        "## 7. Límites",
        "",
        "- La dirección sale de la misma muestra MNQ; NQ/MES son validación de otro instrumento, no de otro periodo. ",
        "- NQ y MES están correlacionados con MNQ; la repetición no es independencia de mercado. ",
        "- NQ tiene 23 operaciones y terciles 7/7/9; se reporta sin sobreinterpretar. ",
        "- El umbral es de MNQ y no se ajusta a NQ/MES. ",
        "- No se abrió 2026-07 ni se tocó config, motor, DB o 8765. Sin commits. ",
        "",
    ]
    return "\n".join(lines)


def write_sha_file() -> None:
    paths = [PRE, PRE_HASH, DATA, LIVE, *[SPECS[n]["trades"] for n in ORDER], VERIFY, TEST, RESULTS,
             FEATURES, VARIANT, BARS_USED, SANITY, REPORT, Path(__file__).resolve()]
    if CHECK_RESULTS.exists():
        paths.append(CHECK_RESULTS)
    with SHA_FILE.open("w", encoding="utf-8", newline="\n") as handle:
        for path in paths:
            if not path.exists():
                raise FileNotFoundError(path)
            handle.write(f"{sha(path)} *{path.relative_to(ROOT).as_posix()}\n")


def main() -> int:
    prereg = check_prereg()
    inputs = check_inputs()
    bars, by_day = load_bars()
    all_rows: dict[str, list[dict[str, Any]]] = {}
    for name in ORDER:
        rows = enrich(load_trades(name), bars[SPECS[name]["data"]])
        all_rows[name] = rows
    write_features([r for name in ORDER for r in all_rows[name]])
    mnq_rows = all_rows["MNQ"]
    baseline = metrics(mnq_rows)
    hour = metrics([r for r in mnq_rows if r["filtered"]])
    variant_rows = [r for r in mnq_rows if r["in_variant"]]
    variant = metrics(variant_rows)
    beats_baseline = variant["pf_r"] is not None and baseline["pf_r"] is not None and variant["pf_r"] > baseline["pf_r"]
    beats_hour = variant["pf_r"] is not None and hour["pf_r"] is not None and variant["pf_r"] > hour["pf_r"]
    beats_both = beats_baseline and beats_hour
    by_year_variant = by_year(variant_rows)
    validation: dict[str, Any] = {}
    for name in ("NQ", "MES"):
        rows = all_rows[name]
        base = metrics(rows)
        var_rows = [r for r in rows if r["in_variant"]]
        var = metrics(var_rows)
        buckets = []
        for bucket in terciles(rows):
            buckets.append({"label": bucket["label"], "metrics": metrics(bucket["rows"]),
                            "median_vol": statistics.median(r["vol_60m"] for r in bucket["rows"] if r["vol_60m"] is not None)})
        low = next((b["metrics"]["pf_r"] for b in buckets if b["label"] == "bajo"), None)
        high = next((b["metrics"]["pf_r"] for b in buckets if b["label"] == "alto"), None)
        pfs = [b["metrics"]["pf_r"] for b in buckets]
        if any(v is None for v in pfs) or len(pfs) != 3:
            monotonic = "n/d"
        elif pfs[0] > pfs[1] > pfs[2]:
            monotonic = "low"
        elif pfs[0] < pfs[1] < pfs[2]:
            monotonic = "high"
        else:
            monotonic = "no"
        validation[name] = {"baseline": base, "variant": var, "terciles": buckets,
                            "direction": direction(low, high), "low_pf": low, "high_pf": high,
                            "monotonic": monotonic, "variant_by_year": by_year(var_rows)}
    direction_repeats = validation["NQ"]["direction"] == "low_better" and validation["MES"]["direction"] == "low_better"
    direction_kills = validation["NQ"]["direction"] == "high_better" and validation["MES"]["direction"] == "high_better"
    if not beats_both:
        status = "cerrar"
        reason = (
            f"MNQ supera al baseline ({fmt(variant['pf_r'])} vs {fmt(baseline['pf_r'])}), pero no al filtro de hora "
            f"({fmt(variant['pf_r'])} < {fmt(hour['pf_r'])}). Además, NQ y MES van en high_better; la dirección de baja "
            "volatilidad no se repite."
        )
    elif direction_kills:
        status = "cerrar"
        reason = "NQ y MES van en dirección contraria: la baja volatilidad no se repite."
    elif direction_repeats:
        status = "merece seguir"
        reason = "MNQ supera a ambos y NQ/MES repiten low_better; aún no es OOS, pero la dirección cruza instrumentos."
    else:
        status = "vigilancia sin aprobar"
        reason = "MNQ supera a ambos, pero NQ/MES no confirman la misma dirección."
    final_rows = final_table(variant_rows)
    payload = {
        "study": "BAJA_VOLATILIDAD_20261213",
        "prereg": prereg, "inputs": inputs,
        "threshold": THRESHOLD,
        "mnq": {"baseline": baseline, "hour_filter": hour, "variant": variant,
                "beats_baseline": beats_baseline, "beats_hour": beats_hour, "beats_both": beats_both,
                "by_year": by_year_variant},
        "validation": {**validation, "direction_repeats": direction_repeats, "direction_kills": direction_kills},
        "status": status, "status_reason": reason,
        "final_table": final_rows,
        "sanity": {"threshold": THRESHOLD, "counts": {n: len(all_rows[n]) for n in ORDER},
                   "variant_counts": {n: sum(1 for r in all_rows[n] if r["in_variant"]) for n in ORDER},
                   "max_entry": max(r["entry_dt"].date().isoformat() for r in mnq_rows + all_rows["NQ"] + all_rows["MES"]),
                   "oos_touched": any(r["entry_dt"].date() > END for r in mnq_rows + all_rows["NQ"] + all_rows["MES"])},
    }
    SANITY.write_text(json.dumps(payload["sanity"], indent=2, ensure_ascii=False), encoding="utf-8")
    write_variant(final_rows)
    RESULTS.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    write_bars(all_rows, bars, by_day)
    REPORT.write_text(render_report(payload), encoding="utf-8")
    write_sha_file()
    print(json.dumps({
        "mnq": {"baseline": baseline, "hour": hour, "variant": variant, "beats_both": beats_both,
                "by_year": by_year_variant},
        "validation": {n: {"direction": validation[n]["direction"], "variant": validation[n]["variant"],
                           "terciles": [(b["label"], b["metrics"]["pf_r"]) for b in validation[n]["terciles"]]} for n in ("NQ", "MES")},
        "status": status, "reason": reason,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
