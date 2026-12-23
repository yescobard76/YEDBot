"""More CSV validation edge cases: encodings, warnings, contracts and CLI."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pytest

from server.config import Settings
from server.market import csv_data
from server.market.contracts import ContractSpec
from server.market.csv_data import (
    CsvRows,
    CsvValidationError,
    ValidationReport,
    _apply_session_validation,
    _build_selection,
    _canonical_payload,
    _contract_offset,
    _fmt,
    _guard_forward_bars,
    _read_csv,
    _select_contract_rows,
    inspect_csv,
    load_bars,
    parse_timestamp,
)
from server.market.synthetic import build_session
from server.models import Bar
from server.timeutil import et_date, et_minutes, local_dt, timestamp_for

HEADER = "timestamp,symbol,open,high,low,close,volume"


def _write(path: Path, lines: list[str], header: str = HEADER) -> Path:
    path.write_text("\n".join([header, *lines]) + "\n", encoding="utf-8")
    return path


def _ts(day: date, hhmm: str = "09:30") -> int:
    return timestamp_for(day, hhmm)


def test_parse_timestamp_rejects_non_numeric_and_unaligned_epoch() -> None:
    with pytest.raises(ValueError, match="timestamp inválido"):
        parse_timestamp("abc", 3)
    with pytest.raises(ValueError, match="no alineado al minuto"):
        parse_timestamp("1748957401", 3)
    with pytest.raises(ValueError, match="timestamp inválido"):
        parse_timestamp("nan", 3)


def test_read_csv_skips_blank_lines_and_handles_volume_zero_warning_cap(tmp_path) -> None:
    rows = [
        f"{_ts(date(2025, 6, 3), f'09:{minute:02d}')},MNQ,10,11,9,10,0"
        for minute in range(30, 38)
    ]
    path = _write(tmp_path / "zero.csv", rows)

    data = _read_csv(path)

    assert data.row_count == 8
    assert data.validation.warning_counts["volume_zero"] == 8
    assert len(data.validation.first_warnings) == csv_data.MAX_REPORTED_ROWS

    blank = tmp_path / "blank.csv"
    blank.write_text(
        HEADER + "\n\n" + f"{_ts(date(2025, 6, 3))},MNQ,10,11,9,10,1\n\n",
        encoding="utf-8",
    )
    assert _read_csv(blank).row_count == 1


def test_read_csv_reports_encoding_nul_and_io_errors(tmp_path, monkeypatch) -> None:
    bad_utf8 = tmp_path / "latin.csv"
    bad_utf8.write_bytes(b"timestamp,symbol,open,high,low,close,volume\n\xff\xfe\n")
    with pytest.raises(CsvValidationError) as excinfo:
        _read_csv(bad_utf8)
    assert excinfo.value.report.error_counts.get("encoding") == 1

    nul = tmp_path / "nul.csv"
    nul.write_bytes(HEADER.encode() + b"\n" + b"\x00" * 4 + b"\n")

    def broken_reader(*args, **kwargs):
        raise csv_data.csv.Error("CSV mal formado")

    monkeypatch.setattr(csv_data.csv, "reader", broken_reader)
    with pytest.raises(CsvValidationError) as excinfo:
        _read_csv(nul)
    assert excinfo.value.report.error_counts.get("csv") == 1

    with pytest.raises(CsvValidationError) as excinfo:
        _read_csv(tmp_path)
    assert excinfo.value.report.error_counts.get("io") == 1


def test_guard_forward_bars_rejects_empty_and_load_bars_accepts_forward(tmp_path) -> None:
    with pytest.raises(ValueError, match="no contiene velas"):
        _guard_forward_bars({})

    day = date(2026, 12, 1)
    data = build_session(day, Settings())
    rows: list[str] = []
    for symbol in ("MNQ", "NQ", "ES"):
        for bar in data[symbol]:
            if et_minutes(bar.ts) < 9 * 60:
                continue
            rows.append(
                f"{local_dt(bar.ts).isoformat()},{symbol},{bar.open},{bar.high},{bar.low},{bar.close},{bar.volume}"
            )
    path = _write(tmp_path / "forward.csv", rows)

    bars = load_bars(path, allow_forward=True)

    assert set(bars) == {"MNQ", "NQ", "ES"}
    assert len(bars["MNQ"]) == 420


def test_fmt_handles_none() -> None:
    assert _fmt(None) is None
    assert _fmt(0) is not None


def test_canonical_payload_includes_all_overlapping_contracts(tmp_path) -> None:
    ts = _ts(date(2025, 6, 3))
    header = f"{HEADER},contract,expiry"
    path = _write(
        tmp_path / "overlap.csv",
        [
            f"{ts},MNQ,10,11,9,10,1,MNQM25,2025-06-20",
            f"{ts},MNQ,12,13,11,12,1,MNQU25,2025-09-19",
        ],
        header,
    )
    data = _read_csv(path)

    payload = _canonical_payload(data)

    contracts = [item["contract"] for item in payload["bars"]]
    assert contracts == ["MNQM25", "MNQU25"]
    assert all(item["expiry"] for item in payload["bars"])


def test_contract_offset_overlap_and_unavailable(tmp_path) -> None:
    ts = _ts(date(2025, 6, 3))
    header = f"{HEADER},contract,expiry"
    path = _write(
        tmp_path / "overlap.csv",
        [
            f"{ts},MNQ,10,11,9,10,1,MNQM25,2025-06-20",
            f"{ts},MNQ,12,13,11,12,1,MNQU25,2025-09-19",
        ],
        header,
    )
    data = _read_csv(path)

    offset, method = _contract_offset(data, "MNQ", "MNQM25", "MNQU25", date(2025, 6, 3))
    assert method == "overlap"
    assert offset == pytest.approx(2.0)

    assert _contract_offset(data, "MNQ", "MNQM25", "MNQZ25", date(2025, 6, 3)) == (
        0.0,
        "unavailable",
    )

    old_bar = Bar(_ts(date(2025, 6, 4)), 10, 11, 9, 10, 1)
    new_bar = Bar(_ts(date(2025, 6, 3)), 10, 11, 9, 10, 1)
    manual = CsvRows(
        bars={"MNQ": [old_bar, new_bar]},
        contracts={"MNQ": ["MNQM25", "MNQU25"]},
        bar_contracts={},
        contract_bars={"MNQ": {"MNQM25": [old_bar], "MNQU25": [new_bar]}},
        contract_specs={},
        contract_expiries={},
        columns=["timestamp", "symbol", "open", "high", "low", "close", "volume", "contract"],
        row_count=2,
        expiry_column=False,
        validation=ValidationReport(),
    )
    assert _contract_offset(manual, "MNQ", "MNQM25", "MNQU25", date(2025, 6, 3)) == (
        0.0,
        "unavailable",
    )


def _manual_rows(
    contract_bars: dict[str, dict[str, list[Bar]]],
    specs: dict[str, ContractSpec],
) -> CsvRows:
    bars = {symbol: [bar for rows in by_contract.values() for bar in rows] for symbol, by_contract in contract_bars.items()}
    return CsvRows(
        bars=bars,
        contracts={symbol: sorted(by_contract) for symbol, by_contract in contract_bars.items()},
        bar_contracts={},
        contract_bars=contract_bars,
        contract_specs=specs,
        contract_expiries={code: spec.expiry.isoformat() for code, spec in specs.items()},
        columns=["timestamp", "symbol", "open", "high", "low", "close", "volume", "contract"],
        row_count=sum(len(rows) for by_contract in contract_bars.values() for rows in by_contract.values()),
        expiry_column=False,
        validation=ValidationReport(),
    )


def _bar(day: date, price: float = 10.0) -> Bar:
    return Bar(_ts(day), price, price + 1, price - 1, price, 1.0)


def test_select_contract_rows_reports_expired_only_session() -> None:
    day = date(2025, 6, 23)
    old = ContractSpec("MNQM25", "MNQ", 6, 2025, date(2025, 6, 20))
    data = _manual_rows({"MNQ": {"MNQM25": [_bar(day)]}}, {"MNQM25": old})

    selection = _select_contract_rows(data, ["MNQ"])

    assert selection.rows["MNQ"] == []
    assert any("sin contrato activo para MNQ" in error for error in selection.errors)


def test_select_contract_rows_reports_unsynchronized_roll_and_build_selection() -> None:
    day1, day2, day3 = date(2025, 6, 3), date(2025, 6, 4), date(2025, 6, 5)
    specs = {
        "MNQM25": ContractSpec("MNQM25", "MNQ", 6, 2025, date(2025, 6, 20)),
        "MNQU25": ContractSpec("MNQU25", "MNQ", 9, 2025, date(2025, 9, 19)),
        "NQM25": ContractSpec("NQM25", "NQ", 6, 2025, date(2025, 6, 20)),
        "NQU25": ContractSpec("NQU25", "NQ", 9, 2025, date(2025, 9, 19)),
    }
    data = _manual_rows(
        {
            "MNQ": {"MNQM25": [_bar(day1), _bar(day2)], "MNQU25": [_bar(day3)]},
            "NQ": {"NQM25": [_bar(day1)], "NQU25": [_bar(day3)]},
        },
        specs,
    )

    selection = _select_contract_rows(data, ["MNQ", "NQ"])
    assert any("Roll no sincronizado el 2025-06-05" in error for error in selection.errors)

    _, bars, report, _ = _build_selection(data, ["MNQ", "NQ"], "raw", False)
    assert report["ok"] is False
    assert any("Roll no sincronizado" in error for error in report["errors"])
    assert len(bars) == 2


def test_build_selection_without_bars_after_roll_exclusion(tmp_path) -> None:
    day1, day2 = date(2025, 6, 3), date(2025, 6, 4)
    ts1, ts2 = _ts(day1), _ts(day2)
    header = f"{HEADER},contract,expiry"
    path = _write(
        tmp_path / "only-roll.csv",
        [
            f"{ts1},MNQ,10,11,9,10,1,MNQM25,2025-06-20",
            f"{ts1},NQ,10,11,9,10,1,NQM25,2025-06-20",
            f"{ts1},ES,10,11,9,10,1,ESM25,2025-06-20",
            f"{ts2},MNQ,10,11,9,10,1,MNQU25,2025-09-19",
        ],
        header,
    )

    report = inspect_csv(path)

    assert report["ok"] is False
    assert any("No quedan sesiones utilizables" in error for error in report["errors"])
    with pytest.raises(CsvValidationError, match="No quedan sesiones utilizables"):
        csv_data.CsvDataset.load(path)


def test_apply_session_validation_without_bars_marks_report_invalid() -> None:
    report: dict = {"ok": True, "errors": []}

    validation = _apply_session_validation(report, [])

    assert validation["ok"] is False
    assert report["ok"] is False
    assert report["errors"]


def test_csv_dataset_rolls_property(tmp_path) -> None:
    dataset = csv_data.CsvDataset(
        path=tmp_path / "x.csv",
        bars=[],
        report={},
        manifest={"rolls": [{"date": "2025-06-05"}]},
    )
    assert dataset.rolls == [{"date": "2025-06-05"}]
    assert csv_data.CsvDataset(tmp_path / "x.csv", [], {}, {}).rolls == []


def test_csv_data_main_cli(tmp_path, monkeypatch, capsys) -> None:
    day = date(2025, 6, 3)
    data = build_session(day, Settings())
    rows: list[str] = []
    for symbol in ("MNQ", "NQ", "ES"):
        for bar in data[symbol]:
            if et_minutes(bar.ts) < 9 * 60:
                continue
            rows.append(
                f"{local_dt(bar.ts).isoformat()},{symbol},{bar.open},{bar.high},{bar.low},{bar.close},{bar.volume}"
            )
    good = _write(tmp_path / "good.csv", rows)

    monkeypatch.setattr(sys, "argv", ["csv_data", str(good), "--series", "raw", "--include-roll-sessions"])
    assert csv_data.main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["ok"] is True
    assert report["series_mode"] == "raw"

    bad = _write(tmp_path / "bad.csv", [f"{_ts(day)},MNQ,10,11,9,10,1"])
    monkeypatch.setattr(sys, "argv", ["csv_data", str(bad)])
    assert csv_data.main() == 1
    report = json.loads(capsys.readouterr().out)
    assert report["ok"] is False


def test_et_date_roundtrip_for_forward_day() -> None:
    assert et_date(_ts(date(2026, 12, 1))) == date(2026, 12, 1)
