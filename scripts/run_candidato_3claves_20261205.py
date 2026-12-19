"""Corrida aislada del candidato de 3 claves sobre W1-W6.

Control   = viva + `next_open` (ledger de decision: 72 trades, 1.481,62).
Candidato = control + `max_contracts=5` + `min_stop_or_ratio=0.25`.

No escribe la config viva, no abre la DB, no llama a la API, no toca el 8765
ni el holdout: W1-W6 termina el 2026-06-30 y `allow_holdout` no se usa.

Uso:
    python scripts/run_candidato_3claves_20261205.py [--workers 6]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "reports/backtest"
for path in (str(ROOT), str(HARNESS)):
    if path not in sys.path:
        sys.path.insert(0, path)

from _manual_common import MANUAL_PATH, aggregate, fmt, run_windows  # noqa: E402
from server.config import Settings, apply_settings  # noqa: E402
from server.experiments import config_sha256  # noqa: E402

LIVE = ROOT / "profiles/live_8765/config.json"
OUT = (
    ROOT
    / "reports/reconciliacion_riesgo_comunes_20261205"
    / "RUN_CANDIDATO_3CLAVES_20261205.json"
)
INITIAL = 25_000.0
BASE_PATCH = {"execution": {"fill_model": "next_open"}}
CAND_PATCH = {
    "execution": {"fill_model": "next_open"},
    "risk": {"max_contracts": 5, "min_stop_or_ratio": 0.25},
}
VARIANTS = {"control": (LIVE, BASE_PATCH), "candidate": (LIVE, CAND_PATCH)}
NAMES = ["control", "candidate"]
CONTROL = {"trades": 72, "net": 1481.62, "dd": 2054.46, "oos": -668.00}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def arm(blocks: list[dict], name: str, item: dict) -> dict:
    trades = [t for block in blocks for t in block["variants"][name]["trades"]]
    by_window = [
        {
            "window": block["window"],
            "sessions": block["sessions"],
            "first": block["first"],
            "last": block["last"],
            "net": round(float(block["variants"][name]["metrics"]["net_profit"]), 2),
            "trades": len(block["variants"][name]["trades"]),
            "dd": round(float(block["variants"][name]["metrics"]["max_drawdown"]), 2),
            "pf": block["variants"][name]["metrics"]["profit_factor"],
        }
        for block in blocks
    ]
    oos = [row for row in by_window if row["window"] in ("W5", "W6")]
    ex_w4 = [row for row in by_window if row["window"] != "W4"]
    worst = min(trades, key=lambda t: float(t["pnl"]))
    risks = [float(t["risk_amount"]) / INITIAL * 100 for t in trades]
    planned = [
        float(t.get("meta", {}).get("planned_risk_amount") or 0) / INITIAL * 100
        for t in trades
    ]
    ratios = [
        float(t["risk_amount"]) / float(t["meta"]["planned_risk_amount"])
        for t in trades
        if float(t.get("meta", {}).get("planned_risk_amount") or 0) > 0
    ]
    exits: dict[str, int] = {}
    for trade in trades:
        reason = str(trade.get("exit_reason") or "unknown")
        exits[reason] = exits.get(reason, 0) + 1
    stats = item["stats"]
    return {
        "stats": {key: stats.get(key) for key in (
            "trades", "net_profit", "profit_factor", "max_drawdown",
            "max_drawdown_pct", "win_rate", "expectancy", "avg_r", "fees",
        )},
        "oos": {
            "windows": [row["window"] for row in oos],
            "net": round(sum(row["net"] for row in oos), 2),
            "trades": sum(row["trades"] for row in oos),
        },
        "ex_w4": round(sum(row["net"] for row in ex_w4), 2),
        "w4": next(row["net"] for row in by_window if row["window"] == "W4"),
        "by_window": by_window,
        "worst_trade": {
            "pnl": round(float(worst["pnl"]), 2),
            "qty": int(worst["qty"]),
            "risk_pct": round(float(worst["risk_amount"]) / INITIAL * 100, 3),
            "exit_reason": worst.get("exit_reason"),
        },
        "risk": {
            "basis": "initial_capital",
            "max_pct": round(max(risks), 3),
            "max_planned_pct": round(max(planned), 3),
            "max_realized_vs_planned": round(max(ratios), 3),
            "over_1pct": sum(1 for value in risks if value > 1.0),
            "over_2pct": sum(1 for value in risks if value > 2.0),
        },
        "max_qty": item["max_qty"],
        "ops_over_5": item["ops_over_5"],
        "exit_reasons": dict(sorted(exits.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    started = time.perf_counter()
    live_payload = json.loads(LIVE.read_text(encoding="utf-8"))
    candidate_settings = apply_settings(
        Settings.model_validate(live_payload), CAND_PATCH
    )

    blocks = run_windows(VARIANTS, MANUAL_PATH, workers=args.workers)
    sessions = sum(int(block["sessions"]) for block in blocks)
    agg = aggregate(blocks, NAMES)
    arms = {name: arm(blocks, name, agg[name]) for name in NAMES}

    control = arms["control"]
    checks = {
        "trades": control["stats"]["trades"] == CONTROL["trades"],
        "net": abs(float(control["stats"]["net_profit"]) - CONTROL["net"]) <= 0.05,
        "dd": abs(float(control["stats"]["max_drawdown"]) - CONTROL["dd"]) <= 1.0,
        "oos": abs(control["oos"]["net"] - CONTROL["oos"]) <= 0.05,
        "sessions": sessions == 362,
    }
    reproduced = all(checks.values())

    candidate = arms["candidate"]
    deltas = {
        "trades": candidate["stats"]["trades"] - control["stats"]["trades"],
        "net": round(candidate["stats"]["net_profit"] - control["stats"]["net_profit"], 2),
        "dd": round(candidate["stats"]["max_drawdown"] - control["stats"]["max_drawdown"], 2),
        "pf": round(
            (candidate["stats"]["profit_factor"] or 0)
            - (control["stats"]["profit_factor"] or 0),
            4,
        ),
        "win_rate": round(
            (candidate["stats"]["win_rate"] or 0) - (control["stats"]["win_rate"] or 0), 2
        ),
        "oos": round(candidate["oos"]["net"] - control["oos"]["net"], 2),
        "ex_w4": round(candidate["ex_w4"] - control["ex_w4"], 2),
        "worst": round(
            candidate["worst_trade"]["pnl"] - control["worst_trade"]["pnl"], 2
        ),
        "max_risk": round(
            candidate["risk"]["max_pct"] - control["risk"]["max_pct"], 3
        ),
    }

    blockers = []
    if candidate["oos"]["net"] < 0:
        blockers.append(
            f"OOS interno W5+W6 negativo ({candidate['oos']['net']:+.2f})"
        )
    if candidate["risk"]["max_pct"] > 1.0:
        blockers.append(
            f"riesgo maximo por trade {candidate['risk']['max_pct']:.3f} % > 1 %"
        )
    blockers.append("W5+W6 no es holdout limpio: ya se uso para analisis")
    blockers.append("DD 2x no recalculado en esta corrida")

    payload = {
        "schema": "candidate-3keys-run-20261205-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "purpose": "evaluacion aislada del candidato de 3 claves; no promocion",
        "status": "corrida_aprobada" if reproduced else "corrida_no_valida",
        "inputs": {
            "live_config": {
                "path": LIVE.relative_to(ROOT).as_posix(),
                "sha256": sha256(LIVE),
            },
            "control_patch": BASE_PATCH,
            "candidate_patch": CAND_PATCH,
            "candidate_config_sha256": config_sha256(candidate_settings),
            "candidate_config": candidate_settings.model_dump(),
            "feed": {
                "dataset_base": MANUAL_PATH.relative_to(ROOT).as_posix(),
                "provider": "csv",
                "csv_path": "data/bars.csv",
                "series_mode": "adjusted",
            },
            "windows": [block["window"] for block in blocks],
            "sessions": sessions,
        },
        "control_expected": CONTROL,
        "control_reproduced": checks,
        "control": control,
        "candidate": candidate,
        "deltas": deltas,
        "verdict": {
            "run_approved": reproduced,
            "promotion_approved": False,
            "blockers": blockers,
        },
        "constraints": {
            "live_config_written": False,
            "db_opened": False,
            "api_called": False,
            "process_8765_touched": False,
            "orders_sent": False,
            "holdout_accessed": False,
            "canonical_modified": False,
        },
        "elapsed_s": round(time.perf_counter() - started, 1),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\nARM           ops    net      pf    dd       oos     max_risk%  worst")
    for name in NAMES:
        row = arms[name]
        print(
            f"{name:12s} {row['stats']['trades']:4d} {fmt(row['stats']['net_profit']):>9s} "
            f"{fmt(row['stats']['profit_factor']):>5s} {fmt(row['stats']['max_drawdown']):>8s} "
            f"{row['oos']['net']:>9.2f} {row['risk']['max_pct']:>9.3f} "
            f"{row['worst_trade']['pnl']:>10.2f}"
        )
    print(f"\ncontrol reproducido: {checks}")
    print(f"deltas: {deltas}")
    print(f"JSON: {OUT.relative_to(ROOT).as_posix()}  ({payload['elapsed_s']}s)")
    if not reproduced:
        print("CORRIDA NO VALIDA: el control no reproduce el ledger")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
