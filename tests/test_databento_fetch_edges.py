"""Edge cases for the Databento converter: parsing, retries and CLI."""

from __future__ import annotations

import json
import sys
import types
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from server.config import Settings
from server.market import databento_fetch
from server.market.contracts import default_expiry
from server.market.databento_fetch import (
    FORWARD_EXPECTED_CODES,
    ROOTS,
    BarRow,
    Definition,
    _as_date,
    _as_epoch,
    _as_float,
    _definition_symbol,
    _fill_session,
    _fmt_number,
    _get_range,
    _import_databento,
    _is_transient_error,
    _normalize_bars,
    _parse_dates,
    _records,
    active_definition,
    convert,
    download_bars,
    download_definitions,
    load_fixture,
    main,
    parse_definitions,
    relative_path,
    roll_dates_for_window,
    roll_out,
)
from server.market.synthetic import build_session
from server.timeutil import timestamp_for

FIXTURE = Path(__file__).parent / "fixtures" / "databento_small.json"
MONTH_NUMBER = {"H": 3, "M": 6, "U": 9, "Z": 12}


class _HttpError(Exception):
    def __init__(self, status: int) -> None:
        super().__init__(f"{status} ERROR")
        self.http_status = status


def _definitions() -> dict[str, Definition]:
    return parse_definitions(load_fixture(FIXTURE)["definitions"])


def _bar(day: date, root: str, contract: str, minute: str = "09:00", **overrides) -> dict:
    record = {
        "symbol": contract,
        "ts_event": timestamp_for(day, minute),
        "open": 100.0,
        "high": 101.0,
        "low": 99.0,
        "close": 100.5,
        "volume": 10.0,
    }
    record.update(overrides)
    return record


def _forward_payload(day: date) -> dict:
    definitions = []
    for code in FORWARD_EXPECTED_CODES:
        root = next(item for item in ROOTS if code.startswith(item))
        month_code = code[len(root)]
        year = 2000 + int(code[len(root) + 1:])
        definitions.append(
            {
                "raw_symbol": f"{root}{month_code}{year % 10}",
                "instrument_id": 7000 + len(definitions),
                "expiration": default_expiry(year, MONTH_NUMBER[month_code]).isoformat(),
            }
        )
    parsed = parse_definitions(definitions, FORWARD_EXPECTED_CODES)
    session = build_session(day, Settings())
    bars = []
    for root in ROOTS:
        active = active_definition(parsed, root, day)
        for bar in session[root]:
            bars.append(
                {
                    "ts_event": bar.ts,
                    "symbol": active.raw_symbol,
                    "open": bar.open,
                    "high": bar.high,
                    "low": bar.low,
                    "close": bar.close,
                    "volume": bar.volume,
                }
            )
    return {"start": day.isoformat(), "end": day.isoformat(), "definitions": definitions, "bars": bars}


def test_records_normalizes_dataframes_and_iterables() -> None:
    assert _records(None) == []
    assert _records({"a": 1}) == [{"a": 1}]
    assert _records([{"a": 1}]) == [{"a": 1}]
    assert _records([[("a", 1)]]) == [{"a": 1}]

    class Frame:
        def __init__(self, value, fail_orient=False):
            self.value = value
            self.fail_orient = fail_orient

        def to_dict(self, *args):
            if args and self.fail_orient:
                raise TypeError("sin orient")
            return self.value

    assert _records(Frame([{"a": 1}])) == [{"a": 1}]
    assert _records(Frame({"a": 1}, fail_orient=True)) == [{"a": 1}]
    assert _records(Frame([{"a": 1}], fail_orient=True)) == [{"a": 1}]


def test_definition_symbol_fallbacks() -> None:
    assert _definition_symbol({"raw_symbol": " mnqh5 "}) == "MNQH5"
    assert _definition_symbol({"raw_symbol": None, "symbol": "nqh5"}) == "NQH5"
    assert _definition_symbol({"raw_symbol": float("nan"), "symbol": "esh5"}) == "ESH5"
    assert _definition_symbol({}) == ""


def test_as_date_accepts_dates_numbers_and_iso() -> None:
    expected = date(2025, 3, 21)
    stamp = int(datetime(2025, 3, 21, 12, 0, tzinfo=timezone.utc).timestamp())
    assert _as_date(datetime(2025, 3, 21, 12, 0)) == expected
    assert _as_date(expected) == expected
    assert _as_date(stamp) == expected
    assert _as_date(stamp * 1_000) == expected
    assert _as_date(stamp * 1_000_000) == expected
    assert _as_date(stamp * 1_000_000_000) == expected
    assert _as_date("2025-03-21") == expected
    assert _as_date("2025-03-21T13:30:00Z") == expected
    assert _as_date("20250321T133000") == expected

    for value in ("", None, "NaT", "none"):
        with pytest.raises(ValueError, match="vacío o inválido"):
            _as_date(value)
    with pytest.raises(ValueError, match="expiration inválido"):
        _as_date("bad")


def test_as_epoch_accepts_datetimes_numbers_and_iso() -> None:
    expected = int(datetime(2025, 7, 3, 13, 0, tzinfo=timezone.utc).timestamp())
    assert _as_epoch(datetime(2025, 7, 3, 13, 0)) == expected
    assert _as_epoch(datetime(2025, 7, 3, 13, 0, tzinfo=timezone.utc)) == expected
    assert _as_epoch(expected) == expected
    assert _as_epoch(expected * 1_000) == expected
    assert _as_epoch(expected * 1_000_000) == expected
    assert _as_epoch(expected * 1_000_000_000) == expected
    assert _as_epoch(str(expected)) == expected
    assert _as_epoch("2025-07-03T13:00:00Z") == expected
    assert _as_epoch("2025-07-03T13:00:00") == expected

    with pytest.raises(ValueError, match="no finito"):
        _as_epoch(float("nan"))
    with pytest.raises(ValueError, match="ts_event vacío"):
        _as_epoch("")
    with pytest.raises(ValueError, match="ts_event inválido"):
        _as_epoch("bad")
    with pytest.raises(ValueError, match="no está alineado"):
        _as_epoch(expected + 1)


def test_as_float_errors() -> None:
    ts = timestamp_for(date(2025, 7, 3), "09:00")
    assert _as_float("1.5", "open", ts, "MNQ") == 1.5
    with pytest.raises(ValueError, match="open no numérico"):
        _as_float("bad", "open", ts, "MNQ")
    with pytest.raises(ValueError, match="open no finito"):
        _as_float(float("inf"), "open", ts, "MNQ")


def test_roll_out_skips_non_trading_days() -> None:
    assert roll_out(date(2025, 3, 21)) == date(2025, 3, 13)
    # 2025-03-24 (lunes) - 8 días = domingo 16 -> lunes 17.
    assert roll_out(date(2025, 3, 24)) == date(2025, 3, 17)


def test_parse_definitions_filters_and_validates() -> None:
    payload = load_fixture(FIXTURE)
    rows = [dict(row) for row in payload["definitions"]]
    rows.append({"raw_symbol": "bad"})
    rows.append({"raw_symbol": "CLH5", "expiration": "2025-03-20"})
    rows.append({"raw_symbol": "MNQZ99", "expiration": "2099-12-17"})
    rows.append(dict(rows[0]))
    rows.append({"raw_symbol": "MNQH25", "expiration": "2025-03-21"})
    definitions = parse_definitions(rows)
    assert len(definitions) == 24
    assert definitions["MNQH25"].instrument_id == 1001

    no_expiry = {k: v for k, v in payload["definitions"][0].items() if k != "expiration"}
    with pytest.raises(ValueError, match="no trae expiration"):
        parse_definitions([no_expiry] + payload["definitions"][1:])
    wrong_month = dict(payload["definitions"][0], expiration="2025-06-20")
    with pytest.raises(ValueError, match="no corresponde al mes"):
        parse_definitions([wrong_month] + payload["definitions"][1:])
    conflict = dict(payload["definitions"][0], expiration="2025-03-28")
    with pytest.raises(ValueError, match="dos vencimientos distintos"):
        parse_definitions(payload["definitions"] + [conflict])
    bad_id = dict(payload["definitions"][0], instrument_id="abc")
    assert parse_definitions([bad_id] + payload["definitions"][1:])["MNQH25"].instrument_id is None
    with pytest.raises(ValueError, match="Faltan definiciones"):
        parse_definitions([payload["definitions"][0]])


def test_roll_dates_mismatch_and_active_missing() -> None:
    definitions = _definitions()
    shifted = dict(definitions)
    original = definitions["NQH25"]
    shifted["NQH25"] = Definition(
        root=original.root,
        raw_symbol=original.raw_symbol,
        code=original.code,
        expiry=date(2025, 3, 28),
        instrument_id=original.instrument_id,
    )
    with pytest.raises(ValueError, match="Los rolls de NQ no coinciden"):
        roll_dates_for_window(shifted, date(2025, 1, 10), date(2026, 10, 30))

    only_first = {"MNQH25": definitions["MNQH25"]}
    with pytest.raises(ValueError, match="no hay contrato activo"):
        active_definition(only_first, "MNQ", date(2026, 1, 1))


def test_normalize_bars_filters_and_errors() -> None:
    definitions = _definitions()
    day = date(2025, 7, 3)
    start, end = day, day

    rows = _normalize_bars(
        [
            _bar(day, "MNQ", "MNQU5"),
            _bar(day, "MNQ", "MNQU5", "09:01"),
            _bar(date(2025, 7, 5), "MNQ", "MNQU5"),
            _bar(date(2025, 7, 4), "MNQ", "MNQU5"),
            _bar(day, "MNQ", "MNQU5", "08:00"),
            _bar(day, "MNQ", "MNQU5", "17:00"),
            _bar(day, "MNQ", "MNQM5", "09:02"),
            {"instrument_id": definitions["NQU25"].instrument_id, "ts_event": timestamp_for(day, "09:00"), "open": 1, "high": 2, "low": 1, "close": 2},
            {"symbol": "MNQU5", "timestamp": timestamp_for(day, "09:03"), "open": 1, "high": 2, "low": 1, "close": 2},
        ],
        definitions,
        start,
        end,
    )
    assert [(row.symbol, row.contract) for row in rows] == [
        ("MNQ", "MNQU25"),
        ("NQ", "NQU25"),
        ("MNQ", "MNQU25"),
        ("MNQ", "MNQU25"),
    ]
    assert rows[-1].volume == 0.0

    with pytest.raises(ValueError, match="no declarado"):
        _normalize_bars([_bar(day, "MNQ", "ZZZ")], definitions, start, end)
    with pytest.raises(ValueError, match="no declarado"):
        _normalize_bars([{"symbol": "ZZZ", "instrument_id": "abc"}], definitions, start, end)
    with pytest.raises(ValueError, match="no declarado"):
        _normalize_bars([{"symbol": "ZZZ", "instrument_id": 999999}], definitions, start, end)
    with pytest.raises(ValueError, match="vela sin ts_event"):
        _normalize_bars([{"symbol": "MNQU5"}], definitions, start, end)
    with pytest.raises(ValueError, match="volumen negativo"):
        _normalize_bars([_bar(day, "MNQ", "MNQU5", volume=-1)], definitions, start, end)
    with pytest.raises(ValueError, match="precios no positivos"):
        _normalize_bars([_bar(day, "MNQ", "MNQU5", open=0)], definitions, start, end)
    with pytest.raises(ValueError, match="OHLC incoherente"):
        _normalize_bars([_bar(day, "MNQ", "MNQU5", high=99)], definitions, start, end)
    with pytest.raises(ValueError, match="timestamp duplicado"):
        _normalize_bars(
            [_bar(day, "MNQ", "MNQU5"), _bar(day, "MNQ", "MNQU5")], definitions, start, end
        )


def test_fill_session_errors() -> None:
    day = date(2025, 7, 3)
    with pytest.raises(ValueError, match="sesión sin velas"):
        _fill_session([], day, "MNQ")

    def bar_at(minute: str) -> BarRow:
        ts = timestamp_for(day, minute)
        return BarRow(
            ts=ts,
            day=day,
            symbol="MNQ",
            open=1.0,
            high=1.0,
            low=1.0,
            close=1.0,
            volume=1.0,
            contract="MNQU25",
            expiry=date(2025, 9, 19),
        )

    with pytest.raises(ValueError, match="fuera de la ventana operativa"):
        _fill_session([bar_at("09:00"), bar_at("13:00")], day, "MNQ")

    bars = [bar_at(f"{hour:02d}:{minute:02d}") for hour in range(9, 13) for minute in range(60)]
    bars = [bar for bar in bars if bar.ts != timestamp_for(day, "09:00")]
    with pytest.raises(ValueError, match="falta el primer minuto"):
        _fill_session(bars, day, "MNQ")


def test_convert_errors_and_summary() -> None:
    payload = load_fixture(FIXTURE)
    day = date(2025, 7, 3)
    with pytest.raises(ValueError, match="start no puede ser posterior"):
        convert(payload["definitions"], payload["bars"], date(2025, 7, 4), date(2025, 7, 3))
    with pytest.raises(ValueError, match="muestra prohibida"):
        convert(payload["definitions"], payload["bars"], day, day, forward=True)

    no_es = [row for row in payload["bars"] if not str(row["symbol"]).startswith("ES")]
    with pytest.raises(ValueError, match="falta la serie ES"):
        convert(payload["definitions"], no_es, day, day)

    result = convert(
        payload["definitions"],
        payload["bars"],
        day,
        day,
        dates=[day, day],
    )
    assert result.summary["expected_sessions"] == 1
    assert result.summary["session_count"] == 1
    assert result.summary["first_session"] == day.isoformat()
    assert result.summary["last_session"] == day.isoformat()

    original = databento_fetch.MAX_FLAT_FILLED_BARS
    databento_fetch.MAX_FLAT_FILLED_BARS = 0
    try:
        with pytest.raises(ValueError, match="barras planas"):
            convert(payload["definitions"], payload["bars"], day, day)
    finally:
        databento_fetch.MAX_FLAT_FILLED_BARS = original


def test_fmt_number_and_load_fixture_errors(tmp_path) -> None:
    assert _fmt_number(-0.0) == "0"
    assert _fmt_number(1.5) == "1.5"
    assert _fmt_number(2.0) == "2"

    bad = tmp_path / "bad.json"
    bad.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="definitions"):
        load_fixture(bad)
    bad.write_text('{"definitions": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="bars"):
        load_fixture(bad)


def test_import_databento_missing_package(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "databento", None)
    with pytest.raises(SystemExit, match="Missing databento package"):
        _import_databento()


def test_is_transient_error_classification(monkeypatch) -> None:
    assert _is_transient_error(_HttpError(429)) is True
    assert _is_transient_error(_HttpError(504)) is True
    assert _is_transient_error(_HttpError(422)) is False
    assert _is_transient_error(OSError("corte")) is True
    assert _is_transient_error(ValueError("bug")) is False

    try:
        from databento.common.error import BentoError
    except ImportError:
        BentoError = None
    if BentoError is not None:
        assert _is_transient_error(BentoError("Response ended prematurely")) is True

    monkeypatch.setitem(sys.modules, "databento.common.error", None)
    assert _is_transient_error(Exception("sin databento")) is False


def test_get_range_retries_and_exhausts(monkeypatch, capsys) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr(databento_fetch.time, "sleep", sleeps.append)

    class Client:
        def __init__(self, failures, error):
            self.failures = failures
            self.error = error
            self.calls = 0
            self.timeseries = self

        def get_range(self, **kwargs):
            self.calls += 1
            if self.calls <= self.failures:
                raise self.error
            return {"ok": True}

    client = Client(2, _HttpError(504))
    assert _get_range(client, schema="ohlcv-1m") == {"ok": True}
    assert client.calls == 3
    assert sleeps == [2.0, 4.0]
    err = capsys.readouterr().err
    assert "HTTP 504" in err
    assert "reintento 1/2" in err

    client = Client(5, _HttpError(503))
    with pytest.raises(_HttpError):
        _get_range(client, schema="ohlcv-1m")
    assert client.calls == 3

    client = Client(1, OSError("corte"))
    assert _get_range(client, schema="ohlcv-1m") == {"ok": True}
    assert "corte de conexión" in capsys.readouterr().err

    client = Client(5, ValueError("bug"))
    with pytest.raises(ValueError):
        _get_range(client, schema="ohlcv-1m")
    assert client.calls == 1


def test_download_definitions_window_clamping() -> None:
    calls: list[dict] = []

    class Client:
        class timeseries:
            @staticmethod
            def get_range(**kwargs):
                calls.append(kwargs)

                class Data:
                    def to_df(self):
                        return [{"raw_symbol": "MNQH5"}]

                return Data()

    client = Client
    download_definitions(client, "GLBX.MDP3", date(2025, 7, 3), date(2030, 1, 1))
    today = date.today()
    assert calls[-1]["end"] == f"{(today + timedelta(days=1)).isoformat()}T00:00:00Z"

    download_definitions(client, "GLBX.MDP3", date(2025, 7, 3), date(2030, 1, 1), allow_future=True)
    assert calls[-1]["end"] == "2030-05-02T00:00:00Z"

    future_start = today + timedelta(days=200)
    download_definitions(client, "GLBX.MDP3", future_start, future_start)
    assert calls[-1]["end"] == f"{(today + timedelta(days=1)).isoformat()}T00:00:00Z"


def test_download_bars_request_end_and_frame_without_reset_index() -> None:
    definitions = _definitions()
    calls: list[dict] = []

    class Frame:
        def to_dict(self, orient):
            return [{"ts_event": "2025-07-03T13:00:00Z", "symbol": "MNQU5"}]

    class Data:
        def to_df(self):
            return Frame()

    class Client:
        class timeseries:
            @staticmethod
            def get_range(**kwargs):
                calls.append(kwargs)
                return Data()

    records = download_bars(
        Client,
        "GLBX.MDP3",
        definitions,
        date(2025, 7, 3),
        date(2025, 7, 4),
        request_end="2025-07-03T20:00:00Z",
    )
    assert calls[-1]["end"] == "2025-07-03T20:00:00Z"
    assert records[0]["symbol"] == "MNQU5"


def test_parse_dates_edges() -> None:
    assert _parse_dates("2025-07-03, 2025-07-01,2025-07-03,") == [
        date(2025, 7, 1),
        date(2025, 7, 3),
    ]
    with pytest.raises(ValueError, match="Fecha inválida"):
        _parse_dates("bad")
    with pytest.raises(ValueError, match="ninguna fecha"):
        _parse_dates(" , ")


def test_relative_path_inside_and_outside(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(databento_fetch, "BASE_DIR", tmp_path)
    inside = tmp_path / "data" / "bars.csv"
    assert relative_path(inside) == "data/bars.csv"
    outside = tmp_path.parent / "outside.csv"
    assert relative_path(outside) == str(outside.resolve())


def test_main_forward_fixture_default_outputs(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(databento_fetch, "DEFAULT_OUT", tmp_path / "default.csv")
    day = date(2026, 12, 3)
    fixture = tmp_path / "forward.json"
    fixture.write_text(json.dumps(_forward_payload(day)), encoding="utf-8")

    assert main(["--forward", "--fixture", str(fixture)]) == 0

    out = tmp_path / "data" / "real" / "bars_mnq_nq_es_1m_forward.csv"
    assert out.exists()
    summary = json.loads(
        (tmp_path / "data" / "real" / "bars_mnq_nq_es_1m_summary.json").read_text(encoding="utf-8")
    )
    assert summary["mode"] == "forward"
    assert summary["expected_contracts"] == len(FORWARD_EXPECTED_CODES)
    assert summary["source"] == f"fixture:{fixture}"
    assert "Contratos: 39" in capsys.readouterr().out


def test_main_forward_dates_with_api(tmp_path, monkeypatch) -> None:
    day = date(2026, 12, 3)
    payload = _forward_payload(day)
    monkeypatch.setenv("DATABENTO_API_KEY", "db-test")
    monkeypatch.setattr(
        databento_fetch,
        "_import_databento",
        lambda: types.SimpleNamespace(Historical=lambda key: object()),
    )
    monkeypatch.setattr(
        databento_fetch,
        "download_definitions",
        lambda *args, **kwargs: payload["definitions"],
    )
    monkeypatch.setattr(
        databento_fetch,
        "download_bars",
        lambda *args, **kwargs: payload["bars"],
    )
    out = tmp_path / "forward.csv"
    summary = tmp_path / "forward_summary.json"
    assert main(
        [
            "--forward",
            "--dates",
            day.isoformat(),
            "--out",
            str(out),
            "--fills-out",
            str(tmp_path / "forward_fills.csv"),
            "--summary",
            str(summary),
        ]
    ) == 0
    data = json.loads(summary.read_text(encoding="utf-8"))
    assert data["mode"] == "forward"
    assert data["dates"] == [day.isoformat()]


def test_main_forward_guard_and_parser_errors(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("DATABENTO_API_KEY", raising=False)
    with pytest.raises(SystemExit):
        main(["--forward", "--activate"])
    with pytest.raises(SystemExit):
        main(["--forward", "--start", "2025-01-01", "--end", "2025-01-02"])
    with pytest.raises(SystemExit):
        main(["--forward", "--dates", "2025-07-03", "--out", str(tmp_path / "x.csv")])
    with pytest.raises(SystemExit, match="DATABENTO_API_KEY"):
        main(["--forward"])


def test_main_dates_and_window_parser_errors(tmp_path) -> None:
    with pytest.raises(SystemExit):
        main(["--dates", "2025-07-03", "--start", "2025-07-03", "--out", str(tmp_path / "x.csv")])
    with pytest.raises(SystemExit):
        main(["--dates", "bad", "--out", str(tmp_path / "x.csv")])
    with pytest.raises(SystemExit):
        main(["--start", "2025-01-17", "--end", "2025-01-16", "--fixture", str(FIXTURE)])


def test_main_fixture_explicit_window_and_default_outputs(tmp_path, monkeypatch) -> None:
    fills = tmp_path / "default_fills.csv"
    summary = tmp_path / "default_summary.json"
    monkeypatch.setattr(databento_fetch, "DEFAULT_FILLS_OUT", fills)
    monkeypatch.setattr(databento_fetch, "DEFAULT_SUMMARY", summary)
    out = tmp_path / "bars.csv"
    assert main(
        [
            "--fixture",
            str(FIXTURE),
            "--start",
            "2025-07-03",
            "--end",
            "2025-07-03",
            "--out",
            str(out),
        ]
    ) == 0
    assert out.exists()
    assert fills.exists()
    assert summary.exists()


def test_main_invalid_fixture_raises(tmp_path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="definitions"):
        main(["--fixture", str(bad), "--out", str(tmp_path / "out.csv")])


def test_main_validation_failure_and_exception(tmp_path, monkeypatch) -> None:
    out = tmp_path / "bars.csv"
    monkeypatch.setattr(
        databento_fetch,
        "inspect_csv",
        lambda *args, **kwargs: {"ok": False, "errors": ["roto"]},
    )
    with pytest.raises(SystemExit, match="no pasó la validación"):
        main(
            [
                "--fixture",
                str(FIXTURE),
                "--out",
                str(out),
                "--fills-out",
                str(tmp_path / "fills.csv"),
                "--summary",
                str(tmp_path / "summary.json"),
            ]
        )
    assert not out.exists()
    assert not out.with_name(out.name + ".tmp").exists()

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(databento_fetch, "inspect_csv", boom)
    with pytest.raises(RuntimeError, match="boom"):
        main(
            [
                "--fixture",
                str(FIXTURE),
                "--out",
                str(out),
                "--fills-out",
                str(tmp_path / "fills.csv"),
                "--summary",
                str(tmp_path / "summary.json"),
            ]
        )
    assert not out.with_name(out.name + ".tmp").exists()


def test_main_api_download_non_dates(tmp_path, monkeypatch) -> None:
    payload = load_fixture(FIXTURE)
    monkeypatch.setenv("DATABENTO_API_KEY", "db-test")
    monkeypatch.setattr(
        databento_fetch,
        "_import_databento",
        lambda: types.SimpleNamespace(Historical=lambda key: object()),
    )
    monkeypatch.setattr(
        databento_fetch,
        "download_definitions",
        lambda *args, **kwargs: payload["definitions"],
    )
    monkeypatch.setattr(
        databento_fetch,
        "download_bars",
        lambda *args, **kwargs: payload["bars"],
    )
    out = tmp_path / "bars.csv"
    summary = tmp_path / "summary.json"
    assert main(
        [
            "--start",
            "2025-07-03",
            "--end",
            "2025-07-03",
            "--out",
            str(out),
            "--fills-out",
            str(tmp_path / "fills.csv"),
            "--summary",
            str(summary),
        ]
    ) == 0
    data = json.loads(summary.read_text(encoding="utf-8"))
    assert data["source"] == "databento:GLBX.MDP3"
    assert data["mode"] == "development"
