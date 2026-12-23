"""Tests del endpoint /api/system/status (salud del sistema)."""

from __future__ import annotations

import platform
import time
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import __version__, system, update
from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine


@pytest.fixture(autouse=True)
def _clean_update_cache():
    update.clear_cache()
    yield
    update.clear_cache()


@pytest.fixture
def engine(tmp_path):
    store = Store(tmp_path / "system.db")
    instance = TradingEngine(store, Settings())
    yield instance
    store.close()


@pytest.fixture
def client(engine):
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    with TestClient(app) as instance:
        yield instance


def test_system_status_reports_real_data(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(system, "STARTED_AT", time.time() - 125)
    monkeypatch.setattr(update, "local_commit", lambda *args, **kwargs: "abc1234")

    response = client.get("/api/system/status")

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["status"] == "warning"
    assert body["time"] > 0

    app = body["app"]
    assert app["version"] == __version__
    assert app["commit"] == "abc1234"
    assert app["python_version"] == platform.python_version()
    assert app["uptime_sec"] >= 125

    engine = body["engine"]
    assert engine["status"] == "stopped"
    assert engine["running"] is False
    assert engine["feed_kind"] == "simulated"
    assert engine["feed_label"] == "Replay simulado"
    assert engine["last_bar_ts"] is None
    assert engine["last_bar_et"] is None
    assert engine["stale"] is False

    storage = body["storage"]
    assert storage["db_path"] == "system.db"
    assert storage["db_exists"] is True
    assert storage["db_size_mb"] >= 0
    assert storage["data_path"] == tmp_path.name
    assert storage["data_size_mb"] >= storage["db_size_mb"]
    assert storage["disk_free_mb"] > 0
    assert storage["disk_total_mb"] > 0
    assert 0 <= storage["disk_free_pct"] <= 100
    assert storage["min_free_mb"] == 500

    assert body["update"] == {
        "checked": False,
        "available": None,
        "current_commit": None,
        "latest_commit": None,
        "behind": 0,
        "change_count": 0,
        "checked_at": None,
        "error": None,
    }
    assert body["checks"] == {
        "engine": "ok",
        "feed": "warning",
        "last_bar": "ok",
        "database": "ok",
        "disk": "ok",
        "update": "ok",
    }
    assert str(tmp_path) not in response.text
    assert "token" not in response.text.lower()


def test_system_status_ok_with_csv_feed_and_fresh_bar(client, engine) -> None:
    engine.feed.kind = "csv"
    engine.feed.label = "CSV histórico"
    engine.status = "running"
    engine.last_tick_ts = 1766450000
    engine._last_received_wall = time.time() - 5

    response = client.get("/api/system/status")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["engine"]["status"] == "running"
    assert body["engine"]["running"] is True
    assert body["engine"]["feed_kind"] == "csv"
    assert body["engine"]["feed_label"] == "CSV histórico"
    assert body["engine"]["last_bar_ts"] == 1766450000
    assert body["engine"]["last_bar_et"] == "2025-12-22 19:33 ET"
    assert body["engine"]["stale"] is False
    assert body["checks"]["feed"] == "ok"
    assert body["checks"]["last_bar"] == "ok"
    assert body["checks"]["engine"] == "ok"


def test_system_status_warns_when_engine_paused(client, engine) -> None:
    engine.feed.kind = "live"
    engine.status = "paused"

    body = client.get("/api/system/status").json()

    assert body["status"] == "warning"
    assert body["checks"]["engine"] == "warning"
    assert body["checks"]["feed"] == "ok"


def test_system_status_warns_when_engine_stale(client, engine, monkeypatch) -> None:
    engine.feed.kind = "csv"
    engine.status = "running"
    engine.last_tick_ts = int(time.time()) - 1000
    engine._last_received_wall = time.time() - 1000

    body = client.get("/api/system/status").json()

    assert body["status"] == "warning"
    assert body["engine"]["stale"] is True
    assert body["checks"]["last_bar"] == "warning"

    monkeypatch.setenv("YED_HEALTH_STALE_SEC", "1")
    engine._last_received_wall = time.time() - 5
    body = client.get("/api/system/status").json()
    assert body["engine"]["stale"] is True


def test_system_status_uses_cached_update_without_network(client, monkeypatch) -> None:
    def fail_if_called(*args, **kwargs):
        raise AssertionError("el endpoint no debe consultar GitHub")

    monkeypatch.setattr(update, "check_for_update", fail_if_called)
    monkeypatch.setattr(
        update,
        "cached_status",
        lambda *args, **kwargs: {
            "ok": True,
            "available": True,
            "current_commit": "aaaaaaa",
            "latest_commit": "bbbbbbb",
            "behind": 2,
            "change_count": 2,
            "checked_at": 1766450000,
            "error": None,
        },
    )

    body = client.get("/api/system/status").json()

    assert body["update"] == {
        "checked": True,
        "available": True,
        "current_commit": "aaaaaaa",
        "latest_commit": "bbbbbbb",
        "behind": 2,
        "change_count": 2,
        "checked_at": 1766450000,
        "error": None,
    }
    assert body["checks"]["update"] == "warning"
    assert body["status"] == "warning"


def test_system_status_update_error_is_warning(client, monkeypatch) -> None:
    monkeypatch.setattr(
        update,
        "cached_status",
        lambda *args, **kwargs: {
            "ok": False,
            "available": False,
            "current_commit": "aaaaaaa",
            "latest_commit": None,
            "behind": 0,
            "change_count": 0,
            "checked_at": 1766450000,
            "error": "No se pudo consultar GitHub: error de red",
        },
    )

    body = client.get("/api/system/status").json()

    assert body["update"]["checked"] is True
    assert body["update"]["available"] is False
    assert body["update"]["error"] == "No se pudo consultar GitHub: error de red"
    assert body["checks"]["update"] == "warning"


def test_system_status_disk_warning_and_error(client, monkeypatch) -> None:
    monkeypatch.setattr(
        system.shutil,
        "disk_usage",
        lambda path: SimpleNamespace(free=10 * 1024 * 1024, total=1000 * 1024 * 1024, used=990 * 1024 * 1024),
    )

    body = client.get("/api/system/status").json()

    assert body["storage"]["disk_free_mb"] == 10.0
    assert body["storage"]["disk_free_pct"] == 1.0
    assert body["checks"]["disk"] == "warning"
    assert body["status"] == "warning"

    def broken_disk_usage(path):
        raise OSError("disco no disponible")

    monkeypatch.setattr(system.shutil, "disk_usage", broken_disk_usage)
    body = client.get("/api/system/status").json()
    assert body["storage"]["disk_free_mb"] is None
    assert body["storage"]["disk_total_mb"] is None
    assert body["storage"]["disk_free_pct"] is None
    assert body["checks"]["disk"] == "warning"


def test_system_status_missing_database_and_feed(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(update, "local_commit", lambda *args, **kwargs: None)
    monkeypatch.setattr(update, "cached_status", lambda *args, **kwargs: None)
    fake_engine = SimpleNamespace(
        store=SimpleNamespace(path=tmp_path / "missing.db"),
        feed=None,
        status="stopped",
        last_tick_ts=None,
        _last_received_wall=0.0,
    )

    result = system.build_status(fake_engine, now=time.time())

    assert result["app"]["commit"] is None
    assert result["engine"]["feed_kind"] == "none"
    assert result["engine"]["feed_label"] == "Sin conexión"
    assert result["storage"]["db_exists"] is False
    assert result["storage"]["db_size_mb"] == 0.0
    assert result["checks"]["database"] == "warning"
    assert result["checks"]["feed"] == "warning"
    assert result["status"] == "warning"


def test_system_status_requires_auth_when_enabled(client, monkeypatch) -> None:
    monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")

    assert client.get("/api/system/status").status_code == 401
    assert client.get("/api/system/status?token=secret-token").status_code == 200


def test_cached_status_reads_cache_without_network(monkeypatch) -> None:
    update.clear_cache()
    calls = []

    def fake_check(repo):
        calls.append(repo)
        return {
            **update._base_result(),
            "ok": True,
            "available": True,
            "change_count": 1,
            "checked_at": 123,
        }

    monkeypatch.setattr(update, "_check_repo", fake_check)

    assert update.cached_status() is None
    update.check_for_update()
    cached = update.cached_status()
    assert cached is not None
    assert cached["available"] is True
    assert cached["cached"] is True
    assert cached["checked_at"] == 123
    assert len(calls) == 1
    assert update.cached_status() is not None
    assert len(calls) == 1


def test_local_commit_reads_git_without_network(tmp_path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    calls = []

    def fake_git(args, repo_dir, timeout=10):
        calls.append(args)
        return 0, "abc1234", ""

    monkeypatch.setattr(update, "_run_git", fake_git)

    assert update.local_commit(repo) == "abc1234"
    assert calls == [["rev-parse", "--short", "HEAD"]]

    monkeypatch.setattr(update, "_run_git", lambda *args, **kwargs: (1, "", "error"))
    assert update.local_commit(repo) is None
    assert update.local_commit(tmp_path / "no-repo") is None


def test_local_commit_reads_head_file_without_git(tmp_path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    (repo / ".git" / "refs" / "heads").mkdir(parents=True)
    (repo / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (repo / ".git" / "refs" / "heads" / "main").write_text(
        "0123456789abcdef0123456789abcdef01234567\n", encoding="utf-8"
    )
    calls = []
    monkeypatch.setattr(
        update,
        "_run_git",
        lambda *args, **kwargs: calls.append(args) or (1, "", "error"),
    )

    assert update.local_commit(repo) == "0123456"
    assert calls == []


def test_local_commit_reads_detached_head(tmp_path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    (repo / ".git" / "HEAD").write_text(
        "abcdef0123456789abcdef0123456789abcdef01\n", encoding="utf-8"
    )
    monkeypatch.setattr(update, "_run_git", lambda *args, **kwargs: (1, "", "error"))

    assert update.local_commit(repo) == "abcdef0"


def test_local_commit_reads_worktree_packed_refs(tmp_path, monkeypatch) -> None:
    common = tmp_path / "common"
    (common / "refs" / "heads").mkdir(parents=True)
    (common / "packed-refs").write_text(
        "# pack-refs with: peeled fully-peeled sorted\n"
        "fedcba9876543210fedcba9876543210fedcba98 refs/heads/main\n",
        encoding="utf-8",
    )
    worktree_git = common / "worktrees" / "wt"
    worktree_git.mkdir(parents=True)
    (worktree_git / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (worktree_git / "commondir").write_text("../..\n", encoding="utf-8")
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").write_text(f"gitdir: {worktree_git}\n", encoding="utf-8")
    monkeypatch.setattr(update, "_run_git", lambda *args, **kwargs: (1, "", "error"))

    assert update.local_commit(repo) == "fedcba9"
