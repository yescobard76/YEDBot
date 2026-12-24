"""Pruebas de la QA contra una segunda fuente y de la muestra determinista."""

from __future__ import annotations

import csv
import hashlib
import math
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

import pytest
from databento_helpers import (
    make_bars,
    make_definitions,
    run_small_pipeline,
)

from server.market import databento_pipeline as dp
from server.market.databento_common import canonical_json_bytes, format_price, sha256_bytes
from server.market.databento_pipeline import (
    DEFAULT_END,
    DEFAULT_START,
    PipelineError,
    build_session_plan,
    expected_contracts_for_range,
    parse_definitions,
)
from server.market.databento_qa import (
    QA_SEED,
    QaBar,
    build_qa_pending_report,
    evaluate_qa,
    fill_keys_from_rows,
    normalize_secondary_csv,
    qa_bar_from_row,
    qa_primary_meta,
    select_qa_sample,
)


def _default_plan():
    codes = expected_contracts_for_range(DEFAULT_START, DEFAULT_END)
    definition_set = parse_definitions(make_definitions(codes), codes)
    return build_session_plan(definition_set, DEFAULT_START, DEFAULT_END)


def test_select_qa_sample_deterministic_and_includes_required():
    plan = _default_plan()
    early_closes = [item.date for item in plan.early_closes]
    sample = select_qa_sample(plan.sessions, plan.roll_sessions, early_closes)
    sessions = [date.fromisoformat(item) for item in sample["sessions"]]
    assert sample["seed"] == QA_SEED == 20250102
    assert sessions == sorted(set(sessions))
    assert sample["count"] == len(sessions)
    assert set(plan.roll_sessions) <= set(sessions)
    assert set(early_closes) <= set(sessions)
    assert plan.sessions[0] in sessions
    assert plan.sessions[-1] in sessions
    months = {(day.year, day.month) for day in plan.sessions}
    assert months <= {(day.year, day.month) for day in sessions}
    payload = {"seed": QA_SEED, "sessions": sample["sessions"]}
    assert sample["sha256"] == sha256_bytes(canonical_json_bytes(payload))
    assert select_qa_sample(plan.sessions, plan.roll_sessions, early_closes) == sample

    selected_base = set(plan.roll_sessions) | set(early_closes) | {
        plan.sessions[0],
        plan.sessions[-1],
    }
    months_first: dict[tuple[int, int], date] = {}
    for day in plan.sessions:
        months_first.setdefault((day.year, day.month), day)
    selected_base.update(months_first.values())
    remaining = [day for day in plan.sessions if day not in selected_base]
    ranked = sorted(
        remaining,
        key=lambda day: hashlib.sha256(
            f"databento-qa-v1|{QA_SEED}|{day.isoformat()}".encode()
        ).hexdigest(),
    )
    expected_extra = ranked[: math.ceil(0.10 * len(remaining))]
    assert set(expected_extra) <= set(sessions)
    assert len(sessions) == len(selected_base) + len(expected_extra)


def test_qa_pending_report_and_pipeline(tmp_path):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(start, end, definitions)
    result = run_small_pipeline(tmp_path, start, end, definitions, bars)
    qa = result.qa_report
    assert qa["status"] == "PENDING"
    assert qa["decision"] == "PENDING"
    assert qa["secondary"] is None
    assert qa["discrepancies"] == []
    assert all(qa["metrics"][f"QA{index}"] is None for index in range(1, 10))
    assert qa["sample"]["count"] >= 3
    assert len(qa["sample"]["sha256"]) == 64
    assert qa["hashes"]["content_sha256"]
    assert qa["hashes"]["manifest_sha256"]
    assert result.manifest["qa"]["status"] == "PENDING"
    assert result.summary["qa_status"] == "PENDING"
    assert result.summary["accepted_for_confirmatory"] is False

    pending = build_qa_pending_report(
        primary_bars_path="bars.csv",
        primary_bars_sha256="a" * 64,
        primary_fills_path="fills.csv",
        primary_fills_sha256="b" * 64,
        sample=qa["sample"],
        snapshot_id="c" * 64,
        reason="sin fuente",
    )
    assert pending["status"] == "PENDING"
    assert pending["justification"] == "sin fuente"


def _write_secondary(
    primary_csv: Path,
    dest: Path,
    *,
    drop: set[tuple[str, str]] | None = None,
    mutate: Callable[[dict[str, str]], dict[str, str]] | None = None,
) -> Path:
    drop = drop or set()
    with primary_csv.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    output: list[dict[str, str]] = []
    for row in rows:
        if (row["timestamp"], row["symbol"]) in drop:
            continue
        if mutate is not None:
            row = mutate(dict(row))
        output.append(row)
    with dest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    return dest


def _primary_qa_inputs(result: dp.PipelineResult) -> tuple[list[QaBar], list[dict[str, Any]]]:
    rows = [
        qa_bar_from_row(
            {
                "ts_ns": row.ts_ns,
                "session_date": row.session_date.isoformat(),
                "minute": row.minute,
                "symbol": row.symbol,
                "open": row.open,
                "high": row.high,
                "low": row.low,
                "close": row.close,
                "volume": row.volume,
                "contract": row.contract,
                "expiry": row.expiry.isoformat(),
            }
        )
        for row in result.fill_result.rows
    ]
    fills = fill_keys_from_rows(
        [
            {
                "ts_ns": fill.ts_ns,
                "symbol": fill.symbol,
                "contract": fill.contract,
                "expiry": fill.expiry.isoformat(),
                "previous_close": format_price(fill.previous_close),
            }
            for fill in result.fill_result.fills
        ]
    )
    return rows, fills


def _secondary_meta() -> dict[str, Any]:
    return {
        "source": "kibot",
        "version": "1.0",
        "raw_sha256": "a" * 64,
        "downloaded_at_utc": "2026-12-24T00:00:00Z",
        "path": "secondary.csv",
        "timestamp_mode": "start",
    }


def test_qa_pass_with_secondary_raw_csv(tmp_path):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(
        start,
        end,
        definitions,
        skip={(date(2025, 7, 2), "MNQ", 630)},
    )
    base = run_small_pipeline(tmp_path / "base", start, end, definitions, bars)
    secondary = _write_secondary(
        base.paths["bars"],
        tmp_path / "secondary.csv",
        drop={("2025-07-02T10:30:00-04:00", "MNQ")},
    )
    result = run_small_pipeline(
        tmp_path / "qa",
        start,
        end,
        definitions,
        bars,
        qa_secondary=secondary,
        qa_secondary_meta={
            "source": "kibot",
            "version": "1.0",
            "raw_sha256": "a" * 64,
            "downloaded_at_utc": "2026-12-24T00:00:00Z",
        },
    )
    qa = result.qa_report
    assert qa["status"] == "PASS", qa["justification"]
    assert qa["decision"] == "PASS"
    assert qa["secondary"]["source"] == "kibot"
    assert qa["secondary"]["version"] == "1.0"
    assert qa["secondary"]["timestamp_mode"] == "start"
    for index in range(1, 10):
        assert qa["metrics"][f"QA{index}"]["ok"] is True
    assert qa["metrics"]["QA1"]["unfillable_secondary"] == []
    assert qa["metrics"]["QA6"]["primary_fills"] == 1
    assert qa["metrics"]["QA6"]["secondary_missing"] == 1
    assert qa["discrepancies"] == []
    assert result.manifest["qa"]["status"] == "PASS"
    assert result.acceptance["P10"]["ok"] is True
    assert result.summary["acceptance"]["P10"] is True
    assert result.summary["accepted_for_confirmatory"] is False  # P11 sigue pendiente


def test_qa_fail_price_contract_and_unfillable_gap(tmp_path):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(
        start,
        end,
        definitions,
        skip={(date(2025, 7, 2), "MNQ", 630)},
    )
    base = run_small_pipeline(tmp_path / "base", start, end, definitions, bars)
    primary_rows, primary_fills = _primary_qa_inputs(base)
    sample = base.qa_report["sample"]
    primary_meta = qa_primary_meta(
        bars_path="bars.csv",
        bars_sha256="b" * 64,
        fills_path="fills.csv",
        fills_sha256="c" * 64,
    )
    roll_sessions = base.plan.roll_sessions
    early_closes = [item.date for item in base.plan.early_closes]

    def evaluate(secondary_path: Path) -> dict[str, Any]:
        secondary_rows = normalize_secondary_csv(secondary_path)
        return evaluate_qa(
            primary_rows=primary_rows,
            primary_fills=primary_fills,
            secondary_rows=secondary_rows,
            sample=sample,
            roll_sessions=roll_sessions,
            early_closes=early_closes,
            primary_meta=primary_meta,
            secondary_meta=_secondary_meta(),
        )

    good = _write_secondary(
        base.paths["bars"],
        tmp_path / "good.csv",
        drop={("2025-07-02T10:30:00-04:00", "MNQ")},
    )
    assert evaluate(good)["status"] == "PASS"

    def bump_price(row: dict[str, str]) -> dict[str, str]:
        if row["timestamp"] == "2025-07-01T09:00:00-04:00" and row["symbol"] == "MNQ":
            for field in ("open", "high", "low", "close"):
                row[field] = format_price(
                    int(Decimal(row[field]) * 1_000_000_000) + 1_000_000_000
                )
        return row

    bad_price = _write_secondary(
        base.paths["bars"],
        tmp_path / "bad_price.csv",
        drop={("2025-07-02T10:30:00-04:00", "MNQ")},
        mutate=bump_price,
    )
    report = evaluate(bad_price)
    assert report["status"] == "FAIL"
    assert report["metrics"]["QA4"]["ok"] is False
    assert any(item["classification"] == "QA4" for item in report["discrepancies"])

    def change_contract(row: dict[str, str]) -> dict[str, str]:
        if row["timestamp"] == "2025-07-01T09:00:00-04:00" and row["symbol"] == "MNQ":
            row["contract"] = "MNQZ25"
        return row

    bad_contract = _write_secondary(
        base.paths["bars"],
        tmp_path / "bad_contract.csv",
        drop={("2025-07-02T10:30:00-04:00", "MNQ")},
        mutate=change_contract,
    )
    report = evaluate(bad_contract)
    assert report["status"] == "FAIL"
    assert report["metrics"]["QA2"]["ok"] is False
    assert any(item["classification"] == "QA2" for item in report["discrepancies"])

    bad_gap = _write_secondary(
        base.paths["bars"],
        tmp_path / "bad_gap.csv",
        drop={
            ("2025-07-02T10:30:00-04:00", "MNQ"),
            ("2025-07-01T09:10:00-04:00", "MNQ"),
            ("2025-07-01T09:11:00-04:00", "MNQ"),
        },
    )
    report = evaluate(bad_gap)
    assert report["status"] == "FAIL"
    assert report["metrics"]["QA1"]["ok"] is False
    assert report["metrics"]["QA1"]["unfillable_secondary"]
    assert report["metrics"]["QA6"]["ok"] is False

    # El pipeline no publica el CSV final si la QA sale FAIL.
    with pytest.raises(PipelineError, match="QA FAIL"):
        run_small_pipeline(
            tmp_path / "qa_fail",
            start,
            end,
            definitions,
            bars,
            qa_secondary=bad_price,
            qa_secondary_meta={
                "source": "kibot",
                "version": "1.0",
                "raw_sha256": "a" * 64,
                "downloaded_at_utc": "2026-12-24T00:00:00Z",
            },
        )
    assert not (tmp_path / "qa_fail" / "data/real/bars_mnq_nq_es_1m.csv").exists()


def test_qa_secondary_normalization_and_timestamp_mode(tmp_path):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(start, end, definitions)
    base = run_small_pipeline(tmp_path / "base", start, end, definitions, bars)

    missing_column = tmp_path / "missing.csv"
    missing_column.write_text("timestamp,symbol,open\n", encoding="utf-8")
    with pytest.raises(PipelineError, match="columnas requeridas"):
        normalize_secondary_csv(missing_column)

    duplicate = tmp_path / "duplicate.csv"
    with base.paths["bars"].open(newline="", encoding="utf-8") as handle:
        lines = handle.readlines()
    duplicate.write_text("".join([*lines[:3], lines[1]]), encoding="utf-8")
    with pytest.raises(PipelineError, match="duplicado"):
        normalize_secondary_csv(duplicate)

    bad_symbol = _write_secondary(
        base.paths["bars"],
        tmp_path / "bad_symbol.csv",
        mutate=lambda row: {**row, "symbol": "CL"} if row["symbol"] == "MNQ" else row,
    )
    with pytest.raises(PipelineError, match="símbolo desconocido"):
        normalize_secondary_csv(bad_symbol)

    # Timestamp de cierre: se desplaza un minuto al inicio.
    small = tmp_path / "small_close.csv"
    with base.paths["bars"].open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        first = next(reader)
    shifted = dict(first)
    shifted["timestamp"] = "2025-07-01T09:01:00-04:00"
    with small.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        writer.writerow(shifted)
    parsed = normalize_secondary_csv(small, timestamp_mode="close")
    assert len(parsed) == 1
    assert parsed[0].minute == 540
    assert parsed[0].session_date == date(2025, 7, 1)


def test_qa9_rejects_secret_and_missing_metadata(tmp_path):
    start, end = date(2025, 7, 1), date(2025, 7, 3)
    codes = expected_contracts_for_range(start, end)
    definitions = make_definitions(codes)
    bars = make_bars(start, end, definitions)
    base = run_small_pipeline(tmp_path / "base", start, end, definitions, bars)
    primary_rows, primary_fills = _primary_qa_inputs(base)
    secondary_rows = normalize_secondary_csv(base.paths["bars"])
    sample = base.qa_report["sample"]
    primary_meta = qa_primary_meta(
        bars_path="bars.csv",
        bars_sha256="b" * 64,
        fills_path="fills.csv",
        fills_sha256="c" * 64,
    )
    meta = {
        "source": "kibot",
        "version": "1.0",
        "raw_sha256": "db-" + "a" * 30,
        "downloaded_at_utc": "2026-12-24T00:00:00Z",
        "path": "secondary.csv",
        "timestamp_mode": "start",
    }
    report = evaluate_qa(
        primary_rows=primary_rows,
        primary_fills=primary_fills,
        secondary_rows=secondary_rows,
        sample=sample,
        roll_sessions=base.plan.roll_sessions,
        early_closes=[item.date for item in base.plan.early_closes],
        primary_meta=primary_meta,
        secondary_meta=meta,
    )
    assert report["status"] == "FAIL"
    assert report["metrics"]["QA9"]["ok"] is False
    assert report["metrics"]["QA9"]["secret_detected"] is True
    assert report["metrics"]["QA9"]["raw_sha256_valid"] is False
