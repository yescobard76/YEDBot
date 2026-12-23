"""Edge cases for the auto-update helpers (git and network mocked)."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from server import update

HEAD = "a" * 40
LATEST = "b" * 40


@pytest.fixture(autouse=True)
def _clean_cache():
    update.clear_cache()
    yield
    update.clear_cache()


def make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    return repo


def test_first_line_handles_empty_and_keeps_last_line() -> None:
    assert update._first_line("") == ""
    assert update._first_line("  \n \n") == ""
    assert update._first_line("first\nsecond\n") == "second"
    assert update._first_line("https://user:secret@github.com/x.git") == "https://***@github.com/x.git"


def test_to_int_invalid_returns_zero() -> None:
    assert update._to_int("abc") == 0
    assert update._to_int("-5") == 0
    assert update._to_int(" 7 ") == 7
    assert update._to_int(None) == 0


def test_unquote_git_path_edge_cases() -> None:
    assert update._unquote_git_path("plain/path.py") == "plain/path.py"
    assert update._unquote_git_path('"abc\\"') == "abc\\"
    assert update._unquote_git_path('"a\\qb"') == "aqb"
    assert update._unquote_git_path('"\\30"') == "30"
    assert update._unquote_git_path('"\\8"') == "8"


def test_read_status_path_handles_unterminated_quote() -> None:
    path, position = update._read_status_path('"sin cerrar', 0)
    assert path == '"sin cerrar'
    assert position == len('"sin cerrar')


def test_dirty_files_skips_short_lines() -> None:
    assert update._dirty_files("x\n\n M server/api.py\n") == ["server/api.py"]
    assert update._dirty_files("") == []


def test_run_git_handles_missing_git_timeout_and_oserror(monkeypatch, tmp_path) -> None:
    repo = make_repo(tmp_path)

    def raise_missing(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(update.subprocess, "run", raise_missing)
    code, out, err = update._run_git(["status"], repo)
    assert code == 127
    assert out == ""
    assert "git" in err

    def raise_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(["git", "fetch"], 1)

    monkeypatch.setattr(update.subprocess, "run", raise_timeout)
    code, out, err = update._run_git(["fetch"], repo)
    assert code == 124
    assert "fetch" in err
    assert "tardó demasiado" in err

    def raise_oserror(*args, **kwargs):
        raise OSError("boom")

    monkeypatch.setattr(update.subprocess, "run", raise_oserror)
    code, out, err = update._run_git(["status"], repo)
    assert code == 1
    assert err == "boom"


def test_check_repo_reports_not_inside_work_tree(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)

    def run(args, repo_dir, timeout=10):
        return 128, "", "fatal: not a git repository"

    monkeypatch.setattr(update, "_run_git", run)
    result = update.check_for_update(repo)

    assert result["ok"] is False
    assert result["available"] is False
    assert "repositorio git" in result["error"]
    assert result["reason"] == result["error"]


def test_check_repo_reports_unreadable_head(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)

    def run(args, repo_dir, timeout=10):
        if args[:2] == ["rev-parse", "--is-inside-work-tree"]:
            return 0, "true", ""
        if args[:2] == ["rev-parse", "HEAD"]:
            return 1, "", "fatal: bad HEAD"
        raise AssertionError(args)

    monkeypatch.setattr(update, "_run_git", run)
    result = update.check_for_update(repo)

    assert result["ok"] is False
    assert "bad HEAD" in result["error"]
    assert result["reason"] == result["error"]


def test_check_repo_reports_missing_remote_branch(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)

    def run(args, repo_dir, timeout=10):
        if args[:2] == ["rev-parse", "--is-inside-work-tree"]:
            return 0, "true", ""
        if args[:2] == ["rev-parse", "HEAD"]:
            return 0, HEAD, ""
        if args[:2] == ["rev-parse", "--abbrev-ref"]:
            return 0, "main", ""
        if args[:2] == ["status", "--porcelain"]:
            return 0, "", ""
        if args[:2] == ["fetch", "--quiet"]:
            return 0, "", ""
        if args[:2] == ["rev-parse", "origin/main"]:
            return 1, "", ""
        raise AssertionError(args)

    monkeypatch.setattr(update, "_run_git", run)
    result = update.check_for_update(repo)

    assert result["ok"] is False
    assert "origin/main" in result["error"]
    assert result["reason"] == result["error"]


def test_check_for_update_returns_cache_populated_while_waiting_for_lock(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    key = str(repo.resolve())
    cached_result = {
        "ok": True,
        "available": True,
        "current_commit": "aaaaaaa",
        "latest_commit": "bbbbbbb",
        "behind": 1,
        "ahead": 0,
        "changes": ["Fix"],
        "change_count": 1,
        "branch": "main",
        "dirty": False,
        "can_apply": True,
        "reason": None,
        "cached": False,
        "error": None,
    }

    class FakeLock:
        def __enter__(self):
            update._cache[key] = (time.time(), dict(cached_result))
            return self

        def __exit__(self, *exc_info):
            return False

    def unexpected(*args, **kwargs):
        raise AssertionError("no debe consultar git si la caché ya está lista")

    monkeypatch.setattr(update, "_check_lock", FakeLock())
    monkeypatch.setattr(update, "_run_git", unexpected)

    result = update.check_for_update(repo)

    assert result["cached"] is True
    assert result["available"] is True
    assert result["changes"] == ["Fix"]


def test_apply_update_rejects_non_git_repo(tmp_path) -> None:
    repo = tmp_path / "plain"
    repo.mkdir()

    result = update.apply_update(repo)

    assert result["ok"] is False
    assert result["updated"] is False
    assert "repositorio git" in result["message"]


def test_apply_update_reports_branch_and_head_read_errors(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)

    def bad_branch(args, repo_dir, timeout=10):
        return 1, "", ""

    monkeypatch.setattr(update, "_run_git", bad_branch)
    result = update.apply_update(repo)
    assert result["ok"] is False
    assert "No se pudo leer la rama actual." in result["message"]

    def bad_head(args, repo_dir, timeout=10):
        if args[:2] == ["rev-parse", "--abbrev-ref"]:
            return 0, "main", ""
        if args[:2] == ["status", "--porcelain"]:
            return 0, "", ""
        if args[:2] == ["rev-parse", "HEAD"]:
            return 1, "", ""
        raise AssertionError(args)

    monkeypatch.setattr(update, "_run_git", bad_head)
    result = update.apply_update(repo)
    assert result["ok"] is False
    assert "No se pudo leer el commit actual." in result["message"]


def test_local_port_invalid_env_falls_back(monkeypatch) -> None:
    monkeypatch.setenv("YED_PORT", "abc")
    assert update._local_port() == 8765
    monkeypatch.setenv("YED_PORT", "9001")
    assert update._local_port() == 9001


class _FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self) -> bytes:
        return self.payload


def test_fetch_local_snapshot_parses_json_and_handles_errors(monkeypatch) -> None:
    monkeypatch.setattr(
        update.urllib.request,
        "urlopen",
        lambda url, timeout: _FakeResponse(b'{"status": "stopped", "position": null}'),
    )
    assert update._fetch_local_snapshot() == {"status": "stopped", "position": None}

    monkeypatch.setattr(
        update.urllib.request,
        "urlopen",
        lambda url, timeout: _FakeResponse(b"[1, 2, 3]"),
    )
    assert update._fetch_local_snapshot() is None

    def fail(url, timeout):
        raise OSError("connection refused")

    monkeypatch.setattr(update.urllib.request, "urlopen", fail)
    assert update._fetch_local_snapshot() is None


def test_persisted_position_handles_corrupt_and_unexpected_state(tmp_path) -> None:
    no_table = tmp_path / "no-table.db"
    conn = sqlite3.connect(no_table)
    conn.execute("CREATE TABLE other (id INTEGER)")
    conn.commit()
    conn.close()
    assert update._persisted_position(no_table) is False

    garbage = tmp_path / "garbage.db"
    garbage.write_bytes(b"not a sqlite database at all")
    assert update._persisted_position(garbage) is False

    db = tmp_path / "state.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("INSERT INTO kv (key, value) VALUES ('engine_state', '')")
    conn.commit()
    conn.close()
    assert update._persisted_position(db) is False

    for raw in ("{not json", "[1, 2]", '"text"'):
        conn = sqlite3.connect(db)
        conn.execute(
            "INSERT OR REPLACE INTO kv (key, value) VALUES ('engine_state', ?)",
            (raw,),
        )
        conn.commit()
        conn.close()
        assert update._persisted_position(db) is False


def test_format_status_includes_reason_when_apply_blocked() -> None:
    result = {
        "ok": True,
        "available": True,
        "current_commit": "aaaaaaa",
        "latest_commit": "bbbbbbb",
        "change_count": 1,
        "changes": ["Fix"],
        "reason": "Hay cambios locales sin guardar en el código.",
        "error": None,
    }
    text = update.format_status(result)
    assert "1 cambio" in text
    assert "No se puede aplicar ahora: Hay cambios locales" in text
    assert "python -m server.update --apply" not in text


class _FakeStdout:
    def __init__(self, reconfigure_error: Exception | None = None) -> None:
        self.parts: list[str] = []
        self._reconfigure_error = reconfigure_error

    def write(self, text: str) -> int:
        self.parts.append(text)
        return len(text)

    def flush(self) -> None:
        return None

    def reconfigure(self, **kwargs) -> None:
        if self._reconfigure_error is not None:
            raise self._reconfigure_error

    def value(self) -> str:
        return "".join(self.parts)


def test_main_ignores_reconfigure_failure_and_prints_apply_json(monkeypatch) -> None:
    fake = _FakeStdout(reconfigure_error=ValueError("no reconfigure"))
    monkeypatch.setattr(update.sys, "stdout", fake)
    monkeypatch.setattr(
        update,
        "apply_update",
        lambda **kwargs: {"ok": True, "updated": True, "message": "Actualización aplicada."},
    )

    assert update.main(["--apply", "--json"]) == 0
    payload = json.loads(fake.value())
    assert payload["ok"] is True
    assert payload["updated"] is True


def test_main_apply_plain_message_fallback(monkeypatch) -> None:
    fake = _FakeStdout(reconfigure_error=AttributeError("no reconfigure"))
    monkeypatch.setattr(update.sys, "stdout", fake)
    monkeypatch.setattr(update, "apply_update", lambda **kwargs: {"ok": True, "updated": True})

    assert update.main(["--apply"]) == 0
    assert "Actualización aplicada." in fake.value()


def test_engine_blocker_without_execution_attribute() -> None:
    assert update.engine_blocker(SimpleNamespace(status="stopped")) is None
