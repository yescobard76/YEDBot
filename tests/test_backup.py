"""Tests de la copia de seguridad de la configuración (/api/backup)."""

from __future__ import annotations

import io
import json
import logging
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import __version__, backup, config as config_module, notify
from server.api import router as api_router
from server.backup_api import router as backup_router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine

SECRET = "123456:SECRET-BACKUP-TOKEN"
NTFY_SECRET = "tk_secret_backup_1234"


@pytest.fixture
def paths(tmp_path, monkeypatch):
    config_path = tmp_path / "data" / "config.json"
    notify_path = tmp_path / "data" / "notify.json"
    config_path.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(config_module, "CONFIG_PATH", config_path)
    monkeypatch.setattr(notify, "NOTIFY_PATH", notify_path)
    return config_path, notify_path


@pytest.fixture
def engine(tmp_path):
    store = Store(tmp_path / "backup.db")
    instance = TradingEngine(store, Settings())
    yield instance
    store.close()


@pytest.fixture
def client(engine, paths):
    app = FastAPI()
    app.include_router(api_router, prefix="/api")
    app.include_router(backup_router, prefix="/api")
    app.state.engine = engine
    with TestClient(app) as instance:
        yield instance


def settings_payload(*, initial_capital: float = 25_000.0) -> dict:
    data = Settings().model_dump(mode="json")
    data["risk"]["initial_capital"] = initial_capital
    return data


def make_zip(entries: dict[str, str | bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            data = content.encode("utf-8") if isinstance(content, str) else content
            archive.writestr(name, data)
    return buffer.getvalue()


def upload(client: TestClient, payload: bytes, filename: str = "copia.zip"):
    return client.post(
        "/api/backup/restore",
        files={"file": (filename, payload, "application/zip")},
    )


def test_download_returns_zip_with_config_notify_and_manifest(client, paths) -> None:
    config_path, notify_path = paths
    config_text = json.dumps(settings_payload(initial_capital=31_000.0), indent=2)
    config_path.write_bytes(config_text.encode("utf-8"))
    notify_text = json.dumps(
        {"provider": "telegram", "telegram_bot_token": SECRET, "telegram_chat_id": "999"},
        indent=2,
    )
    notify_path.write_bytes(notify_text.encode("utf-8"))

    response = client.get("/api/backup/download")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/zip")
    disposition = response.headers["content-disposition"]
    assert "attachment" in disposition
    assert re.search(r'yedbot-backup-\d{8}-\d{4}\.zip', disposition)

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = archive.namelist()
        assert names == ["config.json", "notify.json", "manifest.json"]
        assert archive.read("config.json").decode("utf-8") == config_text
        assert archive.read("notify.json").decode("utf-8") == notify_text
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))

    assert manifest["app_version"] == __version__
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", manifest["created_at"])
    assert manifest["files"] == ["config.json", "notify.json"]
    assert "yedbot.db" not in names
    assert not any(name.endswith(".log") for name in names)


def test_download_without_notify_file(client, paths) -> None:
    config_path, _notify_path = paths
    config_path.write_text(json.dumps(settings_payload()), encoding="utf-8")

    response = client.get("/api/backup/download")

    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        assert archive.namelist() == ["config.json", "manifest.json"]
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
    assert manifest["files"] == ["config.json"]


def test_download_uses_defaults_when_config_is_missing(client, paths) -> None:
    config_path, _notify_path = paths
    assert not config_path.exists()

    response = client.get("/api/backup/download")

    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        saved = json.loads(archive.read("config.json").decode("utf-8"))
    assert Settings.model_validate(saved) == Settings()


def test_build_backup_uses_utc_stamp(client, paths) -> None:
    config_path, _notify_path = paths
    config_path.write_text(json.dumps(settings_payload()), encoding="utf-8")

    filename, payload = backup.build_backup(now=datetime(2026, 12, 23, 7, 45, tzinfo=timezone.utc))

    assert filename == "yedbot-backup-20261223-0745.zip"
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
    assert manifest["created_at"] == "2026-12-23T07:45:00Z"


def test_restore_valid_zip_writes_files_and_creates_bak(client, paths, caplog) -> None:
    config_path, notify_path = paths
    old_config = json.dumps(settings_payload(initial_capital=25_000.0), indent=2)
    config_path.write_bytes(old_config.encode("utf-8"))
    notify_path.write_text(json.dumps({"provider": "off"}, indent=2), encoding="utf-8")
    db_path = config_path.parent / "yedbot.db"
    log_path = config_path.parent / "server.log"
    db_path.write_bytes(b"sqlite-bytes")
    log_path.write_text("log line\n", encoding="utf-8")

    new_config = settings_payload(initial_capital=42_000.0)
    new_notify = {
        "provider": "ntfy",
        "ntfy_url": "https://ntfy.sh/mi-tema",
        "ntfy_token": NTFY_SECRET,
    }
    payload = make_zip(
        {
            "config.json": json.dumps(new_config),
            "notify.json": json.dumps(new_notify),
            "manifest.json": json.dumps(
                {
                    "app_version": __version__,
                    "created_at": "2026-12-23T00:00:00Z",
                    "files": ["config.json", "notify.json"],
                }
            ),
        }
    )

    with caplog.at_level(logging.DEBUG):
        response = upload(client, payload)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is True
    assert body["files"] == ["config.json", "notify.json"]
    assert body["backup_path"].startswith("config.json.bak-")
    assert "Reinicia" in body["message"]
    assert SECRET not in response.text
    assert NTFY_SECRET not in response.text
    assert NTFY_SECRET not in caplog.text

    saved = json.loads(config_path.read_text(encoding="utf-8"))
    assert saved["risk"]["initial_capital"] == 42_000.0
    assert config_module.load_settings().risk.initial_capital == 42_000.0
    saved_notify = json.loads(notify_path.read_text(encoding="utf-8"))
    assert saved_notify["provider"] == "ntfy"
    assert saved_notify["ntfy_token"] == NTFY_SECRET

    backups = list(config_path.parent.glob("config.json.bak-*"))
    assert len(backups) == 1
    assert backups[0].read_bytes() == old_config.encode("utf-8")
    assert backups[0].name == Path(body["backup_path"]).name
    assert db_path.read_bytes() == b"sqlite-bytes"
    assert log_path.read_text(encoding="utf-8") == "log line\n"


def test_restore_without_notify_keeps_existing_notify(client, paths) -> None:
    config_path, notify_path = paths
    config_path.write_text(json.dumps(settings_payload()), encoding="utf-8")
    old_notify = json.dumps({"provider": "off"}, indent=2)
    notify_path.write_bytes(old_notify.encode("utf-8"))

    payload = make_zip({"config.json": json.dumps(settings_payload(initial_capital=30_000.0))})
    response = upload(client, payload)

    assert response.status_code == 200, response.text
    assert response.json()["files"] == ["config.json"]
    assert notify_path.read_bytes() == old_notify.encode("utf-8")
    saved = json.loads(config_path.read_text(encoding="utf-8"))
    assert saved["risk"]["initial_capital"] == 30_000.0


def test_restore_creates_unique_bak_for_same_timestamp(client, paths) -> None:
    config_path, _notify_path = paths
    config_path.write_text(json.dumps(settings_payload(initial_capital=21_000.0)), encoding="utf-8")
    payload = make_zip({"config.json": json.dumps(settings_payload(initial_capital=22_000.0))})
    stamp = datetime(2026, 12, 23, 8, 0, 0, tzinfo=timezone.utc)

    first = backup.restore_backup(payload, now=stamp)
    second = backup.restore_backup(payload, now=stamp)

    assert first["backup_path"] == "config.json.bak-20261223-080000"
    assert second["backup_path"] == "config.json.bak-20261223-080000-1"
    assert (config_path.parent / "config.json.bak-20261223-080000").is_file()
    assert (config_path.parent / "config.json.bak-20261223-080000-1").is_file()


def test_restore_invalid_zip_returns_400(client, paths) -> None:
    config_path, _notify_path = paths
    old_config = json.dumps(settings_payload())
    config_path.write_bytes(old_config.encode("utf-8"))

    response = upload(client, b"esto no es un zip")

    assert response.status_code == 400
    assert "ZIP" in response.json()["detail"]
    assert config_path.read_bytes() == old_config.encode("utf-8")
    assert not list(config_path.parent.glob("config.json.bak-*"))

    empty = upload(client, b"")
    assert empty.status_code == 400
    assert "vacío" in empty.json()["detail"]


def test_restore_bad_config_returns_400(client, paths) -> None:
    config_path, _notify_path = paths
    old_config = json.dumps(settings_payload())
    config_path.write_bytes(old_config.encode("utf-8"))

    broken_json = upload(client, make_zip({"config.json": "{no es json"}))
    assert broken_json.status_code == 400
    assert "config.json" in broken_json.json()["detail"]
    assert "JSON" in broken_json.json()["detail"]

    not_object = upload(client, make_zip({"config.json": "[]"}))
    assert not_object.status_code == 400
    assert "objeto JSON" in not_object.json()["detail"]

    invalid_settings = upload(
        client,
        make_zip({"config.json": json.dumps({"risk": {"initial_capital": -5}})}),
    )
    assert invalid_settings.status_code == 400
    detail = invalid_settings.json()["detail"]
    assert "config.json no es válido" in detail
    assert "risk.initial_capital" in detail

    missing_config = upload(client, make_zip({"manifest.json": "{}"}))
    assert missing_config.status_code == 400
    assert "no contiene config.json" in missing_config.json()["detail"]

    assert config_path.read_bytes() == old_config.encode("utf-8")
    assert not list(config_path.parent.glob("config.json.bak-*"))


def test_restore_bad_notify_and_manifest_return_400(client, paths) -> None:
    config_path, notify_path = paths
    old_config = json.dumps(settings_payload())
    config_path.write_bytes(old_config.encode("utf-8"))

    bad_notify = upload(
        client,
        make_zip(
            {
                "config.json": json.dumps(settings_payload()),
                "notify.json": "{roto",
            }
        ),
    )
    assert bad_notify.status_code == 400
    assert "notify.json" in bad_notify.json()["detail"]

    bad_provider = upload(
        client,
        make_zip(
            {
                "config.json": json.dumps(settings_payload()),
                "notify.json": json.dumps({"provider": "sms", "telegram_bot_token": SECRET}),
            }
        ),
    )
    assert bad_provider.status_code == 400
    detail = bad_provider.json()["detail"]
    assert "notify.json no es válido" in detail
    assert SECRET not in detail

    bad_manifest = upload(
        client,
        make_zip(
            {
                "config.json": json.dumps(settings_payload()),
                "manifest.json": "no-json",
            }
        ),
    )
    assert bad_manifest.status_code == 400
    assert "manifest.json" in bad_manifest.json()["detail"]

    assert config_path.read_bytes() == old_config.encode("utf-8")
    assert not notify_path.exists()
    assert not list(config_path.parent.glob("config.json.bak-*"))


def test_restore_rejects_path_traversal_and_unknown_entries(client, paths, tmp_path) -> None:
    config_path, _notify_path = paths
    old_config = json.dumps(settings_payload())
    config_path.write_bytes(old_config.encode("utf-8"))

    traversal = upload(
        client,
        make_zip(
            {
                "config.json": json.dumps(settings_payload()),
                "../evil.json": "{}",
            }
        ),
    )
    assert traversal.status_code == 400
    assert "rutas no permitidas" in traversal.json()["detail"]
    assert not (tmp_path / "evil.json").exists()
    assert not (config_path.parent.parent / "evil.json").exists()

    nested = upload(
        client,
        make_zip(
            {
                "config.json": json.dumps(settings_payload()),
                "sub/evil.txt": "x",
            }
        ),
    )
    assert nested.status_code == 400
    assert "rutas no permitidas" in nested.json()["detail"]

    unknown = upload(
        client,
        make_zip(
            {
                "config.json": json.dumps(settings_payload()),
                "evil.txt": "x",
            }
        ),
    )
    assert unknown.status_code == 400
    assert "no permitido" in unknown.json()["detail"]

    folder = upload(client, make_zip({"config.json/": ""}))
    assert folder.status_code == 400
    assert "carpetas no permitidas" in folder.json()["detail"]

    assert config_path.read_bytes() == old_config.encode("utf-8")
    assert not list(config_path.parent.glob("config.json.bak-*"))


def test_restore_rejects_oversized_entries_and_upload(client, paths) -> None:
    config_path, _notify_path = paths
    old_config = json.dumps(settings_payload())
    config_path.write_bytes(old_config.encode("utf-8"))

    huge_entry = b"x" * (backup.MAX_ENTRY_BYTES["config.json"] + 1)
    response = upload(client, make_zip({"config.json": huge_entry}))
    assert response.status_code == 400
    assert "demasiado grande" in response.json()["detail"]

    huge_upload = upload(client, b"x" * (backup.MAX_UPLOAD_BYTES + 1))
    assert huge_upload.status_code == 400
    assert "demasiado grande" in huge_upload.json()["detail"]

    assert config_path.read_bytes() == old_config.encode("utf-8")
    assert not list(config_path.parent.glob("config.json.bak-*"))


def test_restore_requires_auth_when_enabled(client, paths, monkeypatch) -> None:
    config_path, _notify_path = paths
    config_path.write_text(json.dumps(settings_payload()), encoding="utf-8")
    monkeypatch.setenv("YED_AUTH_TOKEN", "secret-token")

    assert client.get("/api/backup/download").status_code == 401
    payload = make_zip({"config.json": json.dumps(settings_payload())})
    assert upload(client, payload).status_code == 401

    ok = client.get(
        "/api/backup/download",
        headers={"Authorization": "Bearer secret-token"},
    )
    assert ok.status_code == 200
    restored = client.post(
        "/api/backup/restore",
        files={"file": ("copia.zip", payload, "application/zip")},
        headers={"Authorization": "Bearer secret-token"},
    )
    assert restored.status_code == 200
