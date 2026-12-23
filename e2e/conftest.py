"""Fixtures for the dashboard e2e smoke tests.

Starts the real app on a free port with a temporary profile (simulated replay
feed, engine stopped) and drives headless Chromium. No external network, no
broker and no repo data files are used.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.error
from pathlib import Path

import pytest
from playwright.sync_api import Browser, sync_playwright

from support import Dashboard, get_status

REPO_ROOT = Path(__file__).resolve().parents[1]
STARTUP_TIMEOUT = 30.0


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture(scope="session")
def server(tmp_path_factory: pytest.TempPathFactory):
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    profile = tmp_path_factory.mktemp("yed-e2e-profile")
    log_path = profile / "server.log"
    env = os.environ.copy()
    env.update(
        {
            "YED_OPEN": "0",
            "YED_PORT": str(port),
            "YED_PROFILE_DIR": str(profile),
            "YED_ALLOW_SIMULATED": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONUNBUFFERED": "1",
        }
    )
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    with log_path.open("w", encoding="utf-8", errors="replace") as log_file:
        proc = subprocess.Popen(
            [sys.executable, "run.py"],
            cwd=str(REPO_ROOT),
            env=env,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            creationflags=creationflags,
        )
        try:
            deadline = time.monotonic() + STARTUP_TIMEOUT
            last_error: Exception | None = None
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    log_file.flush()
                    tail = log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
                    raise RuntimeError(f"App exited during startup (code {proc.returncode}):\n{tail}")
                try:
                    if get_status(base_url).get("status") == "stopped":
                        break
                except (OSError, urllib.error.URLError, ValueError) as exc:
                    last_error = exc
                time.sleep(0.2)
            else:
                log_file.flush()
                tail = log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
                raise RuntimeError(
                    f"App did not answer /api/status in {STARTUP_TIMEOUT:.0f}s ({last_error}):\n{tail}"
                )
            yield base_url
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)


@pytest.fixture(scope="session", autouse=True)
def warm_update_cache(server: str) -> None:
    try:
        with urllib.request.urlopen(f"{server}/api/update/status", timeout=25) as response:
            response.read()
    except (OSError, urllib.error.URLError):
        pass


@pytest.fixture(scope="session")
def browser():
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(headless=True)
    try:
        yield browser
    finally:
        browser.close()
        playwright.stop()


@pytest.fixture
def dashboard(server: str, browser: Browser) -> Dashboard:
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    context.add_init_script(
        """
        (() => {
          let pending = 0;
          const originalFetch = window.fetch.bind(window);
          window.fetch = (...args) => {
            pending += 1;
            return originalFetch(...args).finally(() => {
              pending -= 1;
            });
          };
          window.__yedPendingFetches = () => pending;
        })();
        """
    )
    page = context.new_page()
    dash = Dashboard(page=page, base_url=server)

    def route_handler(route):
        url = route.request.url
        if url.startswith(server) or url.startswith(("data:", "blob:")):
            route.continue_()
        else:
            dash.blocked_requests.append(url)
            route.abort()

    context.route("**/*", route_handler)
    page.on("console", lambda msg: dash.console_errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: dash.page_errors.append(str(exc)))
    page.on(
        "requestfailed",
        lambda req: dash.failed_requests.append(f"{req.method} {req.url}: {req.failure}")
        if "ERR_ABORTED" not in (req.failure or "")
        else None,
    )
    page.on(
        "response",
        lambda res: dash.bad_responses.append(f"{res.status} {res.url}") if res.status >= 400 else None,
    )
    try:
        yield dash
    finally:
        context.close()
