"""Indicadores y agregación de velas: OHLCV, ATR de Wilder, VWAP y swings."""

from __future__ import annotations

import pytest

from server.models import Bar
from server.strategy.indicators import aggregate, atr, find_swing, true_range, vwap_series


def _bar(ts: int, o: float, h: float, lo: float, c: float, v: float = 0.0) -> Bar:
    return Bar(ts, o, h, lo, c, v)


def test_aggregate_returns_empty_and_passthrough_for_one_minute() -> None:
    assert aggregate([], 5) == []
    bars = [_bar(60, 1, 2, 0.5, 1.5, 10)]
    result = aggregate(bars, 1)
    assert result == bars
    assert result is not bars


def test_aggregate_builds_aligned_buckets_and_drops_the_incomplete_tail() -> None:
    bars = [
        _bar(0, 10, 12, 9, 11, 100),
        _bar(60, 11, 15, 10, 14, 50),
        _bar(120, 14, 14, 8, 9, 25),
        _bar(180, 9, 10, 7, 8, 5),
        _bar(240, 8, 9, 6, 7, 20),
        _bar(300, 7, 8, 5, 6, 30),
        _bar(360, 6, 7, 4, 5, 40),
    ]
    result = aggregate(bars, 5)
    assert len(result) == 1
    bucket = result[0]
    assert bucket.ts == 0
    assert bucket.open == 10
    assert bucket.high == 15
    assert bucket.low == 6
    assert bucket.close == 7
    assert bucket.volume == 200


def test_aggregate_includes_the_last_bucket_when_the_minute_closes_it() -> None:
    bars = [
        _bar(0, 10, 11, 9, 10, 1),
        _bar(60, 10, 11, 9, 10, 1),
        _bar(120, 10, 11, 9, 10, 1),
        _bar(180, 10, 11, 9, 10, 1),
        _bar(240, 10, 11, 9, 10, 1),
        _bar(300, 20, 21, 19, 20, 2),
        _bar(360, 20, 22, 19, 21, 3),
        _bar(420, 21, 23, 20, 22, 4),
        _bar(480, 22, 24, 21, 23, 5),
        _bar(540, 23, 25, 22, 24, 6),
    ]
    result = aggregate(bars, 5)
    assert [b.ts for b in result] == [0, 300]
    assert result[1].open == 20
    assert result[1].high == 25
    assert result[1].low == 19
    assert result[1].close == 24
    assert result[1].volume == 20


def test_true_range_uses_previous_close_when_available() -> None:
    bar = _bar(60, 10, 12, 9, 11)
    assert true_range(None, bar) == 3
    assert true_range(15, bar) == 6
    assert true_range(8, bar) == 4
    assert true_range(11, bar) == 3


def test_atr_returns_none_with_fewer_than_two_bars() -> None:
    assert atr([]) is None
    assert atr([_bar(0, 10, 11, 9, 10)]) is None


def test_atr_averages_when_there_are_fewer_bars_than_the_period() -> None:
    bars = [
        _bar(0, 10, 12, 9, 11),
        _bar(60, 11, 13, 10, 12),
        _bar(120, 12, 14, 11, 13),
    ]
    trs = [3.0, 3.0, 3.0]
    assert atr(bars, period=14) == pytest.approx(sum(trs) / len(trs))


def test_atr_uses_wilder_smoothing_after_the_first_period() -> None:
    bars = [
        _bar(0, 10, 11, 9, 10),    # TR 2 (sin cierre previo)
        _bar(60, 10, 13, 10, 12),  # TR 3
        _bar(120, 12, 13, 11, 12),  # TR 2
        _bar(180, 12, 17, 12, 16),  # TR 5
    ]
    first = (2 + 3 + 2) / 3
    expected = (first * 2 + 5) / 3
    assert atr(bars, period=3) == pytest.approx(expected)


def test_vwap_series_weights_by_volume_and_falls_back_to_close() -> None:
    assert vwap_series([]) == []
    bars = [
        _bar(0, 10, 12, 8, 10, 0),
        _bar(60, 10, 14, 10, 12, 10),
        _bar(120, 12, 16, 12, 14, 30),
    ]
    result = vwap_series(bars)
    assert result[0] == 10
    typical_1 = (14 + 10 + 12) / 3
    typical_2 = (16 + 12 + 14) / 3
    assert result[1] == pytest.approx(typical_1)
    assert result[2] == pytest.approx((typical_1 * 10 + typical_2 * 30) / 40)


def test_vwap_series_treats_negative_volume_as_zero() -> None:
    bars = [_bar(0, 10, 12, 8, 11, -5)]
    assert vwap_series(bars) == [11]


def test_find_swing_requires_enough_bars() -> None:
    bars = [_bar(i * 60, 10, 11, 9, 10) for i in range(6)]
    assert find_swing(bars, "long", depth=3) is None
    assert find_swing(bars, "short", depth=3) is None


def test_find_swing_returns_confirmed_low_and_high() -> None:
    lows = [10, 9, 8, 7, 8, 9, 10, 11]
    bars = [_bar(i * 60, low, low + 1, low, low + 0.5) for i, low in enumerate(lows)]
    assert find_swing(bars, "long", depth=3) == 7

    highs = [10, 11, 12, 13, 12, 11, 10, 9]
    bars = [_bar(i * 60, high - 1, high, high - 1, high - 0.5) for i, high in enumerate(highs)]
    assert find_swing(bars, "short", depth=3) == 13


def test_find_swing_falls_back_to_the_last_window_extreme() -> None:
    rising = [_bar(i * 60, i + 1, i + 2, i + 1, i + 1.5) for i in range(8)]
    assert find_swing(rising, "long", depth=3) == 3
    assert find_swing(rising, "short", depth=3) == 9
