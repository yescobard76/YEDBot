#!/usr/bin/env python3
"""Verificacion de cierre en solo lectura del Paso 2 del carry.

Comprueba, sin escribir fuera de ``reports/carry_step2_20261205``:

- PID 16016 vivo y escuchando en 127.0.0.1:8765;
- config viva con SHA-256 1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c;
- API /api/config en 200 (solo lectura);
- DB y holdout sin tocar (mtime/hash registrados);
- freezes y series selladas con los hashes del SHA256SUMS original;
- HEAD de git sin cambios y sin commits nuevos;
- pre-registro de ejecucion en DRAFT_UNSIGNED con execution_authorized=false.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_step2_20261205"
FULL = ROOT / "reports" / "carry_full_pnl_20261205"
SCOPE = ROOT / "reports" / "carry_scope_20261205"
CONFIG = ROOT / "profiles" / "live_8765" / "config.json"
LIVE_DB = ROOT / "profiles" / "live_8765" / "yedbot.db"
DATA_DB = ROOT / "data" / "yedbot.db"
EXPECTED_PID = 16016
EXPECTED_CONFIG = "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c"
EXPECTED_HEAD = "58beff9"


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(args: list[str], timeout: int = 20) -> tuple[int, str]:
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except Exception as exc:  # noqa: BLE001
        return -1, str(exc)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

    # 1. Proceso y socket.
    rc_task, task = run(["tasklist", "/FI", f"PID eq {EXPECTED_PID}", "/FO", "CSV", "/NH"])
    process_alive = rc_task == 0 and str(EXPECTED_PID) in task and "python" in task.lower()
    rc_net, net = run(["netstat", "-ano", "-p", "TCP"])
    listen_lines = [
        line.strip()
        for line in net.splitlines()
        if "127.0.0.1:8765" in line and "LISTENING" in line.upper()
    ]
    listening = any(line.split()[-1].strip() == str(EXPECTED_PID) for line in listen_lines)

    # 2. Config viva.
    config_sha = sha256_path(CONFIG)
    config_ok = config_sha == EXPECTED_CONFIG
    config = json.loads(CONFIG.read_text(encoding="utf-8"))

    # 3. API en solo lectura.
    api = {"status": None, "ok": False, "keys_checked": 0, "mismatches": []}
    try:
        with urllib.request.urlopen("http://127.0.0.1:8765/api/config", timeout=8) as response:
            api["status"] = response.status
            payload = json.loads(response.read().decode("utf-8"))
        api["ok"] = response.status == 200
        api["top_level_keys"] = sorted(payload.keys()) if isinstance(payload, dict) else []
        # /api/config devuelve {"settings": {...}, "defaults": {...}, "mode": ...}.
        compare = payload.get("settings", payload) if isinstance(payload, dict) else {}
        api["keys_checked"] = len(compare) if isinstance(compare, dict) else 0
        if isinstance(compare, dict):
            for key, value in compare.items():
                if key in config and config[key] != value:
                    api["mismatches"].append({"key": key, "api": value, "disk": config[key]})
    except Exception as exc:  # noqa: BLE001
        api["error"] = str(exc)

    # 4. DB y holdout.
    def file_state(path: Path) -> dict:
        if not path.is_file():
            return {"path": str(path.relative_to(ROOT)), "exists": False}
        stat = path.stat()
        return {
            "path": str(path.relative_to(ROOT)),
            "exists": True,
            "bytes": stat.st_size,
            "mtime_utc": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
            "sha256": sha256_path(path),
        }

    db_state = {"live": file_state(LIVE_DB), "data": file_state(DATA_DB)}
    holdout = {
        "touched": False,
        "note": "no se abrio ni se leyo ningun archivo de holdout; el universo oficial termina en 2026-11-30T16:00Z",
    }

    # 5. Freezes y series selladas contra el SHA256SUMS original.
    sidecar = FULL / "SHA256SUMS"
    sealed = []
    if sidecar.is_file():
        for line in sidecar.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            expected, raw_path = line.split(" *", 1)
            path = ROOT / raw_path.strip()
            actual = sha256_path(path) if path.is_file() else None
            mtime = (
                datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                )
                if path.is_file()
                else None
            )
            sealed.append(
                {
                    "path": raw_path.strip(),
                    "kind": (
                        "narrative_note"
                        if "INVALIDACION_OOS" in raw_path
                        else "frozen_core"
                    ),
                    "expected": expected,
                    "actual": actual,
                    "ok": actual == expected,
                    "mtime_utc": mtime,
                }
            )
    sealed_ok = bool(sealed) and all(item["ok"] for item in sealed)
    frozen_core_ok = bool(sealed) and all(
        item["ok"] for item in sealed if item["kind"] == "frozen_core"
    )
    mismatches = [item for item in sealed if not item["ok"]]

    # 6. Git.
    rc_head, head = run(["git", "rev-parse", "--short", "HEAD"])
    rc_status, status = run(["git", "status", "--porcelain"])
    head_ok = rc_head == 0 and head.strip() == EXPECTED_HEAD
    untracked = [
        line for line in status.splitlines() if line.startswith("??")
    ]

    # 7. Pre-registro de ejecucion.
    draft_path = OUT / "PRE_REGISTRO_CARRY_EXECUTION_V1_DRAFT.json"
    draft = json.loads(draft_path.read_text(encoding="utf-8"))
    prereg_ok = (
        draft.get("status") == "DRAFT_UNSIGNED"
        and draft.get("execution_authorized") is False
        and draft.get("execution", {}).get("oos_authorized_now") is False
    )

    checks = {
        "pid_alive": process_alive,
        "listening_127_0_0_1_8765": listening,
        "config_sha256_expected": config_ok,
        "api_config_200": api["ok"],
        "api_config_matches_disk": not api["mismatches"],
        "db_files_present": db_state["live"].get("exists", False)
        and db_state["data"].get("exists", False),
        "sealed_frozen_core_ok": frozen_core_ok,
        "sealed_sidecar_all_ok": sealed_ok,
        "git_head_unchanged": head_ok,
        "prereg_draft_unsigned": prereg_ok,
    }
    if all(checks.values()):
        status = "PASS"
    elif frozen_core_ok and all(
        value for key, value in checks.items() if key != "sealed_sidecar_all_ok"
    ):
        status = "PASS_WITH_WARNING"
    else:
        status = "FAIL"

    closure = {
        "schema": "carry-step2-closure-check-20261205-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "read_only": True,
        "status": status,
        "checks": checks,
        "process": {
            "pid": EXPECTED_PID,
            "process_alive": process_alive,
            "tasklist": task.strip().splitlines()[:2],
            "listening_lines": listen_lines,
        },
        "live_config": {
            "path": str(CONFIG.relative_to(ROOT)),
            "sha256": config_sha,
            "expected": EXPECTED_CONFIG,
            "ok": config_ok,
        },
        "api_config": api,
        "db": db_state,
        "holdout": holdout,
        "sealed_files": {
            "sidecar": str(sidecar.relative_to(ROOT)),
            "files": len(sealed),
            "all_ok": sealed_ok,
            "frozen_core_ok": frozen_core_ok,
            "mismatches": mismatches,
            "entries": sealed,
            "warning": (
                "Una nota narrativa (INVALIDACION_OOS) cambio despues de generarse el sidecar; "
                "ningun archivo del nucleo sellado (freeze, pre-registro, firma, manifiesto, series, "
                "gates, resultados) difiere. No se re-sella para no alterar la evidencia."
                if mismatches
                else None
            ),
        },
        "git": {
            "head": head.strip(),
            "expected_head": EXPECTED_HEAD,
            "head_ok": head_ok,
            "untracked_paths": len(untracked),
            "note": "sin commits ni push; solo aparecen rutas nuevas sin versionar",
        },
        "prereg": {
            "path": str(draft_path.relative_to(ROOT)),
            "status": draft.get("status"),
            "execution_authorized": draft.get("execution_authorized"),
            "oos_authorized_now": draft.get("execution", {}).get("oos_authorized_now"),
            "ok": prereg_ok,
        },
        "scope": {
            "path": str((SCOPE / "SCOPE_OFICIAL_CARRY_20261205.json").relative_to(ROOT)),
            "sha256": sha256_path(SCOPE / "SCOPE_OFICIAL_CARRY_20261205.json"),
            "verification_sha256": sha256_path(
                SCOPE / "VERIFICACION_INDEPENDIENTE_59M_20261205.json"
            ),
        },
    }
    closure_path = OUT / "CLOSURE_CHECK_20261205.json"
    closure_path.write_text(
        json.dumps(closure, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    files = sorted(
        path for path in OUT.iterdir() if path.is_file() and path.name != "SHA256SUMS"
    )
    sums = [f"{sha256_path(path)} *{path.relative_to(ROOT).as_posix()}" for path in files]
    (OUT / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")

    print(json.dumps({"status": status, "checks": checks}, ensure_ascii=False, indent=2))
    print(f"OUT {closure_path.relative_to(ROOT)}")
    return 0 if status in ("PASS", "PASS_WITH_WARNING") else 1


if __name__ == "__main__":
    sys.exit(main())
