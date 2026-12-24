"""Helpers de prueba para el pipeline de Databento (cliente falso, sin red)."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

from server.market import databento_pipeline as dp
from server.market.contracts import default_expiry
from server.market.databento_common import ROOTS
from server.market.sessions import early_close_time, is_trading_day
from server.timeutil import hm_to_minutes, timestamp_for

PRICE_SCALE = 1_000_000_000
STEP = 250_000_000
HALF_STEP = 125_000_000
BASE_PRICES = {"MNQ": 20_000, "NQ": 20_000, "ES": 5_000}
MONTH_NUMBER = {"H": 3, "M": 6, "U": 9, "Z": 12}


def ns(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> int:
    return int(
        datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc).timestamp()
    ) * PRICE_SCALE


class FakeFrame:
    def __init__(self, records: list[dict[str, Any]]) -> None:
        self.records = records

    def reset_index(self) -> "FakeFrame":
        return self

    def to_dict(self, orient: str = "records") -> list[dict[str, Any]]:
        return self.records


class FakeStore:
    def __init__(self, records: list[dict[str, Any]]) -> None:
        self._records = records
        self._raw = json.dumps(records, sort_keys=True).encode("utf-8")

    def to_file(self, path: Path | str, mode: str = "w", compression: Any = None) -> None:
        Path(path).write_bytes(self._raw)

    def to_df(self, **kwargs: Any) -> FakeFrame:
        return FakeFrame(self._records)


class FakeTimeseries:
    def __init__(self, responses: dict[str, list[dict[str, Any]]]) -> None:
        self.responses = responses
        self.calls: list[dict[str, Any]] = []

    def get_range(self, **kwargs: Any) -> FakeStore:
        self.calls.append(kwargs)
        schema = str(kwargs.get("schema"))
        if schema not in self.responses:
            raise RuntimeError(f"schema inesperado: {schema}")
        return FakeStore(self.responses[schema])


class FakeClient:
    def __init__(self, responses: dict[str, list[dict[str, Any]]]) -> None:
        self.timeseries = FakeTimeseries(responses)


class RaisingClient:
    """Cliente que falla si se le llama: prueba que no hay red."""

    class _Timeseries:
        def get_range(self, **kwargs: Any) -> Any:
            raise AssertionError(f"no se debe consultar la red: {kwargs}")

    def __init__(self) -> None:
        self.timeseries = self._Timeseries()


def json_record_loader(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    return data


def make_definition(
    code: str,
    instrument_id: int,
    *,
    raw_symbol: str | None = None,
    action: str = "A",
    instrument_class: str = "F",
    expiration_ns: int | None = None,
    activation_ns: int | None = None,
    ts_recv_ns: int | None = None,
    ts_event_ns: int | None = None,
    min_price_increment: int | None = 250_000_000,
    **overrides: Any,
) -> dict[str, Any]:
    root = next(item for item in ROOTS if code.startswith(item))
    rest = code[len(root):]
    month_code = rest[0]
    year = 2000 + int(rest[1:])
    month = MONTH_NUMBER[month_code]
    expiry = default_expiry(year, month)
    if raw_symbol is None:
        raw_symbol = f"{root}{month_code}{year % 10}"
    if expiration_ns is None:
        expiration_ns = timestamp_for(expiry, "09:30") * PRICE_SCALE
    if activation_ns is None:
        activation_ns = ns(2024, 1, 1)
    if ts_recv_ns is None:
        ts_recv_ns = ns(2025, 1, 1)
    if ts_event_ns is None:
        ts_event_ns = ts_recv_ns
    record: dict[str, Any] = {
        "raw_symbol": raw_symbol,
        "instrument_id": instrument_id,
        "security_update_action": action,
        "instrument_class": instrument_class,
        "security_type": "FUT",
        "ts_recv": ts_recv_ns,
        "ts_event": ts_event_ns,
        "expiration": expiration_ns,
        "activation": activation_ns,
        "min_price_increment": min_price_increment,
        "currency": "USD",
        "exchange": "XCME",
        "underlying": root,
        "contract_multiplier": 2,
    }
    record.update(overrides)
    return record


def make_definitions(codes: Sequence[str], base_id: int = 5000) -> list[dict[str, Any]]:
    return [make_definition(code, base_id + index) for index, code in enumerate(codes)]


def make_bar(
    day: date,
    root: str,
    minute: int,
    instrument_id: int,
    raw_symbol: str,
    *,
    price: int | None = None,
    volume: int = 100,
    rtype: int = 33,
    ts_ns: int | None = None,
) -> dict[str, Any]:
    if price is None:
        price = BASE_PRICES[root] * PRICE_SCALE + (minute - 540) * STEP
    if ts_ns is None:
        ts_ns = timestamp_for(day, f"{minute // 60:02d}:{minute % 60:02d}") * PRICE_SCALE
    return {
        "ts_event": ts_ns,
        "rtype": rtype,
        "instrument_id": instrument_id,
        "symbol": raw_symbol,
        "open": price,
        "high": price + STEP,
        "low": price - STEP,
        "close": price + HALF_STEP,
        "volume": volume,
    }


def make_bars(
    start: date,
    end: date,
    definitions: Sequence[dict[str, Any]],
    *,
    skip: Iterable[tuple[date, str, int]] = (),
    extra: Sequence[dict[str, Any]] = (),
) -> list[dict[str, Any]]:
    codes = dp.expected_contracts_for_range(start, end)
    definition_set = dp.parse_definitions(definitions, codes)
    plan = dp.build_session_plan(definition_set, start, end)
    skipped = set(skip)
    bars: list[dict[str, Any]] = []
    for day in plan.sessions:
        close_minute = hm_to_minutes(early_close_time(day) or "16:00")
        for root in ROOTS:
            code = plan.active_by_session[day][root]
            contract = definition_set.contracts[code]
            instrument_id = plan.instrument_ids_by_contract[code][day.isoformat()]
            raw_symbol = contract.raw_symbols[0]
            for minute in range(540, close_minute):
                if (day, root, minute) in skipped:
                    continue
                bars.append(
                    make_bar(day, root, minute, instrument_id, raw_symbol)
                )
    bars.extend(extra)
    return bars


def run_small_pipeline(
    tmp_path: Path,
    start: date,
    end: date,
    definitions: Sequence[dict[str, Any]],
    bars: Sequence[dict[str, Any]],
    **kwargs: Any,
) -> dp.PipelineResult:
    client = FakeClient({"definition": list(definitions), "ohlcv-1m": list(bars)})
    return dp.run_pipeline(
        start=start,
        end=end,
        root=tmp_path,
        client=client,
        record_loader=json_record_loader,
        **kwargs,
    )


def session_days(start: date, end: date) -> list[date]:
    days: list[date] = []
    day = start
    while day <= end:
        if is_trading_day(day):
            days.append(day)
        day += timedelta(days=1)
    return days
