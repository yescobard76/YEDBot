"""Copia de seguridad de la configuración: descargar y restaurar un ZIP.

La copia incluye ``config.json``, ``notify.json`` (si existe) y un
``manifest.json`` con la versión de la app, la fecha UTC y la lista de
archivos. No incluye la base de datos ni los registros.

Al restaurar se valida todo antes de escribir nada: solo se aceptan las
entradas esperadas, sin rutas ni tamaños peligrosos, y ``config.json`` debe
pasar la validación de :class:`server.config.Settings`. La configuración
actual se guarda como ``config.json.bak-<fecha>`` antes de reemplazarla.
"""

from __future__ import annotations

import io
import json
import os
import tempfile
import zipfile
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from . import __version__, config as config_module, notify as notify_module
from .config import BASE_DIR, Settings

BACKUP_PREFIX = "yedbot-backup-"
ALLOWED_ENTRIES = ("config.json", "notify.json", "manifest.json")
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_ENTRY_BYTES = {
    "config.json": 512 * 1024,
    "notify.json": 128 * 1024,
    "manifest.json": 128 * 1024,
}
MAX_TOTAL_UNCOMPRESSED = sum(MAX_ENTRY_BYTES.values())


class BackupError(ValueError):
    """Error de validación con un mensaje claro en español."""


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(BASE_DIR).as_posix() or path.name
    except (OSError, ValueError):
        return path.name or "."


def _utc_now(now: datetime | None = None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


def _atomic_write(path: Path, text: str, *, mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".backup-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        if mode is not None and os.name != "nt":
            try:
                os.chmod(tmp, mode)
            except OSError:
                pass
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def build_backup(now: datetime | None = None) -> tuple[str, bytes]:
    """Devuelve ``(nombre, zip)`` con la configuración actual."""
    stamp = _utc_now(now)
    config_path = config_module.CONFIG_PATH
    if config_path.is_file():
        config_bytes = config_path.read_bytes()
    else:
        config_bytes = Settings().model_dump_json(indent=2).encode("utf-8")

    files = ["config.json"]
    notify_bytes: bytes | None = None
    notify_path = notify_module.NOTIFY_PATH
    if notify_path.is_file():
        notify_bytes = notify_path.read_bytes()
        files.append("notify.json")

    manifest = {
        "app_version": __version__,
        "created_at": stamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": files,
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("config.json", config_bytes)
        if notify_bytes is not None:
            archive.writestr("notify.json", notify_bytes)
        archive.writestr(
            "manifest.json",
            json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8"),
        )
    filename = f"{BACKUP_PREFIX}{stamp.strftime('%Y%m%d-%H%M')}.zip"
    return filename, buffer.getvalue()


def _validation_message(exc: ValidationError) -> str:
    errors = exc.errors()
    if not errors:
        return "datos inválidos"
    first = errors[0]
    loc = ".".join(str(part) for part in first.get("loc", ()) if part != "__root__")
    msg = str(first.get("msg", "valor inválido"))
    return f"{loc}: {msg}" if loc else msg


def _parse_json(name: str, payload: bytes) -> dict[str, Any]:
    try:
        raw = json.loads(payload.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise BackupError(f"{name} no está en UTF-8 válido.") from exc
    except json.JSONDecodeError as exc:
        raise BackupError(
            f"{name} no es un JSON válido (línea {exc.lineno}, columna {exc.colno})."
        ) from exc
    if not isinstance(raw, dict):
        raise BackupError(f"{name} debe ser un objeto JSON.")
    return raw


def _read_entry(archive: zipfile.ZipFile, info: zipfile.ZipInfo, limit: int) -> bytes:
    try:
        with archive.open(info) as handle:
            data = handle.read(limit + 1)
    except NotImplementedError as exc:
        raise BackupError("El ZIP usa una compresión no soportada.") from exc
    except (zipfile.BadZipFile, OSError, RuntimeError, zlib.error) as exc:
        raise BackupError("No se pudo leer el contenido del ZIP.") from exc
    if len(data) > limit:
        raise BackupError(f"{info.filename} es demasiado grande.")
    return data


def _read_entries(data: bytes) -> dict[str, bytes]:
    if not data:
        raise BackupError("El archivo está vacío.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise BackupError("El archivo es demasiado grande (máximo 2 MB).")
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise BackupError("El archivo no es un ZIP válido.")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, OSError) as exc:
        raise BackupError("El archivo no es un ZIP válido.") from exc

    entries: dict[str, bytes] = {}
    with archive:
        infos = archive.infolist()
        if not infos:
            raise BackupError("El ZIP está vacío.")
        total = 0
        for info in infos:
            name = info.filename
            if info.is_dir():
                raise BackupError("El ZIP contiene carpetas no permitidas.")
            if name not in ALLOWED_ENTRIES:
                if ".." in name or name.startswith(("/", "\\")) or any(sep in name for sep in ("/", "\\", ":")):
                    raise BackupError("El ZIP contiene rutas no permitidas.")
                raise BackupError(f"El ZIP contiene un archivo no permitido: {name}.")
            if info.flag_bits & 0x1:
                raise BackupError("El ZIP está protegido con contraseña y no se puede leer.")
            if name in entries:
                raise BackupError(f"El ZIP tiene {name} repetido.")
            limit = MAX_ENTRY_BYTES[name]
            if info.file_size > limit:
                raise BackupError(f"{name} es demasiado grande.")
            total += info.file_size
            if total > MAX_TOTAL_UNCOMPRESSED:
                raise BackupError("El contenido del ZIP es demasiado grande.")
            entries[name] = _read_entry(archive, info, limit)
    return entries


def _next_backup_path(config_path: Path, stamp: str) -> Path:
    candidate = config_path.with_name(f"{config_path.name}.bak-{stamp}")
    counter = 1
    while candidate.exists():
        candidate = config_path.with_name(f"{config_path.name}.bak-{stamp}-{counter}")
        counter += 1
    return candidate


def restore_backup(data: bytes, now: datetime | None = None) -> dict[str, Any]:
    """Valida el ZIP y escribe ``config.json`` y ``notify.json``."""
    entries = _read_entries(data)
    if "config.json" not in entries:
        raise BackupError("El ZIP no contiene config.json.")

    config_raw = _parse_json("config.json", entries["config.json"])
    try:
        settings = Settings.model_validate(config_raw)
    except ValidationError as exc:
        raise BackupError(f"config.json no es válido: {_validation_message(exc)}") from exc

    notify_text: str | None = None
    if "notify.json" in entries:
        notify_raw = _parse_json("notify.json", entries["notify.json"])
        try:
            notify_config = notify_module.NotifyConfig.model_validate(notify_raw)
        except ValidationError as exc:
            raise BackupError(f"notify.json no es válido: {_validation_message(exc)}") from exc
        notify_text = notify_config.model_dump_json(indent=2)

    if "manifest.json" in entries:
        _parse_json("manifest.json", entries["manifest.json"])

    stamp = _utc_now(now)
    config_path = config_module.CONFIG_PATH
    backup_path: Path | None = None
    if config_path.is_file():
        backup_path = _next_backup_path(config_path, stamp.strftime("%Y%m%d-%H%M%S"))
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        backup_path.write_bytes(config_path.read_bytes())

    _atomic_write(config_path, settings.model_dump_json(indent=2))
    restored = ["config.json"]
    if notify_text is not None:
        _atomic_write(notify_module.NOTIFY_PATH, notify_text, mode=0o600)
        restored.append("notify.json")

    return {
        "ok": True,
        "message": "Copia restaurada. Reinicia la app para aplicar los cambios.",
        "files": restored,
        "backup_path": _display_path(backup_path) if backup_path is not None else None,
    }
