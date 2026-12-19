"""Chequeo read-only de las configuraciones congeladas del forward.

Uso: ``python scripts/forward_frozen_config_check.py [--root data/forward]``.

Falla con exit 1 si:

- una ventana ``kind="harness"`` tiene ``feed.forward_window=true`` en algún
  brazo (el guard forward solo pertenece a las ventanas ``kind="forward"``);
- un ``window.json`` o una configuración congelada ``config.json`` no es JSON
  válido.

No escribe archivos, no arranca procesos y no abre conexiones: el 8765 no se
consulta ni se modifica.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[1]
SCHEMA = "forward-frozen-config-check-v1"


def _resolve_root(raw: str) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = PROJECT / path
    return path.resolve()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _read_json(path: Path) -> tuple[Any, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, "archivo ausente"
    except UnicodeDecodeError as exc:
        return None, f"no es UTF-8: {exc}"
    except json.JSONDecodeError as exc:
        return None, (
            f"JSON inválido: {exc.msg} (línea {exc.lineno}, columna {exc.colno})"
        )
    except OSError as exc:
        return None, f"no se pudo leer: {exc}"


def _config_path(profile: Path, snapshot: Any) -> Path:
    """Resuelve ``config_path`` del snapshot sin permitir salir del perfil."""
    candidate = Path("config.json")
    if isinstance(snapshot, dict):
        raw = Path(str(snapshot.get("config_path") or "config.json"))
        if not raw.is_absolute() and ".." not in raw.parts:
            candidate = raw
    return profile / candidate


def _arm_profiles(window_dir: Path) -> list[tuple[str, Path]]:
    arms_root = window_dir / "arms"
    if not arms_root.is_dir():
        return []
    return [
        (profile.parent.name, profile)
        for profile in sorted(arms_root.glob("*/profile"))
        if profile.is_dir()
    ]


def _check(ok: bool, name: str, path: Path, detail: str) -> dict[str, Any]:
    return {
        "ok": bool(ok),
        "check": name,
        "path": _display(path),
        "detail": detail,
    }


def check_window(window_dir: Path) -> dict[str, Any]:
    window_id = window_dir.name
    checks: list[dict[str, Any]] = []
    window_path = window_dir / "window.json"
    payload, error = _read_json(window_path)
    if error is not None:
        checks.append(_check(False, "window_json", window_path, error))
        return {
            "window_id": window_id,
            "kind": None,
            "checks": checks,
            "configs_checked": 0,
        }
    if not isinstance(payload, dict):
        checks.append(
            _check(False, "window_json", window_path, "no es un objeto JSON")
        )
        return {
            "window_id": window_id,
            "kind": None,
            "checks": checks,
            "configs_checked": 0,
        }

    kind = str(payload.get("kind") or "")
    checks.append(
        _check(True, "window_json", window_path, f"JSON válido (kind={kind or '?'})")
    )

    configs_checked = 0
    for arm, profile in _arm_profiles(window_dir):
        snapshot_path = profile / "snapshot.json"
        snapshot = None
        if snapshot_path.is_file():
            snapshot, _ = _read_json(snapshot_path)

        config_path = _config_path(profile, snapshot)
        config, error = _read_json(config_path)
        configs_checked += 1
        if error is not None:
            checks.append(_check(False, "config_json", config_path, error))
            continue
        checks.append(_check(True, "config_json", config_path, "JSON válido"))

        if kind == "harness":
            feed = config.get("feed") if isinstance(config, dict) else None
            if not isinstance(feed, dict):
                checks.append(
                    _check(
                        False,
                        "harness_forward_window",
                        config_path,
                        "config sin bloque feed: no se puede confirmar el guard apagado",
                    )
                )
            elif "forward_window" not in feed:
                checks.append(
                    _check(
                        True,
                        "harness_forward_window",
                        config_path,
                        "feed.forward_window ausente (equivale a off)",
                    )
                )
            else:
                flag = feed["forward_window"]
                checks.append(
                    _check(
                        flag is False,
                        "harness_forward_window",
                        config_path,
                        f"feed.forward_window={flag!r} (arm={arm})",
                    )
                )

    return {
        "window_id": window_id,
        "kind": kind,
        "checks": checks,
        "configs_checked": configs_checked,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default="data/forward",
        help="Raíz de ventanas forward (por defecto data/forward).",
    )
    args = parser.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

    root = _resolve_root(args.root)
    if not root.is_dir():
        print(f"ABORTADO: no existe la raíz {root}", file=sys.stderr)
        return 2

    windows = sorted(
        path for path in root.iterdir() if path.is_dir() and (path / "window.json").is_file()
    )
    if not windows:
        print(f"ABORTADO: no hay ventanas en {root}", file=sys.stderr)
        return 2

    results = [check_window(window_dir) for window_dir in windows]
    checks = [item for result in results for item in result["checks"]]
    failures = [item for item in checks if not item["ok"]]

    for item in checks:
        print(f"[{'PASS' if item['ok'] else 'FAIL'}] {item['path']} :: {item['check']}")
        if not item["ok"]:
            print(f"       {item['detail']}")

    summary = {
        "schema": SCHEMA,
        "root": _display(root),
        "windows": len(results),
        "harness_windows": sum(1 for result in results if result["kind"] == "harness"),
        "configs_checked": sum(result["configs_checked"] for result in results),
        "checks": len(checks),
        "failures": failures,
        "ok": not failures,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
