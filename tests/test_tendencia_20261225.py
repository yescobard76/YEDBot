"""Tests del pre-registro y del filtro de tendencia H-TREND-2026-12-25."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import scripts.research_tendencia_20261225 as trend
from server.models import Bar, Signal
from server.strategy.strategy import Assess, ORBStrategy

ROOT = Path(__file__).resolve().parents[1]
LOCK_PATH = ROOT / "docs" / "pre_registro_h_trend_20261225.lock.json"
DOC_PATH = ROOT / "docs" / "PRE_REGISTRO_H_TREND_2026-12-25.md"
LIVE_CONFIG = ROOT / "profiles" / "live_8765" / "config.json"


def _lock() -> dict:
    return json.loads(LOCK_PATH.read_text(encoding="utf-8"))


def _bar(ts: int, close: float, volume: float = 100.0) -> Bar:
    return Bar(ts=ts, open=close, high=close + 1.0, low=close - 1.0, close=close, volume=volume)


def _signal(direction: str = "short", ts: int = 1_000_000) -> Signal:
    return Signal(
        id=f"2025-03-17-{direction}-{ts}",
        ts=ts,
        direction=direction,
        entry_price=100.0,
        stop=101.0 if direction == "short" else 99.0,
        target=98.0 if direction == "short" else 102.0,
        qty=0,
        risk_amount=0.0,
        signal_type="ORB+SMT+Retest",
        entry_reason="test",
        reference_level=100.0,
        breakout_level=100.0,
        meta={},
    )


def _assess(signal: Signal | None) -> Assess:
    return Assess(
        session_date="2025-03-17",
        signal=signal,
        phases=[
            {"key": "entry", "label": "Confirmación de entrada", "status": "confirmed", "detail": "", "ts": None}
        ],
    )


def test_ema_series_matches_manual() -> None:
    values = [1.0, 2.0, 3.0, 4.0, 5.0]
    result = trend.ema_series(values, 3)
    assert result[:2] == [None, None]
    assert result[2] == pytest.approx(2.0)
    assert result[3] == pytest.approx(3.0)
    assert result[4] == pytest.approx(4.0)
    assert trend.ema_series(values, 10) == [None] * 5


def test_filter_blocks_rules() -> None:
    ema = {"kind": "ema", "tf": 1, "n": 20}
    vwap = {"kind": "vwap"}
    combo = {"kind": "ema_vwap", "tf": 5, "n": 50}
    assert trend.filter_blocks(ema, "short", 100.0, 99.0, None)[0] is True
    assert trend.filter_blocks(ema, "short", 100.0, 100.0, None)[0] is False
    assert trend.filter_blocks(ema, "short", 100.0, 101.0, None)[0] is False
    assert trend.filter_blocks(ema, "long", 100.0, 101.0, None)[0] is True
    assert trend.filter_blocks(ema, "long", 100.0, 99.0, None)[0] is False
    assert trend.filter_blocks(ema, "long", 100.0, None, None)[0] is False
    assert trend.filter_blocks(vwap, "short", 100.0, None, 99.0)[0] is True
    assert trend.filter_blocks(vwap, "long", 100.0, None, 101.0)[0] is True
    assert trend.filter_blocks(vwap, "short", 100.0, None, 101.0)[0] is False
    assert trend.filter_blocks(combo, "short", 103.0, 101.0, 102.0)[0] is True
    assert trend.filter_blocks(combo, "short", 100.0, 101.0, 99.0)[0] is True
    assert trend.filter_blocks(combo, "short", 100.0, 101.0, None)[0] is False
    assert trend.filter_blocks(combo, "short", 100.0, None, 99.0)[0] is True
    assert trend.filter_blocks({"kind": "none"}, "short", 100.0, 99.0, 99.0)[0] is False


def test_build_indicators_uses_only_completed_buckets_and_resets_vwap() -> None:
    day1 = trend.date(2025, 1, 10)
    day2 = trend.date(2025, 1, 13)
    # 09:00..09:19 ET del 2025-01-10 (timestamps UTC: 14:00..14:19)
    base_ts = 1736517600  # 2025-01-10 09:00 ET
    bars1 = [_bar(base_ts + i * 60, 100.0 + i, volume=10.0) for i in range(20)]
    bars2 = [_bar(base_ts + 3 * 86400 + i * 60, 200.0 + i, volume=10.0) for i in range(20)]
    sessions = [
        (day1, {"NQ": bars1, "MNQ": bars1, "ES": bars1}),
        (day2, {"NQ": bars2, "MNQ": bars2, "ES": bars2}),
    ]
    settings = trend.base_settings()
    indicators = trend.build_indicators(sessions, settings, periods=(3,), timeframes=(1, 5, 15))
    # EMA 5m: el bucket 09:00-09:04 cierra a las 09:05; la EMA de 3 buckets
    # solo existe desde el tercer bucket completo (09:10-09:14).
    ema_5m = indicators["ema"][(5, 3)]["2025-01-10"]
    assert ema_5m[3] is None  # 09:03: el bucket 09:00 aún no cerró
    assert ema_5m[4] is None  # 09:04: primer bucket completo, EMA(3) aún no existe
    assert ema_5m[14] == pytest.approx(109.0)  # SMA(104, 109, 114)
    # VWAP se reinicia cada sesión: primer valor de cada día es su propio cierre típico.
    vwap_day1 = indicators["vwap"]["2025-01-10"]
    vwap_day2 = indicators["vwap"]["2025-01-13"]
    assert vwap_day1[0] == pytest.approx(100.0)
    assert vwap_day2[0] == pytest.approx(200.0)


def test_trend_filtered_strategy_blocks_and_allows(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = trend.base_settings()
    day = "2025-03-17"
    ts = 1742228460
    bars = [_bar(ts - 60, 100.0)]
    indicators = {
        "ema": {(1, 20): {day: [99.0]}},
        "vwap": {day: [None]},
    }
    monkeypatch.setattr(ORBStrategy, "evaluate", lambda self, nq, es, trade_window_open=True: _assess(_signal("short", ts)))
    cache: dict = {}
    blocked: list = []
    strategy = trend.TrendFilteredStrategy(
        settings,
        variant={"kind": "ema", "tf": 1, "n": 20},
        indicators=indicators,
        cache=cache,
        blocked_log=blocked,
    )
    assess = strategy.evaluate(bars, bars, True)
    assert assess.signal is None
    assert assess.reject_code == "trend_filter"
    assert len(blocked) == 1
    assert blocked[0]["signal_id"] == f"2025-03-17-short-{ts}"
    # La segunda evaluación de la misma señal sigue bloqueada y no duplica el registro.
    again = strategy.evaluate(bars, bars, True)
    assert again.signal is None
    assert len(blocked) == 1
    # Una señal alineada con la tendencia pasa.
    indicators["ema"][(1, 20)][day] = [101.0]
    allowed = trend.TrendFilteredStrategy(
        settings,
        variant={"kind": "ema", "tf": 1, "n": 20},
        indicators=indicators,
        cache={},
        blocked_log=[],
    )
    assert allowed.evaluate(bars, bars, True).signal is not None


def test_pre_registro_h_trend_lock_matches_document_and_base_config() -> None:
    lock = _lock()
    assert lock["status"] == "pre_registered_not_executed"
    assert lock["can_execute"] is False
    assert lock["hypothesis_id"] == "H-TREND-2026-12-25"
    assert lock["version"] == "1.0"
    assert lock["created"] == "2026-12-25"
    assert lock["protocol"] == "docs/PRE_REGISTRO_H_TREND_2026-12-25.md"
    assert lock["protocol_sha256"] == hashlib.sha256(DOC_PATH.read_bytes()).hexdigest()
    assert lock["base_config"] == {
        "path": "profiles/live_8765/config.json",
        "sha256": hashlib.sha256(LIVE_CONFIG.read_bytes()).hexdigest(),
    }
    assert lock["base_config"]["sha256"] == "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
    for gate in ("G6", "H4"):
        assert lock["gates"][gate]["max_usd"] == 8750.0
        assert lock["gates"][gate]["pct_initial_capital"] == 35.0
        assert lock["gates"][gate]["modes"] == ["1x", "2x"]
    assert lock["gates"]["YEDBOT"] == {
        "metric": "profit_factor",
        "min_1x": 1.335,
        "min_2x": 1.10,
        "min_trades": 40,
    }
    assert lock["holdout"] == {
        "id": "H1",
        "start": "2026-07-01",
        "end": "2026-10-30",
        "sessions": 85,
        "sealed": True,
        "opened": False,
    }
    payload = {key: value for key, value in lock.items() if key != "payload_sha256"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    assert lock["payload_sha256"] == hashlib.sha256(encoded).hexdigest()


def test_research_variants_match_pre_registration() -> None:
    lock = _lock()
    declared = {item["id"] for item in lock["arms"]["variants"]}
    assert set(trend.VARIANTS) == declared | {"base"}
    assert trend.VARIANTS["base"] == {"kind": "none"}
    assert trend.REPLAY_DATES == ("2025-03-17", "2025-05-12", "2025-05-16")
    assert trend.REPLAY_TRADES["2025-03-17"]["hex"] == "ca0df669782f"
    assert trend.REPLAY_TRADES["2025-05-12"]["hex"] == "845397d293cf"
    assert trend.REPLAY_TRADES["2025-05-16"]["hex"] == "b67c22c497ee"
