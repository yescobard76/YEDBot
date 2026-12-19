"""Re-simulación read-only de las dos variantes post-hoc de la tabla.

No toca el 8765, config, DB, H1 ni locks. Fuente de los patches:
`propuestas_rentabilidad_20261126.json` y `live_base_bootstrap_20261126.json`.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "reports" / "backtest", ROOT / "reports" / "autoloop"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from _manual_common import load  # noqa: E402
from _windows import WINDOWS  # noqa: E402
from server.backtest import _simulate, prepare_dataset  # noqa: E402
from server.config import apply_settings  # noqa: E402

import run_improvement_proposals_20261126 as runner  # noqa: E402
from recompute_common import (  # noqa: E402
    aggregate_variant,
    compare_metrics,
    compare_value,
    metrics_from_result,
    validate_net,
)

LIVE = ROOT / "profiles/live_8765/config.json"
OUT = Path(__file__).resolve().parent / "recomputed_custom.json"
CUSTOM = {
    "next_open_maxwidth_06": {
        "patch": {"orb": {"max_width_pct": 0.6}},
        "fill": "next_open",
        "ttl": 30,
        "time_stop": 0,
    },
    "excl_1130_1230": {
        "patch": {
            "risk": {
                "entry_exclusion_start": "11:30",
                "entry_exclusion_end": "12:30",
            }
        },
        "fill": "next_open",
        "ttl": 30,
        "time_stop": 0,
    },
}
EXPECTED = {
    "next_open_maxwidth_06": {
        "aggregate": {"trades": 52, "net": 2421.74, "pf": 1.44, "dd": 1816.06},
        "oos": {"net": -1403.02},
    },
    "excl_1130_1230": {
        "aggregate": {"trades": 44, "net": 2862.74, "pf": 1.74, "dd": 811.48},
        "oos": None,
    },
}


def run_window(spec: tuple[str, str, str, int]) -> dict:
    key, start, _end, days = spec
    live = load(LIVE)
    sessions, source, dataset = prepare_dataset(
        live, days=days, start=date.fromisoformat(start)
    )
    if len(sessions) != days:
        raise RuntimeError(f"{key}: {len(sessions)} sesiones != {days}")
    out = {}
    for name, custom in CUSTOM.items():
        settings = apply_settings(live, custom["patch"])
        settings.execution.fill_model = custom["fill"]
        runner.CAUSAL = False
        runner.LIMIT_TTL = custom["ttl"]
        runner.TIME_STOP = custom["time_stop"]
        runner.NO_FILLS.clear()
        result = _simulate(settings, sessions, source, name, dataset)
        trades = result["trades"]
        for trade in trades:
            trade["window"] = key
        m = metrics_from_result(result)
        validate_net(f"{name}/{key}", m, trades)
        out[name] = {
            "window": key,
            "metrics": m,
            "trades": [runner.slim_trade(t, key) for t in trades],
        }
    return {"window": key, "dates": [d.isoformat() for d, _ in sessions], "variants": out}


def main() -> int:
    by_window = {}
    with ProcessPoolExecutor(max_workers=2) as pool:
        futures = {pool.submit(run_window, spec): spec for spec in WINDOWS}
        for future in as_completed(futures):
            block = future.result()
            by_window[block["window"]] = block
            print(f"[{block['window']}] listo", flush=True)
    ordered = [by_window[spec[0]] for spec in WINDOWS]
    all_sessions = [date.fromisoformat(d) for block in ordered for d in block["dates"]]
    if len(all_sessions) != 362:
        raise RuntimeError(f"calendario {len(all_sessions)} != 362")

    variants = {}
    failures = []
    for name in CUSTOM:
        variants[name] = aggregate_variant(ordered, name, all_sessions)
        compare_metrics(
            variants[name]["aggregate"],
            EXPECTED[name]["aggregate"],
            f"{name}.aggregate",
            failures,
        )
        expected_oos = EXPECTED[name]["oos"]
        if expected_oos is not None:
            compare_value(
                variants[name]["oos"]["net"],
                expected_oos["net"],
                f"{name}.oos",
                failures,
            )

    payload = {
        "schema": "mejoras-8765-recompute-custom-v1",
        "windows": [spec[0] for spec in WINDOWS],
        "sessions": len(all_sessions),
        "variants": variants,
        "failures": failures,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK {OUT.name} failures={len(failures)}")
    for failure in failures:
        print("FAIL", failure)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
