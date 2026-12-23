"""Validación de CSV: reglas, informe estructurado y estado del feed."""

from __future__ import annotations

from datetime import date, timedelta, timezone
from pathlib import Path

import pytest

from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.market.csv_data import (
    CsvDataset,
    CsvValidationError,
    _read_csv,
    inspect_csv,
    parse_timestamp,
)
from server.market.feed import CSVFeed
from server.market.synthetic import build_session
from server.timeutil import et_minutes, local_dt

HEADER = "timestamp,symbol,open,high,low,close,volume"
SYMBOLS = ("MNQ", "NQ", "ES")


def _write(path: Path, rows: list[str], header: str = HEADER) -> Path:
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


def _session_rows(
    day: date,
    *,
    symbols: tuple[str, ...] = SYMBOLS,
    premarket: bool = False,
    timestamp: str = "iso",
    fixed_offset: timezone | None = None,
) -> list[str]:
    data = build_session(day, Settings())
    rows: list[str] = []
    for symbol in symbols:
        for bar in data[symbol]:
            if not premarket and et_minutes(bar.ts) < 9 * 60:
                continue
            if timestamp == "epoch":
                raw_ts = str(bar.ts)
            elif fixed_offset is not None:
                raw_ts = local_dt(bar.ts).replace(tzinfo=fixed_offset).isoformat()
            else:
                raw_ts = local_dt(bar.ts).isoformat()
            rows.append(
                f"{raw_ts},{symbol},{bar.open},{bar.high},{bar.low},{bar.close},{bar.volume}"
            )
    return rows


def _write_sessions(path: Path, days: list[date], **kwargs) -> Path:
    rows: list[str] = []
    for day in days:
        rows.extend(_session_rows(day, **kwargs))
    return _write(path, rows)


def test_good_csv_is_accepted_with_clean_validation_report(tmp_path: Path):
    path = _write_sessions(tmp_path / "good.csv", [date(2025, 6, 3)])

    report = inspect_csv(path)

    assert report["ok"] is True, report["errors"]
    validation = report["validation"]
    assert validation["ok"] is True
    assert validation["rows_read"] == validation["rows_valid"] == 420 * 3
    assert validation["error_counts"] == {}
    assert validation["warning_counts"] == {}
    assert validation["first_errors"] == []
    assert validation["first_warnings"] == []
    assert report["manifest"]["validation"] == validation
    assert CsvDataset.load(path).report["validation"]["ok"] is True


def test_three_session_fixture_has_clean_validation_report():
    fixture = (
        Path(__file__).resolve().parents[1]
        / "tests"
        / "fixtures"
        / "bars_mnq_nq_es_1m_3sessions.csv"
    )

    report = inspect_csv(fixture)

    assert report["ok"] is True, report["errors"]
    validation = report["validation"]
    assert validation["ok"] is True
    assert validation["rows_valid"] == 3285
    assert validation["error_counts"] == {}
    assert validation["warning_counts"] == {}


def test_feed_status_and_snapshot_expose_validation_report(tmp_path: Path):
    path = _write_sessions(tmp_path / "good.csv", [date(2025, 6, 3)])
    settings = Settings()
    settings.feed.provider = "csv"
    settings.feed.csv_path = str(path)
    settings.feed.replay_speed = 200

    feed = CSVFeed(settings)
    info = feed.describe()
    assert info["validation"]["ok"] is True
    assert info["validation"]["rows_valid"] == 420 * 3

    store = Store(tmp_path / "engine.db")
    try:
        engine = TradingEngine(store, settings)
        snapshot = engine.snapshot()
        assert snapshot["data"]["validation"]["ok"] is True
        assert snapshot["data"]["validation"]["rows_valid"] == 420 * 3
    finally:
        store.close()


def test_bad_file_collects_counts_and_first_offending_rows(tmp_path: Path):
    ts0 = "2025-06-03T09:00:00-04:00"
    ts1 = "2025-06-03T09:01:00-04:00"
    path = _write(
        tmp_path / "bad.csv",
        [
            f"{ts0},MNQ,10,11,9,10,1",
            f"{ts0},NQ,10,11,9,10,1",
            f"{ts0},ES,10,11,9,10,1",
            f"{ts1},MNQ,10,9,8,10,1",
            f"{ts1},NQ,10,11,9,10,-1",
            f"{ts1},ES,0,11,9,10,1",
            f"{ts0},MNQ,10,11,9,10,1",
            "2025-06-03T08:59:00-04:00,NQ,10,11,9,10,1",
        ],
    )

    report = inspect_csv(path)

    assert report["ok"] is False
    validation = report["validation"]
    assert validation["ok"] is False
    assert validation["rows_read"] == 8
    assert validation["rows_valid"] == 3
    assert validation["error_counts"] == {
        "ohlc": 1,
        "volume": 1,
        "price": 1,
        "duplicate": 1,
        "order": 1,
    }
    assert validation["total_errors"] == 5
    assert [item["rule"] for item in validation["first_errors"]] == [
        "ohlc",
        "volume",
        "price",
        "duplicate",
        "order",
    ]
    assert validation["first_errors"][0]["line"] == 5
    assert validation["first_errors"][0]["row"][1] == "MNQ"
    assert len(validation["first_errors"][0]["row"]) == 7
    assert "OHLC incoherente" in report["errors"][0]
    assert "4 error(es) más" in report["errors"][0]

    with pytest.raises(CsvValidationError) as excinfo:
        _read_csv(path)
    assert excinfo.value.report.error_counts["ohlc"] == 1
    assert "OHLC incoherente" in str(excinfo.value)


def test_validation_report_caps_first_rows_but_counts_all_errors(tmp_path: Path):
    rows = [
        f"2025-06-03T09:0{minute}:00-04:00,MNQ,10,9,8,10,1"
        for minute in range(8)
    ]
    path = _write(tmp_path / "many.csv", rows)

    report = inspect_csv(path)

    validation = report["validation"]
    assert validation["total_errors"] == 8
    assert validation["error_counts"]["ohlc"] == 8
    assert len(validation["first_errors"]) == 5
    assert len(validation["errors"]) == 8
    assert validation["rows_valid"] == 0


@pytest.mark.parametrize(
    ("header", "rows", "rule", "message"),
    [
        (
            "timestamp,symbol,open,high,low",
            [],
            "columns",
            "Faltan columnas requeridas",
        ),
        (
            "timestamp,symbol,open,high,low,close,close",
            [],
            "header",
            "Columnas duplicadas",
        ),
        (
            "timestamp,symbol,open,high,low,close,expiry",
            [],
            "columns",
            "expiry requiere",
        ),
    ],
)
def test_header_validation_reports_clear_errors(
    tmp_path: Path, header: str, rows: list[str], rule: str, message: str
):
    path = _write(tmp_path / "header.csv", rows, header)

    report = inspect_csv(path)

    assert report["ok"] is False
    assert report["validation"]["error_counts"][rule] == 1
    assert message in report["errors"][0]


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        ("2025-06-03T09:00:00", "zona horaria"),
        ("2025-06-03T09:00:00.500-04:00", "no alineado al minuto"),
        ("2025-06-03T09:00:30-04:00", "no alineado al minuto"),
        ("1748955600.5", "no alineado al minuto"),
        ("1748955600000", "milisegundos"),
        ("nan", "timestamp inválido"),
    ],
)
def test_timestamp_validation_rejects_bad_precision_and_timezone(
    raw: str, message: str
):
    with pytest.raises(ValueError, match=message):
        parse_timestamp(raw, 4)


def test_unknown_symbol_is_rejected_with_clear_error(tmp_path: Path):
    rows = _session_rows(date(2025, 6, 3))
    rows.append("2025-06-03T09:30:00-04:00,CL,70,71,69,70,10")
    path = _write(tmp_path / "unknown_symbol.csv", rows)

    report = inspect_csv(path)

    assert report["ok"] is False
    validation = report["validation"]
    assert validation["error_counts"]["symbol"] == 1
    assert "símbolo desconocido 'CL'" in report["errors"][0]
    assert "MNQ, NQ, ES" in report["errors"][0]
    with pytest.raises(CsvValidationError, match="símbolo desconocido"):
        CsvDataset.load(path)


def test_timestamp_error_is_counted_in_validation_report(tmp_path: Path):
    path = _write(
        tmp_path / "bad_ts.csv",
        ["2025-06-03T09:00:00.500-04:00,MNQ,10,11,9,10,1"],
    )

    report = inspect_csv(path)

    assert report["ok"] is False
    assert report["validation"]["error_counts"]["timestamp"] == 1
    assert "no alineado al minuto" in report["errors"][0]


@pytest.mark.parametrize(
    ("row", "rule", "message"),
    [
        ("2025-06-03T09:00:00-04:00,MNQ,nan,11,9,10,1", "price", "no finito"),
        ("2025-06-03T09:00:00-04:00,MNQ,10,inf,9,10,1", "price", "no finito"),
        (
            "2025-06-03T09:00:00-04:00,MNQ,0,11,9,10,1",
            "price",
            "precios deben ser positivos",
        ),
        (
            "2025-06-03T09:00:00-04:00,MNQ,-1,11,9,10,1",
            "price",
            "precios deben ser positivos",
        ),
        (
            "2025-06-03T09:00:00-04:00,MNQ,10,9,8,10,1",
            "ohlc",
            "OHLC incoherente",
        ),
        (
            "2025-06-03T09:00:00-04:00,MNQ,10,11,10.5,10,1",
            "ohlc",
            "OHLC incoherente",
        ),
    ],
)
def test_price_and_ohlc_rules(
    tmp_path: Path, row: str, rule: str, message: str
):
    path = _write(tmp_path / "price.csv", [row])

    report = inspect_csv(path)

    assert report["ok"] is False
    assert report["validation"]["error_counts"][rule] == 1
    assert message in report["errors"][0]


def test_volume_rules_and_warnings(tmp_path: Path):
    negative = _write(
        tmp_path / "neg.csv",
        ["2025-06-03T09:00:00-04:00,MNQ,10,11,9,10,-1"],
    )
    report = inspect_csv(negative)
    assert report["ok"] is False
    assert report["validation"]["error_counts"]["volume"] == 1
    assert "volumen negativo" in report["errors"][0]

    nan_volume = _write(
        tmp_path / "nan.csv",
        ["2025-06-03T09:00:00-04:00,MNQ,10,11,9,10,nan"],
    )
    report = inspect_csv(nan_volume)
    assert report["ok"] is False
    assert report["validation"]["error_counts"]["volume"] == 1
    assert "volume no finito" in report["errors"][0]

    zero = _write_sessions(tmp_path / "zero.csv", [date(2025, 6, 3)])
    lines = zero.read_text(encoding="utf-8").splitlines()
    parts = lines[1].split(",")
    parts[6] = "0"
    lines[1] = ",".join(parts)
    zero.write_text("\n".join(lines) + "\n", encoding="utf-8")
    report = inspect_csv(zero)
    assert report["ok"] is True, report["errors"]
    validation = report["validation"]
    assert validation["warning_counts"]["volume_zero"] == 1
    assert validation["first_warnings"][0]["rule"] == "volume_zero"
    assert validation["first_warnings"][0]["line"] == 2
    assert any("volumen 0" in warning for warning in report["warnings"])


def test_zero_volume_warning_counts_all_rows(tmp_path: Path):
    path = _write_sessions(tmp_path / "zero_many.csv", [date(2025, 6, 3)])
    lines = path.read_text(encoding="utf-8").splitlines()
    for index in range(1, 4):
        parts = lines[index].split(",")
        parts[6] = "0"
        lines[index] = ",".join(parts)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    report = inspect_csv(path)

    assert report["ok"] is True, report["errors"]
    validation = report["validation"]
    assert validation["warning_counts"]["volume_zero"] == 3
    assert len(validation["first_warnings"]) == 3
    assert any("(y 2 más)" in warning for warning in report["warnings"])


def test_missing_volume_column_is_a_warning(tmp_path: Path):
    rows = _session_rows(date(2025, 6, 3))
    stripped = [",".join(row.split(",")[:6]) for row in rows]
    path = _write(
        tmp_path / "no_volume.csv",
        stripped,
        "timestamp,symbol,open,high,low,close",
    )

    report = inspect_csv(path)

    assert report["ok"] is True, report["errors"]
    validation = report["validation"]
    assert validation["warning_counts"]["missing_volume"] == 1
    assert any("Columna volume ausente" in warning for warning in report["warnings"])


def test_duplicate_rows_are_rejected_and_contracts_can_overlap(tmp_path: Path):
    ts = "2025-06-03T09:00:00-04:00"
    duplicate = _write(
        tmp_path / "dup.csv",
        [
            f"{ts},MNQ,10,11,9,10,1",
            f"{ts},MNQ,10,11,9,10,1",
        ],
    )
    report = inspect_csv(duplicate)
    assert report["ok"] is False
    assert report["validation"]["error_counts"]["duplicate"] == 1
    assert "timestamp duplicado" in report["errors"][0]

    overlap = _write(
        tmp_path / "overlap.csv",
        [
            f"{ts},MNQ,10,11,9,10,1,MNQM25",
            f"{ts},MNQ,10,11,9,10,1,MNQU25",
        ],
        HEADER + ",contract",
    )
    data = _read_csv(overlap)
    assert data.row_count == 2
    assert data.validation.ok is True


def test_unsorted_rows_are_rejected_per_symbol_stream(tmp_path: Path):
    rows = _session_rows(date(2025, 6, 3))
    mnq_indices = [index for index, row in enumerate(rows) if row.split(",")[1] == "MNQ"]
    first, second = mnq_indices[0], mnq_indices[1]
    rows[first], rows[second] = rows[second], rows[first]
    path = _write(tmp_path / "unsorted.csv", rows)

    report = inspect_csv(path)

    assert report["ok"] is False
    validation = report["validation"]
    assert validation["error_counts"]["order"] == 1
    assert validation["first_errors"][0]["rule"] == "order"
    assert "fuera de orden" in report["errors"][0]
    with pytest.raises(ValueError, match="fuera de orden"):
        CsvDataset.load(path)


def test_symbol_grouped_csv_is_accepted(tmp_path: Path):
    path = _write_sessions(tmp_path / "grouped.csv", [date(2025, 6, 3)])

    report = inspect_csv(path)

    assert report["ok"] is True, report["errors"]


def test_missing_minute_is_reported_as_session_error(tmp_path: Path):
    rows = _session_rows(date(2025, 6, 3))
    rows = [
        row
        for row in rows
        if not (row.split(",")[1] == "MNQ" and "T09:30:00" in row)
    ]
    path = _write(tmp_path / "gap.csv", rows)

    report = inspect_csv(path)

    assert report["ok"] is False
    session = report["session_validation"]["sessions"][0]
    assert session["missing_bars"] == 1
    assert session["first_missing"] == "2025-06-03 09:30"
    assert report["validation"]["error_counts"]["session"] >= 1
    assert any("incompleta" in error for error in report["errors"])
    with pytest.raises(ValueError, match="incompleta"):
        CsvDataset.load(path)


def test_missing_complete_session_is_reported(tmp_path: Path):
    rows = _session_rows(date(2025, 6, 3)) + _session_rows(date(2025, 6, 5))
    path = _write(tmp_path / "missing_day.csv", rows)

    report = inspect_csv(path)

    assert report["ok"] is False
    validation = report["session_validation"]
    assert validation["missing_sessions"] == ["2025-06-04"]
    assert report["validation"]["error_counts"]["session"] >= 1
    assert any("completa ausente" in error for error in report["errors"])


@pytest.mark.parametrize(
    "days",
    [
        [date(2025, 3, 7), date(2025, 3, 10)],
        [date(2025, 10, 31), date(2025, 11, 3)],
    ],
)
def test_dst_boundary_sessions_validate_with_et_offsets(
    tmp_path: Path, days: list[date]
):
    path = _write_sessions(tmp_path / "dst.csv", days)

    report = inspect_csv(path)

    assert report["ok"] is True, report["errors"]
    assert report["validation"]["ok"] is True
    assert report["session_count"] == 2
    text = path.read_text(encoding="utf-8")
    assert "-05:00" in text and "-04:00" in text


def test_dst_boundary_epoch_timestamps_are_accepted(tmp_path: Path):
    path = _write_sessions(
        tmp_path / "dst_epoch.csv",
        [date(2025, 3, 7), date(2025, 3, 10)],
        timestamp="epoch",
    )

    report = inspect_csv(path)

    assert report["ok"] is True, report["errors"]


@pytest.mark.parametrize(
    ("day", "offset_hours"),
    [
        (date(2025, 6, 3), -5),
        (date(2025, 12, 1), -4),
    ],
)
def test_fixed_offset_across_dst_shifts_session_and_fails(
    tmp_path: Path, day: date, offset_hours: int
):
    fixed = timezone(timedelta(hours=offset_hours))
    path = _write_sessions(
        tmp_path / "fixed_offset.csv",
        [day],
        fixed_offset=fixed,
    )

    report = inspect_csv(path)

    assert report["ok"] is False
    assert report["session_validation"]["ok"] is False
    assert any("incompleta" in error for error in report["errors"])


def test_missing_file_report_includes_validation_section(tmp_path: Path):
    report = inspect_csv(tmp_path / "missing.csv")

    assert report["ok"] is False
    assert "No se encontró el CSV" in report["errors"][0]
    assert report["validation"]["ok"] is False
    assert report["validation"]["error_counts"]["general"] == 1


def test_invalid_series_mode_report_includes_validation_section(tmp_path: Path):
    path = _write_sessions(tmp_path / "good.csv", [date(2025, 6, 3)])

    report = inspect_csv(path, series_mode="otro")

    assert report["ok"] is False
    assert "series_mode inválido" in report["errors"][0]
    assert report["validation"]["error_counts"]["general"] == 1


def test_dataset_load_raises_validation_error_with_report(tmp_path: Path):
    path = _write(
        tmp_path / "bad.csv",
        ["2025-06-03T09:00:00-04:00,MNQ,10,9,8,10,1"],
    )

    with pytest.raises(CsvValidationError) as excinfo:
        CsvDataset.load(path)

    assert excinfo.value.report.error_counts["ohlc"] == 1
