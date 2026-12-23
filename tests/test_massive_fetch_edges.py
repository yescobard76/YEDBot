"""Edge cases for the Massive downloader: parsing, client and CLI."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone

import httpx
import pytest

from server.config import Settings
from server.market import massive_fetch
from server.market.contracts import default_expiry
from server.market.databento_fetch import (
    EXPECTED_CODES,
    ROOTS,
    active_definition,
)
from server.market.massive_fetch import (
    MassiveClient,
    MassiveError,
    _alternate_tickers,
    _as_date,
    _as_epoch,
    _as_float,
    _candidate_tickers,
    _contract_bars,
    _sha256,
    build_parser,
    definition_records,
    download_contracts,
    load_raw_cache,
    main,
    parse_contracts,
    save_raw_cache,
)
from server.market.synthetic import build_session

MONTH_NUMBER = {"H": 3, "M": 6, "U": 9, "Z": 12}


def _contract_rows() -> list[dict]:
    rows = []
    for code in EXPECTED_CODES:
        root = next(item for item in ROOTS if code.startswith(item))
        month_code = code[len(root)]
        year = 2000 + int(code[len(root) + 1:])
        ticker = f"{root}{month_code}{year % 10}"
        expiry = default_expiry(year, MONTH_NUMBER[month_code]).isoformat()
        rows.append(
            {
                "ticker": ticker,
                "product_code": root,
                "type": "single",
                "settlement_date": expiry,
                "last_trade_date": expiry,
            }
        )
    return rows


def _session_bars(day: date) -> list[dict]:
    definitions = parse_contracts(_contract_rows())
    session = build_session(day, Settings())
    bars = []
    for root in ROOTS:
        active = active_definition(definitions, root, day)
        for bar in session[root]:
            bars.append(
                {
                    "symbol": active.raw_symbol,
                    "ts_event": int(bar.ts),
                    "open": bar.open,
                    "high": bar.high,
                    "low": bar.low,
                    "close": bar.close,
                    "volume": bar.volume,
                }
            )
    return bars


def test_sha256_and_as_date_edges(tmp_path) -> None:
    path = tmp_path / "data.bin"
    path.write_bytes(b"abc")
    assert _sha256(path) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"

    assert _as_date("2025-03-21T00:00:00Z", "settlement_date", "MNQH5") == date(2025, 3, 21)
    with pytest.raises(MassiveError, match="falta settlement_date"):
        _as_date("", "settlement_date", "MNQH5")
    with pytest.raises(MassiveError, match="settlement_date inválido"):
        _as_date("bad", "settlement_date", "MNQH5")


def test_as_epoch_accepts_datetime_numbers_and_iso() -> None:
    expected = int(datetime(2025, 1, 10, 14, 30, tzinfo=timezone.utc).timestamp())
    assert _as_epoch(datetime(2025, 1, 10, 14, 30)) == expected
    assert _as_epoch(datetime(2025, 1, 10, 14, 30, tzinfo=timezone.utc)) == expected
    assert _as_epoch(expected) == expected
    assert _as_epoch(expected * 1_000) == expected
    assert _as_epoch(expected * 1_000_000) == expected
    assert _as_epoch(expected * 1_000_000_000) == expected
    assert _as_epoch(str(expected)) == expected
    assert _as_epoch("2025-01-10T14:30:00Z") == expected
    assert _as_epoch("2025-01-10T14:30:00") == expected

    with pytest.raises(MassiveError, match="no finito"):
        _as_epoch(float("nan"))
    with pytest.raises(MassiveError, match="window_start vacío"):
        _as_epoch("")
    with pytest.raises(MassiveError, match="window_start inválido"):
        _as_epoch("not-a-date")
    with pytest.raises(MassiveError, match="no alineado al minuto"):
        _as_epoch(expected + 1)


def test_as_float_edges() -> None:
    assert _as_float({"x": "1.5"}, "x", "MNQH5") == 1.5
    assert _as_float({"x": 2}, "x", "MNQH5") == 2.0
    with pytest.raises(MassiveError, match="x no numérico"):
        _as_float({}, "x", "MNQH5")
    with pytest.raises(MassiveError, match="x no numérico"):
        _as_float({"x": "abc"}, "x", "MNQH5")
    with pytest.raises(MassiveError, match="x no finito"):
        _as_float({"x": float("inf")}, "x", "MNQH5")


def test_candidate_tickers_and_alternates() -> None:
    candidates = _candidate_tickers()
    assert "MNQH5" in candidates
    assert "MNQH25" in candidates
    assert len(candidates) == 48

    assert _alternate_tickers("MNQH5") == ["MNQH25"]
    assert _alternate_tickers("MNQH25") == ["MNQH5"]
    assert _alternate_tickers("bad") == []


def test_parse_contracts_skips_and_validates() -> None:
    rows = _contract_rows()
    rows.append({"ticker": "bad", "product_code": "MNQ"})
    rows.append({"ticker": "MNQH5", "product_code": "NQ"})
    rows.append({"ticker": "MNQH5", "product_code": "MNQ", "type": "combo"})
    rows.append({"ticker": "CLH5", "product_code": "CL"})
    rows.append({"ticker": "MNQZ99", "product_code": "MNQ", "settlement_date": "2099-12-18"})
    rows.append(dict(rows[0]))
    definitions = parse_contracts(rows)
    assert len(definitions) == 24

    partial = parse_contracts([rows[0]], require_all=False)
    assert list(partial) == ["MNQH25"]
    with pytest.raises(MassiveError, match="Faltan contratos del protocolo"):
        parse_contracts([rows[0]])

    wrong_month = dict(rows[0], settlement_date="2025-06-20")
    with pytest.raises(MassiveError, match="no corresponde al mes del contrato"):
        parse_contracts([wrong_month], require_all=False)

    two_digit = dict(rows[0], ticker="MNQH25")
    assert parse_contracts([two_digit], require_all=False)["MNQH25"].raw_symbol == "MNQH25"


def test_client_init_and_close_edges() -> None:
    with pytest.raises(MassiveError, match="MASSIVE_API_KEY vacía"):
        MassiveClient("   ")

    http = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})))
    client = MassiveClient(" key ", base_url="https://example.test/", http_client=http, request_interval=-1)
    assert client.base_url == "https://example.test"
    assert client.api_key == "key"
    assert client.request_interval == 0.0
    client.close()
    assert not http.is_closed
    http.close()

    owned = MassiveClient("key", request_interval=0)
    owned.close()
    assert owned.http.is_closed


def test_get_retries_transient_errors_and_reports_failures(monkeypatch) -> None:
    monkeypatch.setattr(massive_fetch.time, "sleep", lambda seconds: None)
    responses = [
        httpx.Response(429, text="slow down"),
        httpx.Response(503, text="unavailable"),
        httpx.Response(200, json={"results": []}),
    ]
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return responses.pop(0)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = MassiveClient("key", http_client=http, request_interval=0)
    try:
        assert client._get("https://api.massive.com/x") == {"results": []}
        assert client.requests == 3
    finally:
        client.close()
        http.close()

    def error_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text="not found")

    http = httpx.Client(transport=httpx.MockTransport(error_handler))
    client = MassiveClient("key", http_client=http, request_interval=0)
    try:
        with pytest.raises(MassiveError, match="Massive respondió 404"):
            client._get("https://api.massive.com/x")
    finally:
        client.close()
        http.close()

    def bad_json(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not json")

    http = httpx.Client(transport=httpx.MockTransport(bad_json))
    client = MassiveClient("key", http_client=http, request_interval=0)
    try:
        with pytest.raises(MassiveError, match="JSON inválido"):
            client._get("https://api.massive.com/x")
    finally:
        client.close()
        http.close()

    def list_json(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[1, 2])

    http = httpx.Client(transport=httpx.MockTransport(list_json))
    client = MassiveClient("key", http_client=http, request_interval=0)
    try:
        with pytest.raises(MassiveError, match="respuesta inesperada"):
            client._get("https://api.massive.com/x")
    finally:
        client.close()
        http.close()


def test_paginate_errors_and_filters() -> None:
    def repeated(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [{"ticker": "MNQH5"}],
                "next_url": "https://api.massive.com/futures/v1/contracts?cursor=abc",
            },
        )

    http = httpx.Client(transport=httpx.MockTransport(repeated))
    client = MassiveClient("key", http_client=http, request_interval=0)
    try:
        with pytest.raises(MassiveError, match="next_url repetido"):
            client.paginate("/futures/v1/contracts")
    finally:
        client.close()
        http.close()

    def no_results(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"status": "OK"})

    http = httpx.Client(transport=httpx.MockTransport(no_results))
    client = MassiveClient("key", http_client=http, request_interval=0)
    try:
        with pytest.raises(MassiveError, match="no devolvió results"):
            client.paginate("/futures/v1/contracts")
    finally:
        client.close()
        http.close()

    seen = []

    def mixed(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), dict(request.url.params)))
        return httpx.Response(200, json={"results": [{"a": 1}, "skip", 3]})

    http = httpx.Client(transport=httpx.MockTransport(mixed))
    client = MassiveClient("key", http_client=http, request_interval=0)
    try:
        rows = client.paginate("https://api.massive.com/futures/v1/contracts", {"limit": 1})
    finally:
        client.close()
        http.close()
    assert rows == [{"a": 1}]
    assert seen[0][1]["limit"] == "1"


def test_contracts_and_contracts_at_requests() -> None:
    requests_seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests_seen.append(request)
        return httpx.Response(200, json={"results": []})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = MassiveClient("key", http_client=http, request_interval=0)
    try:
        assert client.contracts() == []
        assert len(requests_seen) == 3
        assert "ticker.any_of" in requests_seen[0].url.params
        assert client.contracts_at("ES", date(2025, 3, 14)) == []
        assert requests_seen[-1].url.params["product_code"] == "ES"
        assert requests_seen[-1].url.params["date"] == "2025-03-14"
    finally:
        client.close()
        http.close()


def test_download_contracts_raises_when_fallback_missing() -> None:
    class StubClient:
        def contracts(self):
            return []

        def contracts_at(self, root, day):
            return []

    with pytest.raises(MassiveError, match="Faltan contratos del protocolo"):
        download_contracts(StubClient())


def test_contract_bars_validation_errors() -> None:
    definitions = parse_contracts(_contract_rows())
    definition = definitions["MNQH25"]
    start = date(2025, 1, 10)
    end = date(2025, 3, 14)

    class StubClient:
        def __init__(self, records):
            self.records = records

        def aggregates(self, ticker, start, end):
            return self.records

    base = {
        "ticker": "MNQH5",
        "window_start": "2025-01-10T14:30:00Z",
        "open": 1,
        "high": 2,
        "low": 1,
        "close": 2,
        "volume": 0,
    }
    assert len(_contract_bars(StubClient([base]), definition, "MNQH5", start, end)) == 1

    with pytest.raises(MassiveError, match="devolvió ticker"):
        _contract_bars(StubClient([base | {"ticker": "NQH5"}]), definition, "MNQH5", start, end)
    with pytest.raises(MassiveError, match="barra sin window_start"):
        _contract_bars(StubClient([{k: v for k, v in base.items() if k != "window_start"}]), definition, "MNQH5", start, end)
    with pytest.raises(MassiveError, match="OHLC/volumen inválido"):
        _contract_bars(StubClient([base | {"open": 0}]), definition, "MNQH5", start, end)
    with pytest.raises(MassiveError, match="OHLC/volumen inválido"):
        _contract_bars(StubClient([base | {"volume": -1}]), definition, "MNQH5", start, end)
    with pytest.raises(MassiveError, match="close no numérico"):
        _contract_bars(StubClient([base | {"close": "bad"}]), definition, "MNQH5", start, end)


def test_build_parser_defaults() -> None:
    args = build_parser().parse_args([])
    assert args.start == massive_fetch.DEFAULT_START
    assert args.end == massive_fetch.DEFAULT_END
    assert args.api_key_env == "MASSIVE_API_KEY"
    assert args.activate is False


def test_main_rejects_inverted_window() -> None:
    with pytest.raises(SystemExit):
        main(["--start", "2025-01-17", "--end", "2025-01-16"])


def test_main_rejects_empty_bars(tmp_path, monkeypatch) -> None:
    definitions = parse_contracts(_contract_rows())
    cache = tmp_path / "raw.jsonl"
    save_raw_cache(
        cache,
        date(2025, 1, 16),
        date(2025, 1, 16),
        definition_records(definitions),
        [],
    )
    with pytest.raises(SystemExit, match="no devolvió ninguna barra"):
        main(
            [
                "--start",
                "2025-01-16",
                "--end",
                "2025-01-16",
                "--out",
                str(tmp_path / "out.csv"),
                "--cache",
                str(cache),
            ]
        )


def test_main_success_from_cache_with_relative_paths(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(massive_fetch, "BASE_DIR", tmp_path)
    monkeypatch.setattr(massive_fetch, "CONFIG_PATH", tmp_path / "config.json")
    activated = []
    monkeypatch.setattr(massive_fetch, "activate_dataset", lambda path: activated.append(path))
    definitions = parse_contracts(_contract_rows())
    day = date(2025, 1, 16)
    cache = tmp_path / "raw.jsonl.gz"
    save_raw_cache(cache, day, day, definition_records(definitions), _session_bars(day))

    code = main(
        [
            "--start",
            day.isoformat(),
            "--end",
            day.isoformat(),
            "--out",
            "out.csv",
            "--cache",
            "raw.jsonl.gz",
            "--activate",
        ]
    )

    assert code == 0
    out = tmp_path / "out.csv"
    assert out.exists()
    assert (tmp_path / "out_fills.csv").exists()
    summary = json.loads((tmp_path / "out_summary.json").read_text(encoding="utf-8"))
    assert summary["source"] == "massive:futures-v1"
    assert summary["cache"] == str(cache)
    assert summary["validation"]["ok"] is True
    assert activated == [out]
    printed = capsys.readouterr().out
    assert "Listo:" in printed
    assert "Configuración activada" in printed


def test_main_validation_failure_removes_tmp(tmp_path, monkeypatch) -> None:
    definitions = parse_contracts(_contract_rows())
    day = date(2025, 1, 16)
    cache = tmp_path / "raw.jsonl"
    save_raw_cache(cache, day, day, definition_records(definitions), _session_bars(day))
    out = tmp_path / "out.csv"
    monkeypatch.setattr(
        massive_fetch,
        "inspect_csv",
        lambda *args, **kwargs: {"ok": False, "errors": ["roto"]},
    )
    with pytest.raises(SystemExit, match="no pasó la validación"):
        main(
            [
                "--start",
                day.isoformat(),
                "--end",
                day.isoformat(),
                "--out",
                str(out),
                "--cache",
                str(cache),
            ]
        )
    assert not out.exists()
    assert not out.with_name(out.name + ".tmp").exists()


def test_main_validation_exception_removes_tmp(tmp_path, monkeypatch) -> None:
    definitions = parse_contracts(_contract_rows())
    day = date(2025, 1, 16)
    cache = tmp_path / "raw.jsonl"
    save_raw_cache(cache, day, day, definition_records(definitions), _session_bars(day))
    out = tmp_path / "out.csv"

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(massive_fetch, "inspect_csv", boom)
    with pytest.raises(RuntimeError, match="boom"):
        main(
            [
                "--start",
                day.isoformat(),
                "--end",
                day.isoformat(),
                "--out",
                str(out),
                "--cache",
                str(cache),
            ]
        )
    assert not out.with_name(out.name + ".tmp").exists()


def test_main_downloads_with_api_key_and_saves_cache(tmp_path, monkeypatch) -> None:
    definitions = parse_contracts(_contract_rows())
    day = date(2025, 1, 16)
    bars = _session_bars(day)
    closed = []

    class FakeClient:
        def __init__(self, api_key, request_interval):
            self.api_key = api_key
            self.request_interval = request_interval

        def close(self):
            closed.append(True)

    monkeypatch.setenv("MASSIVE_API_KEY", "secret")
    monkeypatch.setattr(massive_fetch, "MassiveClient", FakeClient)
    monkeypatch.setattr(massive_fetch, "download_contracts", lambda client: definitions)
    monkeypatch.setattr(massive_fetch, "download_bars", lambda client, defs, start, end: bars)
    cache = tmp_path / "raw.jsonl"
    out = tmp_path / "out.csv"
    assert main(
        [
            "--start",
            day.isoformat(),
            "--end",
            day.isoformat(),
            "--out",
            str(out),
            "--cache",
            str(cache),
            "--request-interval",
            "0",
        ]
    ) == 0
    assert closed == [True]
    meta, loaded = load_raw_cache(cache)
    assert meta["start"] == day.isoformat()
    assert len(loaded) == len(bars)
    assert out.exists()
