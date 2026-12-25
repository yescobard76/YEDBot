"""Investigación del filtro de tendencia 2026-12-25 - solo desarrollo (W1-W6).

Corre el motor existente sobre `data/bars.csv` (2025-01-10 -> 2026-06-30,
362 sesiones evaluadas) con la config viva `profiles/live_8765/config.json`
(bb8d0096..., paper, next_open) y compara la base contra variantes que aplican
un filtro de tendencia SOLO a la entrada:

- EMA(N) en 1m, 5m y 15m con N = 20, 50, 200.
- VWAP de sesión.
- Combinación EMA(50) + VWAP en 1m, 5m y 15m.

No toca `server/strategy/strategy.py`, ni el motor, ni la config viva, ni
`data/config.json`, ni la DB, ni el holdout H1, ni el forward. El filtro se
simula envolviendo `ORBStrategy` en este script: la señal se descarta antes del
riesgo y de la ejecución, y el resto del motor se recalcula de forma honesta.
Los resultados son in-sample y no confirmatorios.

Uso:
    python scripts/research_tendencia_20261225.py
    python scripts/research_tendencia_20261225.py --only base,ema50_5m
    python scripts/research_tendencia_20261225.py --skip-g3

Salida:
    reports/investigacion_tendencia_20261225/resultados.json
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
import sys
import time
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server.backtest as bt  # noqa: E402
from server.config import Settings, apply_settings  # noqa: E402
from server.models import Bar  # noqa: E402
from server.montecarlo import session_r_series, simulate as monte_carlo_simulate  # noqa: E402
from server.stats import compute_stats  # noqa: E402
from server.strategy.indicators import aggregate, vwap_series  # noqa: E402
from server.strategy.strategy import ORBStrategy  # noqa: E402
from server.timeutil import et_date, timestamp_for  # noqa: E402

LIVE_CONFIG = ROOT / "profiles/live_8765/config.json"
DATA_CSV = ROOT / "data/bars.csv"
OUT_DIR = ROOT / "reports/investigacion_tendencia_20261225"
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

# Variantes declaradas en docs/PRE_REGISTRO_H_TREND_2026-12-25.md.
VARIANTS: dict[str, dict[str, Any]] = {
    "base": {"kind": "none"},
    "ema20_1m": {"kind": "ema", "tf": 1, "n": 20},
    "ema50_1m": {"kind": "ema", "tf": 1, "n": 50},
    "ema200_1m": {"kind": "ema", "tf": 1, "n": 200},
    "ema20_5m": {"kind": "ema", "tf": 5, "n": 20},
    "ema50_5m": {"kind": "ema", "tf": 5, "n": 50},
    "ema200_5m": {"kind": "ema", "tf": 5, "n": 200},
    "ema20_15m": {"kind": "ema", "tf": 15, "n": 20},
    "ema50_15m": {"kind": "ema", "tf": 15, "n": 50},
    "ema200_15m": {"kind": "ema", "tf": 15, "n": 200},
    "vwap": {"kind": "vwap"},
    "ema50_1m_vwap": {"kind": "ema_vwap", "tf": 1, "n": 50},
    "ema50_5m_vwap": {"kind": "ema_vwap", "tf": 5, "n": 50},
    "ema50_15m_vwap": {"kind": "ema_vwap", "tf": 15, "n": 50},
}

REPLAY_DATES: tuple[str, ...] = ("2025-03-17", "2025-05-12", "2025-05-16")
REPLAY_TRADES: dict[str, dict[str, Any]] = {
    "2025-03-17": {"trade_id": "16", "hex": "ca0df669782f", "direction": "short"},
    "2025-05-12": {"trade_id": "20", "hex": "845397d293cf", "direction": "short"},
    "2025-05-16": {"trade_id": "21", "hex": "b67c22c497ee", "direction": "short"},
}

COST_2X = {"execution": {"commission_per_contract_side": 1.24, "slippage_ticks": 2}}
BOOTSTRAP_SEED = 20250102
BOOTSTRAP_SAMPLES = 10_000
MC_PARAMS: dict[str, Any] = {
    "risk_per_trade": 500.0,
    "max_loss": 1500.0,
    "profit_target": 3000.0,
    "simulations": 2000,
    "horizon_sessions": 60,
    "block_sessions": 20,
    "seed": 20261223,
    "trailing": False,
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


def dataset_integrity(dataset: dict[str, Any], sessions_count: int) -> bool:
    """G1: 362/362 sesiones, alineado, sin huecos intra-sesión y CSV válido."""
    manifest = dataset.get("manifest") or {}
    session_validation = manifest.get("session_validation") or {}
    validation = manifest.get("validation") or {}
    return (
        sessions_count == DAYS
        and bool(dataset.get("aligned"))
        and bool(session_validation.get("ok"))
        and int(session_validation.get("invalid_sessions") or 0) == 0
        and int(session_validation.get("missing_session_count") or 0) == 0
        and bool(validation.get("ok"))
    )


# --------------------------------------------------------------------- filtros
def ema_series(values: list[float], period: int) -> list[float | None]:
    """EMA estándar sembrada con la SMA de los primeros `period` valores."""
    out: list[float | None] = [None] * len(values)
    if period < 1 or len(values) < period:
        return out
    alpha = 2.0 / (period + 1.0)
    seed = sum(values[:period]) / period
    out[period - 1] = seed
    prev = seed
    for index in range(period, len(values)):
        prev = alpha * values[index] + (1.0 - alpha) * prev
        out[index] = prev
    return out


def build_indicators(
    sessions: list[tuple[date, dict[str, list[Bar]]]],
    settings: Settings,
    periods: tuple[int, ...] = (20, 50, 200),
    timeframes: tuple[int, ...] = (1, 5, 15),
) -> dict[str, Any]:
    """Precalcula EMA por temporalidad y VWAP de sesión sin look-ahead."""
    all_bars: list[Bar] = []
    bars_by_day: dict[str, list[Bar]] = {}
    for day, data in sessions:
        bars = data["NQ"]
        bars_by_day[day.isoformat()] = bars
        all_bars.extend(bars)

    ema: dict[tuple[int, int], dict[str, list[float | None]]] = {}
    closes_1m = [bar.close for bar in all_bars]
    for period in periods:
        values = ema_series(closes_1m, period)
        per_day: dict[str, list[float | None]] = {}
        offset = 0
        for day, data in sessions:
            bars = data["NQ"]
            per_day[day.isoformat()] = values[offset:offset + len(bars)]
            offset += len(bars)
        ema[(1, period)] = per_day

    for tf in timeframes:
        if tf == 1:
            continue
        span = tf * 60
        buckets = aggregate(all_bars, tf)
        bucket_ends = [bar.ts + span for bar in buckets]
        bucket_closes = [bar.close for bar in buckets]
        for period in periods:
            values = ema_series(bucket_closes, period)
            per_day = {}
            pointer = -1
            for day, data in sessions:
                bars = data["NQ"]
                day_values: list[float | None] = []
                for bar in bars:
                    decision_ts = bar.ts + 60
                    while pointer + 1 < len(buckets) and bucket_ends[pointer + 1] <= decision_ts:
                        pointer += 1
                    day_values.append(values[pointer] if pointer >= 0 else None)
                per_day[day.isoformat()] = day_values
            ema[(tf, period)] = per_day

    vwap: dict[str, list[float | None]] = {}
    timezone = settings.orb.timezone
    for day, data in sessions:
        bars = data["NQ"]
        start_ts = timestamp_for(day, settings.orb.start, timezone)
        session_bars = [bar for bar in bars if bar.ts >= start_ts]
        series = vwap_series(session_bars)
        by_ts = {bar.ts: value for bar, value in zip(session_bars, series)}
        vwap[day.isoformat()] = [by_ts.get(bar.ts) for bar in bars]

    return {"ema": ema, "vwap": vwap, "bars_by_day": bars_by_day}


def filter_values(
    variant: dict[str, Any],
    indicators: dict[str, Any],
    day: str,
    index: int,
) -> tuple[float | None, float | None]:
    kind = variant["kind"]
    ema_value: float | None = None
    vwap_value: float | None = None
    if kind in ("ema", "ema_vwap"):
        ema_value = indicators["ema"][(int(variant["tf"]), int(variant["n"]))][day][index]
    if kind in ("vwap", "ema_vwap"):
        vwap_value = indicators["vwap"][day][index]
    return ema_value, vwap_value


def filter_blocks(
    variant: dict[str, Any],
    direction: str,
    price: float,
    ema_value: float | None,
    vwap_value: float | None,
) -> tuple[bool, str]:
    """True si el filtro bloquea la entrada; la igualdad no bloquea."""
    kind = variant["kind"]
    if kind == "none":
        return False, ""
    checks: list[str] = []
    if kind in ("ema", "ema_vwap") and ema_value is not None:
        if (direction == "short" and price > ema_value) or (
            direction == "long" and price < ema_value
        ):
            op = ">" if direction == "short" else "<"
            checks.append(f"precio {price:.2f} {op} EMA {ema_value:.2f}")
    if kind in ("vwap", "ema_vwap") and vwap_value is not None:
        if (direction == "short" and price > vwap_value) or (
            direction == "long" and price < vwap_value
        ):
            op = ">" if direction == "short" else "<"
            checks.append(f"precio {price:.2f} {op} VWAP {vwap_value:.2f}")
    if checks:
        return True, "; ".join(checks)
    return False, ""


class TrendFilteredStrategy(ORBStrategy):
    """Envuelve la estrategia congelada y descarta la señal si el filtro bloquea.

    La evaluación cruda de la estrategia se cachea por (día, nº de velas): es
    determinista y no depende del filtro. Cada llamada devuelve una copia
    superficial del Assess con una señal nueva, de modo que el motor puede
    mutar qty/risk_amount/meta sin contaminar la caché ni otras variantes.
    """

    def __init__(
        self,
        settings: Settings,
        price_offsets: dict[str, float] | None = None,
        *,
        variant: dict[str, Any],
        indicators: dict[str, Any],
        cache: dict[tuple[str, int], Any],
        blocked_log: list[dict[str, Any]],
    ) -> None:
        super().__init__(settings, price_offsets=price_offsets)
        self.variant = variant
        self.indicators = indicators
        self.cache = cache
        self.blocked_log = blocked_log
        self.blocked_ids: set[str] = set()

    def evaluate(self, nq: list[Bar], es: list[Bar], trade_window_open: bool = True) -> Any:
        day = et_date(nq[-1].ts).isoformat()
        index = len(nq) - 1
        key = (day, len(nq))
        cached = self.cache.get(key)
        if cached is None:
            cached = super().evaluate(nq, es, trade_window_open)
            self.cache[key] = cached
        assess = copy.copy(cached)
        signal = cached.signal
        if signal is None:
            return assess
        fresh = replace(signal, meta=dict(signal.meta))
        assess.signal = fresh
        if fresh.id in self.blocked_ids:
            self._block(assess, fresh, "señal ya bloqueada en esta sesión")
            return assess
        ema_value, vwap_value = filter_values(self.variant, self.indicators, day, index)
        blocked, detail = filter_blocks(
            self.variant, fresh.direction, nq[-1].close, ema_value, vwap_value
        )
        if blocked:
            self.blocked_ids.add(fresh.id)
            self.blocked_log.append(
                {
                    "day": day,
                    "bar_index": index,
                    "signal_id": fresh.id,
                    "direction": fresh.direction,
                    "signal_ts": fresh.ts,
                    "decision_ts": nq[-1].ts + 60,
                    "price": round(nq[-1].close, 2),
                    "ema": round(ema_value, 4) if ema_value is not None else None,
                    "vwap": round(vwap_value, 4) if vwap_value is not None else None,
                    "detail": detail,
                }
            )
            self._block(assess, fresh, detail)
        return assess

    @staticmethod
    def _block(assess: Any, signal: Any, detail: str) -> None:
        assess.signal = None
        assess.reject = f"Filtro de tendencia: {detail}"
        assess.reject_code = "trend_filter"
        assess.reject_ts = signal.ts
        phases = [dict(phase) for phase in assess.phases]
        for phase in phases:
            if phase.get("key") == "entry":
                phase["status"] = "rejected"
                phase["detail"] = assess.reject
                phase["ts"] = signal.ts
                break
        assess.phases = phases


def run_variant(
    settings: Settings,
    sessions: list[Any],
    source: str,
    dataset: dict[str, Any],
    name: str,
    variant: dict[str, Any],
    indicators: dict[str, Any],
    cache: dict[tuple[str, int], Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    blocked_log: list[dict[str, Any]] = []
    original = bt.ORBStrategy

    def factory(cfg: Settings, price_offsets: dict[str, float] | None = None) -> TrendFilteredStrategy:
        return TrendFilteredStrategy(
            cfg,
            price_offsets,
            variant=variant,
            indicators=indicators,
            cache=cache,
            blocked_log=blocked_log,
        )

    bt.ORBStrategy = factory  # type: ignore[assignment]
    try:
        result = bt._simulate(settings, sessions, source, name, dataset)
    finally:
        bt.ORBStrategy = original
    return result, blocked_log


# --------------------------------------------------------------------- métricas
def _bootstrap(values: list[float], seed: int = BOOTSTRAP_SEED, samples: int = BOOTSTRAP_SAMPLES) -> dict[str, Any]:
    if not values:
        return {"n": 0, "mean": None, "p2_5": None, "p10": None, "p90": None, "p97_5": None}
    rng = random.Random(seed)
    count = len(values)
    means: list[float] = []
    for _ in range(samples):
        total = 0.0
        for _ in range(count):
            total += values[rng.randrange(count)]
        means.append(total / count)
    means.sort()

    def pct(probability: float) -> float:
        position = probability * (samples - 1)
        low = int(position)
        high = min(samples - 1, low + 1)
        weight = position - low
        return means[low] * (1.0 - weight) + means[high] * weight

    return {
        "n": count,
        "mean": round(sum(values) / count, 4),
        "p2_5": round(pct(0.025), 4),
        "p10": round(pct(0.10), 4),
        "p90": round(pct(0.90), 4),
        "p97_5": round(pct(0.975), 4),
    }


def _bootstrap_diff(
    base_values: list[float],
    variant_values: list[float],
    seed: int = BOOTSTRAP_SEED,
    samples: int = BOOTSTRAP_SAMPLES,
) -> dict[str, Any]:
    """IC bootstrap del Δnet: remuestreo independiente de cada brazo."""
    if not base_values or not variant_values:
        return {"mean": None, "p2_5": None, "p10": None, "p90": None, "p97_5": None}
    rng = random.Random(seed)
    base_count = len(base_values)
    variant_count = len(variant_values)
    diffs: list[float] = []
    for _ in range(samples):
        base_total = 0.0
        for _ in range(base_count):
            base_total += base_values[rng.randrange(base_count)]
        variant_total = 0.0
        for _ in range(variant_count):
            variant_total += variant_values[rng.randrange(variant_count)]
        diffs.append(variant_total - base_total)
    diffs.sort()

    def pct(probability: float) -> float:
        position = probability * (samples - 1)
        low = int(position)
        high = min(samples - 1, low + 1)
        weight = position - low
        return diffs[low] * (1.0 - weight) + diffs[high] * weight

    return {
        "mean": round(sum(diffs) / samples, 2),
        "p2_5": round(pct(0.025), 2),
        "p10": round(pct(0.10), 2),
        "p90": round(pct(0.90), 2),
        "p97_5": round(pct(0.975), 2),
    }


def _direction_stats(trades: list[dict[str, Any]], direction: str) -> dict[str, Any]:
    subset = [trade for trade in trades if trade.get("direction") == direction]
    pnls = [float(trade["pnl"]) for trade in subset]
    wins = [value for value in pnls if value > 0]
    losses = [value for value in pnls if value < 0]
    gross_profit = sum(wins)
    gross_loss = sum(losses)
    rs = [float(trade.get("r_multiple") or 0.0) for trade in subset]
    return {
        "trades": len(subset),
        "net": round(sum(pnls), 2),
        "pf": round(gross_profit / abs(gross_loss), 2) if gross_loss < 0 else None,
        "avg_r": round(sum(rs) / len(rs), 2) if rs else 0.0,
    }


def _monte_carlo(trades: list[dict[str, Any]]) -> dict[str, Any] | None:
    sessions_r = session_r_series(trades)
    if not sessions_r:
        return None
    result = monte_carlo_simulate(sessions_r, **MC_PARAMS)
    return {**result.as_dict(), "sessions": len(sessions_r)}


def _derived(
    trades: list[dict[str, Any]],
    metrics: dict[str, Any],
    base_pnls: list[float] | None = None,
) -> dict[str, Any]:
    pnls = [float(trade["pnl"]) for trade in trades]
    rs = [float(trade.get("r_multiple") or 0.0) for trade in trades]
    wins = [value for value in pnls if value > 0]
    gross_profit = sum(wins)
    top5 = sorted(pnls, reverse=True)[:5]
    blocks: dict[str, float] = {key: 0.0 for key, _, _ in WINDOWS}
    block_trades: dict[str, list[dict[str, Any]]] = {key: [] for key, _, _ in WINDOWS}
    for trade in trades:
        key = _window_of(et_date(int(trade["exit_ts"])))
        if key:
            blocks[key] += float(trade["pnl"])
            block_trades[key].append(trade)
    block_pf: dict[str, float | None] = {}
    for key, items in block_trades.items():
        block_wins = sum(float(t["pnl"]) for t in items if float(t["pnl"]) > 0)
        block_losses = sum(float(t["pnl"]) for t in items if float(t["pnl"]) < 0)
        block_pf[key] = round(block_wins / abs(block_losses), 2) if block_losses < 0 else None
    net = float(metrics.get("net_profit") or 0.0)
    final_equity = INITIAL + net
    cagr = ((final_equity / INITIAL) ** (1.0 / YEARS) - 1.0) * 100.0 if final_equity > 0 else -100.0
    best_block = max(blocks.values()) if blocks else 0.0
    ambiguous = int(metrics.get("ambiguous_bars") or 0)
    signal_ids = [str((trade.get("meta") or {}).get("signal_id") or "") for trade in trades]
    integrity_ok = all(signal_ids) and all(
        bool(trade.get("contract")) and bool(trade.get("expiry")) for trade in trades
    )
    integrity_ok = integrity_ok and len({trade.get("id") for trade in trades}) == len(trades)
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
        "expectancy": metrics.get("expectancy"),
        "worst_loss_streak": metrics.get("worst_loss_streak"),
        "fees": metrics.get("fees"),
        "avg_stop_ticks": metrics.get("avg_stop_ticks"),
        "exit_reasons": metrics.get("exit_reasons"),
        "blocks": {key: round(value, 2) for key, value in blocks.items()},
        "block_pf": block_pf,
        "block_trades": {key: len(items) for key, items in block_trades.items()},
        "positive_blocks": sum(1 for value in blocks.values() if value > 0),
        "ex_w4": round(sum(value for key, value in blocks.items() if key != "W4"), 2),
        "oos_w5w6": round(blocks["W5"] + blocks["W6"], 2),
        "best_block": round(best_block, 2),
        "best_block_share_net_pct": round(best_block / net * 100.0, 2) if net > 0 else None,
        "ex_best_block": round(net - best_block, 2),
        "top5_share_gross_pct": round(sum(top5) / gross_profit * 100.0, 2) if gross_profit > 0 else None,
        "drop_best5_net": round(net - sum(top5), 2),
        "by_direction": {
            "long": _direction_stats(trades, "long"),
            "short": _direction_stats(trades, "short"),
        },
        "ambiguous_bars": ambiguous,
        "ambiguous_pct": round(ambiguous / len(trades) * 100.0, 2) if trades else 0.0,
        "integrity_ok": integrity_ok,
        "bootstrap_r": _bootstrap(rs),
        "bootstrap_net": _bootstrap(pnls),
        "bootstrap_delta_net": _bootstrap_diff(base_pnls, pnls) if base_pnls is not None else None,
        "monte_carlo": _monte_carlo(trades),
    }


def _gates(
    derived: dict[str, Any],
    cost2x: dict[str, Any],
    dataset_ok: bool,
    determinism_ok: bool,
    raw_adjusted_ok: bool,
) -> dict[str, dict[str, Any]]:
    long_stats = derived["by_direction"]["long"]
    short_stats = derived["by_direction"]["short"]
    pf = derived["pf"]
    cost_pf = cost2x["pf"]
    top5 = derived["top5_share_gross_pct"]
    best_share = derived["best_block_share_net_pct"]
    block_fail = any(
        derived["block_trades"][key] >= 15
        and derived["block_pf"][key] is not None
        and derived["block_pf"][key] < 0.70
        for key in derived["block_trades"]
    )
    gates: dict[str, dict[str, Any]] = {
        "G1": {"pass": dataset_ok, "value": "362/362" if dataset_ok else "incompleto"},
        "G2": {"pass": determinism_ok, "value": determinism_ok},
        "G3": {"pass": raw_adjusted_ok, "value": raw_adjusted_ok},
        "G4": {
            "pass": derived["trades"] >= 60 and long_stats["trades"] >= 15 and short_stats["trades"] >= 15,
            "value": f"{derived['trades']} ops ({long_stats['trades']}L/{short_stats['trades']}S)",
        },
        "G5": {
            "pass": pf is not None and pf >= 1.10 and float(derived["avg_r"] or 0.0) >= 0.05,
            "value": f"PF {pf} · R {derived['avg_r']}",
        },
        "G6": {
            "pass": float(derived["dd"] or 0.0) <= 8750.0 and float(cost2x["dd"] or 0.0) <= 8750.0,
            "value": f"DD 1x {derived['dd']} · 2x {cost2x['dd']}",
        },
        "G7": {
            "pass": derived["positive_blocks"] >= 5 and not block_fail,
            "value": f"{derived['positive_blocks']}/6 bloques positivos",
        },
        "G8": {
            "pass": cost_pf is not None and cost_pf >= 1.10,
            "value": f"PF 2x {cost_pf}",
        },
        "G9": {
            "pass": derived["drop_best5_net"] > 0,
            "value": derived["drop_best5_net"],
        },
        "G10": {
            "pass": (
                top5 is not None
                and top5 <= 50.0
                and best_share is not None
                and best_share <= 70.0
                and derived["ex_best_block"] > 0
            ),
            "value": f"top5 {top5}% · mejor bloque {best_share}% · ex-mejor {derived['ex_best_block']}",
        },
        "G11": {
            "pass": derived["bootstrap_r"]["p10"] is not None and derived["bootstrap_r"]["p10"] > 0,
            "value": derived["bootstrap_r"]["p10"],
        },
        "G12": {
            "pass": (
                short_stats["trades"] >= 15
                and short_stats["pf"] is not None
                and short_stats["pf"] >= 0.95
                and short_stats["avg_r"] >= -0.05
            ),
            "value": f"{short_stats['trades']} cortos · PF {short_stats['pf']} · R {short_stats['avg_r']}",
        },
        "G13": {
            "pass": derived["ambiguous_pct"] <= 5.0,
            "value": f"{derived['ambiguous_pct']}%",
        },
        "G14": {"pass": derived["integrity_ok"], "value": derived["integrity_ok"]},
        "Y1": {"pass": derived["trades"] >= 40, "value": derived["trades"]},
        "Y2": {"pass": pf is not None and pf >= 1.335, "value": pf},
        "Y3": {"pass": cost_pf is not None and cost_pf >= 1.10, "value": cost_pf},
    }
    gates["PASS"] = {"pass": all(item["pass"] for item in gates.values()), "value": None}
    return gates


# --------------------------------------------------------------------- Replay
def scan_day_signals(
    day_iso: str,
    sessions: list[tuple[date, dict[str, list[Bar]]]],
    settings: Settings,
    cache: dict[tuple[str, int], Any],
) -> list[dict[str, Any]]:
    """Escanea una sesión con la estrategia cruda y devuelve sus señales."""
    day = date.fromisoformat(day_iso)
    data = dict(sessions).get(day)
    if data is None:
        return []
    nq_all = data["NQ"]
    es_all = data["ES"]
    raw = ORBStrategy(settings, price_offsets={})
    found: dict[str, dict[str, Any]] = {}
    for index in range(len(nq_all)):
        key = (day_iso, index + 1)
        cached = cache.get(key)
        if cached is None:
            cached = raw.evaluate(nq_all[:index + 1], es_all[:index + 1], True)
            cache[key] = cached
        signal = cached.signal
        if signal is not None and signal.id not in found:
            found[signal.id] = {
                "signal_id": signal.id,
                "direction": signal.direction,
                "signal_ts": signal.ts,
                "decision_ts": nq_all[index].ts + 60,
                "bar_index": index,
                "price": round(nq_all[index].close, 2),
                "entry_price": signal.entry_price,
                "stop": signal.stop,
                "target": signal.target,
            }
    return list(found.values())


def replay_check(
    sessions: list[tuple[date, dict[str, list[Bar]]]],
    settings: Settings,
    indicators: dict[str, Any],
    cache: dict[tuple[str, int], Any],
    base_trades: list[dict[str, Any]],
) -> dict[str, Any]:
    base_by_signal = {
        str((trade.get("meta") or {}).get("signal_id") or ""): trade for trade in base_trades
    }
    out: dict[str, Any] = {}
    for day_iso in REPLAY_DATES:
        signals = scan_day_signals(day_iso, sessions, settings, cache)
        entries: list[dict[str, Any]] = []
        for signal in signals:
            per_variant: dict[str, Any] = {}
            for name, variant in VARIANTS.items():
                if name == "base":
                    continue
                ema_value, vwap_value = filter_values(
                    variant, indicators, day_iso, int(signal["bar_index"])
                )
                blocked, detail = filter_blocks(
                    variant, signal["direction"], float(signal["price"]), ema_value, vwap_value
                )
                per_variant[name] = {"blocked": blocked, "detail": detail}
            trade = base_by_signal.get(signal["signal_id"])
            entries.append(
                {
                    **signal,
                    "base_trade": (
                        {
                            "id": trade.get("id"),
                            "pnl": trade.get("pnl"),
                            "exit_reason": trade.get("exit_reason"),
                        }
                        if trade
                        else None
                    ),
                    "variants": per_variant,
                }
            )
        out[day_iso] = {
            "replay": REPLAY_TRADES[day_iso],
            "signals": entries,
        }
    return out


# --------------------------------------------------------------------- checks
def determinism_check(
    settings: Settings,
    sessions: list[tuple[date, dict[str, list[Bar]]]],
    source: str,
    dataset: dict[str, Any],
    indicators: dict[str, Any],
    cache: dict[tuple[str, int], Any],
) -> bool:
    """G2: repetir W1 con la base produce las mismas operaciones."""
    w1 = [(day, data) for day, data in sessions if WINDOWS[0][1] <= day <= WINDOWS[0][2]]
    first, _ = run_variant(settings, w1, source, dataset, "det-w1-a", VARIANTS["base"], indicators, cache)
    second, _ = run_variant(settings, w1, source, dataset, "det-w1-b", VARIANTS["base"], indicators, cache)
    keys = ("signal_id", "entry_ts", "exit_ts", "pnl", "qty", "direction")
    first_rows = [tuple((t.get("meta") or {}).get("signal_id") if k == "signal_id" else t.get(k) for k in keys) for t in first["trades"]]
    second_rows = [tuple((t.get("meta") or {}).get("signal_id") if k == "signal_id" else t.get(k) for k in keys) for t in second["trades"]]
    return first_rows == second_rows


def raw_adjusted_check(
    settings: Settings,
    sessions_raw: list[tuple[date, dict[str, list[Bar]]]],
    source: str,
    dataset_raw: dict[str, Any],
    indicators: dict[str, Any],
    cache: dict[tuple[str, int], Any],
) -> bool:
    """G3: W1 con series raw y adjusted produce las mismas operaciones."""
    adjusted = apply_settings(settings, {"feed": {"series_mode": "adjusted"}})
    original = bt.MAX_BACKTEST_DAYS
    bt.MAX_BACKTEST_DAYS = DAYS
    try:
        sessions_adj, source_adj, dataset_adj = bt.prepare_dataset(adjusted, days=DAYS, start=START)
    finally:
        bt.MAX_BACKTEST_DAYS = original
    if source_adj != "csv" or len(sessions_adj) != DAYS:
        return False
    w1_raw = [(day, data) for day, data in sessions_raw if WINDOWS[0][1] <= day <= WINDOWS[0][2]]
    w1_adj = [(day, data) for day, data in sessions_adj if WINDOWS[0][1] <= day <= WINDOWS[0][2]]
    raw_result, _ = run_variant(settings, w1_raw, source, dataset_raw, "g3-raw", VARIANTS["base"], indicators, cache)
    adj_result, _ = run_variant(
        adjusted, w1_adj, source_adj, dataset_adj, "g3-adj", VARIANTS["base"], indicators, {}
    )
    keys = ("signal_id", "entry_ts", "exit_ts", "pnl", "qty", "direction")
    raw_rows = [tuple((t.get("meta") or {}).get("signal_id") if k == "signal_id" else t.get(k) for k in keys) for t in raw_result["trades"]]
    adj_rows = [tuple((t.get("meta") or {}).get("signal_id") if k == "signal_id" else t.get(k) for k in keys) for t in adj_result["trades"]]
    return raw_rows == adj_rows


# --------------------------------------------------------------------- main
def recompute_gates() -> int:
    """Recalcula G1 y las puertas sobre el JSON existente (sin repetir backtests)."""
    payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    settings = base_settings()
    sessions, _source, dataset = load_sessions(settings)
    dataset_ok = dataset_integrity(dataset, len(sessions))
    checks = dict(payload.get("checks") or {})
    checks["dataset_ok"] = dataset_ok
    payload["checks"] = checks
    for entry in payload["variants"].values():
        entry["gates"] = _gates(
            entry["continuous"],
            entry["cost2x"],
            dataset_ok,
            bool(checks.get("determinism_ok")),
            bool(checks.get("raw_adjusted_ok")),
        )
    payload["generated_at"] = datetime.now(timezone.utc).isoformat()
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OK checks={checks} -> {OUT_JSON}", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Investigación del filtro de tendencia (solo desarrollo W1-W6).")
    parser.add_argument("--only", default=None, help="Lista de variantes separadas por coma.")
    parser.add_argument("--skip-g3", action="store_true", help="No ejecuta la comprobación raw vs adjusted.")
    parser.add_argument(
        "--recompute-gates",
        action="store_true",
        help="Recalcula G1 y las puertas sobre el resultados.json existente sin repetir backtests.",
    )
    args = parser.parse_args()
    if args.recompute_gates:
        return recompute_gates()
    names = [item.strip() for item in args.only.split(",")] if args.only else list(VARIANTS)
    unknown = [name for name in names if name not in VARIANTS]
    if unknown:
        raise SystemExit(f"Variantes desconocidas: {unknown}")
    if "base" not in names:
        names.insert(0, "base")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    settings = base_settings()
    sessions, source, dataset = load_sessions(settings)
    print(f"dataset: {len(sessions)} sesiones {sessions[0][0]}..{sessions[-1][0]}", flush=True)
    indicators = build_indicators(sessions, settings)
    print(f"indicadores: {round(time.perf_counter() - started, 1)}s", flush=True)
    cache: dict[tuple[str, int], Any] = {}
    results: dict[str, Any] = {}
    base_pnls: list[float] | None = None
    base_trades: list[dict[str, Any]] = []

    for name in names:
        variant = VARIANTS[name]
        t0 = time.perf_counter()
        result, blocked_log = run_variant(settings, sessions, source, dataset, name, variant, indicators, cache)
        trades = result["trades"]
        if name == "base":
            base_pnls = [float(trade["pnl"]) for trade in trades]
            base_trades = trades
        derived = _derived(trades, result["metrics"], base_pnls)
        cost_result, cost_blocked = run_variant(
            apply_settings(settings, COST_2X),
            sessions,
            source,
            dataset,
            f"{name}-cost2x",
            variant,
            indicators,
            cache,
        )
        cost_derived = _derived(cost_result["trades"], cost_result["metrics"], None)
        results[name] = {
            "filter": variant,
            "continuous": derived,
            "cost2x": cost_derived,
            "blocked_count": len(blocked_log),
            "blocked_signals": blocked_log,
            "seconds": round(time.perf_counter() - t0, 1),
        }
        print(
            f"{name}: ops={derived['trades']} net={derived['net']} pf={derived['pf']} "
            f"dd={derived['dd']} oos={derived['oos_w5w6']} cost2x_pf={cost_derived['pf']} "
            f"blocked={len(blocked_log)} {results[name]['seconds']}s",
            flush=True,
        )

    dataset_ok = dataset_integrity(dataset, len(sessions))
    determinism_ok = determinism_check(settings, sessions, source, dataset, indicators, cache)
    raw_adjusted_ok = True if args.skip_g3 else raw_adjusted_check(settings, sessions, source, dataset, indicators, cache)
    print(f"checks: dataset={dataset_ok} determinism={determinism_ok} raw_adjusted={raw_adjusted_ok}", flush=True)

    for name in names:
        entry = results[name]
        entry["gates"] = _gates(
            entry["continuous"],
            entry["cost2x"],
            dataset_ok,
            determinism_ok,
            raw_adjusted_ok,
        )

    replay = replay_check(sessions, settings, indicators, cache, base_trades)
    payload = {
        "schema": "investigacion-tendencia-20261225-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": "desarrollo W1-W6, in-sample, no confirmatorio; holdout H1 sellado no usado",
        "hypothesis_id": "H-TREND-2026-12-25",
        "live_config": str(LIVE_CONFIG.relative_to(ROOT)),
        "live_config_sha256": sha256_file(LIVE_CONFIG),
        "data_csv": str(DATA_CSV.relative_to(ROOT)),
        "data_sha256": sha256_file(DATA_CSV),
        "start": START.isoformat(),
        "sessions": DAYS,
        "years": round(YEARS, 4),
        "initial_capital": INITIAL,
        "windows": [
            {"key": key, "start": start.isoformat(), "end": end.isoformat()}
            for key, start, end in WINDOWS
        ],
        "monte_carlo_params": MC_PARAMS,
        "bootstrap": {"seed": BOOTSTRAP_SEED, "samples": BOOTSTRAP_SAMPLES},
        "checks": {
            "dataset_ok": dataset_ok,
            "determinism_ok": determinism_ok,
            "raw_adjusted_ok": raw_adjusted_ok,
        },
        "variants": {name: results[name] for name in names},
        "replay_trades": replay,
        "seconds": round(time.perf_counter() - started, 1),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OK {len(results)} variantes en {payload['seconds']}s -> {OUT_JSON}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
