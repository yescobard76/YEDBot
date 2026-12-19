#!/usr/bin/env python3
"""Verificación final: test del kit, manifiesto v3, parche y proceso 8765."""

from __future__ import annotations

import hashlib
import json
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "var/bot8765_dd_study/v3_20261206"
OUT = ROOT / "logs/8765_20261206/FINAL_VERIFICATION.json"
PID = 16016


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    test = subprocess.run(
        [sys.executable, str(ROOT / "research-kit/tests/test_kit.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    output = (test.stdout or "") + (test.stderr or "")
    kit_ok = sum(1 for line in output.splitlines() if line.startswith("OK   "))
    kit_total = sum(1 for line in output.splitlines() if line.startswith(("OK   ", "FAIL ")))

    manifest_path = V3 / "SHA256SUMS_V3_20261206.txt"
    v3_ok = v3_total = 0
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        v3_total += 1
        digest, name = line.split("  ", 1)
        path = V3 / name.strip()
        if path.is_file() and sha(path) == digest:
            v3_ok += 1

    pid_alive = False
    try:
        import psutil  # type: ignore

        pid_alive = psutil.Process(PID).is_running()
    except Exception:  # noqa: BLE001
        tasklist = subprocess.run(
            ["tasklist", "/FI", f"PID eq {PID}"], capture_output=True, text=True
        )
        pid_alive = str(PID) in (tasklist.stdout or "")

    listener = False
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(2.0)
        listener = sock.connect_ex(("127.0.0.1", 8765)) == 0

    record = {
        "schema": "8765-final-verification-v1",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "kit_rc": test.returncode,
        "kit_ok": kit_ok,
        "kit_total": kit_total,
        "kit_passed": test.returncode == 0 and "TODO OK" in output,
        "v3_ok": v3_ok,
        "v3_total": v3_total,
        "v3_passed": v3_ok == v3_total and v3_total > 0,
        "patch_sha256": sha(V3 / "REVISION_CODIGO_V3_20261206.patch"),
        "manifest_sha256": sha(manifest_path),
        "config_sha256": sha(ROOT / "profiles/live_8765/config.json"),
        "pid": PID,
        "pid_alive": pid_alive,
        "listener": "127.0.0.1:8765" if listener else "sin listener",
        "listener_ok": listener,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0 if (record["kit_passed"] and record["v3_passed"] and listener and pid_alive is not False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
