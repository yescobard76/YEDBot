"""Contrato de ``load_forward_validation``: informe válido y errores explícitos."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from server.validation import SCHEMA, ValidationReportError, load_forward_validation


def _report(**overrides) -> dict:
    payload = {
        "schema": SCHEMA,
        "decision": {"kind": "keep_current"},
        "forward": {},
        "holdout": {"executed": False},
        "development": {},
        "candidates": [
            {"id": "baseline_manual"},
            {"id": "p2"},
            {"id": "p2_be_1r"},
        ],
    }
    payload.update(overrides)
    return payload


def _write(tmp_path: Path, payload) -> Path:
    path = tmp_path / "forward_validation.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_valid_report_is_returned(tmp_path: Path) -> None:
    payload = _report()
    assert load_forward_validation(_write(tmp_path, payload)) == payload


def test_missing_file_raises_file_not_found(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_forward_validation(tmp_path / "missing.json")


def test_invalid_json_raises_validation_error(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text("{no es json", encoding="utf-8")
    with pytest.raises(ValidationReportError, match="JSON de validación inválido"):
        load_forward_validation(path)


def test_non_object_report_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValidationReportError, match="debe ser un objeto"):
        load_forward_validation(_write(tmp_path, [1, 2, 3]))


def test_wrong_schema_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValidationReportError, match="Schema inesperado"):
        load_forward_validation(_write(tmp_path, _report(schema="otro-v0")))


def test_missing_sections_are_named(tmp_path: Path) -> None:
    payload = _report()
    del payload["forward"]
    del payload["development"]
    with pytest.raises(ValidationReportError) as excinfo:
        load_forward_validation(_write(tmp_path, payload))
    message = str(excinfo.value)
    assert "development" in message and "forward" in message


@pytest.mark.parametrize("candidates", [[], "no-lista", None])
def test_candidates_must_be_a_non_empty_list(tmp_path: Path, candidates) -> None:
    with pytest.raises(ValidationReportError, match="candidates debe ser una lista no vacía"):
        load_forward_validation(_write(tmp_path, _report(candidates=candidates)))


def test_missing_candidates_are_named(tmp_path: Path) -> None:
    payload = _report(candidates=[{"id": "baseline_manual"}, {"id": "p2"}, "basura"])
    with pytest.raises(ValidationReportError, match="p2_be_1r"):
        load_forward_validation(_write(tmp_path, payload))


def test_unknown_decision_kind_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValidationReportError, match=re.escape("decision.kind no reconocido")):
        load_forward_validation(_write(tmp_path, _report(decision={"kind": "otra"})))


def test_non_object_decision_is_a_validation_error_not_attribute_error(tmp_path: Path) -> None:
    with pytest.raises(ValidationReportError, match=re.escape("decision.kind no reconocido")):
        load_forward_validation(_write(tmp_path, _report(decision="keep_current")))


def test_holdout_executed_must_be_boolean(tmp_path: Path) -> None:
    with pytest.raises(ValidationReportError, match=re.escape("holdout.executed debe ser booleano")):
        load_forward_validation(_write(tmp_path, _report(holdout={"executed": "no"})))


def test_non_object_holdout_is_a_validation_error_not_attribute_error(tmp_path: Path) -> None:
    with pytest.raises(ValidationReportError, match=re.escape("holdout.executed debe ser booleano")):
        load_forward_validation(_write(tmp_path, _report(holdout=None)))
