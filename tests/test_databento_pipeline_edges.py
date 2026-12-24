"""Casos límite y errores del pipeline determinista de Databento."""

from __future__ import annotations

import dataclasses
import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from databento_helpers import (
    FakeClient,
    FakeStore,
    json_record_loader,
    make_bar,
    make_bars,
    make_definitions,
    ns,
    run_small_pipeline,
)

from server.market import databento_pipeline as dp
from server.market.databento_common import ROOTS, as_ns
from server.market.databento_pipeline import (
    PipelineError,
    build_session_plan,
    expected_contracts_for_range,
    normalize_bars,
    parse_definitions,
)
from server.timeutil import timestamp_for


def _small_setup(start: date, end: date):
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    definition_set = parse_definitions(definitions, codes)
    plan = build_session_plan(definition_set, start, end)
    bars = make_bars(start, end, definitions)
    return codes, definitions, definition_set, plan, bars


def test_normalize_bars_rejects_bad_timestamp_rtype_and_duplicates():
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    _codes, _definitions, definition_set, plan, bars = _small_setup(start, end)

    bad_ts = [dict(bars[0], ts_event=bars[0]["ts_event"] + 1_000_000_000)]
    with pytest.raises(PipelineError, match="alineado al minuto"):
        normalize_bars(bad_ts, definition_set, plan, start, end)

    bad_rtype = [dict(bars[0], rtype=32)]
    with pytest.raises(PipelineError, match="rtype"):
        normalize_bars(bad_rtype, definition_set, plan, start, end)

    missing_rtype = [{key: value for key, value in bars[0].items() if key != "rtype"}]
    with pytest.raises(PipelineError, match="falta rtype"):
        normalize_bars(missing_rtype, definition_set, plan, start, end)

    conflicting = [dict(bars[0]), dict(bars[0], close=bars[0]["close"] + 1)]
    with pytest.raises(PipelineError, match="duplicado conflictivo"):
        normalize_bars(conflicting, definition_set, plan, start, end)

    unmapped = [dict(bars[0], instrument_id=999_999)]
    with pytest.raises(PipelineError, match="no mapeado"):
        normalize_bars(unmapped, definition_set, plan, start, end)

    mismatch = [dict(bars[0], symbol="NQU5")]
    with pytest.raises(PipelineError, match="no coincide"):
        normalize_bars(mismatch, definition_set, plan, start, end)

    missing_id = [{key: value for key, value in bars[0].items() if key != "instrument_id"}]
    with pytest.raises(PipelineError, match="instrument_id ausente"):
        normalize_bars(missing_id, definition_set, plan, start, end)

    negative_volume = [dict(bars[0], volume=-1)]
    with pytest.raises(PipelineError, match="volumen negativo"):
        normalize_bars(negative_volume, definition_set, plan, start, end)

    bad_ohlc = [dict(bars[0], high=bars[0]["low"] - 1)]
    with pytest.raises(PipelineError, match="OHLC incoherente"):
        normalize_bars(bad_ohlc, definition_set, plan, start, end)


def test_normalize_bars_rejects_bar_before_activation():
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    definition_set = parse_definitions(definitions, codes)
    plan = build_session_plan(definition_set, start, end)
    bars = make_bars(start, end, definitions)
    activation_ns = timestamp_for(date(2025, 7, 2), "10:00") * 1_000_000_000
    plan = dataclasses.replace(
        plan,
        effective_activation={
            **plan.effective_activation,
            (date(2025, 7, 2), "MNQU25"): activation_ns,
        },
    )
    with pytest.raises(PipelineError, match="anterior a activation"):
        normalize_bars(bars, definition_set, plan, start, end)


def test_normalize_bars_rejects_bar_after_expiration():
    start, end = date(2025, 9, 10), date(2025, 9, 10)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    for record in definitions:
        record["expiration"] = ns(2025, 9, 19, 13, 30)
    definition_set = parse_definitions(definitions, codes)
    plan = build_session_plan(definition_set, start, end)
    contract = definition_set.contracts["MNQU25"]
    instrument_id = plan.instrument_ids_by_contract["MNQU25"]["2025-09-10"]
    later_day = date(2025, 9, 19)
    later_plan = dataclasses.replace(
        plan,
        sessions=(later_day,),
        evaluated=(later_day,),
        active_by_session={later_day: {root: f"{root}U25" for root in ROOTS}},
        instrument_map={(instrument_id, later_day): "MNQU25"},
        effective_activation={(later_day, "MNQU25"): None},
        effective_expiration={(later_day, "MNQU25"): contract.expiration_ns},
    )
    bar = make_bar(
        later_day,
        "MNQ",
        600,
        instrument_id,
        contract.raw_symbols[0],
    )
    with pytest.raises(PipelineError, match="posterior a expiration"):
        normalize_bars([bar], definition_set, later_plan, start, later_day)


def test_normalize_bars_rejects_bar_after_date_precision_expiry():
    start, end = date(2025, 9, 10), date(2025, 9, 10)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    for record in definitions:
        record["expiration"] = ns(2025, 9, 19, 0, 0)
    definition_set = parse_definitions(definitions, codes)
    plan = build_session_plan(definition_set, start, end)
    contract = definition_set.contracts["MNQU25"]
    assert contract.expiration_precision == "date"
    instrument_id = plan.instrument_ids_by_contract["MNQU25"]["2025-09-10"]
    later_day = date(2025, 9, 22)
    later_plan = dataclasses.replace(
        plan,
        sessions=(later_day,),
        evaluated=(later_day,),
        active_by_session={later_day: {root: f"{root}U25" for root in ROOTS}},
        instrument_map={(instrument_id, later_day): "MNQU25"},
        effective_activation={(later_day, "MNQU25"): None},
        effective_expiration={(later_day, "MNQU25"): contract.expiration_ns},
    )
    bar = make_bar(
        later_day,
        "MNQ",
        570,
        instrument_id,
        contract.raw_symbols[0],
    )
    with pytest.raises(PipelineError, match="posterior a expiry_date"):
        normalize_bars([bar], definition_set, later_plan, start, later_day)


def test_pipeline_aborts_on_gaps_without_writing_final_csv(tmp_path):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)

    consecutive = make_bars(
        start,
        end,
        definitions,
        skip={(date(2025, 7, 2), "MNQ", 630), (date(2025, 7, 2), "MNQ", 631)},
    )
    with pytest.raises(PipelineError, match="hueco de 2 minutos consecutivos"):
        run_small_pipeline(tmp_path / "gap", start, end, definitions, consecutive)
    assert not (tmp_path / "gap" / "data/real/bars_mnq_nq_es_1m.csv").exists()

    first_missing = make_bars(
        start,
        end,
        definitions,
        skip={(date(2025, 7, 2), "MNQ", 540)},
    )
    with pytest.raises(PipelineError, match="falta el primer minuto"):
        run_small_pipeline(tmp_path / "first", start, end, definitions, first_missing)
    assert not (tmp_path / "first" / "data/real/bars_mnq_nq_es_1m.csv").exists()

    day_start = timestamp_for(date(2025, 7, 2), "09:00") * 1_000_000_000
    day_end = timestamp_for(date(2025, 7, 2), "16:00") * 1_000_000_000
    empty_session = [
        bar
        for bar in make_bars(start, end, definitions)
        if not (
            bar["symbol"] == "MNQU5" and day_start <= bar["ts_event"] < day_end
        )
    ]
    with pytest.raises(PipelineError, match="sesión sin velas"):
        run_small_pipeline(tmp_path / "empty", start, end, definitions, empty_session)
    assert not (tmp_path / "empty" / "data/real/bars_mnq_nq_es_1m.csv").exists()


def test_pipeline_bad_responses(tmp_path):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(start, end, definitions)

    class BrokenClient:
        class _Timeseries:
            def get_range(self, **kwargs: Any) -> Any:
                raise RuntimeError("respuesta rota")

        def __init__(self) -> None:
            self.timeseries = self._Timeseries()

    with pytest.raises(RuntimeError, match="respuesta rota"):
        dp.run_pipeline(
            start=start,
            end=end,
            root=tmp_path / "broken",
            client=BrokenClient(),
            record_loader=json_record_loader,
        )

    missing_expiration = [dict(record) for record in definitions]
    missing_expiration[0].pop("expiration")
    with pytest.raises(PipelineError, match="timestamp ausente"):
        run_small_pipeline(
            tmp_path / "noexp", start, end, missing_expiration, bars
        )

    bad_rtype = [dict(bars[0], rtype=32), *bars[1:]]
    with pytest.raises(PipelineError, match="rtype"):
        run_small_pipeline(tmp_path / "rtype", start, end, definitions, bad_rtype)

    no_key = tmp_path / "nokey"
    with pytest.raises(PipelineError, match="Falta DATABENTO_API_KEY"):
        dp.run_pipeline(start=start, end=end, root=no_key)


def test_fragment_ranges_and_download_fragments(tmp_path):
    assert dp._fragment_ranges(
        "2025-07-01T00:00:00Z", "2025-07-04T00:00:00Z", 2
    ) == [
        ("2025-07-01T00:00:00Z", "2025-07-03T00:00:00Z"),
        ("2025-07-03T00:00:00Z", "2025-07-04T00:00:00Z"),
    ]
    assert dp._fragment_ranges(
        "2025-07-01T00:00:00Z", "2025-07-04T00:00:00Z", None
    ) == [("2025-07-01T00:00:00Z", "2025-07-04T00:00:00Z")]
    with pytest.raises(PipelineError, match="positivo"):
        dp._fragment_ranges("2025-07-01T00:00:00Z", "2025-07-04T00:00:00Z", 0)

    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(start, end, definitions)

    class RangeFakeClient:
        class _Timeseries:
            def __init__(self, outer: "RangeFakeClient") -> None:
                self.outer = outer

            def get_range(self, **kwargs: Any) -> FakeStore:
                self.outer.calls.append(kwargs)
                start_ns = as_ns(kwargs["start"], "start")
                end_ns = as_ns(kwargs["end"], "end")
                if kwargs["schema"] == "definition":
                    records = [
                        record
                        for record in self.outer.definitions
                        if start_ns <= int(record["ts_recv"]) < end_ns
                    ]
                else:
                    records = [
                        record
                        for record in self.outer.bars
                        if start_ns <= int(record["ts_event"]) < end_ns
                    ]
                return FakeStore(records)

        def __init__(
            self,
            definitions: list[dict[str, Any]],
            bars: list[dict[str, Any]],
        ) -> None:
            self.definitions = definitions
            self.bars = bars
            self.calls: list[dict[str, Any]] = []
            self.timeseries = self._Timeseries(self)

    client = RangeFakeClient(definitions, bars)
    snapshot = dp.download_snapshot(
        client,
        start=start,
        end=end,
        expected_codes=codes,
        raw_root=tmp_path / "raw",
        fragment_days=100,
        record_loader=json_record_loader,
    )
    assert len(snapshot.raw["definitions"]) == 5
    assert len(snapshot.raw["bars"]) == 1
    assert len(snapshot.queries["definitions"]["fragments"]) == 5
    assert len(snapshot.queries["bars"]["fragments"]) == 1
    assert snapshot.queries["definitions"]["fragments"][1]["records"] == len(definitions)
    assert snapshot.queries["bars"]["fragments"][0]["records"] == len(bars)
    assert snapshot.raw["definitions"][0].name == "definitions.part-000.dbn.zst"
    assert snapshot.raw["bars"][0].name == "bars.dbn.zst"
    assert all(
        item.sha256 == dp.sha256_file(item.path) for item in snapshot.raw["definitions"]
    )
    loaded = dp.load_snapshot(snapshot.directory, record_loader=json_record_loader)
    assert loaded.snapshot_id == snapshot.snapshot_id
    assert len(loaded.definition_records) == len(definitions)
    assert len(loaded.bar_records) == len(bars)


def test_cli_help_evaluated_sessions_and_missing_key(tmp_path, monkeypatch, capsys):
    with pytest.raises(SystemExit) as info:
        dp.main(["--help"])
    assert info.value.code == 0
    assert "evaluated-sessions" in capsys.readouterr().out

    assert dp._end_for_evaluated_sessions(date(2027, 1, 4), 335) == date(2028, 5, 10)
    with pytest.raises(PipelineError, match="positivo"):
        dp._end_for_evaluated_sessions(date(2027, 1, 4), 0)

    monkeypatch.delenv("DATABENTO_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="DATABENTO_API_KEY"):
        dp.main(["--start", "2025-07-01", "--end", "2025-07-03"])

    code = dp.main(
        [
            "--start",
            "2025-07-01",
            "--end",
            "2025-07-03",
            "--snapshot-id",
            "0" * 64,
            "--raw-root",
            str(tmp_path / "raw"),
            "--out",
            str(tmp_path / "bars.csv"),
            "--fills-out",
            str(tmp_path / "fills.csv"),
            "--summary",
            str(tmp_path / "summary.json"),
            "--validator-out",
            str(tmp_path / "validator.json"),
            "--provenance-out",
            str(tmp_path / "provenance.json"),
            "--qa-out",
            str(tmp_path / "qa.json"),
            "--audit-out",
            str(tmp_path / "audit.json"),
        ]
    )
    assert code == 1
    assert "No existe download.json" in capsys.readouterr().err

    with pytest.raises(SystemExit):
        dp.main(["--start", "2025-07-01", "--end", "2025-07-03", "--evaluated-sessions", "3"])


def test_scripts_entry_exists():
    script = Path(__file__).resolve().parents[1] / "scripts" / "databento_pipeline.py"
    assert script.exists()
    text = script.read_text(encoding="utf-8")
    assert "from server.market.databento_pipeline import main" in text
    assert "raise SystemExit(main())" in text


def test_snapshot_download_does_not_include_api_key(tmp_path):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(start, end, definitions)
    client = FakeClient({"definition": definitions, "ohlcv-1m": bars})
    snapshot = dp.download_snapshot(
        client,
        start=start,
        end=end,
        expected_codes=codes,
        raw_root=tmp_path / "raw",
        client_version="0.90.0",
        record_loader=json_record_loader,
    )
    download_text = (snapshot.directory / "download.json").read_text(encoding="utf-8")
    assert "api_key" not in download_text.lower()
    assert "authorization" not in download_text.lower()
    assert "db-" not in download_text
    download = json.loads(download_text)
    assert download["client"] == {"package": "databento", "version": "0.90.0"}
    assert download["api_version"] == "v0"
    assert download["dataset"] == "GLBX.MDP3"
    assert download["endpoint"] == "historical.timeseries.get_range"
    for call in client.timeseries.calls:
        assert call["dataset"] == "GLBX.MDP3"
        assert call["encoding"] == "dbn"
        assert call["compression"] == "zstd"
        assert call["stype_out"] == "instrument_id"
        assert "continuous" not in json.dumps(call).lower()
