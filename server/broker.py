"""Broker adapter interface with a simulated broker.

The engine talks to one small interface. SimulatedBroker runs in memory and
is deterministic. A real adapter (TopstepX/ProjectX, Tradovate) goes here
later; TopstepXBroker is the placeholder.

One bracket order is an entry with a stop and a target attached (OCO). The
broker holds the stop and target, not the bot.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from typing import Literal, NoReturn, cast

Side = Literal["buy", "sell"]
Direction = Literal["long", "short"]
OrderStatus = Literal["pending", "open", "closed", "cancelled", "rejected"]


def new_order_id() -> str:
    """Unique client order id. A retry with the same id never duplicates."""
    return uuid.uuid4().hex


@dataclass(slots=True)
class Candle:
    symbol: str
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


@dataclass(slots=True)
class BracketOrder:
    """Entry order with a stop and a target attached (OCO)."""

    order_id: str
    symbol: str
    side: Side
    qty: int
    entry_type: Literal["market", "limit"]
    entry_price: float | None
    stop: float
    target: float
    status: OrderStatus = "pending"
    entry_fill_price: float | None = None
    entry_fill_ts: int | None = None
    exit_price: float | None = None
    exit_ts: int | None = None
    exit_reason: str = ""
    reason: str = ""


@dataclass(slots=True)
class Position:
    symbol: str
    direction: Direction
    qty: int
    entry_price: float
    stop: float | None = None
    target: float | None = None
    order_id: str = ""
    entry_ts: int | None = None


@dataclass(slots=True)
class Fill:
    order_id: str
    symbol: str
    side: Side
    qty: int
    price: float
    ts: int
    kind: str  # entry, stop, target, flatten


@dataclass(slots=True)
class StopResult:
    cancelled_orders: int
    flattened: int
    fills: list[Fill] = field(default_factory=list)


@dataclass(slots=True)
class Mismatch:
    kind: str
    symbol: str
    order_id: str
    detail: str
    fix: str


@dataclass(slots=True)
class ReconcileReport:
    mismatches: list[Mismatch] = field(default_factory=list)
    positions: list[Position] = field(default_factory=list)
    orders: list[BracketOrder] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.mismatches


def _order_key(order: BracketOrder) -> tuple:
    return (
        order.symbol,
        order.side,
        order.qty,
        order.entry_type,
        order.entry_price,
        order.stop,
        order.target,
    )


class Broker(ABC):
    """Small broker interface. The broker is the source of truth."""

    kind: str = "broker"

    @abstractmethod
    def _connect(self) -> None:
        """Open the connection. Called by connect()."""

    def connect(
        self,
        local_positions: list[Position] | None = None,
        local_orders: list[BracketOrder] | None = None,
    ) -> ReconcileReport:
        """Connect and reconcile local state with the broker."""
        self._connect()
        return self.reconcile(local_positions or [], local_orders or [])

    @abstractmethod
    def get_candles(self, symbol: str, limit: int = 100) -> list[Candle]:
        """Return the last `limit` candles for a symbol."""

    @abstractmethod
    def place_bracket(self, order: BracketOrder) -> BracketOrder:
        """Place an entry with stop and target (OCO). Same order_id = same order."""

    @abstractmethod
    def cancel(self, order_id: str) -> bool:
        """Cancel a pending entry order. True when it was cancelled."""

    @abstractmethod
    def positions(self) -> list[Position]:
        """Open positions at the broker."""

    @abstractmethod
    def open_orders(self) -> list[BracketOrder]:
        """Pending entry orders at the broker."""

    @abstractmethod
    def fills(self) -> list[Fill]:
        """All fills, oldest first."""

    @abstractmethod
    def stop(self) -> StopResult:
        """Emergency stop: cancel all orders and flatten all positions."""

    def reconcile(
        self,
        local_positions: list[Position],
        local_orders: list[BracketOrder],
    ) -> ReconcileReport:
        """Compare local state with the broker and fix mismatches.

        The broker wins. Local positions and orders that the broker does not
        have are dropped. Broker positions missing locally are adopted. Broker
        orders missing locally, or different from the local order, are
        cancelled. `local_orders` are pending entry orders only.
        """
        report = ReconcileReport()
        broker_positions = {p.symbol: p for p in self.positions()}
        local_by_symbol = {p.symbol: p for p in local_positions}
        for symbol in sorted(set(broker_positions) | set(local_by_symbol)):
            local = local_by_symbol.get(symbol)
            remote = broker_positions.get(symbol)
            if remote is None:
                assert local is not None
                report.mismatches.append(
                    Mismatch(
                        kind="position_missing_at_broker",
                        symbol=symbol,
                        order_id=local.order_id,
                        detail=f"local {local.direction} {local.qty} is not open at the broker",
                        fix="dropped local position",
                    )
                )
                continue
            if local is None:
                report.mismatches.append(
                    Mismatch(
                        kind="position_missing_locally",
                        symbol=symbol,
                        order_id=remote.order_id,
                        detail=f"broker {remote.direction} {remote.qty} is not in local state",
                        fix="adopted broker position",
                    )
                )
            elif (local.direction, local.qty) != (remote.direction, remote.qty):
                report.mismatches.append(
                    Mismatch(
                        kind="position_mismatch",
                        symbol=symbol,
                        order_id=remote.order_id,
                        detail=(
                            f"local {local.direction} {local.qty} != "
                            f"broker {remote.direction} {remote.qty}"
                        ),
                        fix="adopted broker position",
                    )
                )
            elif (local.stop, local.target) != (remote.stop, remote.target):
                report.mismatches.append(
                    Mismatch(
                        kind="bracket_mismatch",
                        symbol=symbol,
                        order_id=remote.order_id,
                        detail=(
                            f"local stop/target {local.stop}/{local.target} != "
                            f"broker {remote.stop}/{remote.target}"
                        ),
                        fix="adopted broker stop and target",
                    )
                )
            report.positions.append(replace(remote))

        broker_orders = {o.order_id: o for o in self.open_orders()}
        local_by_id = {o.order_id: o for o in local_orders}
        for order_id in sorted(set(broker_orders) | set(local_by_id)):
            local_order = local_by_id.get(order_id)
            remote_order = broker_orders.get(order_id)
            if remote_order is None:
                assert local_order is not None
                report.mismatches.append(
                    Mismatch(
                        kind="order_missing_at_broker",
                        symbol=local_order.symbol,
                        order_id=order_id,
                        detail="local pending order is not open at the broker",
                        fix="dropped local order",
                    )
                )
                continue
            if local_order is None:
                cancelled = self.cancel(order_id)
                report.mismatches.append(
                    Mismatch(
                        kind="order_missing_locally",
                        symbol=remote_order.symbol,
                        order_id=order_id,
                        detail="broker order is not in local state",
                        fix="cancelled broker order" if cancelled else "could not cancel broker order",
                    )
                )
                if not cancelled:
                    report.orders.append(replace(remote_order))
                continue
            if _order_key(local_order) != _order_key(remote_order):
                cancelled = self.cancel(order_id)
                report.mismatches.append(
                    Mismatch(
                        kind="order_mismatch",
                        symbol=remote_order.symbol,
                        order_id=order_id,
                        detail="local order does not match broker order",
                        fix=(
                            "cancelled broker order and dropped local order"
                            if cancelled
                            else "could not cancel broker order; kept broker order"
                        ),
                    )
                )
                if not cancelled:
                    report.orders.append(replace(remote_order))
                continue
            report.orders.append(replace(remote_order))
        return report


class SimulatedBroker(Broker):
    """In-memory broker with a simple deterministic fill model.

    - Market entry fills at the next candle open.
    - Limit entry fills at the limit price when the candle touches it.
    - Stop fills at the stop price, or at the open when the candle gaps through it.
    - Target fills at the target price, or at the open when the candle gaps past it.
    - If stop and target are both touched in one candle, the stop wins.
    - One bracket per symbol at a time. No partial fills, no slippage.
    """

    kind = "simulated"

    def __init__(self, candles: list[Candle] | None = None) -> None:
        self._connected = False
        self._candles: list[Candle] = [replace(c) for c in candles or []]
        self._orders: dict[str, BracketOrder] = {}
        self._fills: list[Fill] = []

    @property
    def connected(self) -> bool:
        return self._connected

    def _require_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("broker is not connected; call connect() first")

    def _connect(self) -> None:
        self._connected = True

    # ------------------------------------------------------------------ market
    def add_candle(self, candle: Candle) -> None:
        """Add a candle and run the fill model for that symbol."""
        self._require_connected()
        self._candles.append(replace(candle))
        for order in list(self._orders.values()):
            if order.symbol != candle.symbol:
                continue
            if order.status == "pending":
                if self._try_entry(order, candle):
                    self._try_exit(order, candle, at_open=order.entry_type == "market")
            elif order.status == "open":
                self._try_exit(order, candle, at_open=True)

    def get_candles(self, symbol: str, limit: int = 100) -> list[Candle]:
        self._require_connected()
        if limit <= 0:
            return []
        rows = [c for c in self._candles if c.symbol == symbol]
        return [replace(c) for c in rows[-limit:]]

    def _last_candle(self, symbol: str) -> Candle | None:
        for candle in reversed(self._candles):
            if candle.symbol == symbol:
                return candle
        return None

    # ------------------------------------------------------------------ orders
    def place_bracket(self, order: BracketOrder) -> BracketOrder:
        self._require_connected()
        if not order.order_id:
            raise ValueError("order_id is required for idempotency")
        existing = self._orders.get(order.order_id)
        if existing is not None:
            return replace(existing)
        stored = replace(order)
        stored.status = "pending"
        stored.entry_fill_price = None
        stored.entry_fill_ts = None
        stored.exit_price = None
        stored.exit_ts = None
        stored.exit_reason = ""
        stored.reason = ""
        self._orders[stored.order_id] = stored
        error = self._validate(stored)
        if error:
            stored.status = "rejected"
            stored.reason = error
        return replace(stored)

    def _validate(self, order: BracketOrder) -> str:
        if order.qty < 1:
            return "qty must be at least 1"
        if cast(str, order.side) not in ("buy", "sell"):
            return "side must be buy or sell"
        if cast(str, order.entry_type) not in ("market", "limit"):
            return "entry_type must be market or limit"
        if order.entry_type == "limit" and order.entry_price is None:
            return "limit order needs entry_price"
        if order.side == "buy":
            if not order.stop < order.target:
                return "buy bracket needs stop < target"
        elif not order.stop > order.target:
            return "sell bracket needs stop > target"
        if order.entry_type == "limit":
            reference = order.entry_price
        else:
            last = self._last_candle(order.symbol)
            reference = last.close if last is not None else None
        if reference is not None:
            if order.side == "buy" and not (order.stop < reference < order.target):
                return "buy bracket needs stop < entry < target"
            if order.side == "sell" and not (order.target < reference < order.stop):
                return "sell bracket needs target < entry < stop"
        for other in self._orders.values():
            if other is order or other.symbol != order.symbol:
                continue
            if other.status in ("pending", "open"):
                return f"symbol {order.symbol} already has a working order"
        return ""

    def cancel(self, order_id: str) -> bool:
        self._require_connected()
        order = self._orders.get(order_id)
        if order is None or order.status != "pending":
            return False
        order.status = "cancelled"
        order.reason = "cancelled"
        return True

    def order(self, order_id: str) -> BracketOrder | None:
        """Read one order by id, including closed and cancelled ones."""
        self._require_connected()
        order = self._orders.get(order_id)
        return replace(order) if order is not None else None

    def open_orders(self) -> list[BracketOrder]:
        self._require_connected()
        return [replace(o) for o in self._orders.values() if o.status == "pending"]

    def positions(self) -> list[Position]:
        self._require_connected()
        out: list[Position] = []
        for order in self._orders.values():
            if order.status != "open" or order.entry_fill_price is None:
                continue
            out.append(
                Position(
                    symbol=order.symbol,
                    direction="long" if order.side == "buy" else "short",
                    qty=order.qty,
                    entry_price=order.entry_fill_price,
                    stop=order.stop,
                    target=order.target,
                    order_id=order.order_id,
                    entry_ts=order.entry_fill_ts,
                )
            )
        return out

    def fills(self) -> list[Fill]:
        self._require_connected()
        return [replace(f) for f in self._fills]

    # ------------------------------------------------------------------- fills
    def _try_entry(self, order: BracketOrder, candle: Candle) -> bool:
        if order.entry_type == "market":
            price = candle.open
        else:
            limit = order.entry_price
            if limit is None:
                return False
            if order.side == "buy":
                if candle.low > limit:
                    return False
            elif candle.high < limit:
                return False
            price = limit
        order.status = "open"
        order.entry_fill_price = price
        order.entry_fill_ts = candle.ts
        self._fills.append(
            Fill(
                order_id=order.order_id,
                symbol=order.symbol,
                side=order.side,
                qty=order.qty,
                price=price,
                ts=candle.ts,
                kind="entry",
            )
        )
        return True

    def _try_exit(self, order: BracketOrder, candle: Candle, at_open: bool) -> None:
        if order.side == "buy":
            stop_hit = candle.low <= order.stop
            target_hit = candle.high >= order.target
            stop_price = min(order.stop, candle.open) if at_open else order.stop
            target_price = max(order.target, candle.open) if at_open else order.target
        else:
            stop_hit = candle.high >= order.stop
            target_hit = candle.low <= order.target
            stop_price = max(order.stop, candle.open) if at_open else order.stop
            target_price = min(order.target, candle.open) if at_open else order.target
        if stop_hit:
            self._close(order, stop_price, candle.ts, "stop")
        elif target_hit:
            self._close(order, target_price, candle.ts, "target")

    def _close(self, order: BracketOrder, price: float, ts: int, reason: str) -> None:
        order.status = "closed"
        order.exit_price = price
        order.exit_ts = ts
        order.exit_reason = reason
        self._fills.append(
            Fill(
                order_id=order.order_id,
                symbol=order.symbol,
                side="sell" if order.side == "buy" else "buy",
                qty=order.qty,
                price=price,
                ts=ts,
                kind=reason,
            )
        )

    # -------------------------------------------------------------------- stop
    def stop(self) -> StopResult:
        self._require_connected()
        cancelled = 0
        flattened = 0
        fills: list[Fill] = []
        for order in self._orders.values():
            if order.status == "pending":
                order.status = "cancelled"
                order.reason = "emergency stop"
                cancelled += 1
            elif order.status == "open":
                last = self._last_candle(order.symbol)
                price = last.close if last is not None else order.entry_fill_price
                if price is None:
                    price = order.stop
                ts = last.ts if last is not None else (order.entry_fill_ts or 0)
                self._close(order, price, ts, "flatten")
                fills.append(self._fills[-1])
                flattened += 1
        return StopResult(cancelled_orders=cancelled, flattened=flattened, fills=fills)


class TopstepXBroker(Broker):
    """Placeholder for the TopstepX (ProjectX) adapter.

    ProjectX takes the stop and target with the entry order
    (stopLossBracket and takeProfitBracket, in ticks) and a unique customTag
    per order. It needs API credentials and Auto OCO Brackets enabled.
    """

    kind = "topstepx"

    def _not_implemented(self) -> NoReturn:
        raise NotImplementedError(
            "TopstepX adapter is not implemented. Use SimulatedBroker. "
            "A real adapter needs API credentials and Auto OCO Brackets enabled."
        )

    def _connect(self) -> None:
        self._not_implemented()

    def get_candles(self, symbol: str, limit: int = 100) -> list[Candle]:
        self._not_implemented()

    def place_bracket(self, order: BracketOrder) -> BracketOrder:
        self._not_implemented()

    def cancel(self, order_id: str) -> bool:
        self._not_implemented()

    def positions(self) -> list[Position]:
        self._not_implemented()

    def open_orders(self) -> list[BracketOrder]:
        self._not_implemented()

    def fills(self) -> list[Fill]:
        self._not_implemented()

    def stop(self) -> StopResult:
        self._not_implemented()
