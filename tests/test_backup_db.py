"""Tests for scripts/backup_db.py."""

from __future__ import annotations

import importlib.util
import os
import sqlite3
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("backup_db", ROOT / "scripts" / "backup_db.py")
backup_db = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(backup_db)


def _make_db(path: Path) -> None:
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE trades (id INTEGER PRIMARY KEY, pnl REAL)")
    conn.executemany("INSERT INTO trades (pnl) VALUES (?)", [(10.0,), (-5.0,)])
    conn.commit()
    conn.close()


def test_backup_copies_data_and_checks_integrity(tmp_path) -> None:
    db = tmp_path / "yedbot.db"
    _make_db(db)
    out = tmp_path / "backups"

    result = backup_db.backup_database(db, out, keep_days=7)

    assert result.exists()
    assert result.name.startswith("yedbot_") and result.name.endswith(".db")
    assert list(out.glob("*.tmp")) == []
    conn = sqlite3.connect(result)
    try:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("SELECT COUNT(*), SUM(pnl) FROM trades").fetchone() == (2, 5.0)
    finally:
        conn.close()


def test_backup_live_wal_database(tmp_path) -> None:
    db = tmp_path / "live.db"
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE trades (id INTEGER PRIMARY KEY, pnl REAL)")
    conn.execute("INSERT INTO trades (pnl) VALUES (12.5)")
    conn.commit()
    try:
        result = backup_db.backup_database(db, tmp_path / "out", keep_days=7)
        check = sqlite3.connect(result)
        try:
            assert check.execute("SELECT pnl FROM trades").fetchall() == [(12.5,)]
        finally:
            check.close()
        assert conn.execute("SELECT pnl FROM trades").fetchall() == [(12.5,)]
    finally:
        conn.close()


def test_backup_prunes_old_files(tmp_path) -> None:
    db = tmp_path / "yedbot.db"
    _make_db(db)
    out = tmp_path / "out"
    out.mkdir()
    old = out / "yedbot_old.db"
    recent = out / "yedbot_recent.db"
    old.write_bytes(b"old")
    recent.write_bytes(b"recent")
    old_time = time.time() - 10 * 86400
    os.utime(old, (old_time, old_time))
    recent_time = time.time() - 2 * 86400
    os.utime(recent, (recent_time, recent_time))

    result = backup_db.backup_database(db, out, keep_days=7)

    assert not old.exists()
    assert recent.exists()
    assert result.exists()


def test_backup_copy_to_external_folder(tmp_path) -> None:
    db = tmp_path / "yedbot.db"
    _make_db(db)
    out = tmp_path / "out"
    copy_to = tmp_path / "cloud"
    copy_to.mkdir()
    old_copy = copy_to / "yedbot_old.db"
    old_copy.write_bytes(b"old")
    old_time = time.time() - 10 * 86400
    os.utime(old_copy, (old_time, old_time))

    result = backup_db.backup_database(db, out, keep_days=7, copy_to=copy_to)

    copied = copy_to / result.name
    assert copied.exists()
    assert copied.read_bytes() == result.read_bytes()
    assert not old_copy.exists()


def test_backup_missing_database_raises(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        backup_db.backup_database(tmp_path / "missing.db", tmp_path / "out")


def test_cli_success_and_errors(tmp_path, capsys) -> None:
    db = tmp_path / "yedbot.db"
    _make_db(db)
    out = tmp_path / "out"

    assert backup_db.main(["--db", str(db), "--out-dir", str(out), "--keep-days", "7"]) == 0
    assert "backup ok:" in capsys.readouterr().out
    assert list(out.glob("yedbot_*.db"))

    assert backup_db.main(["--db", str(tmp_path / "missing.db"), "--out-dir", str(out)]) == 1
    assert "backup failed:" in capsys.readouterr().err

    assert backup_db.main(["--db", str(db), "--out-dir", str(out), "--keep-days", "0"]) == 2
    assert "at least 1" in capsys.readouterr().err
