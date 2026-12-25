"""Read-only status of the new Databento dataset files."""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import date
from pathlib import Path

import pytest
from databento_helpers import make_bars, make_definitions, run_small_pipeline
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import dataset_status
from server.api import router
from server.config import Settings
from server.dataset_status import FILES, build_dataset_status
from server.db import Store
from server.engine import TradingEngine
from server.market.databento_pipeline import expected_contracts_for_range

START = date(2025, 7, 1)
END = date(2025, 7, 3)
FILLED_TIMESTAMP = "2025-07-02T10:30:00-04:00"


def _write_secondary(primary_csv: Path, dest: Path) -> Path:
    with primary_csv.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = [
            row
            for row in reader
            if not (row["timestamp"] == FILLED_TIMESTAMP and row["symbol"] == "MNQ")
        ]
    with dest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return dest


def _run_pipeline(root: Path, *, qa_pass: bool) -> Path:
    codes = expected_contracts_for_range(START, END)
    definitions = make_definitions(codes)
    bars = make_bars(START, END, definitions, skip={(date(2025, 7, 2), "MNQ", 630)})
    if not qa_pass:
        run_small_pipeline(root, START, END, definitions, bars, dev_end=date(2025, 7, 2))
        return root
    base = run_small_pipeline(
        root / "base", START, END, definitions, bars, dev_end=date(2025, 7, 2)
    )
    secondary = _write_secondary(base.paths["bars"], root / "secondary.csv")
    run_small_pipeline(
        root,
        START,
        END,
        definitions,
        bars,
        dev_end=date(2025, 7, 2),
        qa_secondary=secondary,
        qa_secondary_meta={
            "source": "kibot",
            "version": "1.0",
            "raw_sha256": "a" * 64,
            "downloaded_at_utc": "2026-12-24T00:00:00Z",
        },
    )
    return root


def _file_hashes(root: Path) -> dict[str, str]:
    return {
        key: hashlib.sha256((root / relative).read_bytes()).hexdigest()
        for key, relative in FILES
    }


def test_status_empty_when_no_files(tmp_path: Path) -> None:
    body = build_dataset_status(tmp_path)

    assert body["status"] == "empty"
    assert body["status_text"] == "Sin datos nuevos todavía"
    assert body["read_only"] is True
    assert body["exists"] == {
        "provenance": False,
        "qa": False,
        "validator": False,
        "summary": False,
    }
    assert [item["key"] for item in body["files"]] == [
        "provenance",
        "qa",
        "validator",
        "summary",
    ]
    assert all(item["exists"] is False for item in body["files"])
    assert all(item["bytes"] is None and item["error"] is None for item in body["files"])
    assert body["plan"] == {
        "provider": "databento",
        "dataset": "GLBX.MDP3",
        "bar_schema": "ohlcv-1m",
        "definition_schema": "definition",
        "symbols": ["MNQ", "NQ", "ES"],
        "development_start": "2025-01-10",
        "development_end": "2026-06-30",
    }
    summary = body["summary"]
    assert summary["source"] is None
    assert summary["dataset"] is None
    assert summary["symbols"] == []
    assert summary["range"] == {"start": None, "end": None}
    assert summary["sessions"] == {
        "calendar": None,
        "evaluated": None,
        "development": None,
        "holdout": None,
        "roll_sessions": None,
        "early_closes": None,
    }
    assert summary["rows"] == {"total": None, "by_root": {}}
    assert summary["contracts"] == {"expected": None, "found": None}
    assert summary["fills"] == {"count": None, "proportion": None}
    qa = body["qa"]
    assert qa["status"] is None
    assert qa["passed"] is None
    assert [gate["id"] for gate in qa["gates"]] == [f"QA{index}" for index in range(1, 10)]
    assert all(gate["ok"] is None for gate in qa["gates"])
    assert qa["passed_gates"] == 0
    assert qa["failed_gates"] == 0
    assert qa["pending_gates"] == 9
    assert qa["discrepancies"] == 0
    assert body["validator"]["ok"] is None
    assert body["validator"]["errors"] == []
    assert body["provenance"]["queries"] == []
    assert body["provenance"]["hashes"] == []
    assert body["provenance"]["acceptance"] == []
    assert body["holdout"] == {
        "label": "H1",
        "sealed": True,
        "start": "2026-07-01",
        "end": "2026-10-30",
    }
    assert body["next_eligible_session"] == "2027-01-04"
    assert list(tmp_path.iterdir()) == []


def test_status_ready_with_real_pipeline_files(tmp_path: Path) -> None:
    root = _run_pipeline(tmp_path, qa_pass=True)
    before = _file_hashes(root)

    body = build_dataset_status(root)

    assert body["status"] == "ready"
    assert body["status_text"] == "Datos listos"
    assert body["exists"] == {
        "provenance": True,
        "qa": True,
        "validator": True,
        "summary": True,
    }
    assert all(item["exists"] and item["bytes"] and item["error"] is None for item in body["files"])
    summary = body["summary"]
    assert summary["source"] == "databento"
    assert summary["dataset"] == "GLBX.MDP3"
    assert summary["bar_schema"] == "ohlcv-1m"
    assert summary["symbols"] == ["MNQ", "NQ", "ES"]
    assert summary["range"] == {"start": "2025-07-01", "end": "2025-07-03"}
    assert summary["sessions"] == {
        "calendar": 3,
        "evaluated": 3,
        "development": 2,
        "holdout": 1,
        "roll_sessions": 0,
        "early_closes": 1,
    }
    assert summary["rows"] == {
        "total": 3240,
        "by_root": {"MNQ": 1080, "NQ": 1080, "ES": 1080},
    }
    assert summary["contracts"] == {"expected": 3, "found": 3}
    assert summary["fills"] == {"count": 1, "proportion": "0.000308642"}
    assert len(summary["snapshot_id"] or "") == 64
    assert summary["created_at_utc"]

    qa = body["qa"]
    assert qa["status"] == "PASS"
    assert qa["passed"] is True
    assert qa["passed_gates"] == 9
    assert qa["failed_gates"] == 0
    assert qa["pending_gates"] == 0
    assert all(gate["ok"] is True for gate in qa["gates"])
    assert qa["sessions"] == 3
    assert qa["bars_compared"] == 3240
    assert qa["discrepancies"] == 0
    assert qa["secondary_source"] == "kibot"
    assert qa["justification"]

    validator = body["validator"]
    assert validator["ok"] is True
    assert validator["aligned"] is True
    assert validator["common_bars"] == 1080
    assert validator["all_common_bars"] == 1080
    assert validator["sessions"] == 3
    assert validator["all_sessions"] == 3
    assert validator["invalid_sessions"] == 0
    assert validator["missing_sessions"] == 0
    assert validator["errors"] == []
    assert len(validator["warnings"]) == 2
    assert any("volumen 0" in item for item in validator["warnings"])
    assert len(validator["dataset_id"] or "") > 0
    assert len(validator["series_id"] or "") > 0
    assert len(validator["file_hash"] or "") == 64

    provenance = body["provenance"]
    assert provenance["schema_version"] == "databento-provenance-v1"
    assert provenance["snapshot_id"] == summary["snapshot_id"]
    assert provenance["pipeline_spec_version"] == "1.0"
    assert provenance["pipeline_version"] == "1.0.0"
    assert "databento_client" in provenance
    assert provenance["databento_client"] is None or isinstance(
        provenance["databento_client"], str
    )
    assert [query["name"] for query in provenance["queries"]] == ["definitions", "bars"]
    definitions_query, bars_query = provenance["queries"]
    assert definitions_query["dataset"] == "GLBX.MDP3"
    assert definitions_query["schema_name"] == "definition"
    assert definitions_query["stype_in"] == "parent"
    assert definitions_query["symbols"] == ["MNQ.FUT", "NQ.FUT", "ES.FUT"]
    assert definitions_query["encoding"] == "dbn"
    assert definitions_query["compression"] == "zstd"
    assert bars_query["schema_name"] == "ohlcv-1m"
    assert bars_query["stype_in"] == "raw_symbol"
    assert bars_query["symbols"] == ["MNQU5", "NQU5", "ESU5"]
    assert bars_query["start"] == "2025-07-01T00:00:00Z"
    assert bars_query["end"] == "2025-07-04T00:00:00Z"
    labels = [item["label"] for item in provenance["hashes"]]
    assert labels == [
        "content_sha256",
        "manifest_sha256",
        "bars_csv_sha256",
        "fills_csv_sha256",
        "summary_sha256",
        "validator_sha256",
        "qa_sha256",
    ]
    assert all(len(item["value"]) == 64 for item in provenance["hashes"])
    assert [gate["id"] for gate in provenance["acceptance"]] == [
        f"P{index}" for index in range(1, 13)
    ]
    assert all(gate["ok"] is True for gate in provenance["acceptance"] if gate["id"] in {"P1", "P10"})
    assert provenance["warnings"] == ["STYPE_OUT_INSTRUMENT_ID"]

    assert _file_hashes(root) == before


def test_status_review_when_qa_is_pending(tmp_path: Path) -> None:
    root = _run_pipeline(tmp_path, qa_pass=False)

    body = build_dataset_status(root)

    assert body["status"] == "review"
    assert body["status_text"] == "Revisar QA"
    assert body["qa"]["status"] == "PENDING"
    assert body["qa"]["passed"] is False
    assert body["qa"]["passed_gates"] == 0
    assert body["qa"]["failed_gates"] == 0
    assert body["qa"]["pending_gates"] == 9
    assert body["qa"]["secondary_source"] is None
    assert body["validator"]["ok"] is True
    assert body["summary"]["source"] == "databento"


def test_status_review_when_qa_fails(tmp_path: Path) -> None:
    root = _run_pipeline(tmp_path, qa_pass=True)
    qa_path = root / "reports/backtest/databento_qa.json"
    qa = json.loads(qa_path.read_text(encoding="utf-8"))
    qa["status"] = "FAIL"
    qa["metrics"]["QA4"]["ok"] = False
    qa_path.write_text(json.dumps(qa), encoding="utf-8")

    body = build_dataset_status(root)

    assert body["status"] == "review"
    assert body["status_text"] == "Revisar QA"
    assert body["qa"]["status"] == "FAIL"
    assert body["qa"]["passed"] is False
    assert body["qa"]["passed_gates"] == 8
    assert body["qa"]["failed_gates"] == 1
    assert body["qa"]["pending_gates"] == 0
    failed = [gate["id"] for gate in body["qa"]["gates"] if gate["ok"] is False]
    assert failed == ["QA4"]


def test_status_review_when_validator_fails(tmp_path: Path) -> None:
    root = _run_pipeline(tmp_path, qa_pass=True)
    validator_path = root / "reports/backtest/databento_validator.json"
    validator = json.loads(validator_path.read_text(encoding="utf-8"))
    validator["ok"] = False
    validator["errors"] = ["hueco en la sesión"]
    validator_path.write_text(json.dumps(validator), encoding="utf-8")

    body = build_dataset_status(root)

    assert body["status"] == "review"
    assert body["validator"]["ok"] is False
    assert body["validator"]["errors"] == ["hueco en la sesión"]
    assert body["qa"]["status"] == "PASS"


def test_invalid_json_is_reported_without_crashing(tmp_path: Path) -> None:
    root = _run_pipeline(tmp_path, qa_pass=True)
    qa_path = root / "reports/backtest/databento_qa.json"
    qa_path.write_text("{not json", encoding="utf-8")

    body = build_dataset_status(root)

    assert body["status"] == "review"
    assert body["exists"]["qa"] is True
    qa_file = next(item for item in body["files"] if item["key"] == "qa")
    assert qa_file["exists"] is True
    assert qa_file["bytes"] == len("{not json")
    assert qa_file["error"] is not None and "invalid JSON" in qa_file["error"]
    assert body["qa"]["status"] is None
    assert body["qa"]["pending_gates"] == 9
    assert body["summary"]["source"] == "databento"
    assert body["validator"]["ok"] is True


def test_non_object_json_is_reported(tmp_path: Path) -> None:
    root = _run_pipeline(tmp_path, qa_pass=True)
    summary_path = root / "data/real/bars_mnq_nq_es_1m_summary.json"
    summary_path.write_text("[]", encoding="utf-8")

    body = build_dataset_status(root)

    assert body["status"] == "review"
    summary_file = next(item for item in body["files"] if item["key"] == "summary")
    assert summary_file["error"] == "JSON root is not an object"
    assert body["summary"]["source"] == "databento"
    assert body["summary"]["range"] == {"start": "2025-07-01", "end": "2025-07-03"}
    assert body["summary"]["rows"]["total"] == 3240


def test_partial_files_need_review(tmp_path: Path) -> None:
    root = _run_pipeline(tmp_path, qa_pass=True)
    for relative in (
        "reports/backtest/databento_provenance.json",
        "reports/backtest/databento_qa.json",
        "reports/backtest/databento_validator.json",
    ):
        (root / relative).unlink()

    body = build_dataset_status(root)

    assert body["status"] == "review"
    assert body["exists"] == {
        "provenance": False,
        "qa": False,
        "validator": False,
        "summary": True,
    }
    assert body["summary"]["range"] == {"start": "2025-07-01", "end": "2025-07-03"}
    assert body["summary"]["rows"]["total"] == 3240
    assert body["summary"]["source"] is None
    assert body["qa"]["status"] is None
    assert body["validator"]["ok"] is None


def test_api_endpoint_reads_files_and_requires_auth(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _run_pipeline(tmp_path, qa_pass=True)
    monkeypatch.setattr(dataset_status, "BASE_DIR", root)
    for name in ("YED_AUTH_TOKEN", "YED_AUTH_USER", "YED_AUTH_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    store = Store(tmp_path / "status.db")
    engine = TradingEngine(store, Settings())
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    try:
        with TestClient(app) as client:
            response = client.get("/api/dataset/status")
            assert response.status_code == 200, response.text
            body = response.json()
            assert body["status"] == "ready"
            assert body["status_text"] == "Datos listos"
            assert body["read_only"] is True
            assert body["summary"]["rows"]["total"] == 3240
            assert body["qa"]["passed"] is True
            assert body["holdout"]["sealed"] is True
            assert body["next_eligible_session"] == "2027-01-04"

            monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")
            assert client.get("/api/dataset/status").status_code == 401
            assert (
                client.get(
                    "/api/dataset/status",
                    headers={"Authorization": "Bearer secret-token"},
                ).status_code
                == 200
            )
    finally:
        store.close()
