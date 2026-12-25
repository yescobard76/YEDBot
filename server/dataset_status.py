"""Read-only status of the new Databento dataset files.

Reads the four files the Databento pipeline leaves behind and returns a stable
shape for the panel. It never writes, deletes or changes those files.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import BASE_DIR
from .market.databento_common import ROOTS
from .market.windows import HOLDOUT_END, HOLDOUT_START

PROVIDER = "databento"
DATASET = "GLBX.MDP3"
BAR_SCHEMA = "ohlcv-1m"
DEFINITION_SCHEMA = "definition"
DEVELOPMENT_START = "2025-01-10"
DEVELOPMENT_END = "2026-06-30"
NEXT_ELIGIBLE_SESSION = "2027-01-04"
MAX_FILE_BYTES = 32 * 1024 * 1024

FILES: tuple[tuple[str, str], ...] = (
    ("provenance", "reports/backtest/databento_provenance.json"),
    ("qa", "reports/backtest/databento_qa.json"),
    ("validator", "reports/backtest/databento_validator.json"),
    ("summary", "data/real/bars_mnq_nq_es_1m_summary.json"),
)

STATUS_TEXT: dict[str, str] = {
    "empty": "Sin datos nuevos todavía",
    "ready": "Datos listos",
    "review": "Revisar QA",
}

QA_GATE_IDS: tuple[str, ...] = tuple(f"QA{index}" for index in range(1, 10))


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _text(value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str):
        text = value.strip()
        return text or None
    if isinstance(value, (int, float)):
        return str(value)
    return None


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


def _as_bool(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


def _session_count(value: Any) -> int | None:
    if isinstance(value, dict):
        evaluated = _as_int(value.get("evaluated_sessions"))
        if evaluated is not None:
            return evaluated
        return _as_int(value.get("calendar_sessions"))
    return _as_int(value)


def _load_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None, "file too large"
        raw = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None, "invalid UTF-8"
    except OSError:
        return None, "unreadable file"
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON: {exc.msg} (line {exc.lineno}, column {exc.colno})"
    if not isinstance(data, dict):
        return None, "JSON root is not an object"
    return data, None


def _build_summary(
    summary: dict[str, Any],
    provenance: dict[str, Any],
    validator: dict[str, Any],
) -> dict[str, Any]:
    source = _as_dict(provenance.get("source"))
    prov_sessions = _as_dict(provenance.get("sessions"))
    prov_bars = _as_dict(provenance.get("bars"))
    prov_defs = _as_dict(provenance.get("definitions"))
    prov_fills = _as_dict(provenance.get("fills"))
    prov_outputs = _as_dict(provenance.get("outputs"))
    prov_bars_output = _as_dict(prov_outputs.get("bars"))
    summary_sessions = _as_dict(summary.get("sessions"))
    summary_bars = _as_dict(summary.get("bars"))
    summary_fills = _as_dict(summary.get("fills"))

    symbols: list[str] = []
    selection = _as_dict(prov_defs.get("selection_rules"))
    roots = selection.get("roots")
    if isinstance(roots, list):
        symbols = [str(item) for item in roots if isinstance(item, str)]
    if not symbols:
        rows_by_root_raw = summary_bars.get("rows_by_root") or prov_bars.get("rows_by_root")
        if isinstance(rows_by_root_raw, dict):
            symbols = [str(key) for key in rows_by_root_raw]
    if not symbols:
        contracts = summary.get("contracts")
        if isinstance(contracts, list):
            for item in contracts:
                root = _text(_as_dict(item).get("root"))
                if root and root not in symbols:
                    symbols.append(root)

    start = _text(summary.get("start")) or _text(prov_sessions.get("start"))
    end = _text(summary.get("end")) or _text(prov_sessions.get("end"))
    if not start or not end:
        validator_range = _as_dict(validator.get("range"))
        first_et = _text(validator_range.get("first_et"))
        last_et = _text(validator_range.get("last_et"))
        start = start or (first_et[:10] if first_et else None)
        end = end or (last_et[:10] if last_et else None)

    rows_by_root: dict[str, int] = {}
    rows_by_root_raw = summary_bars.get("rows_by_root") or prov_bars.get("rows_by_root")
    if isinstance(rows_by_root_raw, dict):
        for key, value in rows_by_root_raw.items():
            number = _as_int(value)
            if number is not None:
                rows_by_root[str(key)] = number
    rows_total = _as_int(summary_bars.get("rows_total"))
    if rows_total is None:
        rows_total = _as_int(prov_bars.get("rows_total"))
    if rows_total is None:
        rows_total = _as_int(prov_bars_output.get("rows"))

    early_closes = summary_sessions.get("early_closes")
    early_count = len(early_closes) if isinstance(early_closes, list) else None
    if early_count is None:
        prov_early = prov_sessions.get("early_closes")
        early_count = len(prov_early) if isinstance(prov_early, list) else None

    calendar = _as_int(summary_sessions.get("calendar"))
    if calendar is None:
        calendar = _as_int(prov_sessions.get("calendar_sessions"))
    evaluated = _as_int(summary_sessions.get("evaluated"))
    if evaluated is None:
        evaluated = _as_int(prov_sessions.get("evaluated_sessions"))
    development = _session_count(summary_sessions.get("development"))
    if development is None:
        development = _session_count(prov_sessions.get("development"))
    holdout = _session_count(summary_sessions.get("holdout"))
    if holdout is None:
        holdout = _session_count(prov_sessions.get("holdout"))
    roll_sessions = _as_int(summary_sessions.get("roll_sessions"))
    if roll_sessions is None:
        roll_sessions = _as_int(prov_sessions.get("roll_sessions"))

    expected_contracts = _as_int(summary.get("expected_contracts"))
    if expected_contracts is None:
        expected_contracts = _as_int(prov_defs.get("expected"))
    found_contracts = _as_int(prov_defs.get("found"))
    if found_contracts is None and isinstance(summary.get("contracts"), list):
        found_contracts = len(summary["contracts"])

    fills_count = _as_int(summary_fills.get("count"))
    if fills_count is None:
        fills_count = _as_int(prov_fills.get("count"))
    fills_proportion = _text(summary_fills.get("proportion"))
    if fills_proportion is None:
        fills_proportion = _text(prov_fills.get("proportion"))

    return {
        "source": _text(source.get("provider")),
        "dataset": _text(source.get("dataset")),
        "bar_schema": _text(source.get("bar_schema")),
        "symbols": symbols,
        "range": {"start": start, "end": end},
        "sessions": {
            "calendar": calendar,
            "evaluated": evaluated,
            "development": development,
            "holdout": holdout,
            "roll_sessions": roll_sessions,
            "early_closes": early_count,
        },
        "rows": {"total": rows_total, "by_root": rows_by_root},
        "contracts": {"expected": expected_contracts, "found": found_contracts},
        "fills": {"count": fills_count, "proportion": fills_proportion},
        "snapshot_id": _text(summary.get("snapshot_id")) or _text(provenance.get("snapshot_id")),
        "created_at_utc": _text(provenance.get("created_at_utc")),
    }


def _build_qa(qa: dict[str, Any]) -> dict[str, Any]:
    metrics = _as_dict(qa.get("metrics"))
    gates: list[dict[str, Any]] = []
    for gate_id in QA_GATE_IDS:
        metric = metrics.get(gate_id)
        ok = _as_bool(metric.get("ok")) if isinstance(metric, dict) else None
        gates.append({"id": gate_id, "ok": ok})
    status = _text(qa.get("status"))
    counts = _as_dict(qa.get("counts"))
    secondary = _as_dict(qa.get("secondary"))
    discrepancies = qa.get("discrepancies")
    return {
        "status": status,
        "passed": status == "PASS" if status is not None else None,
        "gates": gates,
        "passed_gates": sum(1 for gate in gates if gate["ok"] is True),
        "failed_gates": sum(1 for gate in gates if gate["ok"] is False),
        "pending_gates": sum(1 for gate in gates if gate["ok"] is None),
        "sessions": _as_int(counts.get("sessions")),
        "bars_compared": _as_int(counts.get("bars_compared")),
        "discrepancies": len(discrepancies) if isinstance(discrepancies, list) else 0,
        "secondary_source": _text(secondary.get("source")),
        "justification": _text(qa.get("justification")),
    }


def _build_validator(validator: dict[str, Any]) -> dict[str, Any]:
    session_validation = _as_dict(validator.get("session_validation"))
    sessions = validator.get("sessions")
    all_sessions = validator.get("all_sessions")
    errors = validator.get("errors")
    warnings = validator.get("warnings")
    return {
        "ok": _as_bool(validator.get("ok")),
        "aligned": _as_bool(validator.get("aligned")),
        "common_bars": _as_int(validator.get("common_bars")),
        "all_common_bars": _as_int(validator.get("all_common_bars")),
        "sessions": len(sessions) if isinstance(sessions, list) else None,
        "all_sessions": len(all_sessions) if isinstance(all_sessions, list) else None,
        "invalid_sessions": _as_int(session_validation.get("invalid_sessions")),
        "missing_sessions": _as_int(session_validation.get("missing_session_count")),
        "errors": [str(item) for item in errors] if isinstance(errors, list) else [],
        "warnings": [str(item) for item in warnings] if isinstance(warnings, list) else [],
        "dataset_id": _text(validator.get("dataset_id")),
        "series_id": _text(validator.get("series_id")),
        "file_hash": _text(validator.get("file_hash")),
    }


def _query_rows(queries: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for name in ("definitions", "bars"):
        query = _as_dict(queries.get(name))
        if not query:
            continue
        symbols = query.get("symbols")
        rows.append(
            {
                "name": name,
                "dataset": _text(query.get("dataset")),
                "schema_name": _text(query.get("schema")),
                "stype_in": _text(query.get("stype_in")),
                "stype_out": _text(query.get("stype_out")),
                "symbols": [str(item) for item in symbols] if isinstance(symbols, list) else [],
                "start": _text(query.get("start")),
                "end": _text(query.get("end")),
                "encoding": _text(query.get("encoding")),
                "compression": _text(query.get("compression")),
            }
        )
    return rows


def _hash_rows(provenance: dict[str, Any]) -> list[dict[str, str]]:
    hashes = _as_dict(provenance.get("hashes"))
    outputs = _as_dict(provenance.get("outputs"))
    validation = _as_dict(provenance.get("validation"))
    qa = _as_dict(provenance.get("qa"))
    candidates = (
        ("content_sha256", hashes.get("content_sha256")),
        ("manifest_sha256", hashes.get("manifest_sha256")),
        ("bars_csv_sha256", _as_dict(outputs.get("bars")).get("sha256")),
        ("fills_csv_sha256", _as_dict(outputs.get("fills")).get("sha256")),
        ("summary_sha256", _as_dict(outputs.get("summary")).get("sha256")),
        ("validator_sha256", validation.get("sha256")),
        ("qa_sha256", qa.get("sha256")),
    )
    rows: list[dict[str, str]] = []
    for label, value in candidates:
        text = _text(value)
        if text:
            rows.append({"label": label, "value": text})
    return rows


def _acceptance_rows(provenance: dict[str, Any]) -> list[dict[str, Any]]:
    acceptance = _as_dict(provenance.get("acceptance"))
    rows: list[dict[str, Any]] = []
    for key in sorted(acceptance, key=lambda item: (int(item[1:]) if item[1:].isdigit() else 999, item)):
        value = acceptance[key]
        if isinstance(value, dict):
            rows.append(
                {
                    "id": key,
                    "ok": _as_bool(value.get("ok")),
                    "status": _text(value.get("status")),
                }
            )
        else:
            rows.append({"id": key, "ok": _as_bool(value), "status": None})
    return rows


def _warning_codes(provenance: dict[str, Any]) -> list[str]:
    warnings = provenance.get("warnings")
    codes: list[str] = []
    if isinstance(warnings, list):
        for item in warnings:
            if isinstance(item, dict):
                code = _text(item.get("code"))
                if code:
                    codes.append(code)
            elif isinstance(item, str) and item.strip():
                codes.append(item.strip())
    return codes


def _build_provenance(provenance: dict[str, Any]) -> dict[str, Any]:
    pipeline = _as_dict(provenance.get("pipeline"))
    return {
        "schema_version": _text(provenance.get("schema_version")),
        "snapshot_id": _text(provenance.get("snapshot_id")),
        "created_at_utc": _text(provenance.get("created_at_utc")),
        "pipeline_spec_version": _text(pipeline.get("spec_version")),
        "pipeline_version": _text(pipeline.get("pipeline_version")),
        "databento_client": _text(pipeline.get("databento_client")),
        "queries": _query_rows(_as_dict(provenance.get("queries"))),
        "hashes": _hash_rows(provenance),
        "acceptance": _acceptance_rows(provenance),
        "warnings": _warning_codes(provenance),
    }


def _status_of(
    exists: dict[str, bool],
    errors: dict[str, str | None],
    qa: dict[str, Any],
    validator: dict[str, Any],
) -> str:
    if not any(exists.values()):
        return "empty"
    if any(errors[key] for key in exists):
        return "review"
    if not all(exists.values()):
        return "review"
    if qa.get("status") != "PASS" or validator.get("ok") is not True:
        return "review"
    return "ready"


def build_dataset_status(base_dir: Path | None = None) -> dict[str, Any]:
    """Return the read-only dataset status for the panel."""
    root = base_dir or BASE_DIR
    exists: dict[str, bool] = {}
    files: list[dict[str, Any]] = []
    parsed: dict[str, dict[str, Any] | None] = {}
    errors: dict[str, str | None] = {}

    for key, relative in FILES:
        path = root / relative
        present = path.is_file()
        exists[key] = present
        size: int | None = None
        error: str | None = None
        data: dict[str, Any] | None = None
        if present:
            try:
                size = path.stat().st_size
            except OSError:
                size = None
            data, error = _load_json(path)
        parsed[key] = data
        errors[key] = error
        files.append(
            {
                "key": key,
                "path": relative,
                "exists": present,
                "bytes": size,
                "error": error,
            }
        )

    summary = _build_summary(
        parsed["summary"] or {},
        parsed["provenance"] or {},
        parsed["validator"] or {},
    )
    qa = _build_qa(parsed["qa"] or {})
    validator = _build_validator(parsed["validator"] or {})
    provenance = _build_provenance(parsed["provenance"] or {})
    status = _status_of(exists, errors, qa, validator)

    return {
        "status": status,
        "status_text": STATUS_TEXT[status],
        "read_only": True,
        "exists": exists,
        "files": files,
        "plan": {
            "provider": PROVIDER,
            "dataset": DATASET,
            "bar_schema": BAR_SCHEMA,
            "definition_schema": DEFINITION_SCHEMA,
            "symbols": list(ROOTS),
            "development_start": DEVELOPMENT_START,
            "development_end": DEVELOPMENT_END,
        },
        "summary": summary,
        "qa": qa,
        "validator": validator,
        "provenance": provenance,
        "holdout": {
            "label": "H1",
            "sealed": True,
            "start": HOLDOUT_START.isoformat(),
            "end": HOLDOUT_END.isoformat(),
        },
        "next_eligible_session": NEXT_ELIGIBLE_SESSION,
    }
