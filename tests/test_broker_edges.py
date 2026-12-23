"""Edge cases for the simulated broker and the TopstepX placeholder."""

from __future__ import annotations

from dataclasses import replace

import pytest

from server.broker import (
    BracketOrder,
    Candle,
    SimulatedBroker,
    TopstepXBroker,
)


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


class _NoCancelBroker(SimulatedBroker):
    """Simulated broker whose cancel always fails, like a stuck remote order."""

    def cancel(self, order_id: str) -> bool:
        return False


def test_reconcile_reports_order_missing_locally_when_cancel_fails() -> None:
    broker = _NoCancelBroker()
    broker.connect()
    placed = broker.place_bracket(bracket(order_id="remote-1"))

    report = broker.reconcile([], [])

    assert report.ok is False
    assert len(report.mismatches) == 1
    mismatch = report.mismatches[0]
    assert mismatch.kind == "order_missing_locally"
    assert mismatch.fix == "could not cancel broker order"
    assert [order.order_id for order in report.orders] == [placed.order_id]
    assert broker.order("remote-1").status == "pending"


def test_reconcile_reports_order_mismatch_when_cancel_fails() -> None:
    broker = _NoCancelBroker()
    broker.connect()
    placed = broker.place_bracket(bracket(order_id="shared-1", qty=1))
    local = replace(placed, qty=2)

    report = broker.reconcile([], [local])

    assert len(report.mismatches) == 1
    mismatch = report.mismatches[0]
    assert mismatch.kind == "order_mismatch"
    assert mismatch.fix == "could not cancel broker order; kept broker order"
    assert [order.order_id for order in report.orders] == ["shared-1"]
    assert report.orders[0].qty == 1


def test_validate_rejects_unknown_side_and_entry_type() -> None:
    broker = SimulatedBroker()
    broker.connect()

    bad_side = broker.place_bracket(bracket(order_id="s1", side="hold"))
    assert bad_side.status == "rejected"
    assert bad_side.reason == "side must be buy or sell"

    bad_type = broker.place_bracket(bracket(order_id="s2", entry_type="stop"))
    assert bad_type.status == "rejected"
    assert bad_type.reason == "entry_type must be market or limit"


def test_validate_rejects_sell_bracket_with_stop_not_above_target() -> None:
    broker = SimulatedBroker()
    broker.connect()

    rejected = broker.place_bracket(
        bracket(order_id="sell-1", side="sell", stop=98.0, target=104.0)
    )

    assert rejected.status == "rejected"
    assert rejected.reason == "sell bracket needs stop > target"


def test_validate_rejects_sell_limit_entry_outside_bracket() -> None:
    broker = SimulatedBroker()
    broker.connect()

    rejected = broker.place_bracket(
        bracket(
            order_id="sell-2",
            side="sell",
            entry_type="limit",
            entry_price=105.0,
            stop=104.0,
            target=98.0,
        )
    )

    assert rejected.status == "rejected"
    assert rejected.reason == "sell bracket needs target < entry < stop"


def test_limit_entry_without_price_is_ignored_by_fill_model() -> None:
    broker = SimulatedBroker()
    broker.connect()
    order = bracket(order_id="lim-1", entry_type="limit", entry_price=None)

    broker._try_entry(order, candle(1, 100.0, 101.0, 99.0, 100.0))

    assert order.status == "pending"
    assert broker.fills() == []


def test_sell_limit_waits_until_candle_high_reaches_limit() -> None:
    broker = SimulatedBroker()
    broker.connect()
    order = bracket(
        order_id="sell-lim",
        side="sell",
        entry_type="limit",
        entry_price=100.0,
        stop=105.0,
        target=95.0,
    )

    broker._try_entry(order, candle(1, 98.0, 99.5, 97.0, 98.5))
    assert order.status == "pending"

    broker._try_entry(order, candle(2, 98.0, 100.5, 97.5, 99.0))
    assert order.status == "open"
    assert order.entry_fill_price == 100.0


def test_stop_falls_back_to_stop_price_without_candle_or_entry_fill() -> None:
    broker = SimulatedBroker()
    broker.connect()
    order = bracket(order_id="open-1", stop=98.0, target=104.0)
    broker._orders[order.order_id] = replace(order, status="open", entry_fill_price=None)

    result = broker.stop()

    assert result.flattened == 1
    assert result.fills[0].price == 98.0
    assert result.fills[0].ts == 0
    assert result.fills[0].kind == "flatten"


def test_topstepx_every_operation_raises_not_implemented() -> None:
    broker = TopstepXBroker()
    order = bracket()

    with pytest.raises(NotImplementedError):
        broker.get_candles("MNQ")
    with pytest.raises(NotImplementedError):
        broker.place_bracket(order)
    with pytest.raises(NotImplementedError):
        broker.cancel(order.order_id)
    with pytest.raises(NotImplementedError):
        broker.positions()
    with pytest.raises(NotImplementedError):
        broker.open_orders()
    with pytest.raises(NotImplementedError):
        broker.fills()
    with pytest.raises(NotImplementedError):
        broker.stop()
