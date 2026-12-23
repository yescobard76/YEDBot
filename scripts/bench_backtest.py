"""Benchmark del backtest sobre el fixture dorado de tres sesiones.

Uso::

    python scripts/bench_backtest.py
    python scripts/bench_backtest.py --repeat 5
    python scripts/bench_backtest.py --profile
"""

from __future__ import annotations

import argparse
import cProfile
import json
import pstats
import statistics
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server.backtest import run_backtest  # noqa: E402
from server.config import Settings  # noqa: E402

CSV_FIXTURE = ROOT / "tests" / "fixtures" / "bars_mnq_nq_es_1m_3sessions.csv"
GOLDEN_PATH = ROOT / "tests" / "fixtures" / "backtest_golden_3sessions.json"
LOCK_PATH = ROOT / "docs" / "protocolo_backtest.lock.json"


def golden_settings() -> tuple[Settings, int, date]:
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    settings = Settings.model_validate(lock["settings"])
    settings.feed.csv_path = str(CSV_FIXTURE)
    window = golden["window"]
    return settings, int(window["days"]), date.fromisoformat(window["start_date"])


def run_once(settings: Settings, days: int, start: date) -> float:
    t0 = time.perf_counter()
    run_backtest(settings, days, None, "bench-3s", start)
    return time.perf_counter() - t0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark del backtest (fixture 3 sesiones).")
    parser.add_argument("--repeat", type=int, default=3, help="Corridas medidas (default 3).")
    parser.add_argument("--warmup", type=int, default=1, help="Corridas de calentamiento (default 1).")
    parser.add_argument("--profile", action="store_true", help="Muestra cProfile de una corrida.")
    parser.add_argument("--top", type=int, default=25, help="Funciones a mostrar en el perfil.")
    parser.add_argument("--json", action="store_true", help="Salida JSON.")
    args = parser.parse_args(argv)

    settings, days, start = golden_settings()
    for _ in range(max(args.warmup, 0)):
        run_once(settings, days, start)

    times: list[float] = []
    if args.profile:
        profiler = cProfile.Profile()
        profiler.enable()
        elapsed = run_once(settings, days, start)
        profiler.disable()
        times.append(elapsed)
        stats = pstats.Stats(profiler).sort_stats("cumulative")
        stats.print_stats(args.top)
    else:
        for _ in range(max(args.repeat, 1)):
            times.append(run_once(settings, days, start))

    summary = {
        "runs": len(times),
        "min_s": round(min(times), 4),
        "median_s": round(statistics.median(times), 4),
        "mean_s": round(statistics.fmean(times), 4),
        "max_s": round(max(times), 4),
    }
    if args.json:
        print(json.dumps(summary))
    else:
        print(
            f"backtest 3 sesiones · runs={summary['runs']} · "
            f"min={summary['min_s']:.4f}s · median={summary['median_s']:.4f}s · "
            f"mean={summary['mean_s']:.4f}s"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
