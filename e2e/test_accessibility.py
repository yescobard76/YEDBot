"""Accessibility tests for the dashboard (axe-core).

Run with: python -m pytest e2e -q
"""

from __future__ import annotations

import urllib.request

from axe_playwright_python.sync_playwright import Axe

from support import (
    ADVANCED_PAGES,
    BASIC_PAGES,
    NAV_AVANZADO,
    NAV_BASICO,
    Dashboard,
    click_nav,
    set_mode,
    wait_heading,
    wait_nav,
)

SERIOUS_IMPACTS = {"serious", "critical"}
THEMES = [("Tema oscuro", "dark"), ("Tema claro", "light")]


def _warm_update_cache(base_url: str) -> None:
    with urllib.request.urlopen(f"{base_url}/api/update/status", timeout=25) as response:
        response.read()


def _set_theme(page, label: str, resolved: str) -> None:
    page.locator(f'.theme-switch button[aria-label="{label}"]').click()
    page.wait_for_function(
        "(theme) => document.documentElement.getAttribute('data-theme') === theme",
        arg=resolved,
        timeout=5000,
    )


def _serious_violations(page, axe: Axe) -> list[str]:
    results = axe.run(page)
    problems: list[str] = []
    for violation in results.response.get("violations", []):
        if violation.get("impact") not in SERIOUS_IMPACTS:
            continue
        targets = []
        for node in violation.get("nodes", []):
            target = node.get("target", [])
            targets.append(" ".join(target) if isinstance(target, list) else str(target))
        problems.append(f"{violation['id']} ({violation['impact']}): {violation['help']} -> {', '.join(targets)}")
    return problems


def test_pages_have_no_serious_accessibility_violations(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    _warm_update_cache(dashboard.base_url)
    dashboard.open()
    axe = Axe()

    for theme_label, theme_value in THEMES:
        _set_theme(page, theme_label, theme_value)

        set_mode(page, "Avanzado")
        wait_nav(page, NAV_AVANZADO)
        click_nav(page, "Inicio")
        wait_heading(page, "Inicio")
        for label, heading in ADVANCED_PAGES:
            click_nav(page, label)
            wait_heading(page, heading)
            dashboard.wait_idle()
            page.wait_for_timeout(150)
            problems = _serious_violations(page, axe)
            assert not problems, f"{theme_value}/avanzado/{label}:\n" + "\n".join(problems)

        set_mode(page, "Básico")
        wait_nav(page, NAV_BASICO)
        click_nav(page, "Inicio")
        wait_heading(page, "Tu bot, en simple")
        for label, heading in BASIC_PAGES:
            click_nav(page, label)
            wait_heading(page, heading)
            dashboard.wait_idle()
            page.wait_for_timeout(150)
            problems = _serious_violations(page, axe)
            assert not problems, f"{theme_value}/basico/{label}:\n" + "\n".join(problems)

    dashboard.assert_clean("accesibilidad")


def test_shortcuts_dialog_has_no_serious_accessibility_violations(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    _warm_update_cache(dashboard.base_url)
    dashboard.open()
    page.locator('button[aria-label="Atajos de teclado"]').click()
    page.get_by_role("dialog").wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)

    problems = _serious_violations(page, Axe())
    assert not problems, "diálogo de atajos:\n" + "\n".join(problems)

    page.keyboard.press("Escape")
    page.get_by_role("dialog").wait_for(state="hidden", timeout=5000)
    dashboard.assert_clean("diálogo de atajos")
