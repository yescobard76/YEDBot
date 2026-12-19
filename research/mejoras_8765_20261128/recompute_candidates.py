"""Re-simulación read-only de las variantes publicadas, W1-W6.

No escribe config, DB, H1 ni locks. Usa el mismo `_simulate`, dataset y ventanas
que `reports/autoloop/run_improvement_proposals_20261126.py`, pero guarda el
resultado nuevo únicamente en este directorio de research.

Uso:
    python research/mejoras_8765_20261128/recompute_candidates.py
    python ... --only live_next_open,next_open_retr30,next_open_tp30 --workers 6
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "reports" / "backtest", ROOT / "reports" / "autoloop"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from _manual_common import load, load_original  # noqa: E402
from _windows import WINDOWS  # noqa: E402
from server.backtest import _simulate, prepare_dataset  # noqa: E402
from server.config import apply_settings  # noqa: E402

import run_improvement_proposals_20261126 as runner  # noqa: E402
from recompute_common import (  # noqa: E402
    INITIAL,
    aggregate_variant,
    compare_metrics,
    compare_value,
    metrics_from_result,
    validate_net,
)

LIVE = ROOT / "profiles/live_8765/config.json"
DATASET = ROOT / "data/bars.csv"
EXPECTED = ROOT / "reports/autoloop/improvement_proposals_20261126_1x.json"
OUT = Path(__file__).resolve().parent / "recomputed_1x.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_one_window(spec: tuple[str, str, str, int], only: set[str] | None = None) -> dict:
    key, start, _end, days = spec
    live = load(LIVE)
    original = load_original()
    sessions, source, dataset = prepare_dataset(
        live, days=days, start=date.fromisoformat(start)
    )
    if len(sessions) != days:
        raise RuntimeError(f"{key}: {len(sessions)} sesiones != {days}")
    if str((dataset.get("selected_range") or {}).get("last_et", "")) > "2026-06-30 23:59":
        raise RuntimeError(f"{key}: toca el holdout")

    variants = [
        v for v in runner.variants_1x() if only is None or v.name in only
    ]
    out = {}
    for variant in variants:
        base = live if variant.base == "live" else original
        settings = apply_settings(base, variant.patch)
        settings.execution.fill_model = (
            "signal_price" if variant.fill == "signal_price" else "next_open"
        )
        runner.CAUSAL = variant.fill == "limit"
        runner.LIMIT_TTL = variant.ttl
        runner.TIME_STOP = variant.time_stop
        runner.NO_FILLS.clear()
        result = _simulate(
            settings, sessions, source, variant.name, dataset
        )
        trades = result["trades"]
        for trade in trades:
            trade["window"] = key
        metrics = metrics_from_result(result)
        validate_net(f"{variant.name}/{key}", metrics, trades)
        out[variant.name] = {
            "window": key,
            "metrics": metrics,
            "trades": [runner.slim_trade(t, key) for t in trades],
        }
    return {
        "window": key,
        "dates": [day.isoformat() for day, _ in sessions],
        "variants": out,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    only = {x.strip() for x in args.only.split(",") if x.strip()} or None
    started = time.perf_counter()
    live_hash = sha256(LIVE)
    bars_hash = sha256(DATASET)
    expected = json.loads(EXPECTED.read_text(encoding="utf-8"))
    expected_variants = expected["variants"]
    wanted = set(expected_variants) if only is None else set(only)
    missing = wanted - set(expected_variants)
    if missing:
        raise SystemExit(f"Variantes desconocidas: {sorted(missing)}")

    by_window: dict[str, dict] = {}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(run_one_window, spec, only): spec for spec in WINDOWS}
        for future in as_completed(futures):
            data = future.result()
            by_window[data["window"]] = data
            print(f"[{data['window']}] listo", flush=True)
    ordered = [by_window[spec[0]] for spec in WINDOWS]
    all_sessions = [
        date.fromisoformat(day)
        for block in ordered
        for day in block["dates"]
    ]
    if len(all_sessions) != 362:
        raise RuntimeError(f"calendario {len(all_sessions)} != 362")
    calendar = [day.isoformat() for day in all_sessions]

    variants: dict[str, dict] = {}
    for name in sorted(wanted):
        variants[name] = aggregate_variant(ordered, name, all_sessions)

    failures: list[str] = []
    for name in sorted(wanted):
        compare_metrics(
            variants[name]["aggregate"],
            expected_variants[name]["aggregate"],
            f"{name}.aggregate",
            failures,
        )
        compare_metrics(
            variants[name]["is"],
            expected_variants[name]["is_oos"]["is"],
            f"{name}.is",
            failures,
        )
        compare_metrics(
            variants[name]["oos"],
            expected_variants[name]["is_oos"]["oos"],
            f"{name}.oos",
            failures,
        )

    # Bootstrap idéntico al runner: sesión, bloque 20, 10.000 remuestras, semilla fija.
    live_trades = variants["live_next_open"]["trades"]
    for name in sorted(wanted):
        expected_boot = (expected_variants[name].get("bootstrap") or {}).get(
            "vs_live_next_open"
        )
        if expected_boot:
            actual_boot = runner.bootstrap_delta(
                variants[name]["trades"], live_trades, calendar
            )
            compare_value(
                actual_boot["point"],
                expected_boot["point"],
                f"{name}.bootstrap.point",
                failures,
            )
            compare_value(
                actual_boot["p_two_sided"],
                expected_boot["p_two_sided"],
                f"{name}.bootstrap.p",
                failures,
                tolerance=0.0001,
            )
            variants[name]["bootstrap"] = actual_boot

    payload = {
        "schema": "mejoras-8765-recompute-1x-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "inputs": {
            "live_config": {"path": str(LIVE.relative_to(ROOT)), "sha256": live_hash},
            "bars": {"path": str(DATASET.relative_to(ROOT)), "sha256": bars_hash},
            "expected": {"path": str(EXPECTED.relative_to(ROOT)), "sha256": sha256(EXPECTED)},
            "runner": "reports/autoloop/run_improvement_proposals_20261126.py",
        },
        "scope": {
            "windows": [spec[0] for spec in WINDOWS],
            "sessions": len(all_sessions),
            "initial_capital": INITIAL,
            "fill": "next_open except live_signal_price",
            "cost_mult": 1,
            "holdout_used": False,
        },
        "variants": variants,
        "failures": failures,
        "seconds": round(time.perf_counter() - started, 1),
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK {OUT.relative_to(ROOT)} rows={len(variants)} failures={len(failures)}")
    for failure in failures:
        print("FAIL", failure)
    print("seconds", payload["seconds"])
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
