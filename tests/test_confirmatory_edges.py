"""Edge cases for the confirmatory preflight, seal and CLI."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import pytest

from server import confirmatory
from server.config import Settings
from server.confirmatory import (
    ConfirmatoryError,
    HoldoutSeal,
    _common_paths,
    _dataset_checks,
    _diff_settings,
    _display,
    _nested,
    _parser,
    _project_settings,
    _read_json,
    _read_lock,
    _session_dates,
    _summarize_fills,
    _write_exclusive_json,
    build_dataset_manifest,
    compute_code_hash,
    freeze_dataset_manifest,
    main,
    research_gate_summary,
    run_holdout,
    sha256_file,
    verify_confirmatory,
)
from server.market.synthetic import build_session


def _write_dataset(path: Path, days: list[date]) -> Path:
    settings = Settings()
    rows = ["timestamp,symbol,open,high,low,close,volume"]
    for day in days:
        data = build_session(day, settings)
        for symbol in ("MNQ", "NQ", "ES"):
            rows.extend(
                f"{bar.ts},{symbol},{bar.open:.4f},{bar.high:.4f},"
                f"{bar.low:.4f},{bar.close:.4f},{bar.volume:.2f}"
                for bar in data[symbol]
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


def _fixture(tmp_path: Path) -> dict:
    root = tmp_path / "project"
    (root / "server").mkdir(parents=True)
    (root / "tests").mkdir(parents=True)
    (root / "server" / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "tests" / "test_app.py").write_text("def test_ok(): assert True\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "data").mkdir()
    (root / "reports").mkdir()

    day_one, day_two = date(2025, 6, 3), date(2025, 6, 4)
    dataset = _write_dataset(root / "data" / "bars.csv", [day_one, day_two])
    fills = root / "data" / "bars_fills.csv"
    fills.write_text("timestamp,symbol,contract,expiry,previous_close\n", encoding="utf-8")
    protocol = root / "docs" / "PROTOCOLO_BACKTEST.md"
    protocol.write_text("protocol fixture\n", encoding="utf-8")

    settings = Settings()
    settings.feed.provider = "csv"
    settings.feed.csv_path = str(dataset)
    settings.feed.series_mode = "raw"
    settings.feed.exclude_roll_sessions = True
    settings.feed.replay_speed = 200

    lock = {
        "protocol": "docs/PROTOCOLO_BACKTEST.md",
        "protocol_version": "test-1",
        "frozen_at": "2026-11-19",
        "protocol_sha256": sha256_file(protocol),
        "status": "frozen-not-executed",
        "dataset": {
            "expected_calendar_sessions": 2,
            "expected_sessions": 2,
            "expected_contracts": 0,
            "expected_roll_events": 0,
            "expected_roll_sessions": 0,
            "expected_regular_bars": 420,
            "expected_early_close_sessions": 0,
            "expected_early_close_bars": {},
            "expected_total_minutes_per_symbol": 900,
            "expected_total_minutes_all_symbols": 2700,
            "max_flat_filled_bars": 0,
        },
        "windows": [
            {
                "id": "W1",
                "start": day_one.isoformat(),
                "end": day_one.isoformat(),
                "calendar_sessions": 1,
                "sessions": 1,
            }
        ],
        "holdout": {
            "id": "H1",
            "start": day_two.isoformat(),
            "end": day_two.isoformat(),
            "calendar_sessions": 1,
            "sessions": 1,
        },
        "settings": settings.model_dump(),
    }
    lock_path = root / "docs" / "protocolo_backtest.lock.json"
    lock_path.write_text(json.dumps(lock, indent=2), encoding="utf-8")
    manifest_path = root / "reports" / "dataset_manifest.json"
    manifest = freeze_dataset_manifest(
        output=manifest_path,
        root=root,
        protocol_path=protocol,
        lock_path=lock_path,
        dataset_path=dataset,
        fills_path=fills,
        settings=settings,
        code_roots=[root / "server", root / "tests"],
    )
    return {
        "root": root,
        "protocol": protocol,
        "lock": lock_path,
        "dataset": dataset,
        "fills": fills,
        "manifest": manifest_path,
        "manifest_data": manifest,
        "settings": settings,
        "code_roots": [root / "server", root / "tests"],
    }


def _verify(fixture: dict, **overrides) -> dict:
    kwargs = {
        "root": fixture["root"],
        "protocol_path": fixture["protocol"],
        "lock_path": fixture["lock"],
        "dataset_manifest_path": fixture["manifest"],
        "settings": fixture["settings"],
        "code_roots": fixture["code_roots"],
    }
    kwargs.update(overrides)
    return verify_confirmatory(**kwargs)


def test_display_nested_and_diff_settings_edges(tmp_path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    inside = root / "a" / "b.txt"
    assert _display(root, inside) == "a/b.txt"
    outside = tmp_path / "outside.txt"
    assert _display(root, outside) == str(outside)

    assert _nested({"a": {"b": 1}}, "a", "b") == 1
    assert _nested({"a": {"b": 1}}, "a", "c", default="x") == "x"
    assert _nested({"a": 1}, "a", "b", default="x") == "x"
    assert _nested(None, "a", default="x") == "x"

    assert _diff_settings({"a": 1}, {"a": 1, "b": 2}) == ["b: falta en el lock"]
    assert _diff_settings({"a": 1, "b": 2}, {"a": 1}) == [
        "b: falta en la configuración activa"
    ]
    assert _diff_settings({"a": 1}, {"a": 2}) == ["a: lock=1 activo=2"]
    assert _diff_settings({"a": {"x": 1}}, {"a": {"x": 2}}) == ["a.x: lock=1 activo=2"]
    many = {f"k{i}": i for i in range(20)}
    assert len(_diff_settings(many, {})) == 12


def test_project_settings_recurses_and_skips_missing() -> None:
    actual = {"a": 1, "b": {"x": 1, "y": 2}, "c": 3}
    declared = {"a": 1, "b": {"x": 1}, "missing": 9, "c": {"nested": 1}}
    assert _project_settings(actual, declared) == {"a": 1, "b": {"x": 1}, "c": 3}


def test_compute_code_hash_errors_and_symlink(tmp_path, monkeypatch) -> None:
    root = tmp_path / "root"
    (root / "server").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "server" / "a.py").write_text("A = 1\n", encoding="utf-8")
    (root / "server" / "__pycache__").mkdir()
    (root / "server" / "__pycache__" / "skip.py").write_text("X = 1\n", encoding="utf-8")

    with pytest.raises(FileNotFoundError, match="No existe la raíz de código"):
        compute_code_hash(root, [root / "missing"])

    empty = tmp_path / "empty"
    (empty / "server").mkdir(parents=True)
    (empty / "tests").mkdir()
    with pytest.raises(ValueError, match=re.escape("No hay archivos .py")):
        compute_code_hash(empty)

    original = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda self: self.name == "a.py" or original(self))
    digest, count = compute_code_hash(root)
    assert count == 1
    assert len(digest) == 64

    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "b.py").write_text("B = 2\n", encoding="utf-8")
    digest_out, count_out = compute_code_hash(root, [outside])
    assert count_out == 1
    assert len(digest_out) == 64


def test_read_lock_read_json_and_write_exclusive_errors(tmp_path, monkeypatch) -> None:
    lock = tmp_path / "lock.json"
    lock.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="no es un objeto JSON"):
        _read_lock(lock)
    lock.write_text('{"status": "x"}', encoding="utf-8")
    with pytest.raises(ValueError, match="no contiene settings"):
        _read_lock(lock)
    lock.write_text('{"settings": {}}', encoding="utf-8")
    value, digest = _read_lock(lock)
    assert value == {"settings": {}}
    assert len(digest) == 64

    bad = tmp_path / "bad.json"
    bad.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="no contiene un objeto JSON"):
        _read_json(bad)

    target = tmp_path / "out.json"
    monkeypatch.setattr(confirmatory.os, "write", lambda fd, data: 0)
    with pytest.raises(OSError, match="No se pudo escribir"):
        _write_exclusive_json(target, {"a": 1})
    monkeypatch.undo()
    with pytest.raises(FileExistsError):
        _write_exclusive_json(target, {"a": 1})


def test_session_dates_and_summarize_fills_edges(tmp_path) -> None:
    with pytest.raises(ValueError, match="no es una lista"):
        _session_dates({"all_sessions": "x"}, "all_sessions")
    assert _session_dates({}, "all_sessions") == []

    root = tmp_path / "root"
    root.mkdir()
    missing = _summarize_fills(root / "missing.csv", root)
    assert missing["present"] is False
    assert missing["count"] == 0

    fills = root / "fills.csv"
    fills.write_text(
        "timestamp,symbol,contract,expiry,previous_close\n"
        "2025-06-03T09:30:00-04:00,MNQ,MNQU25,2025-09-19,100\n"
        "2025-06-03T09:31:00-04:00,MNQ,MNQU25,2025-09-19,100\n"
        "2025-06-03T09:31:00-04:00,MNQ,MNQU25,2025-09-19,100\n"
        "2025-06-03T09:40:00-04:00,MNQ,MNQU25,2025-09-19,100\n"
        "bad,NQ,NQU25,2025-09-19,100\n",
        encoding="utf-8",
    )
    summary = _summarize_fills(fills, root)
    assert summary["present"] is True
    assert summary["count"] == 5
    assert summary["invalid_rows"] == 1
    assert summary["duplicate_timestamps"] == 1
    assert summary["max_consecutive"] == 2
    assert summary["path"] == "fills.csv"

    outside = tmp_path / "outside_fills.csv"
    outside.write_text(
        "timestamp,symbol,contract,expiry,previous_close\n"
        "2025-06-03T09:30:00-04:00,MNQ,MNQU25,2025-09-19,100\n",
        encoding="utf-8",
    )
    assert _summarize_fills(outside, root)["path"] == str(outside)


def test_dataset_checks_holdout_missing_and_overlap() -> None:
    checks: list[dict] = []
    actual = {
        "all_sessions": ["2025-06-03", "2025-06-04"],
        "sessions": ["2025-06-03"],
        "session_validation": {"ok": True, "invalid_sessions": 0, "missing_session_count": 0},
        "aligned": True,
        "series_mode": "raw",
        "exclude_roll_sessions": True,
        "all_common_bars": 900,
        "contracts": {"MNQ": ["MNQH25"]},
        "contract_expiries": {"MNQH25": "2025-03-21"},
        "rolls": [],
        "roll_sessions": [],
    }
    lock = {"dataset": {}, "windows": [], "holdout": {}}
    summary = _dataset_checks(checks, actual, {"present": False}, lock)
    names = {item["name"]: item for item in checks}
    assert names["dataset.holdout.present"]["ok"] is False
    assert summary["calendar_sessions"] == 2
    assert summary["contracts"] == 1

    checks = []
    lock = {
        "dataset": {"max_flat_filled_bars": 5},
        "windows": [
            {
                "id": "W1",
                "start": "2025-06-03",
                "end": "2025-06-03",
                "calendar_sessions": 1,
                "sessions": 1,
            }
        ],
        "holdout": {
            "id": "H1",
            "start": "2025-06-03",
            "end": "2025-06-04",
            "calendar_sessions": 2,
            "sessions": 1,
        },
    }
    fills = {
        "present": True,
        "count": 2,
        "max_consecutive": 2,
        "invalid_rows": 1,
        "duplicate_timestamps": 0,
    }
    _dataset_checks(checks, actual, fills, lock)
    names = {item["name"]: item for item in checks}
    assert names["dataset.holdout.no_overlap"]["ok"] is False
    assert names["dataset.sessions_covered_by_lock"]["ok"] is True
    assert names["dataset.fills_count"]["ok"] is True
    assert names["dataset.fills_not_consecutive"]["ok"] is False
    assert names["dataset.fills_rows_valid"]["ok"] is False
    assert names["dataset.window.W1.calendar_sessions"]["ok"] is True
    assert names["dataset.holdout.calendar_sessions"]["ok"] is True

    checks = []
    lock = {"dataset": {}, "windows": [], "holdout": {"start": "2025-06-04", "end": "2025-06-04"}}
    _dataset_checks(checks, actual, {"present": False}, lock)
    names = {item["name"]: item for item in checks}
    assert names["dataset.sessions_covered_by_lock"]["ok"] is False


def test_verify_confirmatory_failure_paths(tmp_path) -> None:
    fixture = _fixture(tmp_path)
    missing_lock = _verify(fixture, lock_path=fixture["root"] / "missing.json")
    assert missing_lock["ok"] is False
    assert "No se pudo leer el lock" in missing_lock["fatal"]

    fixture["protocol"].unlink()
    report = _verify(fixture)
    names = {item["name"]: item for item in report["checks"]}
    assert names["protocol.readable"]["ok"] is False
    assert names["protocol.sha256"]["ok"] is False
    fixture["protocol"].write_text("protocol fixture\n", encoding="utf-8")

    lock = json.loads(fixture["lock"].read_text(encoding="utf-8"))
    lock["settings"]["risk"]["initial_capital"] = "bad"
    fixture["lock"].write_text(json.dumps(lock), encoding="utf-8")
    report = _verify(fixture)
    names = {item["name"]: item for item in report["checks"]}
    assert names["lock.settings_valid"]["ok"] is False
    assert "dataset.valid" not in names

    fixture = _fixture(tmp_path / "second")

    class BrokenSettings:
        def model_dump(self):
            raise RuntimeError("boom")

    report = _verify(fixture, settings=BrokenSettings())
    names = {item["name"]: item for item in report["checks"]}
    assert names["config.matches_lock"]["ok"] is False
    assert "boom" in names["config.matches_lock"]["detail"]

    report = _verify(fixture, code_roots=[fixture["root"] / "missing"])
    names = {item["name"]: item for item in report["checks"]}
    assert names["code.readable"]["ok"] is False

    report = _verify(fixture, dataset_manifest_path=fixture["root"] / "missing.json")
    names = {item["name"]: item for item in report["checks"]}
    assert names["dataset_manifest.readable"]["ok"] is False

    fixture = _fixture(tmp_path / "third")
    lock = json.loads(fixture["lock"].read_text(encoding="utf-8"))
    lock["settings"]["feed"]["provider"] = "simulated"
    fixture["lock"].write_text(json.dumps(lock), encoding="utf-8")
    settings = fixture["settings"].model_copy(deep=True)
    settings.feed.provider = "simulated"
    report = _verify(fixture, settings=settings)
    names = {item["name"]: item for item in report["checks"]}
    assert names["dataset.feed_provider"]["ok"] is False

    fixture = _fixture(tmp_path / "fourth")
    lock = json.loads(fixture["lock"].read_text(encoding="utf-8"))
    lock["settings"]["feed"]["csv_path"] = str(fixture["root"] / "missing.csv")
    fixture["lock"].write_text(json.dumps(lock), encoding="utf-8")
    settings = fixture["settings"].model_copy(deep=True)
    settings.feed.csv_path = str(fixture["root"] / "missing.csv")
    report = _verify(fixture, settings=settings)
    names = {item["name"]: item for item in report["checks"]}
    assert names["dataset.valid"]["ok"] is False


def test_build_dataset_manifest_error_paths(tmp_path) -> None:
    fixture = _fixture(tmp_path)
    kwargs = {
        "root": fixture["root"],
        "protocol_path": fixture["protocol"],
        "lock_path": fixture["lock"],
        "dataset_path": fixture["dataset"],
        "fills_path": fixture["fills"],
        "settings": fixture["settings"],
        "code_roots": fixture["code_roots"],
    }
    original_lock = fixture["lock"].read_text(encoding="utf-8")

    lock = json.loads(original_lock)
    lock["status"] = "holdout-executed"
    fixture["lock"].write_text(json.dumps(lock), encoding="utf-8")
    with pytest.raises(ConfirmatoryError, match="frozen-not-executed"):
        build_dataset_manifest(**kwargs)

    lock = json.loads(original_lock)
    lock["protocol_sha256"] = "0" * 64
    fixture["lock"].write_text(json.dumps(lock), encoding="utf-8")
    with pytest.raises(ConfirmatoryError, match="hash del protocolo"):
        build_dataset_manifest(**kwargs)

    lock = json.loads(original_lock)
    lock["settings"]["risk"]["initial_capital"] = "bad"
    fixture["lock"].write_text(json.dumps(lock), encoding="utf-8")
    with pytest.raises(ConfirmatoryError, match="Configuración del lock inválida"):
        build_dataset_manifest(**kwargs)

    lock = json.loads(original_lock)
    lock["settings"]["unknown_key"] = 1
    fixture["lock"].write_text(json.dumps(lock), encoding="utf-8")
    with pytest.raises(ConfirmatoryError, match="no reproduce exactamente"):
        build_dataset_manifest(**kwargs)

    fixture["lock"].write_text(original_lock, encoding="utf-8")
    modified = fixture["settings"].model_copy(deep=True)
    modified.risk.initial_capital += 1
    with pytest.raises(ConfirmatoryError, match="configuración activa no coincide"):
        build_dataset_manifest(**{**kwargs, "settings": modified})

    lock = json.loads(original_lock)
    lock["settings"]["feed"]["provider"] = "simulated"
    fixture["lock"].write_text(json.dumps(lock), encoding="utf-8")
    settings = fixture["settings"].model_copy(deep=True)
    settings.feed.provider = "simulated"
    with pytest.raises(ConfirmatoryError, match=re.escape("feed.provider='csv'")):
        build_dataset_manifest(**{**kwargs, "settings": settings})

    fixture["lock"].write_text(original_lock, encoding="utf-8")
    with pytest.raises(ConfirmatoryError, match=re.escape("debe ser exactamente feed.csv_path")):
        build_dataset_manifest(**{**kwargs, "dataset_path": fixture["root"] / "data" / "other.csv"})

    manifest = build_dataset_manifest(
        root=fixture["root"],
        protocol_path=fixture["protocol"],
        lock_path=fixture["lock"],
        dataset_path=fixture["dataset"],
        settings=fixture["settings"],
        code_roots=fixture["code_roots"],
    )
    assert manifest["dataset"]["fills"]["present"] is True


def test_holdout_seal_chmod_and_ledger_failures(tmp_path, monkeypatch) -> None:
    root = tmp_path / "seal"
    seal = HoldoutSeal(
        seal_path=root / "holdout.seal.json",
        ledger_path=root / "holdout.ledger.jsonl",
        result_path=root / "holdout.json",
        receipt_path=root / "holdout.receipt.json",
    )
    monkeypatch.setattr(confirmatory.os, "name", "posix")
    monkeypatch.setattr(
        confirmatory.os,
        "chmod",
        lambda *args: (_ for _ in ()).throw(OSError("no chmod")),
    )
    record = seal.reserve({"protocol_version": "test-1"})
    assert record["status"] == "reserved"
    monkeypatch.undo()

    root2 = tmp_path / "seal2"
    seal2 = HoldoutSeal(
        seal_path=root2 / "holdout.seal.json",
        ledger_path=root2 / "holdout.ledger.jsonl",
        result_path=root2 / "holdout.json",
        receipt_path=root2 / "holdout.receipt.json",
    )
    original_open = Path.open

    def failing_open(self, mode="r", *args, **kwargs):
        if "a" in mode:
            raise OSError("ledger no escribible")
        return original_open(self, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", failing_open)
    with pytest.raises(ConfirmatoryError, match="no se pudo escribir el ledger"):
        seal2.reserve({"protocol_version": "test-1"})
    assert seal2.seal_path.exists()
    assert seal2.blockers() == ["sello"]


def test_research_gate_summary_edges() -> None:
    results = [
        "not-a-mapping",
        {"variant": "full", "metrics": {"dsr": 0.5, "random_entry_control": {"beats_control": True}}},
        {"preset": "p1", "metrics": {"random_entry_control": "bad"}},
        {"id": "id1"},
        {},
    ]
    summary = research_gate_summary(results)
    assert "not-a-mapping" not in summary
    assert summary["full"]["dsr"] == 0.5
    assert summary["full"]["beats_random_entry"] is True
    assert summary["p1"]["beats_random_entry"] is None
    assert summary["id1"]["dsr"] is None
    assert summary["result-4"]["research_pass"] is None


def test_run_holdout_guard_and_runner_errors(tmp_path, monkeypatch) -> None:
    fixture = _fixture(tmp_path)
    paths = {
        "root": fixture["root"],
        "protocol_path": fixture["protocol"],
        "lock_path": fixture["lock"],
        "dataset_manifest_path": fixture["manifest"],
        "seal_path": fixture["root"] / "reports" / "holdout.seal.json",
        "ledger_path": fixture["root"] / "reports" / "holdout.ledger.jsonl",
        "result_path": fixture["root"] / "reports" / "holdout.json",
        "receipt_path": fixture["root"] / "reports" / "holdout.receipt.json",
        "settings": fixture["settings"],
        "code_roots": fixture["code_roots"],
    }

    monkeypatch.setattr(
        confirmatory,
        "verify_confirmatory",
        lambda **kwargs: {"ok": True, "artifacts": {"lock": {"sha256": "other"}}},
    )
    with pytest.raises(ConfirmatoryError, match="lock cambió"):
        run_holdout(**paths)
    monkeypatch.undo()

    lock = json.loads(fixture["lock"].read_text(encoding="utf-8"))
    lock.pop("holdout")
    fixture["lock"].write_text(json.dumps(lock), encoding="utf-8")
    monkeypatch.setattr(
        confirmatory,
        "verify_confirmatory",
        lambda **kwargs: {"ok": True, "artifacts": {}},
    )
    with pytest.raises(ConfirmatoryError, match="no define un holdout válido"):
        run_holdout(**paths)
    monkeypatch.undo()

    fixture = _fixture(tmp_path / "second")
    paths = {
        "root": fixture["root"],
        "protocol_path": fixture["protocol"],
        "lock_path": fixture["lock"],
        "dataset_manifest_path": fixture["manifest"],
        "seal_path": fixture["root"] / "reports" / "holdout.seal.json",
        "ledger_path": fixture["root"] / "reports" / "holdout.ledger.jsonl",
        "result_path": fixture["root"] / "reports" / "holdout.json",
        "receipt_path": fixture["root"] / "reports" / "holdout.receipt.json",
        "settings": fixture["settings"],
        "code_roots": fixture["code_roots"],
    }
    with pytest.raises(ConfirmatoryError, match="no devolvió una lista"):
        run_holdout(**paths, runner=lambda *_: {"not": "a list"})

    fixture = _fixture(tmp_path / "third")
    paths = {
        "root": fixture["root"],
        "protocol_path": fixture["protocol"],
        "lock_path": fixture["lock"],
        "dataset_manifest_path": fixture["manifest"],
        "seal_path": fixture["root"] / "reports" / "holdout.seal.json",
        "ledger_path": fixture["root"] / "reports" / "holdout.ledger.jsonl",
        "result_path": fixture["root"] / "reports" / "holdout.json",
        "receipt_path": fixture["root"] / "reports" / "holdout.receipt.json",
        "settings": fixture["settings"],
        "code_roots": fixture["code_roots"],
    }

    def broken_runner(*_):
        raise RuntimeError("runner boom")

    with pytest.raises(RuntimeError, match="runner boom"):
        run_holdout(**paths, runner=broken_runner)
    assert paths["seal_path"].exists()

    fixture = _fixture(tmp_path / "fourth")
    paths = {
        "root": fixture["root"],
        "protocol_path": fixture["protocol"],
        "lock_path": fixture["lock"],
        "dataset_manifest_path": fixture["manifest"],
        "seal_path": fixture["root"] / "reports" / "holdout.seal.json",
        "ledger_path": fixture["root"] / "reports" / "holdout.ledger.jsonl",
        "result_path": fixture["root"] / "reports" / "holdout.json",
        "receipt_path": fixture["root"] / "reports" / "holdout.receipt.json",
        "settings": fixture["settings"],
        "code_roots": fixture["code_roots"],
    }
    calls: list[dict] = []

    def fake_run_variants(config, **kwargs):
        calls.append(kwargs)
        return [{"variant": "full"}]

    monkeypatch.setattr("server.backtest.run_variants", fake_run_variants)
    result = run_holdout(**paths)
    assert calls == [{"days": 1, "start": date(2025, 6, 4), "allow_holdout": True}]
    assert result["results"] == [{"variant": "full"}]


def test_parser_and_common_paths(tmp_path) -> None:
    parser = _parser()
    args = parser.parse_args(["verify", "--root", str(tmp_path)])
    paths = _common_paths(args)
    assert paths["root"] == tmp_path.resolve()
    assert paths["protocol_path"] == tmp_path.resolve() / "docs" / "PROTOCOLO_BACKTEST.md"
    assert paths["lock_path"] == tmp_path.resolve() / "docs" / "protocolo_backtest.lock.json"
    assert paths["dataset_manifest_path"] == (
        tmp_path.resolve() / "reports" / "backtest" / "dataset_manifest.json"
    )
    assert parser.parse_args(["freeze"]).command == "freeze"
    assert parser.parse_args(["run-holdout"]).command == "run-holdout"
    with pytest.raises(SystemExit):
        parser.parse_args([])


def test_main_verify_and_freeze_commands(tmp_path, monkeypatch, capsys) -> None:
    fixture = _fixture(tmp_path)
    monkeypatch.setattr(confirmatory, "load_settings", lambda: fixture["settings"])
    base = [
        "--root",
        str(fixture["root"]),
        "--protocol",
        "docs/PROTOCOLO_BACKTEST.md",
        "--lock",
        "docs/protocolo_backtest.lock.json",
        "--dataset-manifest",
        "reports/dataset_manifest.json",
    ]
    assert main(["verify", *base]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True

    fixture["protocol"].write_text("altered\n", encoding="utf-8")
    assert main(["verify", *base]) == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False
    fixture["protocol"].write_text("protocol fixture\n", encoding="utf-8")

    output = fixture["root"] / "reports" / "frozen.json"
    assert main(
        [
            "freeze",
            *base,
            "--dataset",
            "data/bars.csv",
            "--fills",
            "data/bars_fills.csv",
            "--output",
            "reports/frozen.json",
        ]
    ) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["ok"] is True
    assert printed["manifest"] == str(output)
    assert output.exists()

    assert main(
        [
            "freeze",
            *base,
            "--dataset",
            "data/bars.csv",
            "--fills",
            "data/bars_fills.csv",
            "--output",
            "reports/frozen.json",
        ]
    ) == 1
    assert "ERROR:" in capsys.readouterr().err


def test_main_run_holdout_command(tmp_path, monkeypatch, capsys) -> None:
    root = tmp_path / "root"
    root.mkdir()
    with pytest.raises(SystemExit):
        main(["run-holdout", "--root", str(root)])

    monkeypatch.setattr(
        confirmatory,
        "run_holdout",
        lambda **kwargs: {
            "result_path": root / "holdout.json",
            "receipt_path": root / "holdout.receipt.json",
            "seal": {"run_id": "abc123"},
        },
    )
    assert main(
        [
            "run-holdout",
            "--root",
            str(root),
            "--execute",
            "--confirm",
            "EJECUTAR HOLDOUT",
        ]
    ) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["run_id"] == "abc123"

    def fail(**kwargs):
        raise ConfirmatoryError("sellado")

    monkeypatch.setattr(confirmatory, "run_holdout", fail)
    assert main(
        [
            "run-holdout",
            "--root",
            str(root),
            "--execute",
            "--confirm",
            "EJECUTAR HOLDOUT",
        ]
    ) == 2
    assert "ERROR: sellado" in capsys.readouterr().err
