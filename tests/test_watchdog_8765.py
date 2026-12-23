"""Tests for scripts/watchdog_8765.ps1 (Windows only)."""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "watchdog_8765.ps1"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" or not POWERSHELL,
    reason="Windows PowerShell only",
)

FAKE_SERVER = """import json, os
from http.server import BaseHTTPRequestHandler, HTTPServer

port = int(os.environ.get("YED_PORT", "8765"))
status = os.environ.get("FAKE_STATUS", "ok")
code = int(os.environ.get("FAKE_CODE", "200"))

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"status": status}).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass

HTTPServer(("127.0.0.1", port), Handler).serve_forever()
"""


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _listener_pid(port: int) -> int | None:
    out = subprocess.run(
        ["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, timeout=15
    ).stdout
    for line in out.splitlines():
        parts = line.split()
        if (
            len(parts) >= 5
            and parts[0] == "TCP"
            and parts[3] == "LISTENING"
            and parts[1].endswith(f":{port}")
        ):
            return int(parts[4])
    return None


def _kill_listener(port: int) -> None:
    pid = _listener_pid(port)
    if pid:
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, timeout=15)
    for _ in range(20):
        if _listener_pid(port) is None:
            return
        time.sleep(0.25)


def _health_ok(port: int) -> bool:
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/health", timeout=2
        ) as response:
            return response.status == 200 and json.loads(response.read())["status"] == "ok"
    except Exception:
        return False


def _mutex_name() -> str:
    return f"Local\\YEDBot-Test-{os.getpid()}-{uuid.uuid4().hex}"


def _run_watchdog(tmp_path: Path, port: int, *extra: str, timeout: int = 60):
    log = tmp_path / "logs" / "watchdog.log"
    stop = tmp_path / "logs" / "watchdog.stop"
    args = [
        POWERSHELL,
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(SCRIPT),
        "-Once",
        "-HealthUrl",
        f"http://127.0.0.1:{port}/api/health",
        "-Port",
        str(port),
        "-RepoRoot",
        str(tmp_path),
        "-PythonPath",
        sys.executable,
        "-LogPath",
        str(log),
        "-StopFile",
        str(stop),
        "-MutexName",
        _mutex_name(),
        *extra,
    ]
    result = subprocess.run(
        args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout
    )
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    return result, text


def test_watchdog_starts_and_restarts_server(tmp_path) -> None:
    (tmp_path / "run.py").write_text(FAKE_SERVER, encoding="utf-8")
    port = _free_port()
    try:
        result, log = _run_watchdog(tmp_path, port, "-StartTimeoutSeconds", "20")
        assert result.returncode == 0
        assert "Started server" in log
        assert "Health OK after restart" in log
        assert _health_ok(port)

        _kill_listener(port)
        assert not _health_ok(port)

        result, log = _run_watchdog(tmp_path, port, "-StartTimeoutSeconds", "20")
        assert result.returncode == 0
        assert "Restarting server" in log
        assert _health_ok(port)
    finally:
        _kill_listener(port)


def test_watchdog_fails_when_server_does_not_start(tmp_path) -> None:
    (tmp_path / "run.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
    port = _free_port()
    result, log = _run_watchdog(tmp_path, port, "-StartTimeoutSeconds", "4")
    assert result.returncode == 1
    assert "Health still failing" in log


def test_watchdog_respects_stop_file(tmp_path) -> None:
    (tmp_path / "run.py").write_text(FAKE_SERVER, encoding="utf-8")
    stop = tmp_path / "logs" / "watchdog.stop"
    stop.parent.mkdir(parents=True, exist_ok=True)
    stop.write_text("stop", encoding="utf-8")
    port = _free_port()
    result, log = _run_watchdog(tmp_path, port)
    assert result.returncode == 0
    assert "Stop file present" in log
    assert _listener_pid(port) is None


def test_watchdog_dry_run_on_degraded_health(tmp_path) -> None:
    (tmp_path / "run.py").write_text(FAKE_SERVER, encoding="utf-8")
    port = _free_port()
    env = dict(os.environ, FAKE_STATUS="degraded", FAKE_CODE="503")
    log = tmp_path / "logs" / "watchdog.log"
    stop = tmp_path / "logs" / "watchdog.stop"
    args = [
        POWERSHELL,
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(SCRIPT),
        "-Once",
        "-DryRun",
        "-HealthUrl",
        f"http://127.0.0.1:{port}/api/health",
        "-Port",
        str(port),
        "-RepoRoot",
        str(tmp_path),
        "-PythonPath",
        sys.executable,
        "-LogPath",
        str(log),
        "-StopFile",
        str(stop),
        "-MutexName",
        _mutex_name(),
    ]
    result = subprocess.run(
        args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, env=env
    )
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    assert result.returncode == 0
    assert "DRY-RUN: would restart server" in text
