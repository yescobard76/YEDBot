"""Shared helpers for the dashboard e2e smoke tests."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass, field

from playwright.sync_api import Page

NAV_BASICO = ["Inicio", "Operaciones", "Historial"]
NAV_AVANZADO = [
    "Inicio",
    "Gráfico",
    "Repetición",
    "Operaciones",
    "Historial",
    "Diario",
    "Calendario",
    "Reporte",
    "Datos",
    "Estadísticas",
    "Configuración",
    "Consola",
    "Ayuda",
]

BASIC_PAGES = [
    ("Inicio", "Tu bot, en simple"),
    ("Operaciones", "Operaciones"),
    ("Historial", "Historial"),
]

ADVANCED_PAGES = [
    ("Inicio", "Inicio"),
    ("Gráfico", "Gráfico"),
    ("Repetición", "Repetición"),
    ("Operaciones", "Operaciones"),
    ("Historial", "Historial de operaciones"),
    ("Diario", "Diario"),
    ("Calendario", "Calendario"),
    ("Reporte", "Reporte"),
    ("Datos", "Datos"),
    ("Estadísticas", "Estadísticas y rendimiento"),
    ("Configuración", "Configuración"),
    ("Consola", "Consola y eventos"),
    ("Ayuda", "Ayuda"),
]


def get_status(base_url: str) -> dict:
    with urllib.request.urlopen(f"{base_url}/api/status", timeout=2) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def get_json(base_url: str, path: str) -> dict:
    with urllib.request.urlopen(f"{base_url}{path}", timeout=10) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def post_json(base_url: str, path: str, payload: dict | None = None) -> dict:
    request = urllib.request.Request(
        f"{base_url}{path}",
        data=json.dumps(payload or {}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Origin": base_url},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def clear_expected_http_errors(dashboard: Dashboard, path: str, count: int = 1) -> None:
    dashboard.bad_responses[:] = [entry for entry in dashboard.bad_responses if path not in entry]
    remaining: list[str] = []
    removed = 0
    for entry in dashboard.console_errors:
        if (
            removed < count
            and "Failed to load resource" in entry
            and "status of 400" in entry
        ):
            removed += 1
            continue
        remaining.append(entry)
    dashboard.console_errors[:] = remaining


@dataclass
class Dashboard:
    page: Page
    base_url: str
    console_errors: list[str] = field(default_factory=list)
    page_errors: list[str] = field(default_factory=list)
    failed_requests: list[str] = field(default_factory=list)
    bad_responses: list[str] = field(default_factory=list)
    blocked_requests: list[str] = field(default_factory=list)

    def open(self) -> None:
        self.page.goto(f"{self.base_url}/", wait_until="domcontentloaded")
        self.page.wait_for_selector(".app", timeout=15000)
        self.page.locator("h1.page-title").first.wait_for(state="visible", timeout=15000)
        self.wait_idle()

    def wait_idle(self) -> None:
        self.page.wait_for_timeout(50)
        self.page.wait_for_function("() => window.__yedPendingFetches() === 0", timeout=5000)
        self.page.wait_for_timeout(50)

    def assert_clean(self, context: str = "") -> None:
        problems: list[str] = []
        if self.console_errors:
            problems.append("console errors:\n  " + "\n  ".join(self.console_errors))
        if self.page_errors:
            problems.append("page errors:\n  " + "\n  ".join(self.page_errors))
        if self.failed_requests:
            problems.append("failed requests:\n  " + "\n  ".join(self.failed_requests))
        if self.bad_responses:
            problems.append("HTTP >= 400 responses:\n  " + "\n  ".join(self.bad_responses))
        if self.blocked_requests:
            problems.append("blocked external requests:\n  " + "\n  ".join(self.blocked_requests))
        if problems:
            prefix = f"[{context}] " if context else ""
            raise AssertionError(prefix + "\n".join(problems))


def nav_labels(page: Page) -> list[str]:
    return page.locator(".nav-item").evaluate_all("els => els.map(e => e.getAttribute('aria-label'))")


def wait_nav(page: Page, labels: list[str]) -> None:
    page.wait_for_function(
        """(expected) => Array.from(document.querySelectorAll('.nav-item'))
            .map((el) => el.getAttribute('aria-label'))
            .join('|') === expected""",
        arg="|".join(labels),
        timeout=5000,
    )


def click_nav(page: Page, label: str) -> None:
    page.locator(f'.nav-item[aria-label="{label}"]').click()


def wait_heading(page: Page, text: str) -> None:
    page.get_by_role("heading", name=text, exact=True).wait_for(state="visible", timeout=10000)


def set_mode(page: Page, mode: str) -> None:
    page.locator(".mode-switch button", has_text=mode).click()
