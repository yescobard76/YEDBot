"""Tests de la lógica de auto-update (git simulado, sin red)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from server import update

HEAD = "a" * 40
LATEST = "b" * 40
NEW_HEAD = "c" * 40


@pytest.fixture(autouse=True)
def _clean_cache():
    update.clear_cache()
    yield
    update.clear_cache()


def make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    return repo


def fake_git(
    *,
    head: str = HEAD,
    latest: str = LATEST,
    behind: int = 2,
    ahead: int = 0,
    branch: str = "main",
    dirty: str = "",
    fetch: tuple[int, str, str] = (0, "", ""),
    subjects: tuple[str, ...] = ("Add update check", "Fix banner"),
    pull: tuple[int, str, str] = (0, "", ""),
    head_after: str | None = None,
    repo_ok: bool = True,
):
    calls: list[list[str]] = []
    state = {"head": head}

    def run(args: list[str], repo_dir: Path, timeout: float = 10) -> tuple[int, str, str]:
        calls.append(list(args))
        if args[:2] == ["rev-parse", "--is-inside-work-tree"]:
            return (0, "true", "") if repo_ok else (128, "", "not a git repository")
        if args[:2] == ["rev-parse", "HEAD"]:
            return 0, state["head"], ""
        if args[:2] == ["rev-parse", "--abbrev-ref"]:
            return 0, branch, ""
        if args[:2] == ["status", "--porcelain"]:
            return 0, dirty, ""
        if args[:2] == ["fetch", "--quiet"]:
            return fetch
        if args[:2] == ["rev-parse", "origin/main"]:
            return 0, latest, ""
        if args[:2] == ["rev-list", "--count"]:
            if args[2].startswith("HEAD.."):
                return 0, str(behind), ""
            return 0, str(ahead), ""
        if args[0] == "log":
            return 0, "\n".join(subjects), ""
        if args[:2] == ["pull", "--ff-only"]:
            if pull[0] == 0 and head_after:
                state["head"] = head_after
            return pull
        return 1, "", f"unexpected git command: {' '.join(args)}"

    return run, calls, state


def test_check_reports_available_update_and_caches(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git()
    monkeypatch.setattr(update, "_run_git", run)

    result = update.check_for_update(repo)

    assert result["ok"] is True
    assert result["available"] is True
    assert result["current_commit"] == "aaaaaaa"
    assert result["latest_commit"] == "bbbbbbb"
    assert result["behind"] == 2
    assert result["change_count"] == 2
    assert result["changes"] == ["Add update check", "Fix banner"]
    assert result["branch"] == "main"
    assert result["dirty"] is False
    assert result["can_apply"] is True
    assert result["reason"] is None
    assert result["cached"] is False
    assert ["fetch", "--quiet", "origin", "main"] in calls

    first_calls = len(calls)
    cached = update.check_for_update(repo)
    assert cached["cached"] is True
    assert cached["available"] is True
    assert len(calls) == first_calls

    forced = update.check_for_update(repo, force=True)
    assert forced["cached"] is False
    assert len(calls) > first_calls

    before_ttl = len(calls)
    update.check_for_update(repo, ttl=0)
    assert len(calls) > before_ttl


def test_check_up_to_date(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(behind=0, ahead=0, subjects=())
    monkeypatch.setattr(update, "_run_git", run)

    result = update.check_for_update(repo)

    assert result["ok"] is True
    assert result["available"] is False
    assert result["behind"] == 0
    assert result["change_count"] == 0
    assert result["changes"] == []
    assert result["can_apply"] is False
    assert result["reason"] is None


def test_check_blocks_apply_when_dirty_or_ahead(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(dirty=" M server/api.py\n")
    monkeypatch.setattr(update, "_run_git", run)

    dirty = update.check_for_update(repo)
    assert dirty["available"] is True
    assert dirty["dirty"] is True
    assert dirty["can_apply"] is False
    assert "cambios locales" in dirty["reason"]

    update.clear_cache()
    run, _, _ = fake_git(ahead=1)
    monkeypatch.setattr(update, "_run_git", run)
    ahead = update.check_for_update(repo)
    assert ahead["available"] is True
    assert ahead["ahead"] == 1
    assert ahead["can_apply"] is False
    assert "commits locales" in ahead["reason"]


def test_check_ignores_runtime_config_change(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(dirty=" M data/config.json\n")
    monkeypatch.setattr(update, "_run_git", run)

    result = update.check_for_update(repo)

    assert result["dirty"] is False
    assert result["can_apply"] is True

    update.clear_cache()
    run, calls, _ = fake_git(dirty=" M data/config.json\n", head_after=NEW_HEAD)
    monkeypatch.setattr(update, "_run_git", run)
    applied = update.apply_update(repo)
    assert applied["ok"] is True
    assert applied["updated"] is True
    assert ["pull", "--ff-only", "origin", "main"] in calls


def test_dirty_files_filters_only_runtime_config() -> None:
    output = " M data/config.json\n M server/api.py\n?? otro.txt\n"
    assert update._dirty_files(output) == ["server/api.py", "otro.txt"]


def test_dirty_files_parses_quoted_paths_and_renames() -> None:
    output = (
        ' M "carpeta con espacios/archivo.py"\n'
        'R  "viejo nombre.py" -> "nuevo nombre.py"\n'
        ' M "data/config.json"\n'
        '?? "otro archivo.txt"\n'
    )
    assert update._dirty_files(output) == [
        "carpeta con espacios/archivo.py",
        "viejo nombre.py",
        "nuevo nombre.py",
        "otro archivo.txt",
    ]


def test_dirty_files_unescapes_git_quoted_paths() -> None:
    output = ' M "caf\\303\\251.txt"\n M "a\\tb.txt"\n M "comillas\\"raras.txt"\n'
    assert update._dirty_files(output) == ["café.txt", "a\tb.txt", 'comillas"raras.txt']


def test_dirty_files_rename_keeps_ignored_path_out() -> None:
    output = "R  data/config.json -> data/config2.json\n"
    assert update._dirty_files(output) == ["data/config2.json"]


def test_run_git_keeps_leading_space_of_status_output(monkeypatch, tmp_path) -> None:
    repo = make_repo(tmp_path)

    def fake_run(*args, **kwargs):
        return SimpleNamespace(returncode=0, stdout=" M data/config.json\n", stderr="")

    monkeypatch.setattr(update.subprocess, "run", fake_run)
    code, out, _ = update._run_git(["status", "--porcelain"], repo)
    assert code == 0
    assert out == " M data/config.json"
    assert update._dirty_files(out) == []


def test_check_blocks_apply_on_other_branch(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(branch="feature")
    monkeypatch.setattr(update, "_run_git", run)

    result = update.check_for_update(repo)

    assert result["available"] is True
    assert result["branch"] == "feature"
    assert result["can_apply"] is False
    assert "rama main" in result["reason"]


def test_check_allows_detached_head_ancestor_of_main(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(branch="HEAD", behind=2, ahead=0)
    monkeypatch.setattr(update, "_run_git", run)

    result = update.check_for_update(repo)

    assert result["available"] is True
    assert result["branch"] == "HEAD"
    assert result["behind"] == 2
    assert result["ahead"] == 0
    assert result["can_apply"] is True
    assert result["reason"] is None


def test_check_allows_detached_head_equal_to_main(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(branch="HEAD", behind=0, ahead=0, subjects=())
    monkeypatch.setattr(update, "_run_git", run)

    result = update.check_for_update(repo)

    assert result["available"] is False
    assert result["branch"] == "HEAD"
    assert result["can_apply"] is False
    assert result["reason"] is None


def test_check_blocks_detached_head_with_local_commits(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(branch="HEAD", ahead=1)
    monkeypatch.setattr(update, "_run_git", run)

    result = update.check_for_update(repo)

    assert result["available"] is True
    assert result["branch"] == "HEAD"
    assert result["can_apply"] is False
    assert "commits locales" in result["reason"]


def test_check_offline_uses_local_ref_and_reports_error(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(
        behind=1,
        subjects=("Fix offline",),
        fetch=(128, "", "fatal: unable to access 'https://user:secret@github.com/x.git': Could not resolve host"),
    )
    monkeypatch.setattr(update, "_run_git", run)

    result = update.check_for_update(repo)

    assert result["ok"] is False
    assert result["available"] is True
    assert result["behind"] == 1
    assert result["can_apply"] is False
    assert "No se pudo consultar GitHub" in result["error"]
    assert "secret" not in result["error"]
    assert "conexión" in result["reason"]


def test_check_not_a_git_repo(tmp_path, monkeypatch) -> None:
    repo = tmp_path / "plain"
    repo.mkdir()
    run, calls, _ = fake_git()
    monkeypatch.setattr(update, "_run_git", run)

    result = update.check_for_update(repo)

    assert result["ok"] is False
    assert result["available"] is False
    assert "repositorio git" in result["error"]
    assert calls == []


def test_apply_refuses_when_guard_blocks(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git()
    monkeypatch.setattr(update, "_run_git", run)

    result = update.apply_update(repo, guard=lambda: "El motor está activo. Detén el motor antes de actualizar.")

    assert result["ok"] is False
    assert result["updated"] is False
    assert result["blocked"] is True
    assert "motor" in result["message"]
    assert calls == []


def test_apply_refuses_dirty_tree(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git(dirty=" M README.md\n")
    monkeypatch.setattr(update, "_run_git", run)

    result = update.apply_update(repo)

    assert result["ok"] is False
    assert "cambios locales" in result["message"]
    assert not any(call[:2] == ["pull", "--ff-only"] for call in calls)


def test_apply_refuses_other_branch(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git(branch="dev")
    monkeypatch.setattr(update, "_run_git", run)

    result = update.apply_update(repo)

    assert result["ok"] is False
    assert "rama main" in result["message"]
    assert not any(call[:2] == ["pull", "--ff-only"] for call in calls)


def test_apply_detached_head_runs_pull_ff_only(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git(branch="HEAD", ahead=0, head_after=NEW_HEAD, subjects=("Add update check",))
    monkeypatch.setattr(update, "_run_git", run)

    result = update.apply_update(repo)

    assert result["ok"] is True
    assert result["updated"] is True
    assert result["previous_commit"] == "aaaaaaa"
    assert result["current_commit"] == "ccccccc"
    assert ["fetch", "--quiet", "origin", "main"] in calls
    assert ["rev-list", "--count", "origin/main..HEAD"] in calls
    assert ["pull", "--ff-only", "origin", "main"] in calls


def test_apply_detached_head_blocks_local_commits(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git(branch="HEAD", ahead=1)
    monkeypatch.setattr(update, "_run_git", run)

    result = update.apply_update(repo)

    assert result["ok"] is False
    assert result["updated"] is False
    assert "commits locales" in result["message"]
    assert not any(call[:2] == ["pull", "--ff-only"] for call in calls)


def test_apply_detached_head_blocks_fetch_error(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git(
        branch="HEAD",
        fetch=(128, "", "fatal: unable to access 'https://user:secret@github.com/x.git': Could not resolve host"),
    )
    monkeypatch.setattr(update, "_run_git", run)

    result = update.apply_update(repo)

    assert result["ok"] is False
    assert result["updated"] is False
    assert "No se pudo consultar GitHub" in result["message"]
    assert "secret" not in result["message"]
    assert not any(call[:2] == ["pull", "--ff-only"] for call in calls)


def test_apply_detached_head_blocks_dirty_tree(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git(branch="HEAD", dirty=" M README.md\n")
    monkeypatch.setattr(update, "_run_git", run)

    result = update.apply_update(repo)

    assert result["ok"] is False
    assert "cambios locales" in result["message"]
    assert not any(call[:2] == ["fetch", "--quiet"] for call in calls)
    assert not any(call[:2] == ["pull", "--ff-only"] for call in calls)


def test_apply_runs_pull_ff_only_and_reports_restart(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git(head_after=NEW_HEAD, subjects=("Add update check",))
    monkeypatch.setattr(update, "_run_git", run)
    update.check_for_update(repo)
    assert update._cache

    result = update.apply_update(repo)

    assert result["ok"] is True
    assert result["updated"] is True
    assert result["previous_commit"] == "aaaaaaa"
    assert result["current_commit"] == "ccccccc"
    assert result["changes"] == ["Add update check"]
    assert "Reinicia la app" in result["message"]
    assert ["pull", "--ff-only", "origin", "main"] in calls
    assert update._cache == {}


def test_apply_already_up_to_date(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(pull=(0, "Already up to date.", ""))
    monkeypatch.setattr(update, "_run_git", run)

    result = update.apply_update(repo)

    assert result["ok"] is True
    assert result["updated"] is False
    assert result["message"] == "Ya tienes la última versión."


def test_apply_pull_failure_returns_message(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, _, _ = fake_git(pull=(1, "", "fatal: Not possible to fast-forward, aborting."))
    monkeypatch.setattr(update, "_run_git", run)

    result = update.apply_update(repo)

    assert result["ok"] is False
    assert result["updated"] is False
    assert "No se pudo aplicar" in result["message"]
    assert "fast-forward" in result["message"]


def test_apply_rejects_concurrent_run(tmp_path, monkeypatch) -> None:
    repo = make_repo(tmp_path)
    run, calls, _ = fake_git()
    monkeypatch.setattr(update, "_run_git", run)

    assert update._apply_lock.acquire(blocking=False)
    try:
        result = update.apply_update(repo)
    finally:
        update._apply_lock.release()

    assert result["ok"] is False
    assert "en curso" in result["message"]
    assert calls == []


def test_engine_blocker_states() -> None:
    assert update.engine_blocker(SimpleNamespace(status="running")) is not None
    assert "motor" in update.engine_blocker(SimpleNamespace(status="paused"))
    assert update.engine_blocker(SimpleNamespace(status="stopped")) is None

    with_position = SimpleNamespace(
        status="stopped",
        execution=SimpleNamespace(position=object(), pending_entry=None),
    )
    assert "posición" in update.engine_blocker(with_position)

    with_pending = SimpleNamespace(
        status="stopped",
        execution=SimpleNamespace(position=None, pending_entry=object()),
    )
    assert "entrada pendiente" in update.engine_blocker(with_pending)


def test_cli_guard_checks_local_server_and_db(monkeypatch) -> None:
    monkeypatch.setattr(update, "_fetch_local_snapshot", lambda: {"status": "running", "position": None})
    assert "motor" in update.cli_guard()

    monkeypatch.setattr(update, "_fetch_local_snapshot", lambda: {"status": "stopped", "position": {"id": "p1"}})
    assert "posición" in update.cli_guard()

    monkeypatch.setattr(update, "_fetch_local_snapshot", lambda: {"status": "stopped", "position": None})
    assert update.cli_guard() is None

    monkeypatch.setattr(update, "_fetch_local_snapshot", lambda: None)
    monkeypatch.setattr(update, "_persisted_position", lambda: True)
    assert "posición" in update.cli_guard()

    monkeypatch.setattr(update, "_persisted_position", lambda: False)
    assert update.cli_guard() is None


def test_persisted_position_reads_engine_state(tmp_path) -> None:
    db = tmp_path / "state.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute(
        "INSERT INTO kv (key, value) VALUES (?, ?)",
        ("engine_state", json.dumps({"status": "stopped", "position": {"id": "p1"}})),
    )
    conn.commit()
    conn.close()
    assert update._persisted_position(db) is True

    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)",
        ("engine_state", json.dumps({"status": "stopped", "position": None})),
    )
    conn.commit()
    conn.close()
    assert update._persisted_position(db) is False
    assert update._persisted_position(tmp_path / "missing.db") is False


def test_format_status_and_cli_check(capsys, monkeypatch) -> None:
    result = {
        "ok": True,
        "available": True,
        "current_commit": "aaaaaaa",
        "latest_commit": "bbbbbbb",
        "change_count": 2,
        "changes": ["Add update check", "Fix banner"],
        "reason": None,
        "error": None,
    }
    text = update.format_status(result)
    assert "2 cambios" in text
    assert "Add update check" in text
    assert "python -m server.update --apply" in text

    monkeypatch.setattr(update, "check_for_update", lambda **kwargs: result)
    assert update.main(["--check"]) == 0
    out = capsys.readouterr().out
    assert "2 cambios" in out
    assert "Fix banner" in out

    assert update.main(["--check", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["available"] is True


def test_cli_check_up_to_date_and_error(capsys, monkeypatch) -> None:
    up_to_date = {
        "ok": True,
        "available": False,
        "current_commit": "aaaaaaa",
        "latest_commit": "aaaaaaa",
        "change_count": 0,
        "changes": [],
        "reason": None,
        "error": None,
    }
    monkeypatch.setattr(update, "check_for_update", lambda **kwargs: up_to_date)
    assert update.main(["--check"]) == 0
    assert "al día" in capsys.readouterr().out

    offline = {**up_to_date, "ok": False, "error": "No se pudo consultar GitHub: sin red"}
    monkeypatch.setattr(update, "check_for_update", lambda **kwargs: offline)
    assert update.main(["--check"]) == 1
    assert "sin red" in capsys.readouterr().out


def test_cli_apply_exit_codes(capsys, monkeypatch) -> None:
    monkeypatch.setattr(
        update,
        "apply_update",
        lambda **kwargs: {"ok": True, "updated": True, "message": "Actualización aplicada. Reinicia la app."},
    )
    assert update.main(["--apply"]) == 0
    assert "Reinicia la app" in capsys.readouterr().out

    monkeypatch.setattr(
        update,
        "apply_update",
        lambda **kwargs: {"ok": False, "updated": False, "message": "El motor está activo. Detén el motor antes de actualizar."},
    )
    assert update.main(["--apply"]) == 1
    assert "motor" in capsys.readouterr().out
