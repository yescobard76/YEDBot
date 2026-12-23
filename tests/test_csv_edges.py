"""CSV de mercado: parseo estricto, alineación y reporte de errores."""

from __future__ import annotations

from pathlib import Path

import pytest

from server.market.csv_data import (
    CsvDataset,
    _read_csv,
    align_bars,
    inspect_csv,
    parse_timestamp,
)
from server.models import Bar

HEADER = "timestamp,symbol,open,high,low,close,volume"
TS = "2026-12-01T10:00:00-05:00"


def _write(path: Path, lines: list[str], header: str = HEADER) -> Path:
    path.write_text("\n".join([header, *lines]) + "\n", encoding="utf-8")
    return path


def test_parse_timestamp_accepts_iso_offsets_z_and_epoch_seconds() -> None:
    expected = 1796137200  # 2026-12-01T10:00:00-05:00
    assert parse_timestamp("2026-12-01T10:00:00-05:00", 2) == expected
    assert parse_timestamp("2026-12-01T15:00:00Z", 2) == expected
    assert parse_timestamp(str(expected), 2) == expected


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        ("", "timestamp vacío"),
        ("123", "epoch demasiado pequeño"),
        ("4102444800", "epoch fuera de rango"),
        ("no-es-fecha", "timestamp inválido"),
        ("2026-12-01T10:00:00", "sin zona horaria"),
        ("2026-12-01T10:00:30-05:00", "no alineado al minuto"),
    ],
)
def test_parse_timestamp_reports_line_and_reason(raw: str, message: str) -> None:
    with pytest.raises(ValueError, match=message) as excinfo:
        parse_timestamp(raw, 7)
    assert "Línea 7" in str(excinfo.value)


@pytest.mark.parametrize(
    ("header", "lines", "message"),
    [
        ("timestamp,symbol,open,high,low", [], "Faltan columnas requeridas"),
        (
            "timestamp,symbol,open,high,low,close,expiry",
            [],
            "La columna expiry requiere la columna contract",
        ),
        (HEADER, [f"{TS},,10,11,9,10,1"], "symbol vacío"),
        (HEADER, [f"{TS},CL,10,11,9,10,1"], "símbolo desconocido"),
        (
            f"{HEADER},contract",
            [f"{TS},MNQ,10,11,9,10,1,"],
            "contract vacío",
        ),
        (
            f"{HEADER},contract",
            [f"{TS},MNQ,10,11,9,10,1,MNQ"],
            "inválido",
        ),
        (
            f"{HEADER},contract",
            [f"{TS},MNQ,10,11,9,10,1,MNQZ25"],
            "vencido el",
        ),
        (
            f"{HEADER},contract,expiry",
            [
                f"{TS},MNQ,10,11,9,10,1,MNQZ26,2026-12-18",
                "2026-12-01T10:01:00-05:00,MNQ,10,11,9,10,1,MNQZ26,2026-12-17",
            ],
            "dos vencimientos distintos",
        ),
        (
            f"{HEADER},contract,expiry",
            [f"{TS},MNQ,10,11,9,10,1,MNQZ26,2026-13-01"],
            "expiry inválido",
        ),
        (HEADER, [f"{TS},MNQ,10,11,9,10,-1"], "volumen negativo"),
        (HEADER, [f"{TS},MNQ,0,11,0,10,1"], "precios deben ser positivos"),
        (HEADER, [f"{TS},MNQ,abc,11,9,10,1"], "open no numérico"),
        (HEADER, [f"{TS},MNQ,10,inf,9,10,1"], "high no finito"),
        (HEADER, [f"{TS},MNQ,10,11,9,10,1", f"{TS},MNQ,10,11,9,10,1"], "timestamp duplicado"),
        (HEADER, [f"{TS},MNQ,10,9,11,10,1"], "OHLC incoherente"),
        (HEADER, [], "El CSV no contiene filas"),
    ],
)
def test_read_csv_rejects_invalid_content(
    tmp_path: Path, header: str, lines: list[str], message: str
) -> None:
    path = _write(tmp_path / "bars.csv", lines, header)
    with pytest.raises(ValueError, match=message):
        _read_csv(path)


def _bars(symbol: str, stamps: list[int]) -> list[Bar]:
    return [Bar(ts, 10.0, 11.0, 9.0, 10.5, 1.0) for ts in stamps]


def test_align_bars_reports_missing_symbol_and_duplicates() -> None:
    rows = {"MNQ": _bars("MNQ", [0, 60]), "NQ": _bars("NQ", [0, 60])}
    bars, report = align_bars(rows)
    assert bars == []
    assert report["ok"] is False
    assert any("Falta la serie ES" in error for error in report["errors"])

    duplicated = {
        "MNQ": _bars("MNQ", [0, 60, 60]),
        "NQ": _bars("NQ", [0, 60]),
        "ES": _bars("ES", [0, 60]),
    }
    _, report = align_bars(duplicated)
    assert report["ok"] is False
    assert any("Timestamp duplicado para MNQ" in error for error in report["errors"])


def test_align_bars_requires_at_least_two_common_bars() -> None:
    rows = {
        "MNQ": _bars("MNQ", [0]),
        "NQ": _bars("NQ", [0]),
        "ES": _bars("ES", [0]),
    }
    bars, report = align_bars(rows)
    assert len(bars) == 1
    assert report["ok"] is False
    assert any("al menos 2 velas comunes" in error for error in report["errors"])

    disjoint = {
        "MNQ": _bars("MNQ", [0, 60]),
        "NQ": _bars("NQ", [120, 180]),
        "ES": _bars("ES", [0, 60]),
    }
    bars, report = align_bars(disjoint)
    assert bars == []
    assert report["ok"] is False
    assert any("No hay velas comunes" in error for error in report["errors"])


def test_align_bars_warns_about_intraday_gaps() -> None:
    rows = {
        "MNQ": _bars("MNQ", [0, 60, 300]),
        "NQ": _bars("NQ", [0, 60, 300]),
        "ES": _bars("ES", [0, 60, 300]),
    }
    bars, report = align_bars(rows)
    assert len(bars) == 3
    assert report["ok"] is True
    assert report["gap_count"] == 1
    assert report["max_gap_seconds"] == 240
    assert any("huecos entre velas comunes" in warning for warning in report["warnings"])
    assert any("huecos de 2–240 min" in warning for warning in report["warnings"])


def test_inspect_csv_returns_an_error_report_instead_of_raising(tmp_path: Path) -> None:
    missing = inspect_csv(tmp_path / "missing.csv")
    assert missing["ok"] is False
    assert "No se encontró el CSV" in missing["errors"][0]
    assert missing["manifest"] is None

    path = _write(tmp_path / "bars.csv", [f"{TS},MNQ,10,11,9,10,1"])
    invalid_mode = inspect_csv(path, series_mode="otro")
    assert invalid_mode["ok"] is False
    assert "series_mode inválido" in invalid_mode["errors"][0]

    empty = _write(tmp_path / "empty.csv", [])
    report = inspect_csv(empty)
    assert report["ok"] is False
    assert "El CSV no contiene filas" in report["errors"][0]


def test_csv_dataset_load_rejects_invalid_mode_and_incomplete_sessions(tmp_path: Path) -> None:
    ts = "2025-06-03T10:00:00-04:00"
    ts_next = "2025-06-03T10:01:00-04:00"
    path = _write(
        tmp_path / "short.csv",
        [
            f"{ts},MNQ,10,11,9,10,1",
            f"{ts},NQ,10,11,9,10,1",
            f"{ts},ES,10,11,9,10,1",
            f"{ts_next},MNQ,10,11,9,10,1",
            f"{ts_next},NQ,10,11,9,10,1",
            f"{ts_next},ES,10,11,9,10,1",
        ],
    )
    with pytest.raises(ValueError, match="series_mode inválido"):
        CsvDataset.load(path, series_mode="otro")
    with pytest.raises(ValueError, match="CSV inválido"):
        CsvDataset.load(path)
    with pytest.raises(FileNotFoundError):
        CsvDataset.load(tmp_path / "missing.csv")
