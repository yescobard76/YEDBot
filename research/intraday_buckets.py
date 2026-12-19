"""Descomposición intradía del PnL y placebo de ventanas.

Lee un dump de `research/validate_delta.py` (operaciones ya ejecutadas, sin
re-simular nada), agrupa por hora de entrada en ET y calcula:

  * PnL por franjas de 30 minutos,
  * el PnL de los conjuntos que definen las exclusiones propuestas,
  * una rejilla de placebo de ventanas de 2 h desplazadas cada 30 min.

Escribe un JSON trazable y no toca config, DB ni procesos.

Uso:
    python research/intraday_buckets.py \
        --dump reports/autoloop/_delta_dump_manual_base.json \
        --out  reports/autoloop/franjas_intradia_20261125.json
"""

from __future__ import annotations

import argparse
import json
import statistics as stats
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")


def entry_minutes(trade: dict) -> int:
    ts = datetime.fromtimestamp(trade["entry_ts"], tz=timezone.utc).astimezone(ET)
    return ts.hour * 60 + ts.minute


def entry_stamp(trade: dict) -> str:
    return datetime.fromtimestamp(trade["entry_ts"], tz=timezone.utc).astimezone(ET).isoformat()


def summarize(trades: list[dict]) -> dict:
    pnl = [t["pnl"] for t in trades]
    if not pnl:
        return {"ops": 0, "pnl": 0.0, "mean": None, "median": None, "win_rate_pct": None, "r_mean": None}
    return {
        "ops": len(trades),
        "pnl": round(sum(pnl), 2),
        "mean": round(stats.mean(pnl), 2),
        "median": round(stats.median(pnl), 2),
        "win_rate_pct": round(100 * sum(1 for x in pnl if x > 0) / len(pnl), 1),
        "r_mean": round(stats.mean([t["r_multiple"] for t in trades]), 2),
    }


def select(trades: list[dict], start: int, end: int) -> list[dict]:
    return [t for t in trades if start <= entry_minutes(t) < end]


def hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", default="reports/autoloop/_delta_dump_manual_base.json")
    ap.add_argument("--out", default="reports/autoloop/franjas_intradia_20261125.json")
    args = ap.parse_args()

    payload = json.loads(Path(args.dump).read_text(encoding="utf-8"))
    trades = payload["trades"]
    total = round(sum(t["pnl"] for t in trades), 2)

    buckets = []
    for start in range(9 * 60 + 30, 16 * 60, 30):
        rows = select(trades, start, start + 30)
        entry = {"start": hhmm(start), "end": hhmm(start + 30)}
        entry.update(summarize(rows))
        buckets.append(entry)

    sets = {}
    for name, (start, end) in {
        "11:30-12:30": (11 * 60 + 30, 12 * 60 + 30),
        "12:00-14:00": (12 * 60, 14 * 60),
        "11:30-13:30": (11 * 60 + 30, 13 * 60 + 30),
        "12:00-12:30": (12 * 60, 12 * 60 + 30),
        "11:30-12:00": (11 * 60 + 30, 12 * 60),
        "12:30-14:00": (12 * 60 + 30, 14 * 60),
    }.items():
        rows = select(trades, start, end)
        entry = {"start": hhmm(start), "end": hhmm(end)}
        entry.update(summarize(rows))
        entry["pnl_if_excluded"] = round(total - entry["pnl"], 2)
        entry["ops_if_excluded"] = len(trades) - entry["ops"]
        sets[name] = entry

    placebo = []
    for start in range(9 * 60, 15 * 60 + 1, 30):
        rows = select(trades, start, start + 120)
        if len(rows) < 8:
            continue
        entry = {"start": hhmm(start), "end": hhmm(start + 120)}
        entry.update(summarize(rows))
        placebo.append(entry)

    block = select(trades, 12 * 60, 12 * 60 + 30)
    result = {
        "schema": "intraday-buckets-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_dump": args.dump,
        "source_id": payload.get("id"),
        "config_sha256": payload.get("config_sha256"),
        "holdout_used": False,
        "aggregate": {"ops": len(trades), "net": total},
        "buckets_30m_et": buckets,
        "sets": sets,
        "placebo_2h_grid": placebo,
        "worst_block": {
            "range": "12:00-12:30 ET",
            **summarize(block),
            "sessions": sorted({entry_stamp(t)[:10] for t in block}),
            "distinct_sessions": len({entry_stamp(t)[:10] for t in block}),
            "exit_reasons": {r: sum(1 for t in block if t["exit_reason"] == r) for r in {t["exit_reason"] for t in block}},
        },
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"base: {len(trades)} ops, neto {total:.2f}")
    for b in buckets:
        if b["ops"]:
            print(f"  {b['start']}-{b['end']}  n={b['ops']:2d}  pnl={b['pnl']:8.2f}  win={b['win_rate_pct']:5.1f}%")
    print("placebo 2h:")
    for p in placebo:
        print(f"  {p['start']}-{p['end']}  n={p['ops']:2d}  pnl={p['pnl']:8.2f}")
    print(f"escrito: {args.out}")


if __name__ == "__main__":
    main()
