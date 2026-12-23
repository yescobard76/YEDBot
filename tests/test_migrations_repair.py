"""Migraciones: validación de filas legacy, reparación y backup previo."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from server import migrations
from server.migrations import (
    BASE_SCHEMA,
    V2_SCHEMA,
    _backup_before_migration,
    _legacy_problems,
    _metrics,
    repair_legacy_backtests,
)

VALID_METRICS = json.dumps({"trades": 3, "net_profit": 120.5, "max_drawdown_pct": 2.5})


def _legacy_row(**overrides) -> dict:
    row = {
        "id": "legacy-1",
        "created_ts": 1_700_000_000,
        "label": "Legacy",
        "data_source": "csv",
        "dataset": "{}",
        "experiment": "{}",
        "metrics": VALID_METRICS,
        "diagnostics": "{}",
        "config": "{}",
        "trades": "[]",
        "equity": "[]",
    }
    row.update(overrides)
    return row


def _db_with_schema(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(BASE_SCHEMA)
    conn.executescript(V2_SCHEMA)
    conn.commit()
    return conn


def test_legacy_problems_reports_every_invalid_field() -> None:
    created_ts, problems = _legacy_problems(_legacy_row())
    assert created_ts == 1_700_000_000
    assert problems == []

    _, problems = _legacy_problems(
        _legacy_row(
            created_ts="no-int",
            dataset="[]",
            experiment="{bad",
            metrics="[]",
            diagnostics="{bad",
            config="[]",
            trades="{}",
            equity="not-json",
        )
    )
    codes = {problem["code"] for problem in problems}
    assert codes == {
        "created_ts_invalid",
        "dataset_invalid",
        "experiment_invalid",
        "metrics_invalid",
        "diagnostics_invalid",
        "config_invalid",
        "trades_invalid",
        "equity_invalid",
    }


def test_metrics_rejects_non_object_invalid_and_non_finite_values() -> None:
    with pytest.raises(ValueError, match="no es JSON válido"):
        _metrics("id", "{bad")
    with pytest.raises(ValueError, match="no es un objeto"):
        _metrics("id", "[]")
    with pytest.raises(ValueError, match="métricas inválidas"):
        _metrics("id", json.dumps({"trades": "muchas"}))
    with pytest.raises(ValueError, match="no finitas"):
        _metrics(
            "id",
            json.dumps(
                {
                    "trades": 1,
                    "net_profit": float("nan"),
                    "max_drawdown_pct": 1.0,
                }
            ),
        )


def test_repair_reports_a_result_id_conflict(tmp_path: Path) -> None:
    path = tmp_path / "conflict.db"
    with closing(_db_with_schema(path)) as conn:
        conn.execute(
            "INSERT INTO backtests (id, created_ts, label, data_source, dataset, "
            "diagnostics, experiment, config, metrics, trades, equity) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                "legacy-1",
                1_700_000_000,
                "Legacy",
                "csv",
                "{}",
                "{}",
                "{}",
                "{}",
                VALID_METRICS,
                "[]",
                "[]",
            ),
        )
        conn.execute(
            "INSERT INTO backtest_results (id, backtest_run_id, result_key, created_ts, "
            "label, data_source, trades, net_profit, max_drawdown_pct, metrics_json) "
            "VALUES ('legacy-1', 'run-x', 'single', 1, 'x', 'csv', 0, 0, 0, '{}')"
        )
        conn.commit()

        report = repair_legacy_backtests(conn, dry_run=False)

    assert report["total"] == 1
    assert report["invalid"] == 1
    assert report["reindexed"] == 0
    item = report["items"][0]
    assert item["status"] == "invalid"
    assert [problem["code"] for problem in item["problems"]] == ["result_id_exists"]


def test_repair_rolls_back_when_indexing_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "rollback.db"
    with closing(_db_with_schema(path)) as conn:
        conn.execute(
            "INSERT INTO backtests (id, created_ts, label, data_source, dataset, "
            "diagnostics, experiment, config, metrics, trades, equity) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                "legacy-1",
                1_700_000_000,
                "Legacy",
                "csv",
                "{}",
                "{}",
                "{}",
                "{}",
                VALID_METRICS,
                "[]",
                "[]",
            ),
        )
        conn.commit()

        def _boom(connection, record, run_id):
            connection.execute(
                "INSERT INTO backtest_runs (id, created_ts, kind, label, data_source, "
                "result_count, legacy_backtest_id) VALUES (?,?,?,?,?,?,?)",
                (run_id, record["created_ts"], "single", record["label"], "csv", 1, record["id"]),
            )
            raise RuntimeError("fallo simulado")

        monkeypatch.setattr(migrations, "_insert_legacy_index", _boom)
        with pytest.raises(RuntimeError, match="fallo simulado"):
            repair_legacy_backtests(conn, dry_run=False)
        assert conn.execute("SELECT COUNT(*) FROM backtest_runs").fetchone()[0] == 0


def test_backup_before_migration_survives_checkpoint_errors(tmp_path: Path) -> None:
    path = tmp_path / "source.db"
    with closing(sqlite3.connect(path)) as real:
        real.execute("CREATE TABLE sample (value TEXT)")
        real.execute("INSERT INTO sample VALUES ('ok')")
        real.commit()

        class _Proxy:
            def execute(self, sql, *args):
                if "wal_checkpoint" in sql:
                    raise sqlite3.OperationalError("no wal")
                return real.execute(sql, *args)

            def backup(self, destination):
                return real.backup(destination)

        _backup_before_migration(_Proxy(), path)

    backups = list((tmp_path / "backups").glob("pre-migration-v*.db"))
    assert len(backups) == 1
    with closing(sqlite3.connect(backups[0])) as copy:
        assert copy.execute("SELECT value FROM sample").fetchone()[0] == "ok"
