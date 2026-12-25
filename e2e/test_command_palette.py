"""End-to-end tests for the command palette (Ctrl+K).

Run with: python -m pytest e2e -q
"""

from __future__ import annotations

import urllib.request

from axe_playwright_python.sync_playwright import Axe

from support import (
    NAV_AVANZADO,
    NAV_BASICO,
    Dashboard,
    set_mode,
    wait_heading,
    wait_nav,
)

SERIOUS_IMPACTS = {"serious", "critical"}


def _warm_update_cache(base_url: str) -> None:
    with urllib.request.urlopen(f"{base_url}/api/update/status", timeout=25) as response:
        response.read()


def _open_palette(page) -> None:
    page.keyboard.press("Control+k")
    page.get_by_role("dialog", name="Paleta de comandos").wait_for(state="visible", timeout=5000)


def test_command_palette_filters_and_navigates_with_keyboard(dashboard: Dashboard) -> None:
    page = dashboard.page
    _warm_update_cache(dashboard.base_url)
    dashboard.open()
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    wait_nav(page, NAV_AVANZADO)

    _open_palette(page)
    combo = page.get_by_role("combobox", name="Buscar comandos")
    assert combo.evaluate("el => el === document.activeElement")
    assert page.get_by_role("listbox", name="Comandos").is_visible()
    first = page.get_by_role("option").first
    assert first.get_attribute("aria-selected") == "true"
    assert first.inner_text().startswith("Inicio")

    page.keyboard.press("ArrowDown")
    assert page.get_by_role("option").nth(1).get_attribute("aria-selected") == "true"
    page.keyboard.press("ArrowUp")
    assert page.get_by_role("option").first.get_attribute("aria-selected") == "true"

    combo.fill("configuracion")
    page.get_by_role("option", name="Configuración", exact=True).wait_for(state="visible", timeout=5000)
    combo.fill("grafico")
    option = page.get_by_role("option", name="Gráfico", exact=True)
    option.wait_for(state="visible", timeout=5000)
    assert option.get_attribute("aria-selected") == "true"
    page.keyboard.press("Enter")
    wait_heading(page, "Gráfico")
    page.get_by_role("dialog", name="Paleta de comandos").wait_for(state="hidden", timeout=5000)
    dashboard.wait_idle()

    _open_palette(page)
    combo = page.get_by_role("combobox", name="Buscar comandos")
    combo.fill("estadisticas")
    page.get_by_role("option", name="Estadísticas", exact=True).click()
    wait_heading(page, "Estadísticas y rendimiento")
    dashboard.wait_idle()
    dashboard.assert_clean("paleta teclado")


def test_command_palette_basic_mode_and_actions(dashboard: Dashboard) -> None:
    page = dashboard.page
    _warm_update_cache(dashboard.base_url)
    dashboard.open()
    wait_heading(page, "Tu bot, en simple")
    wait_nav(page, NAV_BASICO)

    page.locator('.palette-trigger').click()
    page.get_by_role("dialog", name="Paleta de comandos").wait_for(state="visible", timeout=5000)
    labels = page.locator(".palette-option-label").all_inner_texts()
    assert "Inicio" in labels and "Operaciones" in labels and "Historial" in labels
    assert "Pasar a Avanzado" in labels
    assert "Abrir Ayuda" in labels
    for hidden in ("Gráfico", "Calendario", "Reporte", "Datos", "Estadísticas", "Configuración", "Consola"):
        assert hidden not in labels

    page.get_by_role("option", name="Pasar a Avanzado", exact=True).click()
    wait_heading(page, "Inicio")
    wait_nav(page, NAV_AVANZADO)
    assert page.evaluate("() => localStorage.getItem('yed.ui.mode')") == "avanzado"

    _open_palette(page)
    combo = page.get_by_role("combobox", name="Buscar comandos")
    combo.fill("tema claro")
    page.get_by_role("option", name="Tema claro", exact=True).click()
    page.wait_for_function(
        "() => document.documentElement.getAttribute('data-theme') === 'light'",
        timeout=5000,
    )

    _open_palette(page)
    combo = page.get_by_role("combobox", name="Buscar comandos")
    combo.fill("atajos")
    page.get_by_role("option", name="Abrir atajos de teclado", exact=True).click()
    shortcuts = page.get_by_role("dialog", name="Atajos de teclado")
    shortcuts.wait_for(state="visible", timeout=5000)
    assert page.get_by_text("Abrir la paleta de comandos").is_visible()
    page.keyboard.press("Escape")
    shortcuts.wait_for(state="hidden", timeout=5000)

    _open_palette(page)
    combo = page.get_by_role("combobox", name="Buscar comandos")
    combo.fill("ingles")
    page.get_by_role("option", name="Cambiar a inglés", exact=True).click()
    wait_heading(page, "Home")
    assert page.evaluate("() => localStorage.getItem('yed.ui.lang')") == "en"
    dashboard.wait_idle()
    dashboard.assert_clean("paleta acciones")


def test_command_palette_is_accessible_and_fits_mobile(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    _warm_update_cache(dashboard.base_url)
    dashboard.open()
    _open_palette(page)
    page.wait_for_timeout(150)

    problems: list[str] = []
    for violation in Axe().run(page).response.get("violations", []):
        if violation.get("impact") not in SERIOUS_IMPACTS:
            continue
        targets = []
        for node in violation.get("nodes", []):
            target = node.get("target", [])
            targets.append(" ".join(target) if isinstance(target, list) else str(target))
        problems.append(f"{violation['id']} ({violation['impact']}): {violation['help']} -> {', '.join(targets)}")
    assert not problems, "paleta:\n" + "\n".join(problems)

    page.keyboard.press("Escape")
    page.get_by_role("dialog", name="Paleta de comandos").wait_for(state="hidden", timeout=5000)

    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(200)
    page.locator('.palette-trigger').click()
    dialog = page.get_by_role("dialog", name="Paleta de comandos")
    dialog.wait_for(state="visible", timeout=5000)
    box = dialog.bounding_box()
    assert box is not None
    assert box["x"] >= 0 and box["y"] >= 0, box
    assert box["x"] + box["width"] <= 391, box
    assert box["y"] + box["height"] <= 845, box
    metrics = page.evaluate(
        "() => ({doc: document.documentElement.scrollWidth, client: document.documentElement.clientWidth})"
    )
    assert metrics["doc"] <= metrics["client"] + 1, metrics
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden", timeout=5000)
    dashboard.assert_clean("paleta accesible y móvil")
