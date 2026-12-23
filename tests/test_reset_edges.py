"""Edge cases for the operational reset CLI in server/reset.py."""

from __future__ import annotations

import json
import socket
import sqlite3

import server.config as config
from server import reset as reset_cli
from server.config import Settings
from server.db import Store


def test_backup_database_copies_rows_and_skips_missing(tmp_path, monkeypatch) -> None:
    source = tmp_path / "source.db"
    conn = sqlite3.connect(source)
    conn.execute("CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("INSERT INTO kv (key, value) VALUES ('k', 'v')")
    conn.commit()
    conn.close()

    monkeypatch.setattr(reset_cli, "DB_PATH", source)
    destination = tmp_path / "backups" / "yedbot.db"
    reset_cli._backup_database(destination)

    assert destination.exists()
    copied = sqlite3.connect(destination)
    try:
        assert copied.execute("SELECT value FROM kv WHERE key = 'k'").fetchone()[0] == "v"
    finally:
        copied.close()

    monkeypatch.setattr(reset_cli, "DB_PATH", tmp_path / "missing.db")
    missing_destination = tmp_path / "backups" / "missing.db"
    reset_cli._backup_database(missing_destination)
    assert not missing_destination.exists()


def test_backup_file_copies_content_and_reports_missing(tmp_path) -> None:
    source = tmp_path / "server.log"
    source.write_text("contenido", encoding="utf-8")
    destination = tmp_path / "backup" / "server.log"

    assert reset_cli._backup_file(source, destination) is True
    assert destination.read_text(encoding="utf-8") == "contenido"

    assert reset_cli._backup_file(tmp_path / "missing.log", tmp_path / "x.log") is False


def test_server_is_running_detects_listener() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    port = sock.getsockname()[1]
    try:
        assert reset_cli._server_is_running("127.0.0.1", port) is True
    finally:
        sock.close()
    assert reset_cli._server_is_running("127.0.0.1", port) is False


def test_activate_real_csv_updates_feed_and_disables_live(monkeypatch) -> None:
    saved: list[Settings] = []
    settings = Settings()
    settings.mode = "live"
    settings.live.live_enabled = True
    settings.live.live_confirmation = "CONFIRM"
    settings.feed.provider = "simulated"
    settings.feed.loop_sessions = True
    settings.feed.start_date = "2025-01-10"

    monkeypatch.setattr(reset_cli, "load_settings", lambda: settings)
    monkeypatch.setattr(reset_cli, "save_settings", lambda value: saved.append(value))

    reset_cli._activate_real_csv("data/real/x.csv")

    assert len(saved) == 1
    updated = saved[0]
    assert updated.feed.provider == "csv"
    assert updated.feed.csv_path == "data/real/x.csv"
    assert updated.feed.series_mode == "raw"
    assert updated.feed.exclude_roll_sessions is True
    assert updated.feed.loop_sessions is False
    assert updated.feed.start_date == ""
    assert updated.mode == "paper"
    assert updated.live.live_enabled is False
    assert updated.live.live_confirmation == ""


def test_main_dry_run_reports_counts_without_deleting(tmp_path, monkeypatch, capsys) -> None:
    db_path = tmp_path / "dry.db"
    store = Store(db_path)
    try:
        store.insert_event("INFO", "test", "evento")
    finally:
        store.close()

    monkeypatch.setattr(reset_cli, "DB_PATH", db_path)
    monkeypatch.setattr(reset_cli, "_server_is_running", lambda host, port: True)

    assert reset_cli.main(["--dry-run"]) == 0
    body = json.loads(capsys.readouterr().out)
    assert body["ok"] is True
    assert body["dry_run"] is True
    assert body["counts"]["events"] == 1
    assert body["delete_backtests"] is True
    assert body["requires_confirmation"] is True
    assert body["server_running"] is True
    assert "backups" in body["archive_would_be"]
    assert db_path.exists()


def test_main_requires_yes_and_refuses_when_server_running(monkeypatch, capsys) -> None:
    assert reset_cli.main([]) == 2
    assert "añade --yes" in capsys.readouterr().out

    monkeypatch.setattr(reset_cli, "_server_is_running", lambda host, port: True)
    assert reset_cli.main(["--yes"]) == 3
    assert "servidor escuchando" in capsys.readouterr().out


def test_main_full_reset_backs_up_clears_log_and_activates_csv(tmp_path, monkeypatch, capsys) -> None:
    base = tmp_path / "base"
    profile = base / "profile"
    profile.mkdir(parents=True)
    config_path = profile / "config.json"
    config_path.write_text(Settings().model_dump_json(indent=2), encoding="utf-8")
    log_path = profile / "server.log"
    log_path.write_text("log viejo", encoding="utf-8")
    db_path = profile / "yedbot.db"
    store = Store(db_path)
    try:
        store.insert_event("INFO", "test", "evento")
    finally:
        store.close()
    csv_path = base / "data" / "real" / "x.csv"
    csv_path.parent.mkdir(parents=True)
    csv_path.write_text("timestamp,symbol\n", encoding="utf-8")

    monkeypatch.setattr(reset_cli, "BASE_DIR", base)
    monkeypatch.setattr(reset_cli, "PROFILE_DIR", profile)
    monkeypatch.setattr(reset_cli, "CONFIG_PATH", config_path)
    monkeypatch.setattr(reset_cli, "DB_PATH", db_path)
    monkeypatch.setattr(config, "CONFIG_PATH", config_path)
    monkeypatch.setattr(reset_cli, "_server_is_running", lambda host, port: False)

    assert reset_cli.main(["--yes", "--csv-path", "data/real/x.csv"]) == 0
    body = json.loads(capsys.readouterr().out)

    assert body["ok"] is True
    assert body["config_backed_up"] is True
    assert body["log_backed_up"] is True
    assert body["deleted"]["events"] == 1
    assert body["feed"] == {
        "provider": "csv",
        "csv_path": "data/real/x.csv",
        "csv_exists": True,
    }
    backup = reset_cli.Path(body["backup"])
    assert (backup / "yedbot.db").exists()
    assert (backup / "config.json").exists()
    assert (backup / "server.log").read_text(encoding="utf-8") == "log viejo"
    assert log_path.read_text(encoding="utf-8") == ""
    saved = json.loads(config_path.read_text(encoding="utf-8"))
    assert saved["feed"]["provider"] == "csv"
    assert saved["feed"]["csv_path"] == "data/real/x.csv"
    assert saved["mode"] == "paper"


def test_main_accepts_absolute_csv_path(tmp_path, monkeypatch, capsys) -> None:
    base = tmp_path / "base"
    profile = base / "profile"
    profile.mkdir(parents=True)
    config_path = profile / "config.json"
    config_path.write_text(Settings().model_dump_json(indent=2), encoding="utf-8")
    db_path = profile / "yedbot.db"
    Store(db_path).close()
    csv_path = tmp_path / "abs.csv"
    csv_path.write_text("timestamp,symbol\n", encoding="utf-8")

    monkeypatch.setattr(reset_cli, "BASE_DIR", base)
    monkeypatch.setattr(reset_cli, "PROFILE_DIR", profile)
    monkeypatch.setattr(reset_cli, "CONFIG_PATH", config_path)
    monkeypatch.setattr(reset_cli, "DB_PATH", db_path)
    monkeypatch.setattr(config, "CONFIG_PATH", config_path)
    monkeypatch.setattr(reset_cli, "_server_is_running", lambda host, port: False)

    assert reset_cli.main(["--yes", "--csv-path", str(csv_path)]) == 0
    body = json.loads(capsys.readouterr().out)
    assert body["feed"]["csv_exists"] is True
    assert body["feed"]["csv_path"] == str(csv_path)
