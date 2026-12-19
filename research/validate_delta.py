"""Validación del DELTA de una variante contra la base (manual 10/300/210/24).

Dos modos:

    python research/validate_delta.py dump --id excl_1130_1230 --out reports/autoloop/_delta_dump_excl_1130_1230.json
    python research/validate_delta.py analyze --out reports/autoloop/validacion_delta_20261125.json

``dump`` re-ejecuta W1-W6 en un proceso aislado y guarda las operaciones con su
sesión y su ventana. ``analyze`` compara cada variante contra la base con la
misma vara: métricas agregadas, delta por ventana, leave-one-window-out,
bootstrap de bloques móviles (circular) sobre el delta pareado por sesión y
sensibilidad por semanas.

No toca configuración, DB, holdout, red ni el puerto 8765. Solo lee
``data/config.json`` y ``data/bars.csv``, y escribe en ``reports/autoloop``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "reports" / "backtest"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from _windows import WINDOWS  # noqa: E402

from server.backtest import _simulate, prepare_dataset  # noqa: E402
from server.config import Settings, apply_settings  # noqa: E402
from server.stats import compute_stats  # noqa: E402
from server.timeutil import et_date  # noqa: E402

CAPITAL = 25_000.0
OUT_DIR = ROOT / "reports" / "autoloop"
QUEUE = OUT_DIR / "queue.json"

# La base es la config que hay en disco (la única fuente cuando no hay proceso).
BASE_ID = "manual_base"

# Variantes comparadas. Las dos exclusiones coinciden con queue.json; el filtro
# 0,25 no está en la cola del autoloop y se declara aquí de forma explícita.
VARIANTS: dict[str, dict] = {
    "manual_base": {},
    "excl_1130_1230": {
        "risk": {"entry_exclusion_start": "11:30", "entry_exclusion_end": "12:30"}
    },
    "excl_1200_1400": {
        "risk": {"entry_exclusion_start": "12:00", "entry_exclusion_end": "14:00"}
    },
    "stop_or_025": {"risk": {"min_stop_or_ratio": 0.25}},
}

BLOCK_RULE = "ceil(sqrt(sessions))"
BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 20250102
CONFIDENCE = 0.95


# --------------------------------------------------------------------------- #
# utilidades
# --------------------------------------------------------------------------- #
def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def session_key(item) -> str:
    """prepare_dataset devuelve (fecha, barras) por sesión, no la fecha suelta."""
    if isinstance(item, (tuple, list)):
        item = item[0]
    return item.isoformat() if hasattr(item, "isoformat") else str(item)


def queue_patch(vid: str) -> dict | None:
    if not QUEUE.exists():
        return None
    for item in json.loads(QUEUE.read_text(encoding="utf-8")):
        if item.get("id") == vid:
            return item.get("patch") or {}
    return None


# Modelo de costes del repo (server/execution.py):
#   fees     = commission_per_contract_side * 2 * qty   (ida y vuelta por contrato)
#   slippage = min(slippage_ticks, max_slippage_ticks) * tick_size, en contra,
#              aplicado en la entrada y en la salida.
# Coste base = el de la config de disco. Coste x2 = el preset ya usado por el
# repo (`queue.json` id `cost_x2` y `_manual_stopor025_costx2_w1_w6.py`):
# comision 1,24/lado y slippage 2 ticks, los dos escalados a la vez.
COST_BY_MULT = {
    1: {"commission_per_contract_side": 0.62, "slippage_ticks": 1},
    2: {"commission_per_contract_side": 1.24, "slippage_ticks": 2},
}
COST_MULTIPLIERS = tuple(COST_BY_MULT)
BASE_COST = COST_BY_MULT[1]


def cost_patch(mult: int) -> dict:
    """Parche de ejecución para los dos regímenes publicados, 1× y 2×."""
    if mult == 1:
        return {}
    if mult == 2:
        return {"execution": dict(COST_BY_MULT[2])}
    raise SystemExit(f"ERROR: multiplicador de coste no soportado: {mult}")


def settings_for(vid: str, mult: int = 1) -> tuple[Settings, Settings]:
    """Devuelve (base, configuracion_de_la_variante_al_regimen_de_coste)."""
    if mult not in COST_BY_MULT:
        raise SystemExit(f"ERROR: multiplicador de coste no soportado: {mult}")
    base = Settings.model_validate_json(
        (ROOT / "data" / "config.json").read_text(encoding="utf-8")
    )
    patch = VARIANTS[vid]
    if vid != BASE_ID:
        queued = queue_patch(vid)
        if queued is not None and queued != patch:
            raise SystemExit(
                f"ERROR: el patch de {vid} en queue.json no coincide con el declarado"
            )
    cfg = apply_settings(base, patch)
    if mult != 1:
        cfg = apply_settings(cfg, cost_patch(mult))
    expected = COST_BY_MULT[mult]
    if abs(cfg.execution.commission_per_contract_side - expected["commission_per_contract_side"]) > 1e-9:
        raise SystemExit(
            f"ERROR: comision {cfg.execution.commission_per_contract_side} != "
            f"{expected['commission_per_contract_side']}"
        )
    if cfg.execution.slippage_ticks != expected["slippage_ticks"]:
        raise SystemExit(
            f"ERROR: slippage {cfg.execution.slippage_ticks} != "
            f"{expected['slippage_ticks']}"
        )
    return base, cfg


def metrics_of(trades: list[dict]) -> dict:
    stats = compute_stats(trades, CAPITAL)
    net = float(stats.get("net_profit") or 0.0)
    dd = float(stats.get("max_drawdown") or 0.0)
    return {
        "trades": stats.get("trades"),
        "net": round(net, 2),
        "pf": stats.get("profit_factor"),
        "dd": round(dd, 2),
        "dd_pct": stats.get("max_drawdown_pct"),
        "avg_r": stats.get("avg_r"),
        "win_rate": stats.get("win_rate"),
        "rdd": round(net / max(dd, 1.0), 4),
    }


def _percentile(ordered: list[float], q: float) -> float:
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * q
    low = int(math.floor(pos))
    high = min(low + 1, len(ordered) - 1)
    frac = pos - low
    return ordered[low] + (ordered[high] - ordered[low]) * frac


def block_bootstrap(
    values: list[float],
    block_len: int,
    resamples: int,
    seed: int,
    *,
    alpha: float | None = None,
) -> dict:
    """Bootstrap de bloques móviles circular sobre la suma de la serie.

    Cada réplica muestrea exactamente ``n`` valores: los bloques completos
    avanzan hasta agotar la serie y el último se recorta. Sin ese recorte, el
    total bootstrap tendría ``ceil(n / block_len) * block_len`` valores y
    sobreestimaría la incertidumbre y el nivel del estadístico.

    ``alpha`` fija la cola inferior del IC; por defecto se deriva de
    ``CONFIDENCE``. Un alpha literal (0,025) evita el redondeo binario de
    ``(1 - 0,95) / 2`` cuando se reproducen IC históricos al centavo.
    """
    n = len(values)
    if n == 0:
        return {"n": 0}
    rng = random.Random(seed)
    totals: list[float] = []
    for _ in range(resamples):
        total = 0.0
        remaining = n
        while remaining:
            start = rng.randrange(n)
            take = min(block_len, remaining)
            for j in range(take):
                total += values[(start + j) % n]
            remaining -= take
        totals.append(total)
    totals.sort()
    point = sum(values)
    if alpha is None:
        alpha = (1.0 - CONFIDENCE) / 2.0
    low = _percentile(totals, alpha)
    high = _percentile(totals, 1.0 - alpha)
    below = sum(1 for t in totals if t <= 0.0) / len(totals)
    above = sum(1 for t in totals if t >= 0.0) / len(totals)
    p_value = min(1.0, 2.0 * min(below, above))
    return {
        "n_sessions": n,
        "block_length": block_len,
        "block_length_rule": BLOCK_RULE,
        "resamples": resamples,
        "seed": seed,
        "paired": True,
        "point_delta": round(point, 2),
        "ci95": {"low": round(low, 2), "high": round(high, 2)},
        "p_two_sided": round(p_value, 4),
        "share_boot_le_zero": round(below, 4),
        "contains_zero": bool(low <= 0.0 <= high),
    }


# --------------------------------------------------------------------------- #
# modo dump
# --------------------------------------------------------------------------- #
def cmd_dump(
    vid: str, out: Path, only: list[str] | None = None, mult: int = 1
) -> int:
    if vid not in VARIANTS:
        print(f"ERROR: id desconocido {vid}")
        return 2
    base, cfg = settings_for(vid, mult)
    regime = f"x{mult}"
    print(
        f"[{vid}@{regime}] comision {cfg.execution.commission_per_contract_side}/lado "
        f"slippage {cfg.execution.slippage_ticks} ticks",
        flush=True,
    )
    started = time.perf_counter()
    trades: list[dict] = []
    windows: dict[str, dict] = {}
    for key, start, end, days in WINDOWS:
        if only and key not in only:
            continue
        sessions, source, dataset = prepare_dataset(
            base, days=days, start=date.fromisoformat(start)
        )
        result = _simulate(cfg, sessions, source, f"val-{vid}-{regime}-{key}", dataset)
        for t in result["trades"]:
            # Se conserva el registro completo (compute_stats lo necesita) y se
            # añaden ventana y sesión para poder parear por día.
            record = json.loads(json.dumps(t, default=str))
            record["window"] = key
            record["session"] = et_date(int(t["exit_ts"])).isoformat()
            record["entry_ts"] = int(t["entry_ts"])
            record["exit_ts"] = int(t["exit_ts"])
            record["pnl"] = round(float(t["pnl"]), 2)
            trades.append(record)
        windows[key] = {
            "sessions": [session_key(s) for s in sessions],
            "trades": len(result["trades"]),
            "net": round(float(result["metrics"].get("net_profit") or 0.0), 2),
        }
        print(
            f"[{vid}@{regime}][{key}] {len(sessions)} sesiones, "
            f"{len(result['trades'])} ops, net {windows[key]['net']:.2f}",
            flush=True,
        )
        # Volcado incremental: un fallo posterior no pierde las ventanas hechas.
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(
                {
                    "id": vid,
                    "patch": VARIANTS[vid],
                    "cost_mult": mult,
                    "cost_patch": cost_patch(mult),
                    "config_path": "data/config.json",
                    "config_sha256": sha256_file(ROOT / "data" / "config.json"),
                    "partial": True,
                    "windows": windows,
                    "trades": trades,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    payload = {
        "id": vid,
        "patch": VARIANTS[vid],
        "cost_mult": mult,
        "cost_patch": cost_patch(mult),
        "config_path": "data/config.json",
        "config_sha256": sha256_file(ROOT / "data" / "config.json"),
        "seconds": round(time.perf_counter() - started, 1),
        "windows": windows,
        "aggregate": metrics_of(trades),
        "trades": trades,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"id": vid, "aggregate": payload["aggregate"]}, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------- #
# modo analyze
# --------------------------------------------------------------------------- #
def session_series(dump: dict) -> dict[str, float]:
    series: dict[str, float] = {}
    for t in dump["trades"]:
        series[t["session"]] = series.get(t["session"], 0.0) + float(t["pnl"])
    return series


def analyze_one(base: dict, var: dict, calendar: list[str]) -> dict:
    base_series = session_series(base)
    var_series = session_series(var)
    delta_all = {day: var_series.get(day, 0.0) - base_series.get(day, 0.0) for day in calendar}
    # Una sesión activa es la que tiene operaciones, aunque su P&L sea cero.
    base_sessions = {t["session"] for t in base["trades"]}
    var_sessions = {t["session"] for t in var["trades"]}
    active = [d for d in calendar if d in base_sessions or d in var_sessions]

    block_len = int(math.ceil(math.sqrt(len(calendar)))) if calendar else 1

    per_window = {}
    for key, _start, _end, _days in WINDOWS:
        b_net = sum(float(t["pnl"]) for t in base["trades"] if t["window"] == key)
        v_net = sum(float(t["pnl"]) for t in var["trades"] if t["window"] == key)
        b_tr = sum(1 for t in base["trades"] if t["window"] == key)
        v_tr = sum(1 for t in var["trades"] if t["window"] == key)
        per_window[key] = {
            "base_trades": b_tr,
            "var_trades": v_tr,
            "base_net": round(b_net, 2),
            "var_net": round(v_net, 2),
            "delta_net": round(v_net - b_net, 2),
            "base_metrics": metrics_of([t for t in base["trades"] if t["window"] == key]),
            "var_metrics": metrics_of([t for t in var["trades"] if t["window"] == key]),
        }

    delta_total = sum(per_window[k]["delta_net"] for k in per_window)
    best = max(per_window, key=lambda k: per_window[k]["delta_net"])
    worst = min(per_window, key=lambda k: per_window[k]["delta_net"])
    loo = {}
    for key in per_window:
        rest = delta_total - per_window[key]["delta_net"]
        loo[key] = {
            "removed_window": key,
            "removed_delta": per_window[key]["delta_net"],
            "delta_without_window": round(rest, 2),
            "survives": rest > 0,
        }
    positive = [k for k in per_window if per_window[k]["delta_net"] > 0]

    # Bootstrap sobre el delta pareado por sesión: todas las sesiones del
    # calendario (los días sin operaciones aportan delta 0) y solo activas.
    boot_all = block_bootstrap(
        [delta_all[d] for d in calendar], block_len, BOOTSTRAP_RESAMPLES, BOOTSTRAP_SEED
    )
    boot_active = block_bootstrap(
        [delta_all[d] for d in active], block_len, BOOTSTRAP_RESAMPLES, BOOTSTRAP_SEED
    )

    return {
        "id": var["id"],
        "patch": var["patch"],
        "aggregate_base": base["aggregate"],
        "aggregate_var": var["aggregate"],
        "delta_net": round(
            float(var["aggregate"]["net"]) - float(base["aggregate"]["net"]), 2
        ),
        "delta_ops": int(var["aggregate"]["trades"]) - int(base["aggregate"]["trades"]),
        "delta_pf": round(
            float(var["aggregate"]["pf"] or 0) - float(base["aggregate"]["pf"] or 0), 4
        ),
        "delta_dd": round(
            float(var["aggregate"]["dd"]) - float(base["aggregate"]["dd"]), 2
        ),
        "delta_rdd": round(
            float(var["aggregate"]["rdd"]) - float(base["aggregate"]["rdd"]), 4
        ),
        "windows": per_window,
        "delta_by_window": {k: per_window[k]["delta_net"] for k in per_window},
        "positive_windows": positive,
        "n_positive_windows": len(positive),
        "best_window": best,
        "best_window_delta": per_window[best]["delta_net"],
        "best_window_share_pct": round(
            100.0 * per_window[best]["delta_net"] / delta_total, 2
        )
        if delta_total
        else None,
        "worst_window": worst,
        "worst_window_delta": per_window[worst]["delta_net"],
        "leave_one_window_out": loo,
        "loo_survives_every_window_removed": all(v["survives"] for v in loo.values()),
        "loo_worst_margin": round(min(v["delta_without_window"] for v in loo.values()), 2),
        "bootstrap_delta_all_sessions": boot_all,
        "bootstrap_delta_active_sessions": boot_active,
    }


def cmd_calendar(out: Path) -> int:
    base, _cfg = settings_for(BASE_ID)
    windows: dict[str, list[str]] = {}
    for key, start, _end, days in WINDOWS:
        sessions, _source, _dataset = prepare_dataset(
            base, days=days, start=date.fromisoformat(start)
        )
        windows[key] = [session_key(s) for s in sessions]
        print(f"[calendar][{key}] {len(windows[key])} sesiones", flush=True)
    payload = {
        "schema": "session-calendar-v1",
        "config_sha256": sha256_file(ROOT / "data" / "config.json"),
        "windows": windows,
        "all": [d for key, _s, _e, _d in WINDOWS for d in windows[key]],
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"total {len(payload['all'])} sesiones")
    return 0


def cmd_analyze(out: Path, dumps: list[Path], config_sha: str, calendar_path: Path | None) -> int:
    data: dict[tuple[int, str], dict] = {}
    for path in dumps:
        dump = json.loads(path.read_text(encoding="utf-8"))
        if dump["config_sha256"] != config_sha:
            print(f"ERROR: {path.name} se generó con otra config")
            return 2
        mult = int(dump.get("cost_mult", 1))
        if mult not in COST_BY_MULT:
            print(f"ERROR: {path.name} usa un multiplicador no soportado: {mult}")
            return 2
        key = (mult, dump["id"])
        if key in data:
            print(f"ERROR: dump duplicado para x{mult} / {dump['id']}")
            return 2
        data[key] = dump

    if calendar_path is not None:
        cal = json.loads(calendar_path.read_text(encoding="utf-8"))
        if cal.get("config_sha256") != config_sha:
            print("ERROR: el calendario se generó con otra config")
            return 2
        calendar = list(cal["all"])
    else:
        calendar = sorted({t["session"] for d in data.values() for t in d["trades"]})

    known_sessions = set(calendar)
    for dump in data.values():
        unknown = sorted({t["session"] for t in dump["trades"]} - known_sessions)
        if unknown:
            print(
                f"ERROR: {dump['id']} tiene sesiones fuera del calendario: "
                f"{', '.join(unknown[:3])}"
            )
            return 2

    extra_ids: list[str] = []
    for _m, _vid in sorted(data):
        if _vid not in VARIANTS and _vid not in extra_ids:
            extra_ids.append(_vid)
    mults = [m for m in COST_MULTIPLIERS if any(key[0] == m for key in data)]
    regimes: dict[str, dict] = {}
    for mult in mults:
        base = data.get((mult, BASE_ID))
        if base is None:
            print(f"ERROR: falta la base a coste x{mult}")
            return 2
        results = [
            analyze_one(base, data[(mult, vid)], calendar)
            for vid in (list(VARIANTS) + extra_ids)
            if vid != BASE_ID and (mult, vid) in data
        ]
        regimes[f"x{mult}"] = {
            "cost_mult": mult,
            "cost_patch": cost_patch(mult),
            "base": base["aggregate"],
            "results": results,
        }

    comparison: list[dict] = []
    for vid in (list(VARIANTS) + extra_ids):
        if vid == BASE_ID:
            continue
        patch = VARIANTS.get(vid)
        if patch is None:
            patch = next(
                (data[(mult, vid)]["patch"] for mult in mults if (mult, vid) in data),
                {},
            )
        row: dict = {"id": vid, "patch": patch}
        for mult in mults:
            r = next((x for x in regimes[f"x{mult}"]["results"] if x["id"] == vid), None)
            if r is None:
                continue
            boot = r["bootstrap_delta_all_sessions"]
            base_net = float(r["aggregate_base"]["net"])
            row[f"x{mult}"] = {
                "ops": r["aggregate_var"]["trades"],
                "net": r["aggregate_var"]["net"],
                "avg_r": r["aggregate_var"]["avg_r"],
                "pf": r["aggregate_var"]["pf"],
                "dd": r["aggregate_var"]["dd"],
                "rdd": r["aggregate_var"]["rdd"],
                "delta_net": r["delta_net"],
                "delta_pct_of_base": round(100.0 * r["delta_net"] / base_net, 2)
                if base_net
                else None,
                "p_two_sided": boot["p_two_sided"],
                "ci95": boot["ci95"],
                "contains_zero": boot["contains_zero"],
                "survives_bootstrap": not boot["contains_zero"],
                "loo_worst_margin": r["loo_worst_margin"],
                "survives_loo": r["loo_survives_every_window_removed"],
                "n_positive_windows": r["n_positive_windows"],
                "best_window_share_pct": r["best_window_share_pct"],
                "delta_by_window": r["delta_by_window"],
            }
        comparison.append(row)

    payload = {
        "schema": "delta-validation-v2-costs",
        "generated_at": date.today().isoformat(),
        "config_source": "data/config.json",
        "config_sha256": config_sha,
        "base_id": BASE_ID,
        "sessions_evaluated": len(calendar),
        "windows": [w[0] for w in WINDOWS],
        "cost_model": {
            "source": "server/execution.py",
            "commission": "fees = commission_per_contract_side * 2 * qty (ida y vuelta por contrato)",
            "slippage": "min(slippage_ticks, max_slippage_ticks) * tick_size, aplicado en contra en entrada y salida",
            "base_1x": BASE_COST,
            "x2": cost_patch(2)["execution"],
            "applied_together": True,
            "precedent": "queue.json id=cost_x2 y reports/backtest/_manual_stopor025_costx2_w1_w6.py",
        },
        "method": {
            "aggregate": "compute_stats sobre las operaciones de W1-W6 (capital 25.000)",
            "delta": "variante menos base, mismo régimen de coste, mismo dataset, misma simulación",
            "weekly_sensitivity": "delta por ventana W1-W6 y leave-one-window-out",
            "bootstrap": {
                "type": "moving-block bootstrap (circular)",
                "unit": "sesión",
                "paired": True,
                "statistic": "delta neto total",
                "block_length_rule": BLOCK_RULE,
                "resamples": BOOTSTRAP_RESAMPLES,
                "seed": BOOTSTRAP_SEED,
                "confidence": CONFIDENCE,
                "variants": [
                    "todas las sesiones del calendario (días sin operaciones = 0)",
                    "solo sesiones activas (base o variante con operaciones)",
                ],
            },
        },
        "regimes": regimes,
        "comparison": comparison,
        "holdout_used": False,
        "notes": [
            "La base es data/config.json; estas simulaciones no usan el proceso 8765.",
            "Cada régimen re-simula las cuatro corridas: el coste cambia fills, no solo la resta.",
            "El bootstrap remuestrea bloques de sesiones consecutivas con reemplazo circular y recorta la última réplica a n sesiones.",
            "p_two_sided es un p percentil (dos colas), no un p exacto.",
        ],
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, reg in regimes.items():
        b = reg["base"]
        print(
            f"[{name}] BASE OPS {b['trades']:>3} net {b['net']:>9.2f} PF {b['pf']:>5} "
            f"DD {b['dd']:>8.2f} Rm {b['avg_r']}",
            flush=True,
        )
        for r in reg["results"]:
            boot = r["bootstrap_delta_all_sessions"]
            print(
                f"[{name}] {r['id']:<16} ops {r['aggregate_var']['trades']:>3} "
                f"net {r['aggregate_var']['net']:>9.2f} Rm {r['aggregate_var']['avg_r']} "
                f"| dNet {r['delta_net']:>9.2f} "
                f"| p {boot['p_two_sided']} "
                f"CI [{boot['ci95']['low']:.2f},{boot['ci95']['high']:.2f}] "
                f"| LOOmin {r['loo_worst_margin']:.2f} "
                f"| +W {r['n_positive_windows']}/6",
                flush=True,
            )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    d = sub.add_parser("dump")
    d.add_argument("--id", required=True)
    d.add_argument("--out", required=True)
    d.add_argument("--only", default="", help="ventanas separadas por coma (W1,W2)")
    d.add_argument(
        "--mult",
        type=int,
        default=1,
        choices=COST_MULTIPLIERS,
        help="régimen de coste: 1=base, 2=doble",
    )
    d.add_argument(
        "--patch",
        default="",
        help="JSON de parche para un id que no está en queue.json (no lo modifica)",
    )
    a = sub.add_parser("analyze")
    a.add_argument("--out", required=True)
    a.add_argument("--dumps", nargs="+", required=True)
    a.add_argument("--calendar", default="")
    c = sub.add_parser("calendar")
    c.add_argument("--out", required=True)
    args = ap.parse_args()

    if args.mode == "dump":
        only = [w.strip() for w in args.only.split(",") if w.strip()]
        if args.patch:
            VARIANTS[args.id] = json.loads(args.patch)
        return cmd_dump(args.id, Path(args.out), only or None, args.mult)
    if args.mode == "calendar":
        return cmd_calendar(Path(args.out))
    paths = [Path(p) for p in args.dumps]
    shas = {
        json.loads(p.read_text(encoding="utf-8"))["config_sha256"] for p in paths
    }
    if len(shas) != 1:
        print("ERROR: los dumps no comparten config_sha256")
        return 2
    cal_path = Path(args.calendar) if args.calendar else None
    return cmd_analyze(Path(args.out), paths, shas.pop(), cal_path)


if __name__ == "__main__":
    raise SystemExit(main())
