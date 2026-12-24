"""Investigación de rentabilidad 2026-12-24 - solo desarrollo (W1-W6).

Corre el motor existente sobre `data/bars.csv` (2025-01-10 → 2026-06-30,
362 sesiones evaluadas) con la config viva `profiles/live_8765/config.json`
(bb8d0096…, paper, next_open) y una rejilla acotada de variantes de
investigación. No toca `server/`, la config viva, la DB, el holdout ni el
forward. Los resultados son in-sample y no confirmatorios.

Uso:
    python scripts/research_rentabilidad_20261224.py
    python scripts/research_rentabilidad_20261224.py --workers 4 --only retr33,tp35
    python scripts/research_rentabilidad_20261224.py --workers 4 --no-windows --only risk5_cap10_cost2x
    python scripts/research_rentabilidad_20261224.py --merge-only

Salida:
    reports/investigacion_rentabilidad_20261224/resultados.json
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server.backtest as bt  # noqa: E402
from server.config import Settings, apply_settings  # noqa: E402
from server.stats import compute_stats  # noqa: E402
from server.timeutil import et_date  # noqa: E402

LIVE_CONFIG = ROOT / "profiles/live_8765/config.json"
DATA_CSV = ROOT / "data/bars.csv"
OUT_DIR = ROOT / "reports/investigacion_rentabilidad_20261224"
OUT_JSON = OUT_DIR / "resultados.json"

START = date(2025, 1, 10)
DAYS = 362
INITIAL = 25_000.0
YEARS = DAYS / 252.0

WINDOWS: tuple[tuple[str, date, date], ...] = (
    ("W1", date(2025, 1, 10), date(2025, 3, 31)),
    ("W2", date(2025, 4, 1), date(2025, 6, 30)),
    ("W3", date(2025, 7, 1), date(2025, 9, 30)),
    ("W4", date(2025, 10, 1), date(2025, 12, 31)),
    ("W5", date(2026, 1, 1), date(2026, 3, 31)),
    ("W6", date(2026, 4, 1), date(2026, 6, 30)),
)

# Variantes de investigación. Todas parten de la config viva y cambian solo
# las claves indicadas. La rejilla es acotada y se declara antes de correr.
VARIANTS: dict[str, dict[str, Any]] = {
    "base": {},
    "retr33": {"strategy": {"or_retracement_pct": 0.33}},
    "retr34": {"strategy": {"or_retracement_pct": 0.34}},
    "retr30": {"strategy": {"or_retracement_pct": 0.30}},
    "retr40": {"strategy": {"or_retracement_pct": 0.40}},
    "or_mid": {"strategy": {"entry_reference": "or_mid"}},
    "risk1": {"risk": {"risk_per_trade_pct": 1.0}},
    "risk15": {"risk": {"risk_per_trade_pct": 1.5}},
    "risk25": {"risk": {"risk_per_trade_pct": 2.5}},
    "risk30": {"risk": {"risk_per_trade_pct": 3.0}},
    "contracts10": {"risk": {"max_contracts": 10}},
    "contracts5": {"risk": {"max_contracts": 5}},
    "daily_profit3": {"risk": {"max_daily_profit_pct": 3.0}},
    "daily_loss3": {"risk": {"max_daily_loss_pct": 3.0}},
    "size_at_fill": {"risk": {"size_at_fill": True}},
    "trades3": {"risk": {"max_trades_per_day": 3}},
    "window13_15": {"risk": {"trade_window_start": "13:00", "trade_window_end": "15:00"}},
    "window13_1545": {"risk": {"trade_window_start": "13:00"}},
    "excl_1030_1100": {"risk": {"entry_exclusion_start": "10:30", "entry_exclusion_end": "11:00"}},
    "excl_1230_1300": {"risk": {"entry_exclusion_start": "12:30", "entry_exclusion_end": "13:00"}},
    "excl_1200_1400": {"risk": {"entry_exclusion_start": "12:00", "entry_exclusion_end": "14:00"}},
    "tp3": {"strategy": {"tp_rr": 3.0}},
    "tp35": {"strategy": {"tp_rr": 3.5}},
    "sl200": {"risk": {"max_sl_ticks": 200}},
    "sl300": {"risk": {"max_sl_ticks": 300}},
    "trigger_close": {"strategy": {"entry_trigger": "close"}},
    "smt_norecovery": {"smt": {"require_recovery": False}},
    "risk5": {"risk": {"risk_per_trade_pct": 5.0, "max_daily_loss_pct": 15.0, "max_contracts": 25}},
    "risk10": {"risk": {"risk_per_trade_pct": 10.0, "max_daily_loss_pct": 30.0, "max_contracts": 50}},
    "retr33_risk5": {
        "strategy": {"or_retracement_pct": 0.33},
        "risk": {"risk_per_trade_pct": 5.0, "max_daily_loss_pct": 15.0, "max_contracts": 25},
    },
    "retr33_risk10": {
        "strategy": {"or_retracement_pct": 0.33},
        "risk": {"risk_per_trade_pct": 10.0, "max_daily_loss_pct": 30.0, "max_contracts": 50},
    },
    "retr34_risk5": {
        "strategy": {"or_retracement_pct": 0.34},
        "risk": {"risk_per_trade_pct": 5.0, "max_daily_loss_pct": 15.0, "max_contracts": 25},
    },
    "window13_15_risk5": {
        "risk": {
            "trade_window_start": "13:00",
            "trade_window_end": "15:00",
            "risk_per_trade_pct": 5.0,
            "max_daily_loss_pct": 15.0,
            "max_contracts": 25,
        }
    },
    "retr33_window13_15": {
        "strategy": {"or_retracement_pct": 0.33},
        "risk": {"trade_window_start": "13:00", "trade_window_end": "15:00"},
    },
    "retr33_contracts5": {
        "strategy": {"or_retracement_pct": 0.33},
        "risk": {"max_contracts": 5},
    },
    # Complemento HOME-147: riesgo 5 % con tope de 10 contratos (solo cambia
    # risk_per_trade_pct y max_contracts; el resto de la config viva igual).
    "risk5_cap10": {"risk": {"risk_per_trade_pct": 5.0, "max_contracts": 10}},
    "risk5_cap10_dl15": {
        "risk": {"risk_per_trade_pct": 5.0, "max_contracts": 10, "max_daily_loss_pct": 15.0}
    },
    "retr33_risk5_cap10": {
        "strategy": {"or_retracement_pct": 0.33},
        "risk": {"risk_per_trade_pct": 5.0, "max_contracts": 10},
    },
    "retr34_risk5_cap10": {
        "strategy": {"or_retracement_pct": 0.34},
        "risk": {"risk_per_trade_pct": 5.0, "max_contracts": 10},
    },
    "tp35_risk5_cap10": {
        "strategy": {"tp_rr": 3.5},
        "risk": {"risk_per_trade_pct": 5.0, "max_contracts": 10},
    },
    "window13_15_risk5_cap10": {
        "risk": {
            "trade_window_start": "13:00",
            "trade_window_end": "15:00",
            "risk_per_trade_pct": 5.0,
            "max_contracts": 10,
        }
    },
    # Coste 2x (comisión 1,24/lado y slippage 2 ticks) sobre la base y los
    # candidatos que suben el neto.
    "base_cost2x": {
        "execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2}
    },
    "risk5_cap10_cost2x": {
        "risk": {"risk_per_trade_pct": 5.0, "max_contracts": 10},
        "execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2},
    },
    "retr33_cost2x": {
        "strategy": {"or_retracement_pct": 0.33},
        "execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2},
    },
    "retr34_cost2x": {
        "strategy": {"or_retracement_pct": 0.34},
        "execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2},
    },
    "tp35_cost2x": {
        "strategy": {"tp_rr": 3.5},
        "execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2},
    },
    "window13_15_cost2x": {
        "risk": {"trade_window_start": "13:00", "trade_window_end": "15:00"},
        "execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2},
    },
    "retr33_risk5_cap10_cost2x": {
        "strategy": {"or_retracement_pct": 0.33},
        "risk": {"risk_per_trade_pct": 5.0, "max_contracts": 10},
        "execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2},
    },
    "retr34_risk5_cap10_cost2x": {
        "strategy": {"or_retracement_pct": 0.34},
        "risk": {"risk_per_trade_pct": 5.0, "max_contracts": 10},
        "execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2},
    },
    "window13_15_risk5_cap10_cost2x": {
        "risk": {
            "trade_window_start": "13:00",
            "trade_window_end": "15:00",
            "risk_per_trade_pct": 5.0,
            "max_contracts": 10,
        },
        "execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2},
    },
}

# Variantes que además se corren con capital reiniciado por ventana (W1-W6),
# la convención de los informes W1-W6 publicados.
WINDOW_VARIANTS = {
    "base",
    "retr33",
    "retr34",
    "retr30",
    "retr40",
    "or_mid",
    "risk1",
    "risk15",
    "risk25",
    "risk30",
    "contracts10",
    "contracts5",
    "daily_profit3",
    "daily_loss3",
    "size_at_fill",
    "window13_15",
    "excl_1200_1400",
    "tp3",
    "sl200",
    "risk5",
    "retr33_risk5",
    "retr34_risk5",
    "window13_15_risk5",
    "retr33_window13_15",
    "retr33_contracts5",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def base_settings() -> Settings:
    settings = Settings.model_validate_json(LIVE_CONFIG.read_text(encoding="utf-8"))
    return apply_settings(
        settings,
        {"feed": {"csv_path": "data/bars.csv", "series_mode": "raw"}},
    )


def load_sessions(settings: Settings) -> tuple[list[Any], str, dict[str, Any]]:
    original = bt.MAX_BACKTEST_DAYS
    bt.MAX_BACKTEST_DAYS = DAYS
    try:
        sessions, source, dataset = bt.prepare_dataset(settings, days=DAYS, start=START)
    finally:
        bt.MAX_BACKTEST_DAYS = original
    if source != "csv" or len(sessions) != DAYS:
        raise RuntimeError(f"Dataset inesperado: source={source} sessions={len(sessions)}")
    return sessions, source, dataset


def _window_of(day: date) -> str | None:
    for key, start, end in WINDOWS:
        if start <= day <= end:
            return key
    return None


def _derived(trades: list[dict[str, Any]], metrics: dict[str, Any]) -> dict[str, Any]:
    pnls = [float(t["pnl"]) for t in trades]
    wins = [p for p in pnls if p > 0]
    gross_profit = sum(wins)
    top5 = sorted(pnls, reverse=True)[:5]
    blocks: dict[str, float] = {key: 0.0 for key, _, _ in WINDOWS}
    for trade in trades:
        key = _window_of(et_date(int(trade["exit_ts"])))
        if key:
            blocks[key] += float(trade["pnl"])
    net = float(metrics.get("net_profit") or 0.0)
    final_equity = INITIAL + net
    cagr = ((final_equity / INITIAL) ** (1.0 / YEARS) - 1.0) * 100.0 if final_equity > 0 else -100.0
    return {
        "trades": metrics.get("trades"),
        "net": round(net, 2),
        "net_pct": round(net / INITIAL * 100.0, 2),
        "cagr_pct": round(cagr, 2),
        "pf": metrics.get("profit_factor"),
        "dd": metrics.get("max_drawdown"),
        "dd_pct": metrics.get("max_drawdown_pct"),
        "win_rate": metrics.get("win_rate"),
        "avg_r": metrics.get("avg_r"),
        "total_r": metrics.get("total_r"),
        "worst_loss_streak": metrics.get("worst_loss_streak"),
        "fees": metrics.get("fees"),
        "avg_stop_ticks": metrics.get("avg_stop_ticks"),
        "exit_reasons": metrics.get("exit_reasons"),
        "blocks": {key: round(value, 2) for key, value in blocks.items()},
        "ex_w4": round(sum(value for key, value in blocks.items() if key != "W4"), 2),
        "oos_w5w6": round(blocks["W5"] + blocks["W6"], 2),
        "top5_share_gross_pct": round(sum(top5) / gross_profit * 100.0, 2) if gross_profit > 0 else None,
        "drop_best5_net": round(net - sum(top5), 2),
    }


def _run_continuous(
    settings: Settings,
    sessions: list[Any],
    source: str,
    dataset: dict[str, Any],
    name: str,
) -> dict[str, Any]:
    result = bt._simulate(settings, sessions, source, name, dataset)
    trades = result["trades"]
    return _derived(trades, result["metrics"])


def _run_windows(
    settings: Settings,
    sessions: list[Any],
    source: str,
    dataset: dict[str, Any],
    name: str,
) -> dict[str, Any]:
    trades: list[dict[str, Any]] = []
    blocks: dict[str, float] = {}
    for key, start, end in WINDOWS:
        slice_sessions = [(day, data) for day, data in sessions if start <= day <= end]
        result = bt._simulate(settings, slice_sessions, source, f"{name}-{key}", dataset)
        window_trades = result["trades"]
        trades.extend(window_trades)
        blocks[key] = round(sum(float(t["pnl"]) for t in window_trades), 2)
    metrics = compute_stats(trades, INITIAL)
    derived = _derived(trades, metrics)
    derived["blocks"] = blocks
    derived["ex_w4"] = round(sum(value for key, value in blocks.items() if key != "W4"), 2)
    derived["oos_w5w6"] = round(blocks["W5"] + blocks["W6"], 2)
    return derived


def _worker(names: list[str], worker_id: int, run_windows: bool = True) -> dict[str, Any]:
    settings = base_settings()
    sessions, source, dataset = load_sessions(settings)
    partial = OUT_DIR / f"partial_{worker_id}.jsonl"
    out: dict[str, Any] = {}
    for name in names:
        patch = VARIANTS[name]
        started = time.perf_counter()
        try:
            variant = apply_settings(settings, patch) if patch else settings
            entry: dict[str, Any] = {
                "patch": patch,
                "continuous": _run_continuous(variant, sessions, source, dataset, name),
            }
            if run_windows and name in WINDOW_VARIANTS:
                entry["windows"] = _run_windows(variant, sessions, source, dataset, name)
            entry["seconds"] = round(time.perf_counter() - started, 1)
        except Exception as exc:
            entry = {"patch": patch, "error": repr(exc), "seconds": round(time.perf_counter() - started, 1)}
        out[name] = entry
        with partial.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"name": name, **entry}, ensure_ascii=False) + "\n")
            handle.flush()
        print(f"[w{worker_id}] {name} {entry.get('seconds')}s", flush=True)
    return out


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    args = sys.argv[1:]
    workers = 4
    only: list[str] | None = None
    run_windows = True
    merge_only = False
    if "--merge-only" in args:
        merge_only = True
        args.remove("--merge-only")
    if "--no-windows" in args:
        run_windows = False
        args.remove("--no-windows")
    if "--workers" in args:
        idx = args.index("--workers")
        workers = int(args[idx + 1])
        del args[idx : idx + 2]
    if "--only" in args:
        idx = args.index("--only")
        only = [item.strip() for item in args[idx + 1].split(",") if item.strip()]
        del args[idx : idx + 2]
    names = only if only else list(VARIANTS)
    unknown = [name for name in names if name not in VARIANTS]
    if unknown:
        raise SystemExit(f"Variantes desconocidas: {unknown}")
    batches = [names[i::workers] for i in range(workers)]
    started = time.perf_counter()
    results: dict[str, Any] = {}
    if not merge_only:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(_worker, batch, index, run_windows): batch for index, batch in enumerate(batches) if batch}
            for future in as_completed(futures):
                try:
                    results.update(future.result())
                except Exception as exc:
                    print(f"worker failed: {exc!r}", flush=True)
    for partial in sorted(OUT_DIR.glob("partial_*.jsonl")):
        for line in partial.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            name = item.pop("name")
            results[name] = item
    payload = {
        "schema": "investigacion-rentabilidad-20261224-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": "desarrollo W1-W6, in-sample, no confirmatorio; holdout no usado",
        "live_config": str(LIVE_CONFIG.relative_to(ROOT)),
        "live_config_sha256": sha256_file(LIVE_CONFIG),
        "data_csv": str(DATA_CSV.relative_to(ROOT)),
        "data_sha256": sha256_file(DATA_CSV),
        "start": START.isoformat(),
        "sessions": DAYS,
        "years": round(YEARS, 4),
        "initial_capital": INITIAL,
        "variants": {name: results[name] for name in list(VARIANTS) if name in results},
        "seconds": round(
            sum(float(item.get("seconds") or 0.0) for item in results.values())
            if merge_only
            else time.perf_counter() - started,
            1,
        ),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OK {len(payload['variants'])}/{len(VARIANTS)} variantes en {payload['seconds']}s -> {OUT_JSON}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
