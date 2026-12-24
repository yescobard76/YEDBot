"""Pruebas del pipeline determinista de Databento con cliente falso."""

from __future__ import annotations

import copy
import csv
import json
import shutil
from datetime import date
from decimal import Decimal

import pytest
from databento_helpers import (
    FakeClient,
    RaisingClient,
    json_record_loader,
    make_bar,
    make_bars,
    make_definition,
    make_definitions,
    ns,
    run_small_pipeline,
)

from server.market import databento_pipeline as dp
from server.market.databento_common import (
    ROOTS,
    canonical_json_bytes,
    format_et_timestamp,
    format_ns_et,
    format_ns_utc,
    format_price,
    sha256_bytes,
    sha256_file,
)
from server.market.databento_pipeline import (
    DEFAULT_END,
    DEFAULT_START,
    PipelineError,
    build_bars_request,
    build_definition_request,
    build_session_plan,
    confirmatory_manifest_hashes,
    expected_contracts_for_range,
    fill_isolated_minutes,
    load_snapshot,
    normalize_bars,
    parse_definitions,
    roll_out,
)
from server.timeutil import timestamp_for


def test_expected_contracts_default_and_h_retr33():
    codes = expected_contracts_for_range(DEFAULT_START, DEFAULT_END)
    assert len(codes) == 24
    for root in ROOTS:
        root_codes = [code for code in codes if code.startswith(root)]
        assert root_codes == [
            f"{root}H25",
            f"{root}M25",
            f"{root}U25",
            f"{root}Z25",
            f"{root}H26",
            f"{root}M26",
            f"{root}U26",
            f"{root}Z26",
        ]

    h_codes = expected_contracts_for_range(date(2027, 1, 4), date(2028, 5, 10))
    assert len(h_codes) == 18
    for root in ROOTS:
        assert [code for code in h_codes if code.startswith(root)] == [
            f"{root}H27",
            f"{root}M27",
            f"{root}U27",
            f"{root}Z27",
            f"{root}H28",
            f"{root}M28",
        ]
    assert dp._end_for_evaluated_sessions(date(2027, 1, 4), 335) == date(2028, 5, 10)


def test_definition_and_bars_requests():
    definition = build_definition_request(DEFAULT_START, DEFAULT_END)
    assert definition["dataset"] == "GLBX.MDP3"
    assert definition["schema"] == "definition"
    assert definition["stype_in"] == "parent"
    assert definition["symbols"] == ["MNQ.FUT", "NQ.FUT", "ES.FUT"]
    assert definition["stype_out"] == "instrument_id"
    assert definition["symbol_field"] == "raw_symbol"
    assert definition["start"] == "2024-01-11T00:00:00Z"
    assert definition["end"] == "2026-12-14T00:00:00Z"
    assert definition["encoding"] == "dbn"
    assert definition["compression"] == "zstd"
    assert definition["limit"] is None

    bars = build_bars_request(
        DEFAULT_START,
        DEFAULT_END,
        ["MNQH5", "NQH5", "ESH5"],
    )
    assert bars["schema"] == "ohlcv-1m"
    assert bars["stype_in"] == "raw_symbol"
    assert bars["stype_out"] == "instrument_id"
    assert bars["symbols"] == ["MNQH5", "NQH5", "ESH5"]
    assert bars["start"] == "2025-01-10T00:00:00Z"
    assert bars["end"] == "2026-10-31T00:00:00Z"
    assert "continuous" not in json.dumps(bars).lower()


def test_parse_definitions_selects_24_and_counts_out_of_scope():
    codes = expected_contracts_for_range(DEFAULT_START, DEFAULT_END)
    records = make_definitions(codes)
    records.extend(
        [
            make_definition("MNQH27", 9001),
            make_definition("MNQZ24", 9002),
            {"raw_symbol": "MNQH5-MNQU5", "instrument_class": "S"},
            {"raw_symbol": "MNQH5 C20000", "instrument_class": "C"},
            {"raw_symbol": ""},
        ]
    )
    result = parse_definitions(records, codes)
    assert len(result.contracts) == 24
    assert result.counts["kept"] == 24
    assert result.counts["out_of_scope_quarterly"] == 2
    assert result.counts["ignored_non_quarterly"] == 2
    assert result.counts["ignored_empty_symbol"] == 1
    assert result.counts["total"] == 29
    assert result.raw_symbol_to_code["MNQH5"] == "MNQH25"
    assert result.raw_symbol_to_code["MNQH25"] == "MNQH25"

    contract = result.contracts["MNQH25"]
    assert contract.expiry_date == date(2025, 3, 21)
    assert contract.roll_date == date(2025, 3, 13)
    assert contract.expiration_precision == "timestamp"
    assert contract.expiration_utc == "2025-03-21T13:30:00.000000000+00:00"
    assert contract.expiration_et == "2025-03-21T09:30:00.000000000-04:00"
    assert contract.expiration_ns == 1742563800000000000
    assert contract.raw_symbols == ("MNQH5",)
    assert contract.min_price_increment == 250_000_000
    assert contract.currency == "USD"
    assert contract.exchange == "XCME"
    assert contract.underlying == "MNQ"
    assert contract.contract_multiplier == "2"

    m26 = result.contracts["MNQM26"]
    assert m26.expiry_date == date(2026, 6, 18)
    assert m26.roll_date == date(2026, 6, 10)


def test_parse_definitions_two_digit_year_and_versions():
    codes = ("MNQH25",)
    records = [
        make_definition("MNQH25", 5000, raw_symbol="MNQH25", ts_recv_ns=ns(2024, 1, 1)),
        make_definition(
            "MNQH25",
            5000,
            raw_symbol="MNQH25",
            action="M",
            ts_recv_ns=ns(2024, 2, 1),
            ts_event_ns=ns(2024, 2, 1),
        ),
        make_definition("MNQH25", 6000, raw_symbol="MNQH5", ts_recv_ns=ns(2024, 1, 15)),
    ]
    result = parse_definitions(records, codes)
    contract = result.contracts["MNQH25"]
    assert len(contract.groups) == 2
    assert [group.instrument_id for group in contract.groups] == [5000, 6000]
    group = contract.groups[0]
    assert len(group.versions) == 2
    assert group.last_effective.action == "M"
    assert group.last_effective.source_record_index == 1
    assert group.last_version.action == "M"
    assert group.deleted_at_ns is None
    assert contract.raw_symbols == ("MNQH25", "MNQH5")
    assert result.counts["kept"] == 3


@pytest.mark.parametrize(
    ("mutate", "match"),
    [
        (lambda records: records[:-1], "Faltan definiciones"),
        (
            lambda records: [
                *records,
                make_definition("MNQH25", 5000, expiration_ns=ns(2025, 3, 20, 13, 30)),
            ],
            "dos vencimientos distintos",
        ),
        (
            lambda records: [
                *records,
                make_definition("MNQH25", 5000, action="D", ts_recv_ns=ns(2025, 2, 1)),
            ],
            "última versión efectiva es D",
        ),
        (
            lambda records: [
                make_definition("MNQH25", 5000, instrument_class="C")
            ],
            "no es futuro outright",
        ),
        (
            lambda records: [
                {**make_definition("MNQH25", 5000), "instrument_id": None}
            ],
            "instrument_id ausente",
        ),
        (
            lambda records: [
                make_definition("MNQH25", 5000, expiration_ns=(1 << 64) - 1)
            ],
            "expiration inválido",
        ),
        (
            lambda records: [
                make_definition("MNQH25", 5000, expiration_ns=ns(2025, 6, 20, 13, 30))
            ],
            "no pertenece al mes",
        ),
        (
            lambda records: [
                make_definition(
                    "MNQH25",
                    5000,
                    activation_ns=ns(2025, 3, 21, 14, 0),
                )
            ],
            "no es posterior a activation",
        ),
    ],
)
def test_parse_definitions_errors(mutate, match):
    codes = ("MNQH25",)
    records = mutate([make_definition("MNQH25", 5000)])
    with pytest.raises(PipelineError, match=match):
        parse_definitions(records, codes)


def test_expiry_precision_timestamp_and_date():
    # 01:00 UTC del 21 de marzo = 21:00 ET del 20 de marzo: manda la fecha ET.
    records = [make_definition("MNQH25", 5000, expiration_ns=ns(2025, 3, 21, 1, 0))]
    result = parse_definitions(records, ("MNQH25",))
    contract = result.contracts["MNQH25"]
    assert contract.expiration_precision == "timestamp"
    assert contract.expiration_date_utc == date(2025, 3, 21)
    assert contract.expiration_date_et == date(2025, 3, 20)
    assert contract.expiry_date == date(2025, 3, 20)
    assert contract.roll_date == date(2025, 3, 12)
    assert contract.expiration_utc == "2025-03-21T01:00:00.000000000+00:00"
    assert contract.expiration_et == "2025-03-20T21:00:00.000000000-04:00"

    # Medianoche UTC: precisión de fecha, expiry_date = fecha UTC y aviso.
    records = [make_definition("MNQH25", 5000, expiration_ns=ns(2025, 3, 21, 0, 0))]
    result = parse_definitions(records, ("MNQH25",))
    contract = result.contracts["MNQH25"]
    assert contract.expiration_precision == "date"
    assert contract.expiry_date == date(2025, 3, 21)
    assert contract.expiration_utc == "2025-03-21T00:00:00.000000000+00:00"
    assert contract.expiration_et == "2025-03-20T20:00:00.000000000-04:00"
    assert any(item["code"] == "EXPIRATION_DATE_PRECISION" for item in result.warnings)
    assert format_ns_utc(contract.expiration_ns) == contract.expiration_utc
    assert format_ns_et(contract.expiration_ns) == contract.expiration_et


def test_roll_out_skips_non_trading_days():
    assert roll_out(date(2025, 3, 21)) == date(2025, 3, 13)
    assert roll_out(date(2025, 3, 24)) == date(2025, 3, 17)
    assert roll_out(date(2025, 11, 29)) == date(2025, 11, 21)


def test_session_plan_default_counts_and_rolls():
    codes = expected_contracts_for_range(DEFAULT_START, DEFAULT_END)
    definition_set = parse_definitions(make_definitions(codes), codes)
    plan = build_session_plan(definition_set, DEFAULT_START, DEFAULT_END)

    assert plan.counts["calendar_sessions"] == 454
    assert plan.counts["evaluated_sessions"] == 447
    assert plan.counts["roll_sessions"] == 7
    assert plan.counts["roll_events"] == 21
    assert plan.counts["contracts"] == 24
    assert plan.counts["contracts_per_root"] == {"MNQ": 8, "NQ": 8, "ES": 8}
    assert plan.counts["bars_per_root"] == 190_170
    assert plan.counts["evaluated_bars_per_root"] == 187_230
    assert plan.counts["total_minutes"] == 570_510
    assert plan.counts["early_closes"] == 3
    assert plan.counts["development"] == {
        "end": "2026-06-30",
        "calendar_sessions": 368,
        "evaluated_sessions": 362,
    }
    assert plan.counts["holdout"] == {
        "start": "2026-07-01",
        "calendar_sessions": 86,
        "evaluated_sessions": 85,
    }
    expected_rolls = [
        date(2025, 3, 13),
        date(2025, 6, 12),
        date(2025, 9, 11),
        date(2025, 12, 11),
        date(2026, 3, 12),
        date(2026, 6, 10),
        date(2026, 9, 10),
    ]
    for root in ROOTS:
        assert list(plan.roll_dates_by_root[root]) == expected_rolls
        assert len(plan.all_roll_dates_by_root[root]) == 8
        assert plan.all_roll_dates_by_root[root][-1] == date(2026, 12, 10)
    assert [(item.date, item.close, item.bars_per_root) for item in plan.early_closes] == [
        (date(2025, 7, 3), "13:00", 240),
        (date(2025, 11, 28), "13:15", 255),
        (date(2025, 12, 24), "13:15", 255),
    ]
    assert plan.active_by_session[DEFAULT_START]["MNQ"] == "MNQH25"
    assert plan.active_by_session[date(2025, 3, 13)]["MNQ"] == "MNQH25"
    assert plan.active_by_session[date(2025, 3, 14)]["MNQ"] == "MNQM25"
    assert plan.active_by_session[DEFAULT_END]["MNQ"] == "MNQZ26"
    assert len(plan.evaluated) == 447
    assert set(plan.roll_sessions) <= set(plan.sessions)
    assert not (set(plan.roll_sessions) & set(plan.evaluated))
    # Todos los contratos activos tienen instrument_id mapeado en cada sesión.
    for day in plan.sessions:
        for root in ROOTS:
            code = plan.active_by_session[day][root]
            instrument_id = plan.instrument_ids_by_contract[code][day.isoformat()]
            assert plan.instrument_map[(instrument_id, day)] == code


def test_session_plan_early_close_window_and_dst():
    codes = expected_contracts_for_range(date(2025, 7, 1), date(2025, 7, 7))
    definition_set = parse_definitions(make_definitions(codes), codes)
    plan = build_session_plan(definition_set, date(2025, 7, 1), date(2025, 7, 7))
    assert list(plan.sessions) == [
        date(2025, 7, 1),
        date(2025, 7, 2),
        date(2025, 7, 3),
        date(2025, 7, 7),
    ]
    assert plan.close_minute(date(2025, 7, 3)) == 13 * 60
    assert len(list(plan.expected_minutes(date(2025, 7, 3)))) == 240
    assert plan.close_minute(date(2025, 7, 1)) == 16 * 60
    assert len(list(plan.expected_minutes(date(2025, 7, 1)))) == 420

    assert format_et_timestamp(timestamp_for(date(2025, 7, 1), "09:00") * 1_000_000_000).endswith(
        "-04:00"
    )
    assert format_et_timestamp(timestamp_for(date(2025, 12, 1), "09:00") * 1_000_000_000).endswith(
        "-05:00"
    )
    assert format_et_timestamp(timestamp_for(date(2025, 3, 10), "09:00") * 1_000_000_000).endswith(
        "-04:00"
    )
    assert format_et_timestamp(timestamp_for(date(2025, 11, 3), "09:00") * 1_000_000_000).endswith(
        "-05:00"
    )
    assert format_et_timestamp(timestamp_for(date(2026, 3, 9), "09:00") * 1_000_000_000).endswith(
        "-04:00"
    )
    assert format_et_timestamp(timestamp_for(date(2026, 11, 2), "09:00") * 1_000_000_000).endswith(
        "-05:00"
    )


def test_instrument_id_map_reuse_and_change():
    start, end = date(2025, 3, 11), date(2025, 3, 14)
    codes = expected_contracts_for_range(start, end)
    records = []
    for index, root in enumerate(ROOTS):
        old_id = 1000 + index
        new_id = 2000 + index
        records.extend(
            [
                make_definition(f"{root}H25", old_id, ts_recv_ns=ns(2024, 1, 1)),
                make_definition(
                    f"{root}H25",
                    old_id,
                    action="D",
                    ts_recv_ns=ns(2025, 3, 12),
                    ts_event_ns=ns(2025, 3, 12),
                ),
                make_definition(
                    f"{root}H25",
                    new_id,
                    ts_recv_ns=ns(2025, 3, 12),
                    ts_event_ns=ns(2025, 3, 12),
                ),
                make_definition(
                    f"{root}M25",
                    old_id,
                    ts_recv_ns=ns(2025, 3, 12),
                    ts_event_ns=ns(2025, 3, 12),
                ),
            ]
        )
    definition_set = parse_definitions(records, codes)
    plan = build_session_plan(definition_set, start, end)
    assert plan.instrument_map[(1000, date(2025, 3, 11))] == "MNQH25"
    assert plan.instrument_map[(1000, date(2025, 3, 12))] == "MNQM25"
    assert plan.instrument_map[(2000, date(2025, 3, 12))] == "MNQH25"
    assert plan.instrument_map[(2000, date(2025, 3, 14))] == "MNQH25"
    sequence = plan.id_sequences["MNQH25"]
    assert sequence == [
        {"instrument_id": 1000, "from_session": "2025-03-11", "to_session": "2025-03-11"},
        {"instrument_id": 2000, "from_session": "2025-03-12", "to_session": "2025-03-14"},
    ]
    assert any(item["code"] == "INSTRUMENT_ID_CHANGE" for item in plan.warnings)


def test_instrument_id_conflicts_abort():
    start, end = date(2025, 3, 12), date(2025, 3, 14)
    codes = expected_contracts_for_range(start, end)

    two_ids_same_contract = []
    for index, root in enumerate(ROOTS):
        two_ids_same_contract.extend(
            [
                make_definition(f"{root}H25", 1000 + index, ts_recv_ns=ns(2024, 1, 1)),
                make_definition(f"{root}H25", 2000 + index, ts_recv_ns=ns(2024, 2, 1)),
                make_definition(f"{root}M25", 3000 + index, ts_recv_ns=ns(2024, 1, 1)),
            ]
        )
    definition_set = parse_definitions(two_ids_same_contract, codes)
    with pytest.raises(PipelineError, match="dos instrument_id distintos"):
        build_session_plan(definition_set, start, end)

    same_id_two_contracts = []
    for index, root in enumerate(ROOTS):
        same_id_two_contracts.extend(
            [
                make_definition(f"{root}H25", 1000 + index, ts_recv_ns=ns(2024, 1, 1)),
                make_definition(f"{root}M25", 1000 + index, ts_recv_ns=ns(2024, 1, 1)),
            ]
        )
    definition_set = parse_definitions(same_id_two_contracts, codes)
    with pytest.raises(PipelineError, match="asociado a dos contratos"):
        build_session_plan(definition_set, start, end)


def test_normalize_bars_discards_and_window():
    start, end = date(2025, 7, 1), date(2025, 7, 7)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    definition_set = parse_definitions(definitions, codes)
    plan = build_session_plan(definition_set, start, end)
    bars = make_bars(start, end, definitions)
    contract = definition_set.contracts["MNQU25"]
    instrument_id = plan.instrument_ids_by_contract["MNQU25"]["2025-07-01"]
    raw_symbol = contract.raw_symbols[0]
    extra = [
        make_bar(date(2025, 7, 1), "MNQ", 510, instrument_id, raw_symbol),
        make_bar(date(2025, 7, 1), "MNQ", 960, instrument_id, raw_symbol),
        make_bar(date(2025, 7, 3), "MNQ", 780, instrument_id, raw_symbol),
        make_bar(date(2025, 7, 4), "MNQ", 570, instrument_id, raw_symbol),
        make_bar(date(2025, 7, 5), "MNQ", 570, instrument_id, raw_symbol),
        make_bar(date(2025, 6, 30), "MNQ", 570, instrument_id, raw_symbol),
        dict(bars[0]),
    ]
    normalization = normalize_bars(
        bars + extra, definition_set, plan, start, end
    )
    assert normalization.discarded == {
        "premarket": 1,
        "afterhours": 2,
        "non_trading_day": 2,
        "inactive_contract": 0,
        "outside_range": 1,
    }
    assert normalization.duplicates == {"identical": 1, "conflicting": 0}
    assert len(normalization.rows_by_session_root[(date(2025, 7, 3), "MNQ")]) == 240
    assert len(normalization.rows_by_session_root[(date(2025, 7, 1), "MNQ")]) == 420
    for (day, root), rows in normalization.rows_by_session_root.items():
        assert root in ROOTS
        assert all(row.session_date == day for row in rows)
        assert all(540 <= row.minute < plan.close_minute(day) for row in rows)


def test_normalize_bars_discards_inactive_contract():
    start, end = date(2025, 3, 12), date(2025, 3, 14)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    definition_set = parse_definitions(definitions, codes)
    plan = build_session_plan(definition_set, start, end)
    bars = make_bars(start, end, definitions)
    u25_id = plan.instrument_ids_by_contract["MNQM25"]["2025-03-12"]
    h25_id = plan.instrument_ids_by_contract["MNQH25"]["2025-03-14"]
    extra = [
        make_bar(
            date(2025, 3, 12),
            "MNQ",
            570,
            u25_id,
            definition_set.contracts["MNQM25"].raw_symbols[0],
        ),
        make_bar(
            date(2025, 3, 14),
            "MNQ",
            570,
            h25_id,
            definition_set.contracts["MNQH25"].raw_symbols[0],
        ),
    ]
    normalization = normalize_bars(bars + extra, definition_set, plan, start, end)
    assert normalization.discarded["inactive_contract"] == 2
    assert len(normalization.rows_by_session_root[(date(2025, 3, 12), "MNQ")]) == 420
    assert len(normalization.rows_by_session_root[(date(2025, 3, 14), "MNQ")]) == 420


def test_fill_rule_isolated_and_limits():
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    definition_set = parse_definitions(definitions, codes)
    plan = build_session_plan(definition_set, start, end)
    skip = {
        (date(2025, 7, 2), "MNQ", 630),
        (date(2025, 7, 2), "MNQ", 632),
    }
    bars = make_bars(start, end, definitions, skip=skip)
    normalization = normalize_bars(bars, definition_set, plan, start, end)
    result = fill_isolated_minutes(normalization, plan)
    assert len(result.fills) == 2
    assert result.stats["filled_minutes"] == 2
    assert result.stats["missing_minutes_before_fill"] == 2
    assert result.stats["unfilled_gaps"] == 0
    assert result.stats["first_minute_missing"] == 0
    assert result.stats["max_consecutive"] == 1
    assert result.stats["proportion"] == "0.000617284"
    assert len(result.rows) == 3240
    for fill in result.fills:
        assert fill.symbol == "MNQ"
        assert fill.contract == "MNQU25"
        assert fill.expiry == date(2025, 9, 19)
        filled = next(
            row
            for row in result.rows
            if row.ts_ns == fill.ts_ns and row.symbol == "MNQ"
        )
        assert filled.open == filled.high == filled.low == filled.close == fill.previous_close
        assert filled.volume == 0
        assert filled.contract == fill.contract
        assert filled.expiry == fill.expiry

    with pytest.raises(PipelineError, match="superan el máximo"):
        fill_isolated_minutes(normalization, plan, max_flat=1)
    with pytest.raises(PipelineError, match="Proporción de relleno"):
        fill_isolated_minutes(normalization, plan, max_proportion=Decimal("0.0001"))


def test_fill_rule_aborts_consecutive_first_minute_and_empty_session():
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    definition_set = parse_definitions(definitions, codes)
    plan = build_session_plan(definition_set, start, end)

    consecutive = make_bars(
        start,
        end,
        definitions,
        skip={(date(2025, 7, 2), "MNQ", 630), (date(2025, 7, 2), "MNQ", 631)},
    )
    normalization = normalize_bars(consecutive, definition_set, plan, start, end)
    with pytest.raises(PipelineError, match="hueco de 2 minutos consecutivos"):
        fill_isolated_minutes(normalization, plan)

    first_missing = make_bars(
        start,
        end,
        definitions,
        skip={(date(2025, 7, 2), "MNQ", 540)},
    )
    normalization = normalize_bars(first_missing, definition_set, plan, start, end)
    with pytest.raises(PipelineError, match="falta el primer minuto"):
        fill_isolated_minutes(normalization, plan)

    # Quitar todas las barras de MNQ del 2 de julio.
    day_start = timestamp_for(date(2025, 7, 2), "09:00") * 1_000_000_000
    day_end = timestamp_for(date(2025, 7, 2), "16:00") * 1_000_000_000
    empty_session = [
        bar
        for bar in make_bars(start, end, definitions)
        if not (
            bar["symbol"] == "MNQU5"
            and day_start <= bar["ts_event"] < day_end
        )
    ]
    normalization = normalize_bars(empty_session, definition_set, plan, start, end)
    with pytest.raises(PipelineError, match="sesión sin velas"):
        fill_isolated_minutes(normalization, plan)


def test_pipeline_small_range_csv_validation_and_manifest(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABENTO_API_KEY", "db-sentinel-no-debe-aparecer-123456")
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    skip = {(date(2025, 7, 2), "MNQ", 630)}
    bars = make_bars(start, end, definitions, skip=skip)
    result = run_small_pipeline(tmp_path, start, end, definitions, bars)

    bars_path = result.paths["bars"]
    fills_path = result.paths["fills"]
    summary_path = result.paths["summary"]
    validator_path = result.paths["validator"]
    provenance_path = result.paths["provenance"]
    qa_path = result.paths["qa"]
    audit_path = result.paths["audit"]
    for path in (
        bars_path,
        fills_path,
        summary_path,
        validator_path,
        provenance_path,
        qa_path,
        audit_path,
    ):
        assert path.exists()
        assert "db-sentinel-no-debe-aparecer" not in path.read_text(encoding="utf-8")

    with bars_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        rows = list(reader)
    assert header == [
        "timestamp",
        "symbol",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "contract",
        "expiry",
    ]
    assert len(rows) == 3240
    assert rows[0][0] == "2025-07-01T09:00:00-04:00"
    assert [row[1] for row in rows[:3]] == ["MNQ", "NQ", "ES"]
    assert rows[-1][0] == "2025-07-03T12:59:00-04:00"
    assert rows[-1][1] == "ES"
    assert all(len(row) == 9 for row in rows)
    assert all(row[7] in {"MNQU25", "NQU25", "ESU25"} for row in rows)
    assert all(row[8] == "2025-09-19" for row in rows)
    assert all(row[6].isdigit() for row in rows)
    assert all("e" not in row[2].lower() for row in rows)
    assert all(row[2].count(".") == 1 and len(row[2].split(".")[1]) >= 2 for row in rows)
    filled_row = next(
        row
        for row in rows
        if row[0] == "2025-07-02T10:30:00-04:00" and row[1] == "MNQ"
    )
    assert filled_row[2] == filled_row[3] == filled_row[4] == filled_row[5]
    assert filled_row[6] == "0"

    with fills_path.open(newline="", encoding="utf-8") as handle:
        fill_rows = list(csv.DictReader(handle))
    assert list(fill_rows[0]) == [
        "timestamp",
        "symbol",
        "contract",
        "expiry",
        "previous_close",
    ]
    assert fill_rows == [
        {
            "timestamp": "2025-07-02T10:30:00-04:00",
            "symbol": "MNQ",
            "contract": "MNQU25",
            "expiry": "2025-09-19",
            "previous_close": "20022.375",
        }
    ]

    validator = json.loads(validator_path.read_text(encoding="utf-8"))
    assert validator["ok"] is True
    assert validator["aligned"] is True
    assert validator["session_validation"]["invalid_sessions"] == 0
    assert validator["session_validation"]["missing_session_count"] == 0
    assert validator["session_validation"]["scheduled_early_close_sessions"] == ["2025-07-03"]
    assert len(validator["all_sessions"]) == 3
    assert len(validator["sessions"]) == 3
    assert validator["all_common_bars"] == 1080
    assert validator["common_bars"] == 1080
    assert validator["series_mode"] == "raw"
    assert validator["exclude_roll_sessions"] is True
    assert "mtime" not in validator["manifest"]
    assert validator["path"] == "data/real/bars_mnq_nq_es_1m.csv"

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["schema_version"] == "databento-pipeline-summary-v1"
    assert summary["snapshot_id"] == result.snapshot.snapshot_id
    assert summary["expected_contracts"] == 3
    assert summary["sessions"]["calendar"] == 3
    assert summary["sessions"]["evaluated"] == 3
    assert summary["sessions"]["early_closes"] == [
        {"date": "2025-07-03", "close": "13:00", "bars_per_root": 240}
    ]
    assert summary["bars"]["rows_total"] == 3240
    assert summary["fills"]["count"] == 1
    assert summary["acceptance"]["P1"] is True
    assert summary["acceptance"]["P5"] is True
    assert summary["acceptance"]["P9"] is False
    assert summary["acceptance"]["P10"] is False
    assert summary["acceptance"]["P11"] is False
    assert summary["qa_status"] == "PENDING"
    assert summary["accepted_for_confirmatory"] is False

    manifest = json.loads(provenance_path.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "databento-provenance-v1"
    assert manifest["snapshot_id"] == result.snapshot.snapshot_id
    assert manifest["pipeline"]["spec_version"] == "1.0"
    assert manifest["pipeline"]["pipeline_version"] == "1.0.0"
    assert len(manifest["pipeline"]["code_sha256"]) == 64
    assert manifest["source"]["dataset"] == "GLBX.MDP3"
    assert manifest["source"]["definition_schema"] == "definition"
    assert manifest["source"]["bar_schema"] == "ohlcv-1m"
    assert manifest["queries"]["definitions"]["stype_in"] == "parent"
    assert manifest["queries"]["definitions"]["symbols"] == ["MNQ.FUT", "NQ.FUT", "ES.FUT"]
    assert manifest["queries"]["bars"]["stype_in"] == "raw_symbol"
    assert manifest["queries"]["bars"]["symbols"] == ["MNQU5", "NQU5", "ESU5"]
    assert manifest["queries"]["definitions"]["fragments"][0]["file"] == "definitions.dbn.zst"
    assert manifest["queries"]["bars"]["fragments"][0]["file"] == "bars.dbn.zst"
    assert manifest["definitions"]["expected"] == 3
    assert manifest["definitions"]["found"] == 3
    assert manifest["definitions"]["audit"]["path"] == "reports/backtest/databento_definitions_audit.json"
    assert len(manifest["contracts"]) == 3
    contract = manifest["contracts"][0]
    assert contract["canonical_contract"] == "MNQU25"
    assert contract["expiration_precision"] == "timestamp"
    assert contract["expiry_date"] == "2025-09-19"
    assert contract["roll_date"] == "2025-09-11"
    assert contract["instrument_ids_by_session"] == {
        "2025-07-01": 5000,
        "2025-07-02": 5000,
        "2025-07-03": 5000,
    }
    assert manifest["rolls"]["by_root"] == {"MNQ": [], "NQ": [], "ES": []}
    assert manifest["rolls"]["equal_across_roots"] is True
    assert manifest["sessions"]["calendar_sessions"] == 3
    assert manifest["sessions"]["early_closes"] == [
        {"date": "2025-07-03", "close": "13:00", "bars_per_root": 240}
    ]
    assert manifest["sessions"]["counts_by_session"]["2025-07-03"] == {
        "MNQ": 240,
        "NQ": 240,
        "ES": 240,
    }
    assert manifest["bars"]["rows_by_root"] == {"MNQ": 1080, "NQ": 1080, "ES": 1080}
    assert manifest["bars"]["rows_total"] == 3240
    assert manifest["bars"]["filled_minutes"] == 1
    assert manifest["bars"]["discarded"]["premarket"] == 0
    assert manifest["fills"]["count"] == 1
    assert manifest["fills"]["max_consecutive"] == 1
    assert manifest["fills"]["minutes"][0]["symbol"] == "MNQ"
    assert manifest["outputs"]["bars"]["sha256"] == sha256_file(bars_path)
    assert manifest["outputs"]["fills"]["sha256"] == sha256_file(fills_path)
    assert manifest["outputs"]["summary"]["sha256"] == sha256_file(summary_path)
    assert manifest["validation"]["ok"] is True
    assert manifest["validation"]["sha256"] == sha256_file(validator_path)
    assert manifest["validation"]["counts"]["contracts"] == 3
    assert manifest["qa"]["status"] == "PENDING"
    assert manifest["qa"]["sha256"] == sha256_file(qa_path)
    assert manifest["acceptance"]["P1"]["ok"] is True
    assert manifest["acceptance"]["P9"]["status"] == "PENDING"
    assert manifest["acceptance"]["P10"]["status"] == "PENDING"
    assert manifest["acceptance"]["P11"]["status"] == "PENDING"
    assert manifest["confirmatory"]["required_hashes"]["bars_csv_sha256"] == sha256_file(
        bars_path
    )
    assert any(item["code"] == "STYPE_OUT_INSTRUMENT_ID" for item in manifest["warnings"])

    content_view = copy.deepcopy(manifest)
    content_view.pop("created_at_utc")
    content_view["hashes"] = {}
    assert manifest["hashes"]["content_sha256"] == sha256_bytes(
        canonical_json_bytes(content_view)
    )
    manifest_view = copy.deepcopy(manifest)
    manifest_view["hashes"].pop("manifest_sha256")
    assert manifest["hashes"]["manifest_sha256"] == sha256_bytes(
        canonical_json_bytes(manifest_view)
    )

    hashes = confirmatory_manifest_hashes(
        provenance_path=provenance_path,
        bars_path=bars_path,
        fills_path=fills_path,
        qa_path=qa_path,
        validator_path=validator_path,
    )
    assert hashes == {
        "bars_csv_sha256": sha256_file(bars_path),
        "fills_csv_sha256": sha256_file(fills_path),
        "databento_provenance_sha256": sha256_file(provenance_path),
        "databento_qa_sha256": sha256_file(qa_path),
        "validator_sha256": sha256_file(validator_path),
    }

    snapshot_dir = result.snapshot.directory
    assert snapshot_dir.name == result.snapshot.snapshot_id
    for name in (
        "definitions.dbn.zst",
        "bars.dbn.zst",
        "definitions.request.json",
        "bars.request.json",
        "download.json",
    ):
        assert (snapshot_dir / name).exists()
    download = json.loads((snapshot_dir / "download.json").read_text(encoding="utf-8"))
    assert download["snapshot_id"] == result.snapshot.snapshot_id
    assert download["client"]["package"] == "databento"
    assert download["endpoint"] == "historical.timeseries.get_range"
    assert "db-sentinel-no-debe-aparecer" not in json.dumps(download)
    assert "api_key" not in json.dumps(download).lower()


def test_pipeline_roll_range(tmp_path):
    start, end = date(2025, 3, 12), date(2025, 3, 14)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    definition_set = parse_definitions(definitions, codes)
    plan = build_session_plan(definition_set, start, end)
    bars = make_bars(start, end, definitions)
    extra = [
        make_bar(
            date(2025, 3, 12),
            "MNQ",
            570,
            plan.instrument_ids_by_contract["MNQM25"]["2025-03-12"],
            definition_set.contracts["MNQM25"].raw_symbols[0],
        ),
        make_bar(
            date(2025, 3, 14),
            "MNQ",
            570,
            plan.instrument_ids_by_contract["MNQH25"]["2025-03-14"],
            definition_set.contracts["MNQH25"].raw_symbols[0],
        ),
    ]
    result = run_small_pipeline(tmp_path, start, end, definitions, bars + extra)

    with result.paths["bars"].open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by_day: dict[str, set[str]] = {}
    for row in rows:
        by_day.setdefault(row["timestamp"][:10], set()).add(row["contract"])
    assert by_day["2025-03-12"] == {"MNQH25", "NQH25", "ESH25"}
    assert by_day["2025-03-13"] == {"MNQH25", "NQH25", "ESH25"}
    assert by_day["2025-03-14"] == {"MNQM25", "NQM25", "ESM25"}

    validator = result.validation.report
    assert validator["ok"] is True
    assert validator["roll_sessions"] == ["2025-03-13"]
    assert len(validator["rolls"]) == 1
    assert validator["rolls"][0]["from"] == {
        "MNQ": "MNQH25",
        "NQ": "NQH25",
        "ES": "ESH25",
    }
    assert validator["rolls"][0]["to"] == {
        "MNQ": "MNQM25",
        "NQ": "NQM25",
        "ES": "ESM25",
    }
    assert len(validator["all_sessions"]) == 3
    assert len(validator["sessions"]) == 2
    assert validator["all_common_bars"] == 1260
    assert validator["common_bars"] == 840

    manifest = result.manifest
    assert manifest["rolls"]["by_root"] == {
        "MNQ": ["2025-03-13"],
        "NQ": ["2025-03-13"],
        "ES": ["2025-03-13"],
    }
    assert manifest["rolls"]["roll_events"] == 3
    assert manifest["bars"]["discarded"]["inactive_contract"] == 2
    assert manifest["sessions"]["roll_sessions"] == 1
    assert manifest["sessions"]["evaluated_sessions"] == 2
    assert manifest["validation"]["counts"]["roll_sessions"] == 1
    assert manifest["validation"]["counts"]["roll_events"] == 3


def test_pipeline_determinism_and_snapshot_reuse(tmp_path):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(
        start,
        end,
        definitions,
        skip={(date(2025, 7, 2), "MNQ", 630)},
    )
    run1 = tmp_path / "run1"
    first = run_small_pipeline(run1, start, end, definitions, bars, check_determinism=True)
    assert first.acceptance["P9"]["ok"] is True
    assert first.acceptance["P9"]["verified"] is True
    assert first.summary["acceptance"]["P9"] is True
    snapshot_id = first.snapshot.snapshot_id
    bars_bytes = first.paths["bars"].read_bytes()
    fills_bytes = first.paths["fills"].read_bytes()
    summary_bytes = first.paths["summary"].read_bytes()
    content_sha = first.manifest["hashes"]["content_sha256"]

    # Copiar el snapshot al raw_root de la segunda ejecución y no consultar red.
    run2 = tmp_path / "run2"
    raw1 = run1 / "data/real/databento/raw"
    raw2 = run2 / "data/real/databento/raw"
    raw2.mkdir(parents=True, exist_ok=True)
    shutil.copytree(raw1 / snapshot_id, raw2 / snapshot_id)
    second = dp.run_pipeline(
        start=start,
        end=end,
        root=run2,
        snapshot_id=snapshot_id,
        client=RaisingClient(),
        record_loader=json_record_loader,
        check_determinism=True,
    )
    assert second.paths["bars"].read_bytes() == bars_bytes
    assert second.paths["fills"].read_bytes() == fills_bytes
    assert second.paths["summary"].read_bytes() == summary_bytes
    assert second.manifest["hashes"]["content_sha256"] == content_sha
    assert second.snapshot.snapshot_id == snapshot_id

    # Reutilizar el snapshot existente no lo sobrescribe ni cambia download.json.
    download_before = (raw1 / snapshot_id / "download.json").read_bytes()
    client = FakeClient({"definition": definitions, "ohlcv-1m": bars})
    reused = dp.download_snapshot(
        client,
        start=start,
        end=end,
        expected_codes=codes,
        raw_root=raw1,
        downloaded_at_utc="2030-01-01T00:00:00Z",
        record_loader=json_record_loader,
    )
    assert reused.snapshot_id == snapshot_id
    assert (raw1 / snapshot_id / "download.json").read_bytes() == download_before

    # Un byte cambiado en el crudo invalida el snapshot.
    broken = tmp_path / "broken"
    shutil.copytree(raw1 / snapshot_id, broken / snapshot_id)
    raw_file = broken / snapshot_id / "bars.dbn.zst"
    data = bytearray(raw_file.read_bytes())
    data[0] ^= 0xFF
    raw_file.write_bytes(bytes(data))
    with pytest.raises(PipelineError, match="SHA-256 crudo distinto"):
        load_snapshot(broken / snapshot_id, record_loader=json_record_loader)


def test_pipeline_no_overwrite_and_missing_key(tmp_path, monkeypatch):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(start, end, definitions)
    run_small_pipeline(tmp_path, start, end, definitions, bars)

    with pytest.raises(PipelineError, match="ya existe"):
        run_small_pipeline(tmp_path, start, end, definitions, bars)
    with pytest.raises(PipelineError, match="Mismo snapshot y misma versión"):
        run_small_pipeline(
            tmp_path, start, end, definitions, bars, allow_overwrite=True
        )

    monkeypatch.delenv("DATABENTO_API_KEY", raising=False)
    with pytest.raises(PipelineError, match="Falta DATABENTO_API_KEY"):
        dp.run_pipeline(start=start, end=end, root=tmp_path / "nokey")
    with pytest.raises(SystemExit, match="DATABENTO_API_KEY"):
        dp.main(
            [
                "--start",
                start.isoformat(),
                "--end",
                end.isoformat(),
                "--out",
                str(tmp_path / "nokey" / "bars.csv"),
            ]
        )


def test_format_price_and_volume_exact():
    assert format_price(20_000 * 1_000_000_000) == "20000.00"
    assert format_price(20_015_250_000_000) == "20015.25"
    assert format_price(20_015_125_000_000) == "20015.125"
    assert format_price(20_015_000_000_001) == "20015.000000001"
    assert format_price(1) == "0.000000001"
    assert "e" not in format_price(20_015_000_000_001).lower()
