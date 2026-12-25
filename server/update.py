"""Actualización segura de YEDTradingBot desde GitHub.

Compara la copia local con ``origin/main`` usando git, cachea el resultado
para no golpear la red en cada consulta y solo aplica ``git pull --ff-only``
cuando el motor está detenido y no hay posiciones abiertas.

Uso por consola::

    python -m server.update --check
    python -m server.update --apply
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable

from .config import BASE_DIR, DB_PATH

CACHE_TTL_SEC = 600
FETCH_TIMEOUT_SEC = 20
LOCAL_TIMEOUT_SEC = 10
PULL_TIMEOUT_SEC = 60
MAX_CHANGES = 30
REMOTE = "origin"
BRANCH = "main"
DETACHED = "HEAD"
# La app guarda la configuración del usuario en este archivo versionado.
# Un cambio ahí no debe bloquear la actualización; git igual protege si
# upstream también lo modifica (el pull --ff-only falla sin pisar nada).
IGNORED_DIRTY_PATHS = {"data/config.json"}

_cache_lock = threading.Lock()
_check_lock = threading.Lock()
_apply_lock = threading.Lock()
_cache: dict[str, tuple[float, dict[str, Any]]] = {}

_CREDENTIALS_RE = re.compile(r"://[^/@\s]+@")


def _sanitize(text: str) -> str:
    return _CREDENTIALS_RE.sub("://***@", text)


def _first_line(text: str, limit: int = 240) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    if not lines:
        return ""
    return _sanitize(lines[-1])[:limit]


def _to_int(text: str) -> int:
    try:
        return max(0, int((text or "").strip()))
    except ValueError:
        return 0


_C_ESCAPES = {
    "a": "\a",
    "b": "\b",
    "t": "\t",
    "n": "\n",
    "v": "\v",
    "f": "\f",
    "r": "\r",
    '"': '"',
    "\\": "\\",
}


def _unquote_git_path(text: str) -> str:
    """Desescapa una ruta entre comillas del formato porcelain de git."""
    if len(text) < 2 or not (text.startswith('"') and text.endswith('"')):
        return text
    body = text[1:-1]
    out = bytearray()
    index = 0
    while index < len(body):
        char = body[index]
        if char != "\\":
            out.extend(char.encode("utf-8"))
            index += 1
            continue
        index += 1
        if index >= len(body):
            out.append(ord("\\"))
            break
        escape = body[index]
        if escape in _C_ESCAPES:
            out.extend(_C_ESCAPES[escape].encode("utf-8"))
            index += 1
        elif escape in "01234567":
            digits = body[index:index + 3]
            if len(digits) == 3 and all(d in "01234567" for d in digits):
                out.append(int(digits, 8) & 0xFF)
                index += 3
            else:
                out.extend(escape.encode("utf-8"))
                index += 1
        else:
            out.extend(escape.encode("utf-8"))
            index += 1
    return out.decode("utf-8", errors="replace")


def _read_status_path(text: str, start: int) -> tuple[str, int]:
    if start < len(text) and text[start] == '"':
        index = start + 1
        while index < len(text):
            if text[index] == "\\":
                index += 2
                continue
            if text[index] == '"':
                return _unquote_git_path(text[start:index + 1]), index + 1
            index += 1
        return _unquote_git_path(text[start:]), len(text)
    end = text.find(" -> ", start)
    if end == -1:
        return text[start:].strip(), len(text)
    return text[start:end].strip(), end


def _dirty_files(status_out: str) -> list[str]:
    dirty: list[str] = []
    for line in (status_out or "").splitlines():
        if len(line) < 4:
            continue
        rest = line[3:]
        paths: list[str] = []
        position = 0
        while position < len(rest):
            path, position = _read_status_path(rest, position)
            if path:
                paths.append(path)
            if rest.startswith(" -> ", position):
                position += 4
                continue
            break
        for path in paths:
            if path in IGNORED_DIRTY_PATHS:
                continue
            dirty.append(path)
    return dirty


def _git_env() -> dict[str, str]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "Never"
    ssh_cmd = env.get("GIT_SSH_COMMAND") or "ssh"
    if "BatchMode" not in ssh_cmd:
        env["GIT_SSH_COMMAND"] = f"{ssh_cmd} -o BatchMode=yes -o ConnectTimeout=15"
    return env


def _run_git(args: list[str], repo_dir: Path, timeout: float = LOCAL_TIMEOUT_SEC) -> tuple[int, str, str]:
    """Ejecuta git sin ventana ni preguntas interactivas."""
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=_git_env(),
            creationflags=creationflags,
        )
    except FileNotFoundError:
        return 127, "", "git no está instalado o no está en el PATH"
    except subprocess.TimeoutExpired:
        return 124, "", f"git {' '.join(args)} tardó demasiado"
    except OSError as exc:
        return 1, "", str(exc)
    return proc.returncode, proc.stdout.rstrip("\r\n"), proc.stderr.strip()


def _base_result() -> dict[str, Any]:
    return {
        "ok": False,
        "available": False,
        "current_commit": None,
        "current_commit_full": None,
        "latest_commit": None,
        "latest_commit_full": None,
        "behind": 0,
        "ahead": 0,
        "changes": [],
        "change_count": 0,
        "branch": None,
        "dirty": False,
        "can_apply": False,
        "reason": None,
        "checked_at": int(time.time()),
        "cached": False,
        "error": None,
    }


def _apply_reason(result: dict[str, Any]) -> str | None:
    if result.get("error"):
        return "No se pudo consultar GitHub. Revisa la conexión e inténtalo de nuevo."
    if not result.get("available"):
        return None
    if result.get("branch") not in (BRANCH, DETACHED):
        return f"El repositorio no está en la rama {BRANCH}."
    if result.get("dirty"):
        return "Hay cambios locales sin guardar en el código. Guárdalos o descártalos antes de actualizar."
    if result.get("ahead", 0) > 0:
        return "Hay commits locales que no están en GitHub. Súbelos antes de actualizar."
    return None


def _check_repo(repo: Path) -> dict[str, Any]:
    result = _base_result()
    if not (repo / ".git").exists():
        result["error"] = "Esta copia no es un repositorio git."
        result["reason"] = result["error"]
        return result

    code, out, err = _run_git(["rev-parse", "--is-inside-work-tree"], repo)
    if code != 0 or out != "true":
        result["error"] = "Esta copia no es un repositorio git."
        result["reason"] = result["error"]
        return result

    code, head, err = _run_git(["rev-parse", "HEAD"], repo)
    if code != 0 or not head:
        result["error"] = _first_line(err) or "No se pudo leer el commit actual."
        result["reason"] = result["error"]
        return result
    result["current_commit_full"] = head
    result["current_commit"] = head[:7]

    code, branch, _ = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], repo)
    result["branch"] = branch if code == 0 and branch else None

    code, status_out, _ = _run_git(["status", "--porcelain", "--untracked-files=no"], repo)
    result["dirty"] = code == 0 and bool(_dirty_files(status_out))

    fetch_code, _, fetch_err = _run_git(["fetch", "--quiet", REMOTE, BRANCH], repo, timeout=FETCH_TIMEOUT_SEC)
    if fetch_code != 0:
        result["error"] = f"No se pudo consultar GitHub: {_first_line(fetch_err) or 'error de red'}"

    code, latest, _ = _run_git(["rev-parse", f"{REMOTE}/{BRANCH}"], repo)
    if code != 0 or not latest:
        if not result["error"]:
            result["error"] = f"No se encontró la rama {REMOTE}/{BRANCH}."
        result["reason"] = result["error"]
        return result
    result["latest_commit_full"] = latest
    result["latest_commit"] = latest[:7]

    code, behind_out, _ = _run_git(["rev-list", "--count", f"HEAD..{REMOTE}/{BRANCH}"], repo)
    behind = _to_int(behind_out) if code == 0 else 0
    code, ahead_out, _ = _run_git(["rev-list", "--count", f"{REMOTE}/{BRANCH}..HEAD"], repo)
    ahead = _to_int(ahead_out) if code == 0 else 0
    result["behind"] = behind
    result["ahead"] = ahead
    result["available"] = behind > 0
    result["change_count"] = behind

    if behind > 0:
        code, log_out, _ = _run_git(
            ["log", f"--max-count={MAX_CHANGES}", "--format=%s", f"HEAD..{REMOTE}/{BRANCH}"],
            repo,
        )
        result["changes"] = [line.strip() for line in log_out.splitlines() if line.strip()] if code == 0 else []

    result["ok"] = result["error"] is None
    result["reason"] = _apply_reason(result)
    result["can_apply"] = bool(result["available"] and result["reason"] is None)
    return result


def clear_cache(repo_dir: Path | str | None = None) -> None:
    with _cache_lock:
        if repo_dir is None:
            _cache.clear()
        else:
            _cache.pop(str(Path(repo_dir).resolve()), None)


def check_for_update(
    repo_dir: Path | str | None = None,
    *,
    force: bool = False,
    ttl: float | None = None,
) -> dict[str, Any]:
    """Consulta si hay commits nuevos en origin/main (con caché de 10 minutos)."""
    repo = Path(repo_dir or BASE_DIR).resolve()
    ttl = CACHE_TTL_SEC if ttl is None else ttl
    key = str(repo)

    if not force:
        with _cache_lock:
            cached = _cache.get(key)
            if cached and time.time() - cached[0] < ttl:
                result = dict(cached[1])
                result["cached"] = True
                return result

    with _check_lock:
        if not force:
            with _cache_lock:
                cached = _cache.get(key)
                if cached and time.time() - cached[0] < ttl:
                    result = dict(cached[1])
                    result["cached"] = True
                    return result
        result = _check_repo(repo)
        with _cache_lock:
            _cache[key] = (time.time(), dict(result))
        return result


def cached_status(repo_dir: Path | str | None = None) -> dict[str, Any] | None:
    """Último resultado de ``check_for_update`` guardado en caché, sin tocar la red."""
    repo = Path(repo_dir or BASE_DIR).resolve()
    with _cache_lock:
        cached = _cache.get(str(repo))
        if not cached:
            return None
        result = dict(cached[1])
    result["cached"] = True
    return result


def _read_head_commit(repo: Path) -> str | None:
    """Lee el commit de HEAD sin lanzar git; ``None`` si no puede resolverlo."""
    git_path = repo / ".git"
    if git_path.is_dir():
        git_dir = git_path
    elif git_path.is_file():
        try:
            pointer = git_path.read_text(encoding="utf-8").strip()
        except OSError:
            return None
        if not pointer.startswith("gitdir:"):
            return None
        raw = pointer[len("gitdir:"):].strip()
        if not raw:
            return None
        git_dir = Path(raw)
        if not git_dir.is_absolute():
            git_dir = (repo / git_dir).resolve()
    else:
        return None
    try:
        head = (git_dir / "HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if head.startswith("ref:"):
        ref = head[len("ref:"):].strip()
        if not ref.startswith("refs/"):
            return None
        common = git_dir
        try:
            commondir = (git_dir / "commondir").read_text(encoding="utf-8").strip()
        except OSError:
            commondir = ""
        if commondir:
            common = (git_dir / commondir).resolve()
        sha = ""
        for base in (git_dir, common):
            try:
                sha = (base / ref).read_text(encoding="utf-8").strip()
            except OSError:
                continue
            if sha:
                break
        if not sha:
            try:
                lines = (common / "packed-refs").read_text(encoding="utf-8").splitlines()
            except OSError:
                lines = []
            for line in lines:
                if not line or line.startswith(("#", "^")):
                    continue
                parts = line.split()
                if len(parts) == 2 and parts[1] == ref:
                    sha = parts[0]
                    break
    else:
        sha = head
    if len(sha) < 7 or any(char not in "0123456789abcdefABCDEF" for char in sha):
        return None
    return sha[:7]


def local_commit(repo_dir: Path | str | None = None) -> str | None:
    """Commit local (corto) sin consultar GitHub."""
    repo = Path(repo_dir or BASE_DIR).resolve()
    if not (repo / ".git").exists():
        return None
    direct = _read_head_commit(repo)
    if direct is not None:
        return direct
    code, out, _ = _run_git(["rev-parse", "--short", "HEAD"], repo)
    if code != 0:
        return None
    return out.strip() or None


def engine_blocker(engine: Any) -> str | None:
    """Motivo por el que no se puede actualizar con el motor en este estado."""
    status = getattr(engine, "status", "stopped")
    if status in ("running", "paused"):
        return "El motor está activo. Detén el motor antes de actualizar."
    execution = getattr(engine, "execution", None)
    if execution is not None and getattr(execution, "position", None) is not None:
        return "Hay una posición abierta. Ciérrala antes de actualizar."
    if execution is not None and getattr(execution, "pending_entry", None) is not None:
        return "Hay una entrada pendiente. Espera o cancélala antes de actualizar."
    return None


def _fail(message: str, *, blocked: bool = False) -> dict[str, Any]:
    return {"ok": False, "updated": False, "message": message, "blocked": blocked}


def _detached_blocker(repo: Path) -> str | None:
    code, _, err = _run_git(["fetch", "--quiet", REMOTE, BRANCH], repo, timeout=FETCH_TIMEOUT_SEC)
    if code != 0:
        return f"No se pudo consultar GitHub: {_first_line(err) or 'error de red'}"
    code, ahead_out, err = _run_git(["rev-list", "--count", f"{REMOTE}/{BRANCH}..HEAD"], repo)
    if code != 0:
        return _first_line(err) or f"No se pudo comparar con {REMOTE}/{BRANCH}."
    if _to_int(ahead_out) > 0:
        return "Hay commits locales que no están en GitHub. Súbelos antes de actualizar."
    return None


def apply_update(
    repo_dir: Path | str | None = None,
    *,
    guard: Callable[[], str | None] | None = None,
) -> dict[str, Any]:
    """Aplica la actualización con git pull --ff-only si es seguro."""
    repo = Path(repo_dir or BASE_DIR).resolve()
    if not _apply_lock.acquire(blocking=False):
        return _fail("Ya hay una actualización en curso.")

    try:
        if guard is not None:
            blocker = guard()
            if blocker:
                return _fail(blocker, blocked=True)

        if not (repo / ".git").exists():
            return _fail("Esta copia no es un repositorio git.")

        code, branch, err = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], repo)
        if code != 0:
            return _fail(_first_line(err) or "No se pudo leer la rama actual.")
        if branch != BRANCH and branch != DETACHED:
            return _fail(f"El repositorio no está en la rama {BRANCH} (rama actual: {branch or 'desconocida'}).")

        code, dirty_out, _ = _run_git(["status", "--porcelain", "--untracked-files=no"], repo)
        if code == 0 and _dirty_files(dirty_out):
            return _fail("Hay cambios locales sin guardar en el código. Guárdalos o descártalos antes de actualizar.")

        if branch == DETACHED:
            blocker = _detached_blocker(repo)
            if blocker:
                return _fail(blocker)

        code, before, err = _run_git(["rev-parse", "HEAD"], repo)
        if code != 0 or not before:
            return _fail(_first_line(err) or "No se pudo leer el commit actual.")

        code, out, err = _run_git(["pull", "--ff-only", REMOTE, BRANCH], repo, timeout=PULL_TIMEOUT_SEC)
        if code != 0:
            detail = _first_line(err) or _first_line(out) or "git pull falló"
            return _fail(f"No se pudo aplicar la actualización: {detail}")

        code, after, _ = _run_git(["rev-parse", "HEAD"], repo)
        after = after if code == 0 and after else before
        clear_cache(repo)
        if after == before:
            return {
                "ok": True,
                "updated": False,
                "previous_commit": before[:7],
                "current_commit": after[:7],
                "current_commit_full": after,
                "changes": [],
                "change_count": 0,
                "message": "Ya tienes la última versión.",
            }

        code, log_out, _ = _run_git(["log", "--format=%s", f"{before}..{after}"], repo)
        changes = [line.strip() for line in log_out.splitlines() if line.strip()] if code == 0 else []
        return {
            "ok": True,
            "updated": True,
            "previous_commit": before[:7],
            "current_commit": after[:7],
            "current_commit_full": after,
            "changes": changes,
            "change_count": len(changes),
            "message": "Actualización aplicada. Reinicia la app para usar la nueva versión.",
        }
    finally:
        _apply_lock.release()


def _local_port() -> int:
    try:
        return int(os.environ.get("YED_PORT", "8765"))
    except ValueError:
        return 8765


def _fetch_local_snapshot(timeout: float = 1.5) -> dict[str, Any] | None:
    url = f"http://127.0.0.1:{_local_port()}/api/status"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def _persisted_position(db_path: Path | str | None = None) -> bool:
    path = Path(db_path or DB_PATH)
    if not path.is_file():
        return False
    try:
        conn = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=1)
        try:
            row = conn.execute("SELECT value FROM kv WHERE key = ?", ("engine_state",)).fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        return False
    if not row or not row[0]:
        return False
    try:
        state = json.loads(row[0])
    except (TypeError, ValueError):
        return False
    return bool(isinstance(state, dict) and state.get("position"))


def cli_guard() -> str | None:
    """Comprueba el servidor local y la base antes de actualizar por consola."""
    snapshot = _fetch_local_snapshot()
    if snapshot is not None:
        if snapshot.get("status") in ("running", "paused"):
            return "El motor está activo. Detén el motor antes de actualizar."
        if snapshot.get("position"):
            return "Hay una posición abierta. Ciérrala antes de actualizar."
        return None
    if _persisted_position():
        return "Hay una posición abierta guardada. Ciérrala antes de actualizar."
    return None


def format_status(result: dict[str, Any]) -> str:
    lines: list[str] = []
    if result.get("error"):
        lines.append(f"Error: {result['error']}")
    if not result.get("available"):
        if result.get("ok"):
            lines.append(f"YEDTradingBot está al día ({result.get('current_commit') or '?'}).")
        return "\n".join(lines)
    count = int(result.get("change_count") or 0)
    noun = "cambio" if count == 1 else "cambios"
    lines.append(
        f"Hay una actualización disponible: {count} {noun} "
        f"({result.get('current_commit')} → {result.get('latest_commit')})."
    )
    lines.extend(f"  - {subject}" for subject in result.get("changes") or [])
    if result.get("reason"):
        lines.append(f"No se puede aplicar ahora: {result['reason']}")
    else:
        lines.append("Aplícala con: python -m server.update --apply")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass
    parser = argparse.ArgumentParser(
        prog="python -m server.update",
        description="Consulta o aplica actualizaciones de YEDTradingBot desde GitHub.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="Solo consulta si hay una versión nueva (por defecto).")
    group.add_argument("--apply", action="store_true", help="Aplica la actualización con git pull --ff-only.")
    parser.add_argument("--json", action="store_true", help="Muestra el resultado en JSON.")
    parser.add_argument("--refresh", action="store_true", help="Ignora la caché de 10 minutos.")
    args = parser.parse_args(argv)

    if args.apply:
        result = apply_update(guard=cli_guard)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(result.get("message") or ("Actualización aplicada." if result.get("ok") else "No se pudo actualizar."))
        return 0 if result.get("ok") else 1

    result = check_for_update(force=args.refresh)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_status(result))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
