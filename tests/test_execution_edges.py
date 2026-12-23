"""Ejecución: equity, armado/cancelación, gaps de target y restauración."""

from __future__ import annotations

import math

import pytest

from server.config import Settings
from server.execution import ExecutionEngine
from server.models import Bar, Signal


def _signal(**overrides) -> Signal:
    payload = {
        "id": "sig-1",
        "ts": 100,
        "direction": "long",
        "entry_price": 100.0,
        "stop": 99.0,
        "target": 103.0,
        "qty": 1,
        "risk_amount": 2.0,
        "signal_type": "ORB",
        "entry_reason": "ruptura",
        "reference_level": 100.0,
        "breakout_level": 100.0,
        "meta": {},
    }
    payload.update(overrides)
    return Signal(**payload)


def _bar(ts: int, o: float, h: float, lo: float, c: float) -> Bar:
    return Bar(ts, o, h, lo, c, 0.0)


def test_current_equity_requires_a_real_source_outside_backtest() -> None:
    paper = ExecutionEngine(Settings(), mode="paper")
    with pytest.raises(RuntimeError, match="sin equity real en modo 'paper'"):
        paper.current_equity()

    sourced = ExecutionEngine(Settings(), mode="paper", equity_source=lambda: 12_345.0)
    assert sourced.current_equity() == 12_345.0

    for bad in (0.0, -5.0, float("nan"), float("inf")):
        broken = ExecutionEngine(Settings(), mode="paper", equity_source=lambda value=bad: value)
        with pytest.raises(RuntimeError, match="equity_source no válida"):
            broken.current_equity()

    backtest = ExecutionEngine(Settings(), mode="backtest")
    assert backtest.current_equity() == 25_000.0


def test_arm_ignores_new_signals_while_one_is_pending_or_open() -> None:
    engine = ExecutionEngine(Settings(), mode="backtest")
    first = _signal(id="sig-1")
    second = _signal(id="sig-2")
    engine.arm(first)
    engine.arm(second)
    assert engine.pending_entry is first
    assert len(engine.pending_orders) == 1

    engine.on_bar(_bar(100, 100.0, 100.5, 99.5, 100.0))
    assert engine.position is not None
    assert engine.pending_entry is None

    engine.arm(second)
    assert engine.pending_entry is None
    assert engine.position is not None


def test_cancel_all_and_cancel_pending_entry_report_what_changed() -> None:
    engine = ExecutionEngine(Settings(), mode="backtest")
    assert engine._cancel_pending_entry("sin nada") is False
    assert engine.cancel_all("sin nada") == 0

    engine.arm(_signal())
    assert engine.cancel_all("manual") == 1
    assert engine.pending_entry is None
    assert engine.pending_orders == []

    engine.arm(_signal(id="sig-3"))
    assert engine._cancel_pending_entry("exclusión") is True
    assert engine.pending_entry is None
    assert "sig-3" in engine.seen_signals


def test_manage_position_ignores_bars_before_the_entry() -> None:
    engine = ExecutionEngine(Settings(), mode="backtest")
    engine.arm(_signal())
    engine.on_bar(_bar(100, 100.0, 100.5, 99.5, 100.0))
    assert engine.position is not None

    engine.on_bar(_bar(40, 100.0, 100.0, 50.0, 50.0))
    assert engine.position is not None
    assert engine.closed_trades == []


def test_long_gap_target_fills_at_the_open_without_slippage() -> None:
    engine = ExecutionEngine(Settings(), mode="backtest")
    engine.arm(_signal())
    engine.on_bar(_bar(100, 100.0, 100.5, 99.5, 100.0))
    assert engine.position is not None
    assert engine.position.entry_price == 100.25

    engine.on_bar(_bar(160, 105.0, 106.0, 104.0, 105.0))
    assert engine.position is None
    trade = engine.closed_trades[-1]
    assert trade.exit_reason == "take_profit"
    assert trade.exit_price == 105.0
    assert trade.meta["gap_target"] is True


def test_short_gap_target_fills_at_the_open_without_slippage() -> None:
    engine = ExecutionEngine(Settings(), mode="backtest")
    engine.arm(_signal(direction="short", stop=101.0, target=97.0))
    engine.on_bar(_bar(100, 100.0, 100.5, 99.5, 100.0))
    assert engine.position is not None
    assert engine.position.entry_price == 99.75

    engine.on_bar(_bar(160, 95.0, 96.0, 94.0, 95.0))
    assert engine.position is None
    trade = engine.closed_trades[-1]
    assert trade.exit_reason == "take_profit"
    assert trade.exit_price == 95.0
    assert trade.meta["gap_target"] is True


def test_close_without_position_returns_none() -> None:
    engine = ExecutionEngine(Settings(), mode="backtest")
    assert engine.close(100.0, 100, "manual") is None


def test_restore_position_roundtrips_and_reports_invalid_payloads() -> None:
    events: list[tuple[str, str, str, dict | None]] = []
    engine = ExecutionEngine(
        Settings(),
        emit=lambda level, category, message, data=None: events.append((level, category, message, data)),
        mode="backtest",
    )
    engine.arm(_signal())
    engine.on_bar(_bar(100, 100.0, 100.5, 99.5, 100.0))
    snapshot = engine.position_dict()
    assert snapshot is not None

    restored = ExecutionEngine(Settings(), mode="backtest")
    restored.restore_position(snapshot)
    assert restored.position is not None
    assert restored.position.id == engine.position.id
    assert restored.position.entry_price == engine.position.entry_price
    assert restored.position.qty == engine.position.qty

    restored.restore_position(None)
    assert restored.position is not None

    broken = ExecutionEngine(
        Settings(),
        emit=lambda level, category, message, data=None: events.append((level, category, message, data)),
        mode="backtest",
    )
    broken.restore_position({"id": "solo-id"})
    assert broken.position is None
    assert any(level == "ERROR" and "No se pudo restaurar la posición" in message for level, _, message, _ in events)


def test_orders_snapshot_lists_pending_and_bracket_orders() -> None:
    engine = ExecutionEngine(Settings(), mode="backtest")
    engine.arm(_signal())
    pending = engine.orders_snapshot()
    assert [order["role"] for order in pending] == ["entry"]

    engine.on_bar(_bar(100, 100.0, 100.5, 99.5, 100.0))
    snapshot = engine.orders_snapshot()
    assert {order["role"] for order in snapshot} == {"stop", "target"}
    assert all(math.isfinite(order["limit_price"]) for order in snapshot)
