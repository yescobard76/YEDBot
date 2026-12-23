"""Edge cases for forward session closing and signal export."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import date
from pathlib import Path

import pytest

from server.config import Settings
from server.experiments import config_sha256
from server.forward import identity, paths, session as session_module
from server.forward.identity import GENESIS, SNAPSHOT_SCHEMA
from server.forward.ledger import read_records
from server.forward.session import (
    SessionError,
    _atomic_write,
    _export_signals,
    _guard_session_date,
    _previous_session_hash,
    _profit_factor,
    _read_rows,
    _read_stream,
    _signal_record,
    _trade_day,
    close_session,
    main,
)

WINDOW = "TEST-SESSION-EDGES"
ARM = "control"
FIXED_CODE = {
    "sha256": "a" * 64,
    "algorithm": "sha256-tree-v1",
    "roots": ["server", "tests"],
    "files": 1,
}


def _make_profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **snapshot_overrides):
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    monkeypatch.setattr(identity, "code_identity", lambda: dict(FIXED_CODE))
    profile = paths.profile_dir(WINDOW, ARM)
    profile.mkdir(parents=True, exist_ok=True)
    payload = {"mode": "paper", "live": {"live_enabled": False}}
    raw = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
    (profile / "config.json").write_bytes(raw)
    snapshot = {
        "schema": SNAPSHOT_SCHEMA,
        "window_id": WINDOW,
        "arm": ARM,
        "kind": "harness",
        "config_path": "config.json",
        "config_file_sha256": hashlib.sha256(raw).hexdigest(),
        "config_sha256": config_sha256(Settings.model_validate(payload)),
        "code_sha256": FIXED_CODE["sha256"],
        "code_files": FIXED_CODE["files"],
        "initial_capital": 25_000.0,
    }
    snapshot.update(snapshot_overrides)
    (profile / "snapshot.json").write_text(json.dumps(snapshot), encoding="utf-8")
    return profile, snapshot


def test_guard_session_date_rejects_invalid_and_forbidden_dates() -> None:
    assert _guard_session_date("2026-12-03") == "2026-12-03"
    with pytest.raises(SessionError, match="fecha de sesión inválida"):
        _guard_session_date("03/12/2026")
    with pytest.raises(SessionError, match="holdout sellado"):
        _guard_session_date("2026-07-01")
    with pytest.raises(SessionError, match="fuera de la ventana forward"):
        _guard_session_date("2026-11-20")


def test_read_rows_validates_schema_and_sqlite_errors(tmp_path) -> None:
    with pytest.raises(SessionError, match="ausente"):
        _read_rows(tmp_path / "missing.db", ("id",))

    corrupt = tmp_path / "corrupt.db"
    corrupt.write_bytes(b"not sqlite")
    with pytest.raises(SessionError, match="no se puede leer"):
        _read_rows(corrupt, ("id",))

    no_table = tmp_path / "no-table.db"
    sqlite3.connect(no_table).close()
    with pytest.raises(SessionError, match="no tiene columnas legibles"):
        _read_rows(no_table, ("id",))

    db = tmp_path / "trades.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE trades (id TEXT, mode TEXT, exit_ts INTEGER)")
    conn.execute("INSERT INTO trades VALUES ('t1', 'paper', 100)")
    conn.execute("INSERT INTO trades VALUES ('t2', 'live', 200)")
    conn.commit()
    conn.close()

    with pytest.raises(SessionError, match="no tiene signal_id"):
        _read_rows(db, ("id", "signal_id"))
    with pytest.raises(SessionError, match="no tiene columnas legibles"):
        _read_rows(db, ())
    rows = _read_rows(db, ("id", "mode"))
    assert rows == [{"id": "t1", "mode": "paper"}]


def test_trade_day_and_profit_factor_edges() -> None:
    assert _trade_day({"exit_ts": "no-numero"}) == ""
    assert _trade_day({"exit_ts": 0}) == "1969-12-31"
    assert _profit_factor([1.0, 2.0]) is None
    assert _profit_factor([10.0, -5.0]) == 2.0
    assert _profit_factor([]) is None


def test_atomic_write_removes_temp_file_on_replace_error(tmp_path, monkeypatch) -> None:
    target = tmp_path / "artifact.json"

    def fail_replace(src, dst):
        raise OSError("replace failed")

    monkeypatch.setattr(session_module.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        _atomic_write(target, b"data")

    assert list(tmp_path.glob(".forward-session-*.tmp")) == []
    assert not target.exists()


def test_previous_session_hash_errors_and_chain(tmp_path) -> None:
    folder = tmp_path / "sessions"
    folder.mkdir()
    assert _previous_session_hash(folder, "2026-12-03") == GENESIS

    (folder / "2026-12-01.json").write_text("{bad", encoding="utf-8")
    with pytest.raises(SessionError, match="ilegible"):
        _previous_session_hash(folder, "2026-12-03")

    (folder / "2026-12-01.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SessionError, match="sin session_sha256"):
        _previous_session_hash(folder, "2026-12-03")

    (folder / "2026-12-01.json").write_text(
        json.dumps({"session_sha256": "abc"}), encoding="utf-8"
    )
    (folder / "2026-12-02.json").write_text(
        json.dumps({"session_sha256": "def"}), encoding="utf-8"
    )
    assert _previous_session_hash(folder, "2026-12-03") == "def"
    assert _previous_session_hash(folder, "2026-12-02") == "abc"


def test_signal_record_and_read_stream_edges(tmp_path) -> None:
    assert _signal_record({"signal_id": "   "}, "2026-12-03") is None
    record = _signal_record(
        {
            "id": "t1",
            "signal_id": " s1 ",
            "direction": "long",
            "qty": 1,
            "entry_ts": 100,
            "exit_ts": 200,
            "pnl": 10.0,
        },
        "2026-12-03",
    )
    assert record is not None
    assert record["signal_id"] == "s1"
    assert record["status"] == "filled"
    assert record["trade_id"] == "t1"

    stream = tmp_path / "signals.jsonl"
    assert _read_stream(stream) == []
    stream.write_text(
        '{"signal_id": "a"}\nnot json\n[1, 2]\n\n{"signal_id": "b"}\n',
        encoding="utf-8",
    )
    assert [row["signal_id"] for row in _read_stream(stream)] == ["a", "b"]


def test_export_signals_merges_stream_and_skips_other_days(tmp_path) -> None:
    arm_path = tmp_path / "arm"
    arm_path.mkdir()
    (arm_path / "signals.jsonl").write_text(
        json.dumps({"signal_id": "old", "session": "2026-12-02", "entry_ts": 50}) + "\n",
        encoding="utf-8",
    )
    from server.timeutil import timestamp_for

    exit_ts = timestamp_for(date(2026, 12, 3), "10:30")
    trades = [
        {"id": "t1", "signal_id": "s1", "exit_ts": exit_ts, "entry_ts": 100},
        {"id": "t2", "signal_id": "s2", "exit_ts": exit_ts, "entry_ts": 200},
        {"id": "t3", "signal_id": "", "exit_ts": exit_ts, "entry_ts": 300},
    ]
    day = _trade_day(trades[0])

    rows, session_rows = _export_signals(arm_path, day, trades)

    assert [row["signal_id"] for row in session_rows] == ["s1", "s2"]
    assert [row["signal_id"] for row in rows] == ["old", "s1", "s2"]
    again, _ = _export_signals(arm_path, day, trades)
    assert [row["signal_id"] for row in again] == ["old", "s1", "s2"]


def test_close_session_reports_integrity_failure_from_load_strict(tmp_path, monkeypatch) -> None:
    _profile, _snapshot = _make_profile(
        tmp_path, monkeypatch, config_sha256="0" * 64
    )

    result = close_session(window_id=WINDOW, arm=ARM, session_date="2026-12-03")

    assert result["ok"] is True
    assert result["valid"] is False
    assert result["window_status"] == "NO_VALIDA"
    assert any("config_sha256 distinto" in problem for problem in result["problems"])
    sealed = json.loads(Path(result["session_file"]).read_text(encoding="utf-8"))
    assert sealed["reason"] == "integridad T0"
    events = [record["event"] for record in read_records(paths.ledger_path(WINDOW, ARM))]
    assert events == ["INTEGRITY_FAIL", "SESSION_CLOSED"]


def test_close_session_reports_unreadable_database(tmp_path, monkeypatch) -> None:
    _make_profile(tmp_path, monkeypatch)

    result = close_session(window_id=WINDOW, arm=ARM, session_date="2026-12-03")

    assert result["valid"] is False
    assert any("DB del brazo ausente" in problem for problem in result["problems"])
    sealed = json.loads(Path(result["session_file"]).read_text(encoding="utf-8"))
    assert sealed["reason"] == "DB del brazo no legible"


def test_close_session_main_cli_error_and_success(monkeypatch, capsys) -> None:
    def boom(**kwargs):
        raise RuntimeError("sin snapshot")

    monkeypatch.setattr(session_module, "close_session", boom)
    assert main(["--window-id", WINDOW, "--arm", ARM, "--date", "2026-12-03"]) == 2
    assert "FORWARD_SESSION_FAIL" in capsys.readouterr().err

    monkeypatch.setattr(
        session_module,
        "close_session",
        lambda **kwargs: {"ok": True, "valid": True, "session": kwargs["session_date"]},
    )
    assert main(["--window-id", WINDOW, "--arm", ARM, "--date", "2026-12-03"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["valid"] is True
    assert payload["session"] == "2026-12-03"
