"""Read-only lab slices: grouping, buckets, small samples and bars."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from server.lab import (
    MIN_SLICE_N,
    SLICE_NOTE,
    build_slices,
    current_config,
    trusted_slices,
)
from server.research_stats import t_statistic
from server.timeutil import timestamp_for


def _trade(
    trade_id: str,
    entry_ts: int,
    *,
    pnl: float = 100.0,
    r_multiple: float = 1.0,
    direction: str = "long",
    exit_reason: str = "take_profit",
    signal_type: str = "ORB+SMT+Retest",
    meta: dict | None = None,
    entry_price: float = 20_000.0,
) -> dict:
    return {
        "id": trade_id,
        "mode": "paper",
        "direction": direction,
        "entry_ts": entry_ts,
        "exit_ts": entry_ts + 600,
        "entry_price": entry_price,
        "exit_price": entry_price + 10.0,
        "pnl": pnl,
        "fees": 1.24,
        "r_multiple": r_multiple,
        "risk_amount": 100.0,
        "signal_type": signal_type,
        "exit_reason": exit_reason,
        "meta": meta or {},
    }


def _bar(ts: int, close: float, spread: float = 1.0, volume: float = 100.0) -> dict:
    return {
        "t": ts,
        "o": close,
        "h": close + spread,
        "l": close - spread,
        "c": close,
        "v": volume,
    }


def test_slices_empty() -> None:
    result = build_slices([])
    assert result["trades"] == 0
    assert result["min_n"] == MIN_SLICE_N
    assert result["bars_used"] is False
    assert all(groups == [] for groups in result["slices"].values())
    assert trusted_slices(result) == []


def test_slices_groups_by_time_side_exit_and_smt() -> None:
    entry_ts = timestamp_for(date(2026, 1, 6), "10:00")
    trades = [
        _trade(f"w{i}", entry_ts, pnl=100.0, r_multiple=1.0, meta={"smt_label": "confirmed"})
        for i in range(15)
    ] + [
        _trade(f"l{i}", entry_ts, pnl=-100.0, r_multiple=-1.0, meta={"smt_label": "confirmed"})
        for i in range(10)
    ]
    result = build_slices(trades)
    assert result["trades"] == 25
    weekday = result["slices"]["weekday"][0]
    assert weekday["key"] == "tue"
    assert weekday["n"] == 25
    assert weekday["mean_r"] == pytest.approx(0.2)
    assert weekday["profit_factor"] == pytest.approx(1.5)
    assert weekday["t_stat"] == pytest.approx(round(t_statistic([1.0] * 15 + [-1.0] * 10), 2))
    assert weekday["insufficient"] is False
    assert weekday["note"] == ""
    assert result["slices"]["hour"][0]["key"] == "10"
    assert result["slices"]["hour"][0]["label"] == "10:00"
    assert result["slices"]["direction"][0]["key"] == "long"
    assert result["slices"]["exit_reason"][0]["key"] == "take_profit"
    assert result["slices"]["smt"][0]["key"] == "confirmed"


def test_slices_marks_small_groups_as_not_enough_data() -> None:
    entry_ts = timestamp_for(date(2026, 1, 6), "10:00")
    trades = [_trade(f"t{i}", entry_ts) for i in range(5)]
    result = build_slices(trades)
    group = result["slices"]["weekday"][0]
    assert group["n"] == 5
    assert group["insufficient"] is True
    assert group["note"] == SLICE_NOTE
    assert trusted_slices(result) == []


def test_slices_uses_bars_for_atr_rsi_and_trend() -> None:
    start = timestamp_for(date(2026, 1, 6), "09:00")
    rising = [_bar(start + i * 60, 100.0 + i, spread=10.0) for i in range(60)]
    entry_ts = start + 60 * 60
    up_trade = _trade("up", entry_ts, entry_price=160.0)
    up = build_slices([up_trade], bars=rising)
    assert up["bars_used"] is True
    assert up["slices"]["atr"][0]["key"] == "high"
    assert up["slices"]["rsi"][0]["key"] == "overbought"
    assert up["slices"]["trend"][0]["key"] == "up"

    falling = [_bar(start + i * 60, 200.0 - i, spread=10.0) for i in range(60)]
    down_trade = _trade("down", entry_ts, entry_price=140.0)
    down = build_slices([down_trade], bars=falling)
    assert down["slices"]["trend"][0]["key"] == "down"
    assert down["slices"]["rsi"][0]["key"] == "oversold"

    flat = [_bar(start + i * 60, 100.0, spread=1.0) for i in range(60)]
    flat_trade = _trade("flat", entry_ts, entry_price=100.0)
    chop = build_slices([flat_trade], bars=flat)
    assert chop["slices"]["atr"][0]["key"] == "low"
    assert chop["slices"]["trend"][0]["key"] == "chop"


def test_slices_meta_fallback_without_bars() -> None:
    entry_ts = timestamp_for(date(2026, 1, 6), "10:00")
    trade = _trade(
        "meta",
        entry_ts,
        entry_price=101.0,
        meta={"atr": 10.0, "rsi": 60.0, "ema": 100.0, "vwap": 99.0, "smt_label": "none"},
    )
    result = build_slices([trade])
    assert result["bars_used"] is False
    assert result["slices"]["atr"][0]["key"] == "mid"
    assert result["slices"]["rsi"][0]["key"] == "high"
    assert result["slices"]["trend"][0]["key"] == "up"
    assert result["slices"]["smt"][0]["key"] == "none"


def test_trusted_slices_skips_unknown_and_small_groups() -> None:
    entry_ts = timestamp_for(date(2026, 1, 6), "10:00")
    unknown = [_trade(f"u{i}", entry_ts) for i in range(25)]
    known = [
        _trade(f"k{i}", entry_ts, meta={"atr": 10.0, "rsi": 60.0, "ema": 100.0, "vwap": 99.0})
        for i in range(25)
    ]
    result = build_slices(unknown + known)
    trusted = trusted_slices(result)
    assert any(item["dimension"] == "trend" and item["group"] == "up" for item in trusted)
    assert not any(item["group"] == "unknown" for item in trusted)
    assert all(item["n"] >= MIN_SLICE_N for item in trusted)


def test_current_config_reads_only_allowed_values(tmp_path: Path) -> None:
    config_dir = tmp_path / "profiles" / "live_8765"
    config_dir.mkdir(parents=True)
    (config_dir / "config.json").write_text(
        json.dumps(
            {
                "strategy": {"or_retracement_pct": 0.382, "tp_rr": 2.0, "retr33_enabled": False},
                "risk": {"max_trades_per_day": 5},
                "smt": {"require_recovery": True},
            }
        ),
        encoding="utf-8",
    )
    values = current_config(tmp_path)
    assert values["strategy"]["or_retracement_pct"] == pytest.approx(0.382)
    assert values["strategy"]["tp_rr"] == pytest.approx(2.0)
    assert "retr33_enabled" not in values["strategy"]
    assert values["risk"]["max_trades_per_day"] == 5
    assert values["smt"]["require_recovery"] is True
