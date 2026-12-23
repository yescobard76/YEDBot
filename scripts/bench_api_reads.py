"""Benchmark de los endpoints de lectura con un dataset sintético grande.

Crea una base temporal con 20 000 operaciones cerradas repartidas en ~2 años,
5 000 eventos, 20 000 puntos de equity y 300 corridas de backtest, y mide el
tiempo de respuesta de los endpoints principales con FastAPI TestClient.

Uso::

    python scripts/bench_api_reads.py
    python scripts/bench_api_reads.py --repeat 7 --json
    python scripts/bench_api_reads.py --trades 5000
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from server.api import router  # noqa: E402
from server.config import Settings  # noqa: E402
from server.db import Store  # noqa: E402
from server.engine import CHART_HISTORY_LIMIT, TradingEngine  # noqa: E402
from server.timeutil import timestamp_for  # noqa: E402

ET = "America/New_York"
SIGNAL_TYPES = ("ORB", "SMT", "ORB+SMT")
EXIT_REASONS = ("take_profit", "stop_loss", "session_close", "trailing_stop")
CONFIG_SHA = "a" * 64


def _sessions(start: date, end: date) -> list[date]:
    days: list[date] = []
    day = start
    while day <= end:
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    return days


def _trade_rows(total: int, rng: random.Random) -> list[tuple]:
    start = date(2025, 1, 2)
    end = date(2026, 12, 18)
    days = _sessions(start, end)
    per_day = max(1, total // len(days))
    rows: list[tuple] = []
    index = 0
    for day in days:
        for slot in range(per_day):
            if index >= total:
                break
            minute = 9 * 60 + 35 + (slot * 9) % 360
            hhmm = f"{minute // 60:02d}:{minute % 60:02d}"
            exit_ts = timestamp_for(day, hhmm, ET)
            duration = rng.randint(120, 3600)
            entry_ts = exit_ts - duration
            direction = "long" if index % 2 == 0 else "short"
            r_multiple = round(rng.gauss(0.08, 1.1), 2)
            risk_amount = 100.0
            pnl = round(r_multiple * risk_amount, 2)
            fees = 1.88
            gross_pnl = round(pnl + fees, 2)
            entry_price = round(20_000.0 + rng.uniform(-400, 400), 2)
            stop = round(entry_price - 20.0, 2) if direction == "long" else round(entry_price + 20.0, 2)
            target = round(entry_price + 40.0, 2) if direction == "long" else round(entry_price - 40.0, 2)
            exit_price = round(entry_price + pnl / 2.0, 2)
            signal_type = SIGNAL_TYPES[index % len(SIGNAL_TYPES)]
            meta = json.dumps(
                {
                    "signal_id": f"sig-{index}",
                    "config_sha256": CONFIG_SHA,
                    "signal_entry": round(entry_price - 0.25, 2),
                    "breakout_level": round(entry_price - 1.0, 2),
                }
            )
            notes = "revisar entrada" if index % 10 == 0 else ""
            tags = "revisar, impulso" if index % 10 == 0 else ""
            screenshot = "capturas/trade.png" if index % 50 == 0 else ""
            rows.append(
                (
                    f"trade-{index:06d}",
                    "paper",
                    f"sig-{index}",
                    "MNQ",
                    direction,
                    1,
                    entry_ts,
                    entry_price,
                    exit_ts,
                    exit_price,
                    stop,
                    target,
                    pnl,
                    gross_pnl,
                    fees,
                    r_multiple,
                    risk_amount,
                    signal_type,
                    "ruptura del rango de apertura",
                    EXIT_REASONS[index % len(EXIT_REASONS)],
                    duration,
                    round(max(r_multiple, 0.0) + 0.2, 2),
                    round(min(r_multiple, 0.0) - 0.2, 2),
                    round(max(r_multiple, 0.0) * risk_amount, 2),
                    round(min(r_multiple, 0.0) * risk_amount, 2),
                    round(rng.uniform(0.0, 40.0), 2),
                    "MNQZ5",
                    "2025-12-19",
                    meta,
                    notes,
                    tags,
                    screenshot,
                )
            )
            index += 1
        if index >= total:
            break
    return rows


def _seed(store: Store, total_trades: int, total_events: int, total_runs: int) -> None:
    rng = random.Random(42)
    rows = _trade_rows(total_trades, rng)
    columns = (
        "id, mode, signal_id, symbol, direction, qty, entry_ts, entry_price, "
        "exit_ts, exit_price, stop, target, pnl, gross_pnl, fees, r_multiple, "
        "risk_amount, signal_type, entry_reason, exit_reason, duration_sec, "
        "mfe_r, mae_r, mfe_usd, mae_usd, open_drawdown, contract, expiry, "
        "meta, notes, tags, screenshot"
    )
    marks = ", ".join("?" for _ in range(32))
    with store._lock:
        store._conn.executemany(
            f"INSERT INTO trades ({columns}) VALUES ({marks})", rows
        )
        base_ms = 1_766_000_000_000
        store._conn.executemany(
            "INSERT INTO events (ts, level, category, message, meta) VALUES (?, ?, ?, ?, ?)",
            [
                (
                    base_ms - (total_events - i) * 1000,
                    ("INFO", "WARNING", "ERROR", "SUCCESS")[i % 4],
                    ("system", "trade", "execution", "config")[i % 4],
                    f"evento sintético {i}",
                    json.dumps({"index": i, "detail": "x" * 40}),
                )
                for i in range(total_events)
            ],
        )
        store._conn.executemany(
            "INSERT INTO equity (ts, equity, mode) VALUES (?, ?, ?)",
            [
                (rows[i % len(rows)][8], 25_000.0 + i * 1.5, "paper")
                for i in range(min(20_000, total_trades))
            ],
        )
        store._conn.commit()

    for i in range(total_runs):
        created = datetime(2025, 1, 2, 10, 0) + timedelta(days=i)
        store.save_backtest(
            {
                "id": f"bt-{i:05d}",
                "created_ts": int(created.timestamp() * 1000),
                "label": f"Backtest sintético {i}",
                "data_source": "csv",
                "dataset": {"id": f"dataset-{i % 5}"},
                "metrics": {
                    "trades": 100 + i,
                    "net_profit": round(rng.uniform(-500, 4000), 2),
                    "max_drawdown_pct": round(rng.uniform(1, 12), 2),
                    "profit_factor": round(rng.uniform(0.8, 2.2), 2),
                },
                "trades": [],
                "equity": [],
                "config": {},
                "experiment": {},
            },
            kind="single",
            label=f"Backtest sintético {i}",
        )


def _fill_chart(engine: TradingEngine) -> None:
    base = timestamp_for(date(2026, 12, 18), "09:30", ET)
    for i in range(CHART_HISTORY_LIMIT):
        price = 20_000.0 + (i % 200) * 0.25
        engine.chart_history.append(
            {
                "t": base + i * 60,
                "o": price,
                "h": round(price + 2.0, 2),
                "l": round(price - 2.0, 2),
                "c": round(price + 0.5, 2),
                "v": 100 + i % 50,
            }
        )


def _cases() -> list[tuple[str, str, str, dict | None]]:
    montecarlo = {
        "risk_per_trade": 100.0,
        "max_loss": 300.0,
        "profit_target": 600.0,
        "horizon_sessions": 60,
        "simulations": 200,
        "block_sessions": 20,
    }
    return [
        ("stats", "GET", "/api/stats", None),
        ("stats period=all", "GET", "/api/stats?period=all", None),
        ("stats period=30d", "GET", "/api/stats?period=30d", None),
        ("stats period=month", "GET", "/api/stats?period=month", None),
        ("stats period=week", "GET", "/api/stats?period=week", None),
        ("stats period=today", "GET", "/api/stats?period=today", None),
        ("trades all limit=100", "GET", "/api/trades?period=all&limit=100", None),
        ("trades 30d limit=100", "GET", "/api/trades?period=30d&limit=100", None),
        (
            "trades filtros",
            "GET",
            "/api/trades?period=all&limit=100&direction=long&result=win&signal_type=ORB",
            None,
        ),
        ("trades offset=5000", "GET", "/api/trades?period=all&limit=100&offset=5000", None),
        (
            "trades rango fechas",
            "GET",
            "/api/trades?date_from=2025-06-01&date_to=2025-12-31&limit=100",
            None,
        ),
        ("chart history 3000", "GET", "/api/chart/history?limit=3000", None),
        ("events limit=200", "GET", "/api/events?limit=200", None),
        ("events level=ERROR", "GET", "/api/events?limit=200&level=ERROR", None),
        ("journal weekly", "GET", "/api/journal/weekly", None),
        ("montecarlo", "POST", "/api/stats/montecarlo", montecarlo),
        ("backtest runs limit=25", "GET", "/api/backtest/runs?limit=25", None),
        (
            "backtest runs filtro",
            "GET",
            "/api/backtest/runs?limit=25&kind=single&label=sint%C3%A9tico",
            None,
        ),
        ("backtest runs offset=100", "GET", "/api/backtest/runs?limit=25&offset=100", None),
        ("system status", "GET", "/api/system/status", None),
        ("status snapshot", "GET", "/api/status", None),
    ]


def run_benchmark(
    trades: int, events: int, runs: int, repeat: int, warmup: int
) -> list[dict]:
    with tempfile.TemporaryDirectory(prefix="yed-bench-") as tmp:
        db_path = Path(tmp) / "bench.db"
        store = Store(db_path)
        engine: TradingEngine | None = None
        try:
            _seed(store, trades, events, runs)
            engine = TradingEngine(store, Settings())
            _fill_chart(engine)
            app = FastAPI()
            app.include_router(router, prefix="/api")
            app.state.engine = engine
            results: list[dict] = []
            with TestClient(app) as client:
                for name, method, url, payload in _cases():
                    for _ in range(max(warmup, 0)):
                        if method == "POST":
                            client.post(url, json=payload)
                        else:
                            client.get(url)
                    samples: list[float] = []
                    for _ in range(max(repeat, 1)):
                        start = time.perf_counter()
                        if method == "POST":
                            response = client.post(url, json=payload)
                        else:
                            response = client.get(url)
                        elapsed = time.perf_counter() - start
                        if response.status_code != 200:
                            raise RuntimeError(
                                f"{method} {url} -> {response.status_code}: {response.text[:200]}"
                            )
                        samples.append(elapsed * 1000)
                    results.append(
                        {
                            "case": name,
                            "median_ms": round(statistics.median(samples), 2),
                            "min_ms": round(min(samples), 2),
                            "max_ms": round(max(samples), 2),
                        }
                    )
            return results
        finally:
            if engine is not None:
                engine.store.close()
            else:
                store.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark de lectura de la API.")
    parser.add_argument("--trades", type=int, default=20_000)
    parser.add_argument("--events", type=int, default=5_000)
    parser.add_argument("--runs", type=int, default=300)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    results = run_benchmark(args.trades, args.events, args.runs, args.repeat, args.warmup)
    if args.json:
        print(json.dumps({"trades": args.trades, "results": results}, indent=2))
    else:
        print(f"dataset: {args.trades} trades | {args.events} events | {args.runs} backtests")
        print(f"{'caso':<28} {'mediana':>10} {'min':>10} {'max':>10}")
        for item in results:
            print(
                f"{item['case']:<28} {item['median_ms']:>8.2f}ms "
                f"{item['min_ms']:>8.2f}ms {item['max_ms']:>8.2f}ms"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
