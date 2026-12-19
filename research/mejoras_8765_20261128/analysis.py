"""Analisis read-only de las 72 operaciones del 8765 y de los candidatos ya medidos.

No escribe en profiles/, data/, H1, locks ni en la DB del bot.
Salidas: segments.json y candidates.json dentro de este directorio.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
ET = ZoneInfo("America/New_York")
INITIAL = 25_000.0

DB_PATH = ROOT / "profiles/live_8765/yedbot.db"
CONFIG_PATH = ROOT / "profiles/live_8765/config.json"
BARS_PATH = ROOT / "data/bars.csv"
FILL_AUDIT_PATH = ROOT / "reports/autoloop/fill_audit_8765_20261126.json"
PROPOSALS_PATH = ROOT / "reports/autoloop/improvement_proposals_20261126.json"
PROPUESTAS_PATH = ROOT / "reports/autoloop/propuestas_rentabilidad_20261126.json"
LIVE_BASE_PATH = ROOT / "reports/autoloop/live_base_bootstrap_20261126.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def max_dd(pnls: list[float], initial: float = INITIAL) -> float:
    equity = initial
    peak = equity
    worst = 0.0
    for pnl in pnls:
        equity += pnl
        peak = max(peak, equity)
        worst = min(worst, equity - peak)
    return -worst


def stats(rows: list[dict], all_rows: list[dict], full_dd: float) -> dict:
    pnls = [float(r["pnl"]) for r in rows]
    gross_profit = sum(p for p in pnls if p > 0)
    gross_loss = -sum(p for p in pnls if p < 0)
    return {
        "n": len(rows),
        "net": round(sum(pnls), 2),
        "pf": round(gross_profit / gross_loss, 4) if gross_loss else None,
        "win_rate": round(100 * sum(p > 0 for p in pnls) / len(pnls), 2) if pnls else 0.0,
        "avg_pnl": round(sum(pnls) / len(pnls), 2) if pnls else 0.0,
        "avg_r": round(sum(float(r["r_multiple"]) for r in rows) / len(rows), 3) if rows else 0.0,
        "gross_profit": round(gross_profit, 2),
        "gross_loss": round(gross_loss, 2),
        "dd_sequence": round(max_dd(pnls), 2),
        "dd_marginal": round(full_dd - max_dd([float(r["pnl"]) for r in all_rows if r not in rows]), 2),
        "share_of_net": round(sum(pnls) / sum(float(r["pnl"]) for r in all_rows) * 100, 2) if sum(float(r["pnl"]) for r in all_rows) else None,
    }


def bucket_hour(hour: float) -> str:
    if hour < 11:
        return "10:00-10:59"
    if hour < 12:
        return "11:00-11:59"
    if hour < 13:
        return "12:00-12:59"
    if hour < 14:
        return "13:00-13:59"
    return "14:00-15:30"


def bucket_qty(qty: int) -> str:
    if qty <= 2:
        return "1-2"
    if qty <= 4:
        return "3-4"
    if qty <= 6:
        return "5-6"
    return "7-8"


def bucket_duration(minutes: float) -> str:
    if minutes <= 30:
        return "<=30m"
    if minutes <= 120:
        return "31-120m"
    if minutes <= 360:
        return "121-360m"
    return ">360m"


def bucket_stop(ticks: float) -> str:
    if ticks <= 100:
        return "<=100t"
    if ticks <= 200:
        return "101-200t"
    if ticks <= 300:
        return "201-300t"
    return ">300t"


def bucket_width(width: float) -> str:
    if width <= 0.30:
        return "<=0.30%"
    if width <= 0.60:
        return "0.30-0.60%"
    if width <= 0.90:
        return "0.60-0.90%"
    return ">0.90%"


def group(rows: list[dict], key, name: str) -> list[dict]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[str(key(row))].append(row)
    return [
        {"group": k, **stats(v, rows, full_dd)}
        for k, v in sorted(grouped.items(), key=lambda item: item[0])
    ]


# --- lectura read-only -----------------------------------------------------
con = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
trades = [dict(r) for r in con.execute("SELECT * FROM trades ORDER BY entry_ts")]
state = con.execute("SELECT value FROM kv WHERE key='engine_state'").fetchone()
engine_state = json.loads(state[0]) if state else {}
con.close()

fill_audit = load_json(FILL_AUDIT_PATH)
proposals = load_json(PROPOSALS_PATH)
propuestas = load_json(PROPUESTAS_PATH)
live_base = load_json(LIVE_BASE_PATH)
features = {r["signal_id"]: r for r in proposals["feature_analysis"]["rows"]}

if len(trades) != 72 or len(features) != 72:
    raise SystemExit(f"Se esperaban 72 trades y 72 features; hay {len(trades)} y {len(features)}")
missing = [t["signal_id"] for t in trades if t["signal_id"] not in features]
if missing:
    raise SystemExit(f"Faltan features para: {missing}")

for t in trades:
    f = features[t["signal_id"]]
    for key in (
        "group", "window", "entry_et", "entry_hour", "or_width_ticks",
        "or_width_pct", "stop_ticks", "stop_or_ratio", "retest_distance_ticks",
        "entry_delay_min",
    ):
        t[key] = f[key]
    t["dt"] = datetime.fromtimestamp(int(t["entry_ts"]), ET)
    t["session"] = t["dt"].date().isoformat()
    t["month"] = t["dt"].strftime("%Y-%m")
    t["duration_min"] = float(t["duration_sec"]) / 60.0

if round(sum(float(t["pnl"]) for t in trades), 2) != 4883.88:
    raise SystemExit("La suma de P&L no coincide con 4.883,88")

full_dd = max_dd([float(t["pnl"]) for t in trades])
full_stats = stats(trades, trades, full_dd)
days = Counter(t["session"] for t in trades)
gross_loss = -sum(float(t["pnl"]) for t in trades if float(t["pnl"]) < 0)
gross_profit = sum(float(t["pnl"]) for t in trades if float(t["pnl"]) > 0)

segments = {
    "window": group(trades, lambda t: t["window"], "window"),
    "month": group(trades, lambda t: t["month"], "month"),
    "hour": group(trades, lambda t: bucket_hour(float(t["entry_hour"])), "hour"),
    "direction": group(trades, lambda t: t["direction"], "direction"),
    "qty": group(trades, lambda t: bucket_qty(int(t["qty"])), "qty"),
    "duration": group(trades, lambda t: bucket_duration(float(t["duration_min"])), "duration"),
    "stop_ticks": group(trades, lambda t: bucket_stop(float(t["stop_ticks"])), "stop_ticks"),
    "or_width": group(trades, lambda t: bucket_width(float(t["or_width_pct"])), "or_width"),
    "fill_group": group(trades, lambda t: t["group"], "fill_group"),
    "exit_reason": group(trades, lambda t: t["exit_reason"], "exit_reason"),
}

# next_open por grupo de ejecutabilidad: cifras del fill audit/harness
next_by_group = {g["group"]: g for g in propuestas["filters"]["groups"]}
for row in segments["fill_group"]:
    extra = next_by_group.get(row["group"], {})
    row["next_open_net"] = extra.get("next_open_net")
    row["signal_net"] = extra.get("signal_net")

summary = {
    "trades": full_stats,
    "days": len(days),
    "trades_per_day": dict(sorted(Counter(days.values()).items())),
    "top_losses": [
        {k: t[k] for k in ("entry_et", "direction", "qty", "pnl", "r_multiple", "exit_reason", "group", "or_width_pct", "stop_ticks")}
        for t in sorted(trades, key=lambda t: float(t["pnl"]))[:10]
    ],
    "top_wins": [
        {k: t[k] for k in ("entry_et", "direction", "qty", "pnl", "r_multiple", "exit_reason", "group", "or_width_pct", "stop_ticks")}
        for t in sorted(trades, key=lambda t: -float(t["pnl"]))[:10]
    ],
    "top_5_loss_share_pct": round(-sum(sorted(float(t["pnl"]) for t in trades if float(t["pnl"]) < 0)[:5]) / gross_loss * 100, 2),
    "top_10_loss_share_pct": round(-sum(sorted(float(t["pnl"]) for t in trades if float(t["pnl"]) < 0)[:10]) / gross_loss * 100, 2),
    "top_5_win_share_pct": round(sum(sorted((float(t["pnl"]) for t in trades if float(t["pnl"]) > 0), reverse=True)[:5]) / gross_profit * 100, 2),
    "ghost_trades": fill_audit["groups"]["never_fillable_before_exit"]["trades"],
    "ghost_net_signal": fill_audit["groups"]["never_fillable_before_exit"]["net"],
    "ghost_share_signal_pct": fill_audit["groups"]["never_fillable_before_exit"]["share_of_net_pct"],
    "ghost_net_next_open": propuestas["fill"]["ghost_sum_next"],
    "executable_net_next_open": propuestas["fill"]["executable_next"],
    "fill_effect_signal_minus_next": round(
        float(full_stats["net"]) - float(proposals["references"]["live_next_open_1x"]["net"]), 2
    ),
    "fill_effect_artifact_signal_minus_next": propuestas["fill"]["signal_price_minus_next_open"],
}

# --- candidatos: cifras ya medidas en los artefactos ----------------------
ranking = {r["name"]: r for r in proposals["ranking"]}
base = proposals["references"]["live_next_open_1x"]

shortlist = []
for name in ("next_open_retr30", "next_open_tp30", "next_open_retr30_risk080"):
    r = ranking[name]
    shortlist.append({
        "name": name,
        "label": r["label"],
        "rule": r["patch"],
        "ops": r["ops"],
        "net": r["net"],
        "pf": r["pf"],
        "dd": r["dd"],
        "delta_net_vs_next": r["delta_live_net"],
        "delta_pf_vs_next": r["delta_live_pf"],
        "delta_dd_vs_next": r["delta_live_dd"],
        "p_two_sided": (r.get("bootstrap") or {}).get("vs_live_next_open", {}).get("p_two_sided"),
        "ci95": (r.get("bootstrap") or {}).get("vs_live_next_open", {}).get("ci95"),
        "oos_net": (r.get("oos") or {}).get("net"),
        "oos_ops": (r.get("oos") or {}).get("trades"),
        "ops_2x": r.get("ops_2x"),
        "net_2x": r.get("net_2x"),
        "pf_2x": r.get("pf_2x"),
        "dd_2x": r.get("dd_2x"),
        "delta_net_2x": r.get("delta_live_net_2x"),
    })

# exclusion 11:30-12:30 desde el bootstrap de la base viva
excl = None
for cand in live_base["regimes"]["x1"]["candidates"]:
    if cand["id"] == "excl_1130_1230":
        excl = cand
        break
if excl is None:
    raise SystemExit("No se encontro excl_1130_1230")

discarded = []
for name, reason in [
    ("next_open_retr35", "OOS -258,40; p 0,0114 no sobrevive a 32 comparaciones"),
    ("next_open_retr25", "OOS -217,04; IC incluye cero"),
    ("next_open_retr30_tp30", "DD 2.374,48 > 2.000; p 0,2534"),
    ("next_open_tp25", "OOS -215,50; menor neto que TP30"),
    ("next_open_slbuf2", "DD 2.002,94 > 2.000; OOS -43,48"),
    ("next_open_minstop_025", "OOS -681,66; p 0,835"),
    ("next_open_retest16", "OOS -848,72"),
    ("next_open_sl250", "OOS -503,04"),
    ("next_open_maxwidth_10", "Neto -192,06 frente a next_open"),
    ("next_open_smt_off", "Neto -1.222,96; DD 3.092,26"),
    ("next_open_valid150", "Neto -2.515,36; DD 2.748,02"),
    ("next_open_timestop30", "Neto -915,50; OOS +356,76 no compensa"),
    ("next_open_timestop60", "Neto -1.066,00"),
    ("next_open_timestop120", "Neto -273,00"),
    ("next_open_risk080", "Neto -303,44; solo control de riesgo"),
    ("next_open_mc7", "Neto -19,28; DD 2.049,48"),
    ("next_open_mc6", "Neto -38,56; DD 2.044,50"),
]:
    r = ranking.get(name)
    if not r:
        continue
    discarded.append({
        "name": name, "rule": r["patch"], "ops": r["ops"], "net": r["net"],
        "pf": r["pf"], "dd": r["dd"], "delta_net_vs_next": r["delta_live_net"],
        "oos_net": (r.get("oos") or {}).get("net"), "reason": reason,
    })

for row in propuestas["filters"]["rows"]:
    if row["name"] in {"next_open_excl_1200_1400", "next_open_maxwidth_06"}:
        discarded.append({
            "name": row["name"], "rule": row["patch"], "ops": row["ops"], "net": row["net"],
            "pf": row["pf"], "dd": row["dd"], "delta_net_vs_next": row["delta_live_net"],
            "oos_net": row.get("oos_net"),
            "reason": (
                "Exclusion 12-14: neto -538,90" if "excl_1200" in row["name"]
                else "OR <=0,60% post-hoc: +940,12 pero OOS -1.403,02 y p 0,4288"
            ),
        })

discarded.append({
    "name": "excl_1130_1230", "rule": {"risk": {"entry_exclusion_start": "11:30", "entry_exclusion_end": "12:30"}},
    "ops": excl["stats"]["trades"], "net": excl["stats"]["net"], "pf": excl["stats"]["pf"],
    "dd": excl["stats"]["dd"], "delta_net_vs_next": excl["delta_net"],
    "oos_net": None, "reason": "P 0,4268; solo 4/6 ventanas positivas; W1/W4 negativas",
})

# --- verificacion de estado ------------------------------------------------
api = {}
try:
    with urllib.request.urlopen("http://127.0.0.1:8765/api/status", timeout=5) as resp:
        status = json.load(resp)
    api = {
        "status": status.get("status"),
        "mode": status.get("mode"),
        "session": (status.get("session") or {}).get("date"),
        "position": status.get("position"),
        "orders": status.get("orders"),
        "trades": status.get("stats", {}).get("trades"),
        "net_profit": status.get("stats", {}).get("net_profit"),
        "config_sha_expected": "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c",
        "config_sha_actual": sha256(CONFIG_PATH),
        "db_sha_actual": sha256(DB_PATH),
    }
except Exception as exc:  # noqa: BLE001
    api = {"error": repr(exc)}

result = {
    "schema": "mejoras-8765-readonly-20261128-v1",
    "generated_at": datetime.now(ET).isoformat(),
    "sources": {
        "db": {"path": str(DB_PATH.relative_to(ROOT)), "sha256": sha256(DB_PATH)},
        "config": {"path": str(CONFIG_PATH.relative_to(ROOT)), "sha256": sha256(CONFIG_PATH)},
        "bars": {"path": str(BARS_PATH.relative_to(ROOT)), "sha256": sha256(BARS_PATH)},
        "fill_audit": {"path": str(FILL_AUDIT_PATH.relative_to(ROOT)), "sha256": sha256(FILL_AUDIT_PATH)},
        "proposals": {"path": str(PROPOSALS_PATH.relative_to(ROOT)), "sha256": sha256(PROPOSALS_PATH)},
    },
    "engine_state": engine_state,
    "api": api,
    "baseline": {
        "signal_price_db": {"ops": 72, "net": 4883.88, "pf": 1.5499, "dd": 1330.82},
        "next_open": {"ops": base["trades"], "net": base["net"], "pf": base["pf"], "dd": base["dd"], "avg_r": base["avg_r"]},
        "original_next_open": {"ops": 38, "net": 661.44, "pf": 1.13, "dd": 1967.82},
        "delta_vs_original": 820.18,
        "p_two_sided_user_reference": 0.7288,
        "sample": "72 ops; 362 sesiones; W1-W6; sin H1",
    },
    "summary": summary,
    "segments": segments,
    "shortlist": shortlist,
    "discarded": discarded,
    "constraints": {
        "read_only": True,
        "bot_api_mutation": False,
        "config_written": False,
        "db_written": False,
        "h1_touched": False,
        "locks_written": False,
        "writes": ["research/mejoras_8765_20261128/segments.json", "research/mejoras_8765_20261128/candidates.json"],
    },
}

(OUT / "segments.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(OUT / "candidates.json").write_text(json.dumps({"shortlist": shortlist, "discarded": discarded, "baseline": result["baseline"]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print("OK", OUT / "segments.json", OUT / "candidates.json")
print("baseline", result["baseline"])
print("summary", json.dumps(summary, ensure_ascii=False)[:2000])
print("api", api)
print("shortlist")
for row in shortlist:
    print(json.dumps(row, ensure_ascii=False))
print("discarded", len(discarded))
