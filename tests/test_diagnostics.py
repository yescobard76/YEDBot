"""Diagnóstico legacy: bases ausentes, esquemas incompletos y filas inválidas."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from server.diagnostics import diagnose_database, legacy_diagnostics, main


def _connect(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path)


def test_missing_database_raises_and_cli_returns_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "no-existe.db"
    with pytest.raises(FileNotFoundError, match="No existe la base de datos"):
        diagnose_database(missing)
    assert main(["--db", str(missing)]) == 2
    assert "Error:" in capsys.readouterr().err


def test_empty_database_reports_missing_backtests(tmp_path: Path) -> None:
    path = tmp_path / "empty.db"
    with closing(_connect(path)):
        pass
    report = diagnose_database(path)
    assert report["schema_version"] == 0
    assert report["migration_required"] is True
    assert report["migration_blocked"] is False
    assert report["total"] == 0
    assert "backtests_missing" in report["warnings"]
    assert legacy_diagnostics(path)["warnings"] == report["warnings"]


def test_invalid_schema_migrations_table_is_reported(tmp_path: Path) -> None:
    path = tmp_path / "bad-migrations.db"
    with closing(_connect(path)) as conn:
        conn.execute("CREATE TABLE schema_migrations (foo TEXT)")
        conn.commit()
    report = diagnose_database(path)
    assert report["schema_version"] == 0
    assert "schema_migrations_invalid" in report["warnings"]


def test_incomplete_index_tables_are_reported_as_warnings(tmp_path: Path) -> None:
    path = tmp_path / "incomplete-index.db"
    with closing(_connect(path)) as conn:
        conn.execute("CREATE TABLE backtest_runs (id TEXT)")
        conn.execute("CREATE TABLE backtest_results (foo TEXT)")
        conn.execute("CREATE TABLE backtests (id TEXT)")
        conn.commit()
    report = diagnose_database(path)
    assert "backtest_runs_schema_incomplete" in report["warnings"]
    assert "backtest_results_schema_incomplete" in report["warnings"]


def test_invalid_json_fields_and_missing_result_are_reported(tmp_path: Path) -> None:
    path = tmp_path / "invalid-fields.db"
    with closing(_connect(path)) as conn:
        conn.execute("CREATE TABLE schema_migrations (version INTEGER)")
        conn.execute("INSERT INTO schema_migrations VALUES (2)")
        conn.execute(
            "CREATE TABLE backtests ("
            "id TEXT, created_ts INTEGER, label TEXT, dataset TEXT, experiment TEXT, "
            "metrics TEXT, diagnostics TEXT, config TEXT, trades TEXT, equity TEXT)"
        )
        conn.execute(
            "INSERT INTO backtests VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                "legacy-1",
                1_700_000_000,
                "Legacy",
                "{}",
                "{}",
                json.dumps({"trades": 1, "net_profit": 10.0, "max_drawdown_pct": 1.0}),
                "{bad",
                "[]",
                "{}",
                "not-json",
            ),
        )
        conn.execute(
            "CREATE TABLE backtest_runs (id TEXT, legacy_backtest_id TEXT, primary_result_id TEXT)"
        )
        conn.execute(
            "INSERT INTO backtest_runs VALUES ('run-1', 'legacy-1', 'missing-result')"
        )
        conn.execute("CREATE TABLE backtest_results (id TEXT)")
        conn.execute("INSERT INTO backtest_results VALUES ('other-result')")
        conn.commit()

    report = diagnose_database(path)
    assert report["schema_version"] == 2
    assert report["migration_required"] is True
    assert report["migration_blocked"] is False
    assert report["total"] == 1
    assert report["indexed"] == 1
    assert report["invalid"] == 1
    item = report["items"][0]
    assert item["id"] == "legacy-1"
    assert item["status"] == "invalid"
    assert item["indexed"] is True
    assert item["backtest_run_id"] == "run-1"
    assert item["primary_result_id"] == "missing-result"
    codes = {problem["code"] for problem in item["problems"]}
    assert {"diagnostics_invalid", "config_invalid", "trades_invalid", "equity_invalid", "missing_result"} <= codes


def test_cli_returns_zero_when_nothing_blocks_migration(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "clean.db"
    with closing(_connect(path)) as conn:
        conn.execute("CREATE TABLE backtests (id TEXT)")
        conn.commit()
    assert main(["--db", str(path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["migration_blocked"] is False
