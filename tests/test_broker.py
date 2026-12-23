"""Tests for the broker interface, simulated broker and engine hook."""

from __future__ import annotations

import asyncio

import pytest

from server.broker import (
    BracketOrder,
    Candle,
    Position,
    SimulatedBroker,
    TopstepXBroker,
    new_order_id,
)
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.market.feed import Tick
from server.models import Bar, Position as EnginePosition, Signal


def candle(ts: int, o: float, h: float, lo: float, c: float, symbol: str = "MNQ") -> Candle:
    return Candle(symbol=symbol, ts=ts, open=o, high=h, low=lo, close=c)


def bracket(
    order_id: str = "ord-1",
    side: str = "buy",
    qty: int = 1,
    entry_type: str = "market",
    entry_price: float | None = None,
    stop: float = 98.0,
    target: float = 104.0,
    symbol: str = "MNQ",
) -> BracketOrder:
    return BracketOrder(
        order_id=order_id,
        symbol=symbol,
        side=side,
        qty=qty,
        entry_type=entry_type,
        entry_price=entry_price,
        stop=stop,
        target=target,
    )


def connected(candles: list[Candle] | None = None) -> SimulatedBroker:
    broker = SimulatedBroker(candles)
    broker.connect()
    return broker


# ------------------------------------------------------------------ basics
def test_connect_reports_clean_state() -> None:
    broker = SimulatedBroker()

    report = broker.connect()

    assert report.ok
    assert report.positions == []
    assert report.orders == []
    assert broker.connected


def test_methods_require_connection() -> None:
    broker = SimulatedBroker()

    with pytest.raises(RuntimeError, match="not connected"):
        broker.positions()
    with pytest.raises(RuntimeError, match="not connected"):
        broker.place_bracket(bracket())


def test_get_candles_returns_last_candles_for_symbol() -> None:
    broker = connected(
        [
            candle(1, 100, 101, 99, 100),
            candle(2, 100, 102, 99, 101, symbol="NQ"),
            candle(3, 101, 103, 100, 102),
        ]
    )

    assert [c.ts for c in broker.get_candles("MNQ", limit=1)] == [3]
    assert [c.ts for c in broker.get_candles("MNQ")] == [1, 3]
    assert broker.get_candles("MNQ", limit=0) == []


def test_market_bracket_fills_at_next_open() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])

    order = broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    assert order.status == "pending"
    assert broker.positions() == []

    broker.add_candle(candle(2, 101, 102, 100, 101))

    positions = broker.positions()
    assert len(positions) == 1
    assert positions[0].direction == "long"
    assert positions[0].qty == 1
    assert positions[0].entry_price == 101
    assert positions[0].stop == 98
    assert positions[0].target == 104
    assert positions[0].order_id == "a"
    fills = broker.fills()
    assert len(fills) == 1
    assert fills[0].kind == "entry"
    assert fills[0].side == "buy"
    assert fills[0].price == 101
    assert broker.open_orders() == []
    assert broker.order("a").status == "open"


def test_limit_bracket_waits_for_touch() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])

    order = broker.place_bracket(
        bracket(order_id="lim", entry_type="limit", entry_price=99.5, stop=98, target=104)
    )
    assert order.status == "pending"

    broker.add_candle(candle(2, 100, 101, 99.8, 100))
    assert broker.positions() == []

    broker.add_candle(candle(3, 100, 100.5, 99.4, 100))
    positions = broker.positions()
    assert len(positions) == 1
    assert positions[0].entry_price == 99.5


def test_limit_entry_does_not_use_pre_entry_open_for_target() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(
        bracket(order_id="lim", entry_type="limit", entry_price=100, stop=98, target=104)
    )

    broker.add_candle(candle(2, 106, 107, 99, 100))

    order = broker.order("lim")
    assert order.entry_fill_price == 100
    assert order.exit_reason == "target"
    assert order.exit_price == 104


def test_short_limit_entry_does_not_use_pre_entry_open_for_target() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(
        bracket(
            order_id="lim",
            side="sell",
            entry_type="limit",
            entry_price=100,
            stop=102,
            target=96,
        )
    )

    broker.add_candle(candle(2, 94, 101, 93, 100))

    order = broker.order("lim")
    assert order.entry_fill_price == 100
    assert order.exit_reason == "target"
    assert order.exit_price == 96


def test_rejects_bad_brackets() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])

    bad = broker.place_bracket(bracket(order_id="bad1", stop=104, target=98))
    assert bad.status == "rejected"
    assert "stop < target" in bad.reason

    bad = broker.place_bracket(bracket(order_id="bad2", stop=101, target=104))
    assert bad.status == "rejected"
    assert "stop < entry < target" in bad.reason

    bad = broker.place_bracket(bracket(order_id="bad3", qty=0))
    assert bad.status == "rejected"
    assert "qty" in bad.reason

    bad = broker.place_bracket(bracket(order_id="bad4", entry_type="limit", entry_price=None))
    assert bad.status == "rejected"
    assert "entry_price" in bad.reason

    with pytest.raises(ValueError, match="order_id"):
        broker.place_bracket(bracket(order_id=""))


def test_one_working_bracket_per_symbol() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])

    first = broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    second = broker.place_bracket(bracket(order_id="b", stop=98, target=104))

    assert first.status == "pending"
    assert second.status == "rejected"
    assert "already has a working order" in second.reason


def test_cancel_pending_order() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))

    assert broker.cancel("a") is True
    assert broker.order("a").status == "cancelled"
    assert broker.open_orders() == []
    assert broker.cancel("a") is False

    broker.add_candle(candle(2, 100, 101, 99, 100))
    assert broker.fills() == []
    assert broker.positions() == []


def test_cancel_open_bracket_returns_false() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    assert broker.cancel("a") is False
    assert len(broker.positions()) == 1


# ------------------------------------------------------------------ brackets
def test_stop_exit_fills_and_cancels_target() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    broker.add_candle(candle(3, 100, 100.5, 97.5, 98.5))

    order = broker.order("a")
    assert order.status == "closed"
    assert order.exit_reason == "stop"
    assert order.exit_price == 98
    assert broker.positions() == []
    fills = broker.fills()
    assert [f.kind for f in fills] == ["entry", "stop"]
    assert fills[1].side == "sell"
    assert fills[1].price == 98

    # The target is gone (OCO): a later rally does nothing.
    broker.add_candle(candle(4, 99, 105, 98.5, 104.5))
    assert len(broker.fills()) == 2
    assert broker.order("a").exit_reason == "stop"


def test_target_exit_fills_and_cancels_stop() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    broker.add_candle(candle(3, 101, 104.5, 100.5, 104))

    order = broker.order("a")
    assert order.status == "closed"
    assert order.exit_reason == "target"
    assert order.exit_price == 104
    assert [f.kind for f in broker.fills()] == ["entry", "target"]

    # The stop is gone (OCO): a later drop does nothing.
    broker.add_candle(candle(4, 100, 100.5, 97, 97.5))
    assert len(broker.fills()) == 2


def test_both_levels_in_one_candle_use_stop() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    broker.add_candle(candle(3, 100, 105, 97, 100))

    order = broker.order("a")
    assert order.exit_reason == "stop"
    assert order.exit_price == 98
    assert [f.kind for f in broker.fills()] == ["entry", "stop"]


def test_gap_through_stop_fills_at_open() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    broker.add_candle(candle(3, 96, 97, 95, 96))

    order = broker.order("a")
    assert order.exit_reason == "stop"
    assert order.exit_price == 96


def test_gap_through_target_fills_at_open() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    broker.add_candle(candle(3, 106, 107, 105, 106))

    order = broker.order("a")
    assert order.exit_reason == "target"
    assert order.exit_price == 106


def test_short_bracket_stop_and_target() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="s", side="sell", stop=102, target=96))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    positions = broker.positions()
    assert positions[0].direction == "short"
    assert positions[0].entry_price == 100

    broker.add_candle(candle(3, 100, 102.5, 99, 101))
    order = broker.order("s")
    assert order.exit_reason == "stop"
    assert order.exit_price == 102
    assert broker.fills()[1].side == "buy"

    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="s", side="sell", stop=102, target=96))
    broker.add_candle(candle(2, 100, 101, 99, 100))
    broker.add_candle(candle(3, 99, 99.5, 95, 96))
    order = broker.order("s")
    assert order.exit_reason == "target"
    assert order.exit_price == 96


# --------------------------------------------------------------- idempotency
def test_retry_with_same_order_id_does_not_duplicate() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])

    first = broker.place_bracket(bracket(order_id="dup", stop=98, target=104))
    second = broker.place_bracket(bracket(order_id="dup", stop=98, target=104))
    assert first.order_id == second.order_id == "dup"
    assert len(broker.open_orders()) == 1

    broker.add_candle(candle(2, 100, 101, 99, 100))
    assert len(broker.positions()) == 1
    assert len(broker.fills()) == 1

    # Retry after the fill returns the same open order, not a new one.
    third = broker.place_bracket(bracket(order_id="dup", stop=98, target=104))
    assert third.status == "open"
    assert len(broker.positions()) == 1
    assert len(broker.fills()) == 1

    # A retry with different fields still returns the first order.
    retry = broker.place_bracket(bracket(order_id="dup", qty=5, stop=90, target=110))
    assert retry.qty == 1
    assert retry.stop == 98


def test_rejected_order_retry_returns_same_rejection() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])

    first = broker.place_bracket(bracket(order_id="bad", qty=0))
    second = broker.place_bracket(bracket(order_id="bad", qty=0))

    assert first.status == second.status == "rejected"
    assert second.reason == first.reason


def test_new_order_id_is_unique() -> None:
    ids = {new_order_id() for _ in range(100)}

    assert len(ids) == 100
    assert all(ids)


# ------------------------------------------------------------ reconciliation
def test_reconcile_matching_state() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    report = broker.reconcile(broker.positions(), [])

    assert report.ok
    assert len(report.positions) == 1
    assert report.positions[0].order_id == "a"
    assert report.orders == []


def test_connect_drops_local_position_missing_at_broker() -> None:
    broker = SimulatedBroker()
    local = [
        Position(
            symbol="MNQ",
            direction="long",
            qty=1,
            entry_price=100,
            stop=98,
            target=104,
            order_id="old",
        )
    ]

    report = broker.connect(local, [])

    assert not report.ok
    assert [m.kind for m in report.mismatches] == ["position_missing_at_broker"]
    assert report.positions == []
    assert "dropped" in report.mismatches[0].fix


def test_connect_adopts_broker_position_missing_locally() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    report = broker.connect([], [])

    assert [m.kind for m in report.mismatches] == ["position_missing_locally"]
    assert len(report.positions) == 1
    assert report.positions[0].order_id == "a"
    assert "adopted" in report.mismatches[0].fix


def test_reconcile_position_qty_and_bracket_mismatch() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))

    local = [
        Position(
            symbol="MNQ",
            direction="long",
            qty=3,
            entry_price=100,
            stop=98,
            target=104,
            order_id="a",
        )
    ]
    report = broker.reconcile(local, [])
    assert [m.kind for m in report.mismatches] == ["position_mismatch"]
    assert report.positions[0].qty == 1

    local = [
        Position(
            symbol="MNQ",
            direction="long",
            qty=1,
            entry_price=100,
            stop=97,
            target=104,
            order_id="a",
        )
    ]
    report = broker.reconcile(local, [])
    assert [m.kind for m in report.mismatches] == ["bracket_mismatch"]
    assert report.positions[0].stop == 98


def test_reconcile_drops_local_order_missing_at_broker() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])

    report = broker.reconcile([], [bracket(order_id="ghost", stop=98, target=104)])

    assert [m.kind for m in report.mismatches] == ["order_missing_at_broker"]
    assert report.orders == []


def test_reconcile_cancels_broker_order_missing_locally() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="unknown", stop=98, target=104))

    report = broker.reconcile([], [])

    assert [m.kind for m in report.mismatches] == ["order_missing_locally"]
    assert "cancelled" in report.mismatches[0].fix
    assert broker.order("unknown").status == "cancelled"
    assert broker.open_orders() == []
    assert report.orders == []


def test_reconcile_cancels_mismatched_order() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))

    report = broker.reconcile([], [bracket(order_id="a", qty=2, stop=98, target=104)])

    assert [m.kind for m in report.mismatches] == ["order_mismatch"]
    assert broker.order("a").status == "cancelled"
    assert report.orders == []


def test_reconcile_keeps_matching_pending_order() -> None:
    broker = connected([candle(1, 100, 101, 99, 100)])
    broker.place_bracket(bracket(order_id="a", stop=98, target=104))

    report = broker.reconcile([], [bracket(order_id="a", stop=98, target=104)])

    assert report.ok
    assert [o.order_id for o in report.orders] == ["a"]
    assert broker.order("a").status == "pending"


# -------------------------------------------------------------------- stop
def test_stop_cancels_orders_and_flattens_position() -> None:
    broker = connected(
        [
            candle(1, 100, 101, 99, 100),
            candle(1, 200, 201, 199, 200, symbol="NQ"),
        ]
    )
    broker.place_bracket(bracket(order_id="open", stop=98, target=104))
    broker.add_candle(candle(2, 100, 101, 99, 100))
    broker.place_bracket(bracket(order_id="pending", symbol="NQ", stop=198, target=204))

    result = broker.stop()

    assert result.cancelled_orders == 1
    assert result.flattened == 1
    assert len(result.fills) == 1
    assert result.fills[0].kind == "flatten"
    assert result.fills[0].price == 100
    assert broker.positions() == []
    assert broker.open_orders() == []
    assert broker.order("pending").status == "cancelled"
    assert broker.order("open").status == "closed"
    assert broker.order("open").exit_reason == "flatten"
    assert [f.kind for f in broker.fills()] == ["entry", "flatten"]

    broker.add_candle(candle(3, 100, 110, 90, 100))
    assert len(broker.fills()) == 2


def test_stop_with_nothing_open() -> None:
    broker = connected()

    result = broker.stop()

    assert result.cancelled_orders == 0
    assert result.flattened == 0
    assert result.fills == []


# ------------------------------------------------------------- real adapter
def test_topstepx_stub_raises_not_implemented() -> None:
    broker = TopstepXBroker()

    with pytest.raises(NotImplementedError, match="TopstepX adapter is not implemented"):
        broker.connect()
    with pytest.raises(NotImplementedError, match="SimulatedBroker"):
        broker.place_bracket(bracket())


# --------------------------------------------------------------- engine hook
def test_engine_attach_broker_reconciles(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        broker = SimulatedBroker()

        report = engine.attach_broker(broker)

        assert report.ok
        assert engine.broker is broker
        assert broker.connected
        assert any("Broker connected" in e["message"] for e in store.list_events(limit=20))
    finally:
        store.close()


def test_engine_attach_broker_reports_mismatch(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        broker = connected([candle(1, 100, 101, 99, 100)])
        broker.place_bracket(bracket(order_id="a", stop=98, target=104))
        broker.add_candle(candle(2, 100, 101, 99, 100))

        report = engine.attach_broker(broker)

        assert [m.kind for m in report.mismatches] == ["position_missing_locally"]
        assert len(report.positions) == 1
        assert any("mismatch" in e["message"] for e in store.list_events(limit=20))
        pos = engine.execution.position
        assert pos is not None
        assert pos.direction == "long"
        assert pos.qty == 1
        assert pos.entry_price == 100
        assert pos.stop == 98
        assert pos.target == 104
        assert pos.signal_id == "a"
    finally:
        store.close()


def test_engine_attach_broker_keeps_local_position_without_exit_fill(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        engine.execution.position = EnginePosition(
            id="p1",
            symbol="MNQ",
            direction="long",
            qty=1,
            entry_price=100.0,
            entry_ts=1,
            stop=98.0,
            target=104.0,
            initial_stop=98.0,
            risk_amount=4.0,
            signal_id="sig-1",
            signal_type="ORB",
            entry_reason="test",
        )

        report = engine.attach_broker(SimulatedBroker())

        assert [m.kind for m in report.mismatches] == ["position_missing_at_broker"]
        assert engine.execution.position is not None
        assert engine.execution.closed_trades == []
        assert store.all_closed_trades() == []
        assert any(
            e["level"] == "ERROR" and "kept open" in e["message"]
            for e in store.list_events(limit=20)
        )
    finally:
        store.close()


def test_engine_attach_broker_records_broker_closed_position(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        broker = connected([candle(1, 100, 101, 99, 100)])
        broker.place_bracket(bracket(order_id="a", stop=98, target=104))
        broker.add_candle(candle(2, 100, 101, 99, 100))
        engine.attach_broker(broker)
        assert engine.execution.position is not None

        # The broker stop fills while the engine is detached.
        broker.add_candle(candle(3, 100, 100.5, 97.5, 98.5))
        assert broker.positions() == []

        report = engine.attach_broker(broker)

        assert [m.kind for m in report.mismatches] == ["position_missing_at_broker"]
        assert engine.execution.position is None
        assert len(engine.execution.closed_trades) == 1
        trade = engine.execution.closed_trades[0]
        assert trade.exit_reason == "stop_loss"
        assert trade.exit_price == 98
        assert trade.exit_ts == 3
        assert len(store.all_closed_trades()) == 1
        assert engine.equity < engine.settings.risk.initial_capital
    finally:
        store.close()


def test_engine_attach_broker_closes_replaced_position(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        broker = connected([candle(1, 100, 101, 99, 100)])
        broker.place_bracket(bracket(order_id="old", stop=98, target=104))
        broker.add_candle(candle(2, 100, 101, 99, 100))
        engine.attach_broker(broker)

        # The old position takes profit, then a new bracket opens a new one.
        broker.add_candle(candle(3, 101, 104.5, 100.5, 104))
        broker.place_bracket(bracket(order_id="new", stop=98, target=110))
        broker.add_candle(candle(4, 105, 106, 104, 105))
        assert broker.positions()[0].order_id == "new"

        report = engine.attach_broker(broker)

        assert [m.kind for m in report.mismatches] == ["bracket_mismatch"]
        assert engine.execution.position is not None
        assert engine.execution.position.signal_id == "new"
        assert engine.execution.position.entry_price == 105
        assert len(engine.execution.closed_trades) == 1
        trade = engine.execution.closed_trades[0]
        assert trade.exit_reason == "take_profit"
        assert trade.exit_price == 104
        assert trade.exit_ts == 3
        assert len(store.all_closed_trades()) == 1
    finally:
        store.close()


def test_engine_attach_broker_updates_same_position_without_closing(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        broker = connected([candle(1, 100, 101, 99, 100)])
        broker.place_bracket(bracket(order_id="a", stop=98, target=104))
        broker.add_candle(candle(2, 100, 101, 99, 100))
        engine.attach_broker(broker)
        engine.execution.position.stop = 97

        report = engine.attach_broker(broker)

        assert [m.kind for m in report.mismatches] == ["bracket_mismatch"]
        assert engine.execution.position is not None
        assert engine.execution.position.stop == 98
        assert engine.execution.closed_trades == []
    finally:
        store.close()


def test_engine_attach_broker_drops_pending_entry_missing_at_broker(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        signal = Signal(
            id="sig-1",
            ts=1,
            direction="long",
            entry_price=100.0,
            stop=98.0,
            target=104.0,
            qty=1,
            risk_amount=4.0,
            signal_type="ORB",
            entry_reason="test",
            reference_level=100.0,
            breakout_level=100.0,
        )
        engine.execution.arm(signal)
        broker = connected([candle(1, 100, 101, 99, 100)])

        report = engine.attach_broker(broker)

        assert [m.kind for m in report.mismatches] == ["order_missing_at_broker"]
        assert report.mismatches[0].order_id == "sig-1"
        assert report.mismatches[0].symbol == "MNQ"
        assert engine.execution.pending_entry is None
        assert engine.execution.pending_orders == []
        assert "sig-1" in engine.execution.seen_signals
    finally:
        store.close()


def test_engine_attach_broker_updates_engine_opened_position(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        signal = Signal(
            id="sig-1",
            ts=1,
            direction="long",
            entry_price=100.0,
            stop=98.0,
            target=104.0,
            qty=1,
            risk_amount=4.0,
            signal_type="ORB",
            entry_reason="test",
            reference_level=100.0,
            breakout_level=100.0,
        )
        engine.execution.arm(signal)
        engine.execution.on_bar(Bar(ts=2, open=100, high=101, low=99, close=100))
        assert engine.execution.position is not None
        assert engine.execution.position.signal_id == "sig-1"
        entry_price = engine.execution.position.entry_price

        broker = connected([candle(1, entry_price, entry_price + 1, entry_price - 1, entry_price)])
        broker.place_bracket(
            bracket(order_id="sig-1", stop=97.5, target=104, entry_price=None)
        )
        broker.add_candle(candle(2, entry_price, entry_price + 1, entry_price - 1, entry_price))
        assert broker.positions()[0].order_id == "sig-1"

        report = engine.attach_broker(broker)

        assert [m.kind for m in report.mismatches] == ["bracket_mismatch"]
        assert engine.execution.position is not None
        assert engine.execution.position.signal_id == "sig-1"
        assert engine.execution.position.stop == 97.5
        assert engine.execution.closed_trades == []
    finally:
        store.close()


def test_engine_emergency_stops_attached_broker(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        broker = connected([candle(1, 100, 101, 99, 100)])
        broker.place_bracket(bracket(order_id="a", stop=98, target=104))
        broker.add_candle(candle(2, 100, 101, 99, 100))
        engine.attach_broker(broker)
        engine.mnq.append(Bar(ts=2, open=100, high=101, low=99, close=100))

        ok, _ = engine.emergency("test", close_positions=True)

        assert ok is True
        assert engine.execution.position is None
        assert broker.positions() == []
        assert broker.order("a").exit_reason == "flatten"
    finally:
        store.close()


def test_engine_emergency_keeps_position_when_close_positions_false(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        broker = connected([candle(1, 100, 101, 99, 100)])
        broker.place_bracket(bracket(order_id="a", stop=98, target=104))
        broker.add_candle(candle(2, 100, 101, 99, 100))
        engine.attach_broker(broker)
        broker.place_bracket(bracket(order_id="pending", symbol="NQ", stop=198, target=204))

        ok, _ = engine.emergency("test", close_positions=False)

        assert ok is True
        assert engine.execution.position is not None
        assert len(broker.positions()) == 1
        assert broker.order("pending").status == "cancelled"
    finally:
        store.close()


# ------------------------------------------------------- engine status / loop
class _TickFeed:
    kind = "simulated"
    quality = "simulated"

    def __init__(self, ticks: list) -> None:
        self._ticks = list(ticks)

    async def next_tick(self):
        return self._ticks.pop(0) if self._ticks else None

    def describe(self) -> dict:
        return {
            "kind": self.kind,
            "label": "REPLAY SIMULADO",
            "quality": self.quality,
            "connected": True,
            "detail": "feed de prueba",
        }


def test_engine_broker_status_in_snapshot(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        assert engine.snapshot()["broker"] == {
            "connected": False,
            "kind": None,
            "last_reconcile": None,
        }

        report = engine.attach_broker(SimulatedBroker())

        status = engine.snapshot()["broker"]
        assert report.ok
        assert status["connected"] is True
        assert status["kind"] == "simulated"
        assert status["last_reconcile"]["ok"] is True
        assert status["last_reconcile"]["mismatches"] == []
        assert status["last_reconcile"]["positions"] == []
        assert status["last_reconcile"]["orders"] == []
        assert isinstance(status["last_reconcile"]["ts"], int)

        ok, message = engine.detach_broker()

        assert ok is True
        assert message == "Broker desconectado"
        assert engine.broker is None
        status = engine.snapshot()["broker"]
        assert status["connected"] is False
        assert status["kind"] is None
        assert status["last_reconcile"]["ok"] is True
        assert any("Broker desconectado" in e["message"] for e in store.list_events(limit=20))
        assert engine.detach_broker() == (False, "No hay broker conectado")
    finally:
        store.close()


def test_engine_broker_reconcile_payload_in_snapshot(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        broker = connected([candle(1, 100, 101, 99, 100)])
        broker.place_bracket(bracket(order_id="a", stop=98, target=104))
        broker.add_candle(candle(2, 100, 101, 99, 100))

        engine.attach_broker(broker)

        reconcile = engine.snapshot()["broker"]["last_reconcile"]
        assert reconcile["ok"] is False
        assert [m["kind"] for m in reconcile["mismatches"]] == ["position_missing_locally"]
        assert reconcile["mismatches"][0]["symbol"] == "MNQ"
        assert reconcile["mismatches"][0]["order_id"] == "a"
        assert reconcile["positions"] == [
            {
                "symbol": "MNQ",
                "direction": "long",
                "qty": 1,
                "entry_price": 100.0,
                "stop": 98.0,
                "target": 104.0,
                "order_id": "a",
                "entry_ts": 2,
            }
        ]
        assert reconcile["orders"] == []
    finally:
        store.close()


def test_engine_loop_runs_with_broker_attached(tmp_path) -> None:
    store = Store(tmp_path / "broker.db")
    try:
        engine = TradingEngine(store, Settings())
        engine.attach_broker(SimulatedBroker())
        base = 1_750_000_000
        ticks = [
            Tick(
                ts=base + index * 60,
                bars={
                    "NQ": Bar(ts=base + index * 60, open=20_000, high=20_001, low=19_999, close=20_000, volume=10),
                    "MNQ": Bar(ts=base + index * 60, open=20_000, high=20_001, low=19_999, close=20_000, volume=10),
                    "ES": Bar(ts=base + index * 60, open=5_000, high=5_001, low=4_999, close=5_000, volume=10),
                },
            )
            for index in range(2)
        ]
        engine.feed = _TickFeed(ticks)
        engine.status = "running"

        asyncio.run(engine._loop())

        assert engine.status == "stopped"
        assert engine.broker is not None
        assert engine.snapshot()["broker"]["connected"] is True
        assert engine.session_date is not None
        assert not any(
            e["level"] == "ERROR" and e["category"] in ("engine", "broker")
            for e in store.list_events(limit=50)
        )
    finally:
        store.close()
