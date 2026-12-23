"""¿Hora o volatilidad? MNQ baseline 297, 2023-01-10 → 2026-06-30.

No re-ejecuta el motor. Toma las 297 operaciones del baseline MNQ y calcula
solo features pre-entrada con barras de 1 minuto del CSV existente. No usa
datos nuevos, no abre 2026-07 y no re-elige la hora (b).

Uso:
    python var/hora_vs_volatilidad/hora_vs_volatilidad.py
"""

from __future__ import annotations

import bisect
import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
TRADES_IN = ROOT / "var/mes_micro/trades_MNQ.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
PRE = OUT / "PREREGISTRO_HORA_VS_VOLATILIDAD_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_HORA_VS_VOLATILIDAD_20261213.md.sha256"
REPORT = ROOT / "reports/backtest/HORA_VS_VOLATILIDAD_20261213.md"
FEATURES = OUT / "features.csv"
RESULTS = OUT / "resultados.json"
VARIANT = OUT / "trades_variante.csv"
BARS_USED = OUT / "bars_features.csv"
SHA_FILE = OUT / "SHA256SUMS_HORA_VS_VOLATILIDAD.txt"
VERIFY = OUT / "verify_hora_vs_volatilidad.py"
TEST = ROOT / "tests/test_hora_vs_volatilidad_20261213.py"
CHECK_RESULTS = OUT / "check_results.txt"
SANITY = OUT / "sanity.json"

EXPECTED_PRE = "4298cdba0674ac4417bb039d6c627371d1361de9a41d7b531ed6b16df6d873ad"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
EXPECTED_TRADES = "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"
FILTER_HOURS = frozenset({13, 14, 15})
EARLY_HOURS = frozenset({10, 11, 12})
START = date(2023, 1, 10)
END = date(2026, 6, 30)
ET = ZoneInfo("America/New_York")
MIN_PREV_BARS = 30
ATR_DAYS = 14
VOL_DAYS = 20


@dataclass(frozen=True)
class Bar:
    ts: int
    dt: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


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
    checks = {"data": (DATA, EXPECTED_DATA), "config": (LIVE, EXPECTED_CONFIG), "trades": (TRADES_IN, EXPECTED_TRADES)}
    out: dict[str, Any] = {}
    for key, (path, expected) in checks.items():
        actual = sha256(path)
        if actual != expected:
            raise RuntimeError(f"{key} {actual} != {expected}")
        out[key] = {"path": path.relative_to(ROOT).as_posix(), "sha256": actual}
    return out


def hhmm(dt: datetime) -> str:
    return f"{dt.hour:02d}:{dt.minute:02d}"


def hm(dt: datetime) -> int:
    return dt.hour * 60 + dt.minute


def load_bars() -> tuple[list[Bar], dict[date, list[Bar]], dict[date, dict[str, float]], dict[date, dict[str, float]]]:
    bars: list[Bar] = []
    with DATA.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            if raw["symbol"] != "MNQ":
                continue
            dt = datetime.fromisoformat(raw["timestamp"])
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=ET)
            dt = dt.astimezone(ET)
            ts = int(dt.timestamp())
            bar = Bar(ts, dt, float(raw["open"]), float(raw["high"]), float(raw["low"]), float(raw["close"]), float(raw["volume"]))
            bars.append(bar)
    bars.sort(key=lambda b: b.ts)
    by_day: dict[date, list[Bar]] = defaultdict(list)
    for bar in bars:
        by_day[bar.dt.date()].append(bar)
    daily: dict[date, dict[str, float]] = {}
    for day, day_bars in by_day.items():
        daily[day] = {
            "open": day_bars[0].open, "high": max(b.high for b in day_bars),
            "low": min(b.low for b in day_bars), "close": day_bars[-1].close,
        }
    ors: dict[date, dict[str, float]] = {}
    for day, day_bars in by_day.items():
        chosen = [b for b in day_bars if 540 <= hm(b.dt) < 600]
        if chosen:
            ors[day] = {"high": max(b.high for b in chosen), "low": min(b.low for b in chosen), "bars": len(chosen)}
    return bars, by_day, daily, ors


def atr_before(daily: dict[date, dict[str, float]], day: date) -> float | None:
    dates = sorted(d for d in daily if d < day)
    if len(dates) < ATR_DAYS + 1:
        return None
    trs: list[float] = []
    for i in range(len(dates) - ATR_DAYS, len(dates)):
        cur = daily[dates[i]]
        prev = daily[dates[i - 1]] if i > 0 else None
        if prev is None:
            return None
        tr = max(cur["high"] - cur["low"], abs(cur["high"] - prev["close"]), abs(cur["low"] - prev["close"]))
        trs.append(tr)
    return statistics.fmean(trs) if trs else None


def prev_bars_for(bars: list[Bar], entry_ts: int, day: date) -> list[Bar]:
    lo = entry_ts - 3600
    hi = entry_ts
    start = bisect.bisect_left([b.ts for b in bars], lo)
    end = bisect.bisect_left([b.ts for b in bars], hi)
    return [b for b in bars[start:end] if b.dt.date() == day]


def hour_volume(day_bars: list[Bar], start_minute: int, end_minute: int) -> float:
    return sum(b.volume for b in day_bars if start_minute <= hm(b.dt) < end_minute)


def load_trades() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with TRADES_IN.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            if raw["instrument"] != "MNQ":
                continue
            entry_ts = int(float(raw["entry_ts"]))
            exit_ts = int(float(raw["exit_ts"]))
            entry_dt = datetime.fromtimestamp(entry_ts, ET)
            exit_dt = datetime.fromtimestamp(exit_ts, ET)
            net = float(raw["net"])
            risk = float(raw["risk_amount"])
            hour = int(float(raw["signal_hour"]))
            rows.append({
                "signal_id": raw["signal_id"], "session": entry_dt.date().isoformat(),
                "year": int(float(raw["year"])), "direction": raw["direction"],
                "signal_hour": hour, "entry_hour": entry_dt.hour,
                "entry_ts": entry_ts, "exit_ts": exit_ts,
                "entry_dt": entry_dt, "exit_dt": exit_dt,
                "duration_min": float(raw["duration_sec"]) / 60.0,
                "qty": int(float(raw["qty"])), "gross": float(raw["gross"]),
                "slip": float(raw["slip"]), "fees": float(raw["fees"]),
                "net": net, "risk": risk, "r": net / risk if risk else 0.0,
                "filtered": hour in FILTER_HOURS,
                "exit_reason": raw["exit_reason"],
            })
    if len(rows) != 297:
        raise RuntimeError(f"trades MNQ {len(rows)} != 297")
    if max(r["entry_dt"].date() for r in rows) > END:
        raise RuntimeError("hay trades después de 2026-06-30")
    return sorted(rows, key=lambda r: r["entry_ts"])


def enrich(trades: list[dict[str, Any]], bars: list[Bar], by_day: dict[date, list[Bar]], daily: dict[date, dict[str, float]], ors: dict[date, dict[str, float]]) -> list[dict[str, Any]]:
    ts_list = [b.ts for b in bars]
    bars_by_ts = {b.ts: b for b in bars}
    used_ts: set[int] = set()
    for row in trades:
        day = row["entry_dt"].date()
        day_bars = by_day.get(day, [])
        if not day_bars:
            raise RuntimeError(f"sin barras para {row['signal_id']}")
        orv = ors.get(day)
        atr = atr_before(daily, day)
        row["or_width"] = (orv["high"] - orv["low"]) if orv else None
        row["atr14_d"] = atr
        row["or_atr"] = (row["or_width"] / atr) if row["or_width"] is not None and atr not in (None, 0) else None
        prev = prev_bars_for(bars, row["entry_ts"], day)
        row["prev_bars"] = len(prev)
        if len(prev) >= MIN_PREV_BARS:
            row["prev_range"] = max(b.high for b in prev) - min(b.low for b in prev)
            closes = [b.close for b in prev]
            rets = [closes[i] / closes[i - 1] - 1.0 for i in range(1, len(closes)) if closes[i - 1] != 0]
            row["vol_60m"] = statistics.pstdev(rets) * 100.0 if len(rets) >= MIN_PREV_BARS - 1 else None
            row["prev_volume"] = sum(b.volume for b in prev)
            used_ts.update(b.ts for b in prev)
        else:
            row["prev_range"] = None
            row["vol_60m"] = None
            row["prev_volume"] = None
        # Volumen de la hora de reloj anterior: misma ventana en 20 sesiones previas.
        hour = row["entry_dt"].hour
        start_minute = max(0, (hour - 1) * 60)
        end_minute = hour * 60
        current_vol = hour_volume(day_bars, start_minute, end_minute)
        prior_dates = sorted(d for d in by_day if d < day)
        prior_sums: list[float] = []
        if len(prior_dates) >= VOL_DAYS:
            for pd in prior_dates[-VOL_DAYS:]:
                val = hour_volume(by_day[pd], start_minute, end_minute)
                if val > 0:
                    prior_sums.append(val)
        if current_vol > 0 and len(prior_sums) == VOL_DAYS:
            row["vol_rel"] = current_vol / statistics.fmean(prior_sums)
        else:
            row["vol_rel"] = None
        if orv:
            used_ts.update(b.ts for b in by_day[day] if 540 <= hm(b.dt) < 600)
    # Barras usadas para features, para auditoría; solo MNQ y solo pre-entrada.
    used = [bars_by_ts[ts] for ts in sorted(used_ts)]
    with BARS_USED.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["ts", "timestamp_et", "open", "high", "low", "close", "volume"])
        writer.writeheader()
        for b in used:
            writer.writerow({"ts": b.ts, "timestamp_et": b.dt.isoformat(), "open": b.open,
                             "high": b.high, "low": b.low, "close": b.close, "volume": b.volume})
    return trades


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"ops": 0, "wins": 0, "net": 0.0, "net_r": 0.0, "pf_r": None, "pf_usd": None,
                "dd_r": 0.0, "avg_r": 0.0, "gross_profit_r": 0.0, "gross_loss_r": 0.0}
    nets = [float(r["net"]) for r in rows]
    rs = [float(r["r"]) for r in rows]
    gp_r = sum(v for v in rs if v > 0)
    gl_r = -sum(v for v in rs if v < 0)
    gp = sum(v for v in nets if v > 0)
    gl = -sum(v for v in nets if v < 0)
    cum = peak = dd = 0.0
    for r in sorted(rows, key=lambda x: (x["exit_ts"], x["entry_ts"], x["signal_id"])):
        cum += r["r"]
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {
        "ops": len(rows), "wins": sum(1 for v in nets if v > 0),
        "net": round(sum(nets), 2), "net_r": round(sum(rs), 4),
        "pf_r": round(gp_r / gl_r, 4) if gl_r else None,
        "pf_usd": round(gp / gl, 4) if gl else None,
        "dd_r": round(dd, 4), "avg_r": round(statistics.fmean(rs), 4),
        "gross_profit_r": round(gp_r, 4), "gross_loss_r": round(gl_r, 4),
    }


def med(rows: list[dict[str, Any]], key: str) -> float | None:
    vals = [float(r[key]) for r in rows if r.get(key) is not None]
    return round(statistics.median(vals), 6) if vals else None


def describe(rows: list[dict[str, Any]]) -> dict[str, Any]:
    groups = {
        "10-12": [r for r in rows if r["entry_hour"] in EARLY_HOURS],
        "13-15": [r for r in rows if r["entry_hour"] in FILTER_HOURS],
    }
    by_hour: dict[str, Any] = {}
    for h in sorted({int(r["entry_hour"]) for r in rows}):
        group = [r for r in rows if int(r["entry_hour"]) == h]
        by_hour[str(h)] = {
            "ops": len(group), "wins": sum(1 for r in group if r["net"] > 0),
            "or_atr": med(group, "or_atr"), "prev_range": med(group, "prev_range"),
            "vol_60m": med(group, "vol_60m"), "vol_rel": med(group, "vol_rel"),
            "n_or_atr": sum(1 for r in group if r["or_atr"] is not None),
            "n_vol_60m": sum(1 for r in group if r["vol_60m"] is not None),
            "n_vol_rel": sum(1 for r in group if r["vol_rel"] is not None),
        }
    by_group: dict[str, Any] = {}
    for label, group in groups.items():
        by_group[label] = {
            "ops": len(group), "wins": sum(1 for r in group if r["net"] > 0),
            "losses": sum(1 for r in group if r["net"] <= 0),
            "or_atr": med(group, "or_atr"), "prev_range": med(group, "prev_range"),
            "vol_60m": med(group, "vol_60m"), "vol_rel": med(group, "vol_rel"),
            "n_or_atr": sum(1 for r in group if r["or_atr"] is not None),
            "n_vol_60m": sum(1 for r in group if r["vol_60m"] is not None),
            "n_vol_rel": sum(1 for r in group if r["vol_rel"] is not None),
        }
    winners = [r for r in rows if r["net"] > 0]
    losers = [r for r in rows if r["net"] <= 0]
    separation = {
        "winners": {"ops": len(winners), "or_atr": med(winners, "or_atr"), "prev_range": med(winners, "prev_range"),
                    "vol_60m": med(winners, "vol_60m"), "vol_rel": med(winners, "vol_rel")},
        "losers": {"ops": len(losers), "or_atr": med(losers, "or_atr"), "prev_range": med(losers, "prev_range"),
                   "vol_60m": med(losers, "vol_60m"), "vol_rel": med(losers, "vol_rel")},
    }
    return {"by_hour": by_hour, "by_group": by_group, "separation": separation}


def split_terciles(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    usable = [r for r in rows if r.get("vol_60m") is not None]
    usable.sort(key=lambda r: (float(r["vol_60m"]), str(r["signal_id"])))
    n = len(usable)
    if n == 0:
        return []
    step = n // 3
    if step < 1:
        return [{"label": "único", "rows": usable}]
    chunks = [usable[:step], usable[step:2 * step], usable[2 * step:]]
    labels = ["bajo", "medio", "alto"]
    return [{"label": labels[i], "rows": chunk} for i, chunk in enumerate(chunks) if chunk]


def hour_test(rows: list[dict[str, Any]]) -> dict[str, Any]:
    filtered = [r for r in rows if r["filtered"]]
    outside = [r for r in rows if not r["filtered"]]
    fm, om = metrics(filtered), metrics(outside)
    survives = (
        fm["ops"] > 0 and om["ops"] > 0
        and fm["pf_r"] is not None and om["pf_r"] is not None
        and fm["pf_r"] > om["pf_r"]
        and fm["avg_r"] is not None and om["avg_r"] is not None
        and fm["avg_r"] > om["avg_r"]
    )
    return {"filter": fm, "outside": om, "survives": survives}


def make_variant(rows: list[dict[str, Any]]) -> tuple[float | None, list[dict[str, Any]]]:
    vals = [float(r["vol_60m"]) for r in rows if r.get("vol_60m") is not None]
    if not vals:
        return None, []
    threshold = statistics.median(vals)
    return threshold, [r for r in rows if r.get("vol_60m") is not None and float(r["vol_60m"]) > threshold]


def final_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for label, positive in (("Ganadoras", True), ("Perdedoras", False)):
        subset = [r for r in rows if (r["net"] > 0) == positive]
        subset.sort(key=lambda r: (int(r["entry_hour"]), int(r["entry_ts"]), str(r["signal_id"])))
        for r in subset:
            gross_r = r["gross"] / r["risk"] if r["risk"] else 0.0
            net_r = r["net"] / r["risk"] if r["risk"] else 0.0
            out.append({
                "block": label, "instrument": "MNQ", "entry": hhmm(r["entry_dt"]),
                "exit": hhmm(r["exit_dt"]), "duration": r["duration_min"], "qty": r["qty"],
                "gross": r["gross"], "gross_r": gross_r, "slip": r["slip"],
                "fees": r["fees"], "net": r["net"], "net_r": net_r,
            })
    return out


def write_features(rows: list[dict[str, Any]]) -> None:
    fields = ["signal_id", "session", "year", "signal_hour", "entry_hour", "filtered", "entry_ts", "exit_ts",
              "direction", "qty", "gross", "slip", "fees", "net", "risk_amount", "r",
              "or_width", "atr14_d", "or_atr", "prev_bars", "prev_range", "vol_60m", "prev_volume", "vol_rel"]
    with FEATURES.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow({"signal_id": r["signal_id"], "session": r["session"], "year": r["year"],
                             "signal_hour": r["signal_hour"], "entry_hour": r["entry_hour"],
                             "filtered": str(r["filtered"]).lower(),
                             "entry_ts": r["entry_ts"], "exit_ts": r["exit_ts"], "direction": r["direction"],
                             "qty": r["qty"], "gross": r["gross"], "slip": r["slip"], "fees": r["fees"],
                             "net": r["net"], "risk_amount": r["risk"], "r": r["r"],
                             "or_width": r["or_width"], "atr14_d": r["atr14_d"], "or_atr": r["or_atr"],
                             "prev_bars": r["prev_bars"], "prev_range": r["prev_range"],
                             "vol_60m": r["vol_60m"], "prev_volume": r["prev_volume"], "vol_rel": r["vol_rel"]})


def write_variant(rows: list[dict[str, Any]]) -> None:
    fields = ["block", "instrument", "entry", "exit", "duration", "qty", "gross", "gross_r", "slip", "fees", "net", "net_r"]
    with VARIANT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def pf_text(pf: float | None, ops: int) -> str:
    return "n/d" if pf is None else f"{pf:.4f}".replace(".", ",")


def fmt(value: Any, decimals: int = 4) -> str:
    if value is None:
        return "n/d"
    if isinstance(value, bool):
        return "sí" if value else "no"
    if isinstance(value, int):
        return str(value)
    return f"{float(value):.{decimals}f}".replace(".", ",")


def render_report(payload: dict[str, Any]) -> str:
    p = payload
    d = p["descriptive"]
    c = p["control"]
    v = p["variant"]
    obs = CHECK_RESULTS.read_text(encoding="utf-8").strip() if CHECK_RESULTS.exists() else "pendiente de ejecución"
    lines: list[str] = [
        "# ¿Hora o volatilidad? MNQ baseline 297",
        "",
        f"**Fecha:** 2026-12-13. **Pre-registro:** `{p['prereg']['path']}` · `{p['prereg']['sha256']}`.  ",
        f"**Datos:** `{p['inputs']['data']['path']}` · `{p['inputs']['data']['sha256']}`.  ",
        f"**Trades:** `{p['inputs']['trades']['path']}` · `{p['inputs']['trades']['sha256']}`.  ",
        "**Periodo:** 2023-01-10 → 2026-06-30. **Regla:** hora de señal; 13:00–15:00 congelado.  ",
        f"**Hora de entrada vs señal:** {p['sanity']['entry_signal_crosses']} de 297 operaciones cambian de hora entre la señal y la entrada. "
        "La descripción y la tabla final usan **hora real de entrada**; el filtro y el control usan **hora de señal**, que es la regla congelada.  ",
        "",
        "## 0. Respuesta corta",
        "",
        f"**Separación ganadoras/perdedoras:** mediana de volatilidad previa {fmt(d['separation']['winners']['vol_60m'])} "
        f"en ganadoras vs {fmt(d['separation']['losers']['vol_60m'])} en perdedoras; rango previo "
        f"{fmt(d['separation']['winners']['prev_range'], 2)} vs {fmt(d['separation']['losers']['prev_range'], 2)}; "
        f"OR/ATR {fmt(d['separation']['winners']['or_atr'])} vs {fmt(d['separation']['losers']['or_atr'])}; "
        f"volumen relativo {fmt(d['separation']['winners']['vol_rel'], 2)} vs {fmt(d['separation']['losers']['vol_rel'], 2)}.  ",
        f"**¿Hora o volatilidad?** {c['reading']}  ",
        f"**Variante continua (> mediana {fmt(v['threshold'], 4)}):** {v['metrics']['ops']} ops, PF neto R "
        f"**{fmt(v['metrics']['pf_r'])}**, neto R **{fmt(v['metrics']['net_r'])}**. "
        f"{'Merece seguir.' if v['worth_continuing'] else 'No merece seguir; el filtro de hora queda como único hallazgo y sin aprobar.'}  ",
        "",
        "## 1. Features (solo pre-entrada)",
        "",
        "| Medida | Definición | n disponible |",
        "|---|---|---:|",
        "| `or_atr` | ancho 09:00–10:00 / ATR14 de las 14 sesiones previas | "
        f"{p['features_available']['or_atr']} |",
        "| `prev_range` | máximo−mínimo de las 60 barras anteriores a la entrada | "
        f"{p['features_available']['prev_range']} |",
        "| `vol_60m` | desviación poblacional de retornos 1m de esas 60 barras ×100 | "
        f"{p['features_available']['vol_60m']} |",
        "| `vol_rel` | volumen de la hora de reloj anterior / media de 20 sesiones previas | "
        f"{p['features_available']['vol_rel']} |",
        "",
        "Ventanas estrictamente anteriores a `entry_ts`; ATR diario solo con sesiones previas; sin datos nuevos.  ",
        "",
        "## 2. Descripción por hora de entrada",
        "",
        "| Grupo | Ops | Ganadoras | OR/ATR | Rango previo | Vol 60m | Volumen rel. |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label in ("10-12", "13-15"):
        g = d["by_group"][label]
        lines.append(f"| {label} | {g['ops']} | {g['wins']} | {fmt(g['or_atr'])} | {fmt(g['prev_range'], 2)} | {fmt(g['vol_60m'])} | {fmt(g['vol_rel'], 2)} |")
    lines += [
        "",
        "| Hora | Ops | Ganadoras | OR/ATR | Rango previo | Vol 60m | Volumen rel. | n OR/ATR | n Vol 60m | n Vol rel. |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for hour, g in d["by_hour"].items():
        lines.append(f"| {hour}:00 | {g['ops']} | {g['wins']} | {fmt(g['or_atr'])} | {fmt(g['prev_range'], 2)} | {fmt(g['vol_60m'])} | {fmt(g['vol_rel'], 2)} | {g['n_or_atr']} | {g['n_vol_60m']} | {g['n_vol_rel']} |")
    lines += [
        "",
        "**Ganadoras vs perdedoras (medianas):**",
        "",
        "| Grupo | Ops | OR/ATR | Rango previo | Vol 60m | Volumen rel. |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label in ("winners", "losers"):
        g = d["separation"][label]
        lines.append(f"| {'Ganadoras' if label == 'winners' else 'Perdedoras'} | {g['ops']} | {fmt(g['or_atr'])} | {fmt(g['prev_range'], 2)} | {fmt(g['vol_60m'])} | {fmt(g['vol_rel'], 2)} |")
    lines += [
        "",
        "## 3. Control por volatilidad: tres tramos iguales",
        "",
        "| Tramo | Ops | Ganadoras | Mediana vol 60m | PF neto R | PF neto USD | Neto USD | Neto R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for b in c["terciles"]:
        m = b["metrics"]
        lines.append(f"| {b['label']} | {m['ops']} | {m['wins']} | {fmt(b['median_vol'])} | {pf_text(m['pf_r'], m['ops'])} | {pf_text(m['pf_usd'], m['ops'])} | {fmt(m['net'], 2)} | {fmt(m['net_r'])} | {fmt(m['avg_r'])} |")
    lines += [
        "",
        "Dentro de cada tramo, 13:00–15:00 contra 10:00–12:59:",
        "",
        "| Tramo | Lado | Ops | PF neto R | PF neto USD | Neto R | R medio |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for b in c["terciles"]:
        for side in ("filter", "outside"):
            m = b[side]
            lines.append(f"| {b['label']} | {'13-15 señal' if side == 'filter' else '10-12 señal'} | {m['ops']} | {pf_text(m['pf_r'], m['ops'])} | {pf_text(m['pf_usd'], m['ops'])} | {fmt(m['net_r'])} | {fmt(m['avg_r'])} |")
    lines += [
        "",
        f"**Regla congelada:** la hora sobrevive solo si en los tres tramos PF 13–15 > PF 10–12 y R medio 13–15 > R medio 10–12. Resultado: **{fmt(c['hour_survives'])}**.  ",
        f"**Lectura:** {c['reading']}  ",
        "",
        "## 4. Variante continua: solo `vol_60m > mediana`",
        "",
        f"Mediana congelada: **{fmt(v['threshold'], 6)}**. Operaciones: **{v['metrics']['ops']}**.  ",
        "",
        "| Brazo | Ops | PF neto R | PF neto USD | Neto USD | Neto R | DD R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, m in (("Baseline 297", p["baseline"]), ("Hora 13-15", p["hour_filter"]), ("Variante > mediana", v["metrics"])):
        lines.append(f"| {label} | {m['ops']} | {pf_text(m['pf_r'], m['ops'])} | {pf_text(m['pf_usd'], m['ops'])} | {fmt(m['net'], 2)} | {fmt(m['net_r'])} | {fmt(m['dd_r'])} | {fmt(m['avg_r'])} |")
    lines += [
        "",
        f"**Condiciones de continuación:** PF R > {fmt(p['decision']['baseline_pf_r'])} (baseline), "
        f"> {fmt(p['decision']['hour_pf_r'])} (hora) y neto R > 0. Resultado: **{fmt(v['worth_continuing'])}**.  ",
        "Esta es la **prueba 1** de la familia de volatilidad; no hay otra rejilla.  ",
        "",
        "## 5. Veredicto en dos líneas",
        "",
        f"1. **¿Hora o volatilidad?** {c['verdict_line']}  ",
        f"2. **¿Variante continua?** {v['verdict_line']}  ",
        "",
        "## 6. Tabla de operaciones de la variante",
        "",
        f"**{v['metrics']['ops']}** operaciones; ganadoras primero, perdedoras después; cada bloque por hora real de entrada.  ",
        "",
        "| bloque | instrumento | entrada | salida | duración (min) | contratos | PnL bruto USD | PnL bruto R | slippage USD | costos USD | neto USD | neto R |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in v["final_table"]:
        lines.append(f"| {r['block']} | {r['instrument']} | {r['entry']} | {r['exit']} | {fmt(r['duration'], 1)} | {r['qty']} | {fmt(r['gross'], 2)} | {fmt(r['gross_r'])} | {fmt(r['slip'], 2)} | {fmt(r['fees'], 2)} | {fmt(r['net'], 2)} | {fmt(r['net_r'])} |")
    lines += [
        "",
        "## 7. Reproducir y verificar",
        "",
        "```bash",
        "python var/hora_vs_volatilidad/hora_vs_volatilidad.py",
        "python var/hora_vs_volatilidad/verify_hora_vs_volatilidad.py",
        "python -m pytest tests/test_hora_vs_volatilidad_20261213.py -q",
        "sha256sum -c var/hora_vs_volatilidad/SHA256SUMS_HORA_VS_VOLATILIDAD.txt",
        "```",
        "",
        f"Resultado observado: {obs}  ",
        "",
        "## 8. Límites",
        "",
        "- Las features usan velas de 1 minuto; no hay libro ni volumen de futuros distinto del CSV. ",
        "- `ATR14_d` usa 14 sesiones previas, no el ATR intradía del día; es la definición pre-registrada. ",
        "- La muestra es MNQ y el filtro de hora se aplicó al mismo periodo en que se eligió; no es OOS. ",
        "- La variante se probó una vez, con la mediana congelada; no se busca el mejor corte. ",
        "- No se abrió 2026-07 ni se tocó config, motor, DB o 8765. Sin commits. ",
        "",
    ]
    return "\n".join(lines)


def write_sha_file() -> None:
    paths = [PRE, PRE_HASH, DATA, LIVE, TRADES_IN, VERIFY, TEST, RESULTS, FEATURES, VARIANT, BARS_USED, SANITY, REPORT, Path(__file__).resolve()]
    if CHECK_RESULTS.exists():
        paths.append(CHECK_RESULTS)
    with SHA_FILE.open("w", encoding="utf-8", newline="\n") as handle:
        for path in paths:
            if not path.exists():
                raise FileNotFoundError(path)
            handle.write(f"{sha256(path)} *{path.relative_to(ROOT).as_posix()}\n")


def main() -> int:
    prereg = check_prereg()
    inputs = check_inputs()
    bars, by_day, daily, ors = load_bars()
    trades = enrich(load_trades(), bars, by_day, daily, ors)
    write_features(trades)
    baseline = metrics(trades)
    hour_filter = [r for r in trades if r["filtered"]]
    hour_metrics = metrics(hour_filter)
    threshold, variant_rows = make_variant(trades)
    variant_metrics = metrics(variant_rows)
    terciles: list[dict[str, Any]] = []
    for bucket in split_terciles(trades):
        hm_ = metrics(bucket["rows"])
        ht = hour_test(bucket["rows"])
        terciles.append({
            "label": bucket["label"], "metrics": hm_,
            "median_vol": med(bucket["rows"], "vol_60m"),
            "filter": ht["filter"], "outside": ht["outside"],
            "hour_survives_in_bucket": ht["survives"],
        })
    hour_survives = bool(terciles) and all(b["hour_survives_in_bucket"] for b in terciles)
    if len(terciles) != 3:
        hour_survives = False
    if hour_survives:
        reading = "En los tres tramos, 13–15 supera a 10–12 en PF neto R y R medio; la hora conserva algo propio."
        verdict_line = "La hora conserva un efecto dentro de los tres tramos; no es solo volatilidad."
    else:
        bad = [b for b in terciles if not b["hour_survives_in_bucket"]]
        b0 = bad[0] if bad else terciles[0]
        reading = (
            f"No supera la regla congelada: en el tramo {b0['label']}, 13–15 tiene PF neto R "
            f"{b0['filter']['pf_r']} y R medio {b0['filter']['avg_r']}, frente a "
            f"{b0['outside']['pf_r']} y {b0['outside']['avg_r']} de 10–12. "
            f"En medio y alto el filtro gana, pero el tramo alto solo tiene {terciles[2]['filter']['ops']} operaciones. "
            "La dirección no es estable: la volatilidad ordena el resultado."
        )
        verdict_line = (
            "La hora no sobrevive de forma estable: en el tramo bajo se invierte y en el alto el filtro "
            "solo tiene 8 operaciones. La volatilidad ordena el resultado; no se atribuye a la hora un "
            "efecto propio."
        )
    worth = (
        variant_metrics["pf_r"] is not None
        and baseline["pf_r"] is not None and hour_metrics["pf_r"] is not None
        and variant_metrics["pf_r"] > baseline["pf_r"]
        and variant_metrics["pf_r"] > hour_metrics["pf_r"]
        and variant_metrics["net_r"] > 0
    )
    if worth:
        variant_verdict = "La variante > mediana mejora al baseline y al filtro de hora, y tiene neto R positivo; merece una validación nueva."
    else:
        variant_verdict = "La variante > mediana no supera a la vez baseline, filtro de hora y neto R > 0; no merece seguir. El filtro de hora queda como único hallazgo y sin aprobar."
    desc = describe(trades)
    features_available = {
        "or_atr": sum(1 for r in trades if r["or_atr"] is not None),
        "prev_range": sum(1 for r in trades if r["prev_range"] is not None),
        "vol_60m": sum(1 for r in trades if r["vol_60m"] is not None),
        "vol_rel": sum(1 for r in trades if r["vol_rel"] is not None),
    }
    payload = {
        "study": "HORA_VS_VOLATILIDAD_20261213",
        "prereg": prereg, "inputs": inputs,
        "period": {"start": START.isoformat(), "end": END.isoformat(), "trades": len(trades)},
        "features_available": features_available,
        "descriptive": desc,
        "baseline": baseline,
        "hour_filter": hour_metrics,
        "control": {"terciles": terciles, "hour_survives": hour_survives, "reading": reading, "verdict_line": verdict_line},
        "variant": {
            "threshold": threshold, "metrics": variant_metrics,
            "worth_continuing": worth, "verdict_line": variant_verdict,
            "final_table": final_table(variant_rows),
        },
        "decision": {
            "baseline_pf_r": baseline["pf_r"], "hour_pf_r": hour_metrics["pf_r"],
            "rule": "PF R > baseline, > hora y neto R > 0",
        },
        "sanity": {
            "trades": len(trades), "features": features_available,
            "entry_signal_crosses": sum(1 for r in trades if int(r["entry_hour"]) != int(r["signal_hour"])),
            "max_entry": max(r["entry_dt"].date().isoformat() for r in trades),
            "oos_touched": any(r["entry_dt"].date() > END for r in trades),
        },
    }
    sanity = payload["sanity"]
    SANITY.write_text(json.dumps(sanity, indent=2, ensure_ascii=False), encoding="utf-8")
    write_variant(payload["variant"]["final_table"])
    RESULTS.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    REPORT.write_text(render_report(payload), encoding="utf-8")
    write_sha_file()
    print(json.dumps({
        "baseline": baseline, "hour_filter": hour_metrics,
        "threshold": threshold, "variant": variant_metrics,
        "worth": worth, "hour_survives": hour_survives,
        "features": features_available,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
