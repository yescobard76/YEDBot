"""Salud del sistema para el panel: versión, motor, datos y disco (solo lectura)."""

from __future__ import annotations

import os
import platform
import shutil
import time
from pathlib import Path
from typing import Any

from . import __version__, update as update_service
from .config import BASE_DIR
from .timeutil import local_dt

STARTED_AT = time.time()

_FEED_LABELS = {
    "simulated": "Replay simulado",
    "csv": "CSV histórico",
    "live": "Datos en vivo",
    "none": "Sin conexión",
}


def _env_int(name: str, default: int) -> int:
    try:
        value = int(os.environ.get(name, "").strip())
    except ValueError:
        return default
    return value if value > 0 else default


def _display_path(path: Path) -> str:
    """Ruta relativa al proyecto cuando se puede; si no, solo el nombre."""
    try:
        return path.resolve().relative_to(BASE_DIR).as_posix() or "."
    except (OSError, ValueError):
        return path.name or "."


def _dir_size_bytes(path: Path) -> int:
    total = 0
    try:
        for root, _dirs, files in os.walk(path):
            for name in files:
                try:
                    total += (Path(root) / name).stat().st_size
                except OSError:
                    continue
    except OSError:
        return total
    return total


def _mb(size_bytes: int | float) -> float:
    return round(float(size_bytes) / (1024 * 1024), 2)


def _last_bar_et(ts: int | None) -> str | None:
    if not ts:
        return None
    return local_dt(int(ts)).strftime("%Y-%m-%d %H:%M ET")


def build_status(engine: Any, *, now: float | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    db_path = Path(engine.store.path)
    data_dir = db_path.parent
    db_exists = db_path.is_file()
    db_size = db_path.stat().st_size if db_exists else 0
    data_size = _dir_size_bytes(data_dir) if data_dir.is_dir() else 0

    min_free_mb = _env_int("YED_HEALTH_MIN_FREE_MB", 500)
    try:
        usage = shutil.disk_usage(data_dir if data_dir.exists() else data_dir.parent)
        disk_free_mb: float | None = _mb(usage.free)
        disk_total_mb: float | None = _mb(usage.total)
        disk_free_pct: float | None = round(usage.free / usage.total * 100, 1) if usage.total else 0.0
    except OSError:
        disk_free_mb = None
        disk_total_mb = None
        disk_free_pct = None

    feed = getattr(engine, "feed", None)
    feed_kind = str(getattr(feed, "kind", None) or "none")
    feed_label = _FEED_LABELS.get(feed_kind, str(getattr(feed, "label", None) or feed_kind))
    engine_status = str(getattr(engine, "status", "stopped"))
    last_bar_ts = getattr(engine, "last_tick_ts", None)
    last_wall = float(getattr(engine, "_last_received_wall", 0.0) or 0.0)
    stale_sec = _env_int("YED_HEALTH_STALE_SEC", 180)
    last_tick_age = int(now - last_wall) if last_wall else None
    stale = bool(engine_status == "running" and last_tick_age is not None and last_tick_age > stale_sec)

    cached = update_service.cached_status()
    update_available = bool(cached.get("available")) if cached else None
    update_error = cached.get("error") if cached else None
    update_info = {
        "checked": cached is not None,
        "available": update_available,
        "current_commit": cached.get("current_commit") if cached else None,
        "latest_commit": cached.get("latest_commit") if cached else None,
        "behind": int(cached.get("behind") or 0) if cached else 0,
        "change_count": int(cached.get("change_count") or 0) if cached else 0,
        "checked_at": int(cached.get("checked_at") or 0) if cached else None,
        "error": update_error,
    }

    checks = {
        "engine": "warning" if engine_status == "paused" else "ok",
        "feed": "ok" if feed_kind in ("csv", "live") else "warning",
        "last_bar": "warning" if stale else "ok",
        "database": "ok" if db_exists else "warning",
        "disk": "ok" if disk_free_mb is not None and disk_free_mb >= min_free_mb else "warning",
        "update": "warning" if (update_available or update_error) else "ok",
    }
    status = "ok" if all(value == "ok" for value in checks.values()) else "warning"

    return {
        "ok": True,
        "status": status,
        "time": int(now * 1000),
        "app": {
            "version": __version__,
            "commit": update_service.local_commit(),
            "python_version": platform.python_version(),
            "uptime_sec": max(0, int(now - STARTED_AT)),
        },
        "engine": {
            "status": engine_status,
            "running": engine_status == "running",
            "feed_kind": feed_kind,
            "feed_label": feed_label,
            "last_bar_ts": int(last_bar_ts) if last_bar_ts else None,
            "last_bar_et": _last_bar_et(last_bar_ts),
            "stale": stale,
        },
        "storage": {
            "db_path": _display_path(db_path),
            "db_exists": db_exists,
            "db_size_mb": _mb(db_size),
            "data_path": _display_path(data_dir),
            "data_size_mb": _mb(data_size),
            "disk_free_mb": disk_free_mb,
            "disk_total_mb": disk_total_mb,
            "disk_free_pct": disk_free_pct,
            "min_free_mb": min_free_mb,
        },
        "update": update_info,
        "checks": checks,
    }
