"""Mobile layout e2e tests: drawer, no horizontal overflow and touch targets.

Run with: python -m pytest e2e -q
"""

from __future__ import annotations

import urllib.request

import pytest
from playwright.sync_api import Browser, Page

from support import (
    ADVANCED_PAGES,
    BASIC_PAGES,
    NAV_AVANZADO,
    NAV_BASICO,
    Dashboard,
    set_mode,
    wait_heading,
    wait_nav,
)

MOBILE = {"width": 390, "height": 844}
TABLET = {"width": 768, "height": 1024}

OVERFLOW_JS = """() => {
    const doc = document.documentElement;
    const main = document.querySelector('.main');
    const content = document.querySelector('.content');
    const box = content.getBoundingClientRect();
    const offenders = [];
    for (const el of content.querySelectorAll('*')) {
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) continue;
        if (r.right <= box.right + 1 && r.left >= box.left - 1) continue;
        let parent = el.parentElement;
        let clipped = false;
        while (parent && parent !== content) {
            const style = getComputedStyle(parent);
            if (/(auto|scroll|hidden)/.test(style.overflowX)) { clipped = true; break; }
            parent = parent.parentElement;
        }
        if (clipped) continue;
        offenders.push(`${el.tagName}.${String(el.className || '').slice(0, 40)}`);
    }
    return {
        docScroll: doc.scrollWidth,
        docClient: doc.clientWidth,
        bodyScroll: document.body.scrollWidth,
        mainScroll: main.scrollWidth,
        mainClient: main.clientWidth,
        contentScroll: content.scrollWidth,
        contentClient: content.clientWidth,
        innerWidth: window.innerWidth,
        offenders: offenders.slice(0, 8),
    };
}"""


def _warm_update_cache(base_url: str) -> None:
    with urllib.request.urlopen(f"{base_url}/api/update/status", timeout=25) as response:
        response.read()


@pytest.fixture
def mobile(browser: Browser, server: str) -> Dashboard:
    _warm_update_cache(server)
    context = browser.new_context(viewport=MOBILE)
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


def _open_drawer(page: Page) -> None:
    page.locator(".menu-btn").click()
    page.locator(".sidebar.open").wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(250)


def _click_nav(page: Page, label: str) -> None:
    _open_drawer(page)
    page.locator(f'.nav-item[aria-label="{label}"]').click()
    page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)
    page.wait_for_timeout(150)


def _set_mode(page: Page, label: str) -> None:
    _open_drawer(page)
    page.locator(".mode-switch button", has_text=label).click()
    page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)
    page.wait_for_timeout(200)


def _assert_no_overflow(page: Page, context: str) -> None:
    metrics = page.evaluate(OVERFLOW_JS)
    assert metrics["innerWidth"] == page.viewport_size["width"], context
    assert metrics["docScroll"] <= metrics["docClient"] + 1, f"{context}: {metrics}"
    assert metrics["bodyScroll"] <= metrics["docClient"] + 1, f"{context}: {metrics}"
    assert metrics["mainScroll"] <= metrics["mainClient"] + 1, f"{context}: {metrics}"
    assert metrics["contentScroll"] <= metrics["contentClient"] + 1, f"{context}: {metrics}"
    assert not metrics["offenders"], f"{context}: elementos fuera de la pantalla: {metrics['offenders']}"


def test_mobile_drawer_opens_and_closes(mobile: Dashboard) -> None:
    mobile.open()
    page = mobile.page

    sidebar = page.locator(".sidebar")
    menu = page.locator(".menu-btn")
    assert menu.is_visible()
    assert not sidebar.is_visible()
    assert menu.get_attribute("aria-expanded") == "false"
    assert menu.get_attribute("aria-controls") == "sidebar-nav"

    _open_drawer(page)
    assert sidebar.is_visible()
    assert menu.get_attribute("aria-expanded") == "true"
    assert page.locator(".sidebar-close").evaluate("el => el === document.activeElement")

    page.locator(".sidebar-backdrop").click(position={"x": 370, "y": 400})
    sidebar.wait_for(state="hidden", timeout=5000)
    assert menu.get_attribute("aria-expanded") == "false"

    _open_drawer(page)
    page.keyboard.press("Escape")
    sidebar.wait_for(state="hidden", timeout=5000)
    assert menu.get_attribute("aria-expanded") == "false"

    _open_drawer(page)
    page.locator('.nav-item[aria-label="Operaciones"]').click()
    sidebar.wait_for(state="hidden", timeout=5000)
    wait_heading(page, "Operaciones")
    assert menu.get_attribute("aria-expanded") == "false"

    _open_drawer(page)
    page.locator(".mode-switch button", has_text="Avanzado").click()
    sidebar.wait_for(state="hidden", timeout=5000)
    wait_nav(page, NAV_AVANZADO)
    wait_heading(page, "Operaciones")

    _open_drawer(page)
    page.locator(".sidebar-close").click()
    sidebar.wait_for(state="hidden", timeout=5000)
    mobile.assert_clean("drawer móvil")


def test_mobile_pages_have_no_horizontal_overflow(mobile: Dashboard) -> None:
    mobile.open()
    page = mobile.page

    for viewport in (MOBILE, TABLET):
        page.set_viewport_size(viewport)
        width = viewport["width"]

        _set_mode(page, "Básico")
        wait_nav(page, NAV_BASICO)
        for label, heading in BASIC_PAGES:
            _click_nav(page, label)
            wait_heading(page, heading)
            mobile.wait_idle()
            _assert_no_overflow(page, f"{width}px básico {label}")

        _set_mode(page, "Avanzado")
        wait_nav(page, NAV_AVANZADO)
        for label, heading in ADVANCED_PAGES:
            _click_nav(page, label)
            wait_heading(page, heading)
            mobile.wait_idle()
            _assert_no_overflow(page, f"{width}px avanzado {label}")
            if label == "Gráfico":
                chart = page.locator(".chart-shell").first.bounding_box()
                content = page.locator(".content").bounding_box()
                assert chart and content and chart["width"] <= content["width"] + 1, f"{width}px gráfico: {chart}"
                assert chart["width"] > 240, f"{width}px gráfico demasiado estrecho: {chart}"

    page.set_viewport_size(MOBILE)
    _click_nav(page, "Estadísticas")
    wait_heading(page, "Estadísticas y rendimiento")
    for tab in ("Resumen", "Rendimiento", "Por dirección", "Por hora", "Por mes"):
        page.locator(".tab-row .tab", has_text=tab).click()
        page.wait_for_timeout(200)
        _assert_no_overflow(page, f"390px estadísticas {tab}")

    _click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    for tab in ("Estrategia", "Riesgo", "Horarios", "Instrumentos", "Avanzado"):
        page.locator(".tab-row .tab", has_text=tab).click()
        page.wait_for_timeout(200)
        _assert_no_overflow(page, f"390px configuración {tab}")

    mobile.assert_clean("overflow móvil")


def test_mobile_touch_targets_and_modals(mobile: Dashboard) -> None:
    mobile.open()
    page = mobile.page

    def assert_min_height(locator, label: str, minimum: float = 44) -> None:
        box = locator.first.bounding_box()
        assert box is not None, f"{label} no visible"
        assert box["height"] >= minimum - 0.5, f"{label} mide {box['height']:.1f}px de alto"

    assert_min_height(page.locator(".menu-btn"), "botón de menú")
    assert_min_height(page.locator(".tb-controls .btn.icon"), "control del HUD")
    assert_min_height(page.locator(".basic-head-actions .btn"), "acción de página")

    _open_drawer(page)
    assert_min_height(page.locator(".nav-item"), "elemento de navegación")
    assert_min_height(page.locator(".sidebar-close"), "cerrar menú")
    assert_min_height(page.locator(".mode-switch button"), "selector de modo")
    page.keyboard.press("Escape")
    page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)

    page.locator('button[aria-label="Atajos de teclado"]').click()
    dialog = page.get_by_role("dialog")
    dialog.wait_for(state="visible", timeout=5000)
    box = dialog.bounding_box()
    assert box is not None
    assert box["x"] >= 0 and box["y"] >= 0, box
    assert box["x"] + box["width"] <= MOBILE["width"] + 1, box
    assert box["y"] + box["height"] <= MOBILE["height"] + 1, box
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden", timeout=5000)

    _set_mode(page, "Avanzado")
    _click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    mobile.wait_idle()
    assert_min_height(page.locator(".input"), "campo de texto")
    assert_min_height(page.locator(".select"), "selector")
    assert_min_height(page.locator(".tab-row .tab"), "pestaña")

    page.locator(".page-actions button", has_text="Restaurar valores").click()
    dialog = page.get_by_role("dialog")
    dialog.wait_for(state="visible", timeout=5000)
    box = dialog.bounding_box()
    assert box is not None
    assert box["x"] >= 0 and box["y"] >= 0, box
    assert box["x"] + box["width"] <= MOBILE["width"] + 1, box
    assert box["y"] + box["height"] <= MOBILE["height"] + 1, box
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden", timeout=5000)

    mobile.assert_clean("táctil y modales móvil")


def test_mobile_monte_carlo_button_is_44px(mobile: Dashboard) -> None:
    mobile.open()
    page = mobile.page
    _set_mode(page, "Avanzado")
    _click_nav(page, "Estadísticas")
    wait_heading(page, "Estadísticas y rendimiento")
    mobile.wait_idle()
    box = page.get_by_role("button", name="Simular", exact=True).bounding_box()
    assert box is not None
    assert box["height"] >= 43.5, box
    mobile.assert_clean("botón simular móvil")
