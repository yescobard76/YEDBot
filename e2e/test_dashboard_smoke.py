"""End-to-end smoke tests for the dashboard.

Run with: python -m pytest e2e -q
"""

from __future__ import annotations

from support import (
    ADVANCED_PAGES,
    BASIC_PAGES,
    NAV_AVANZADO,
    NAV_BASICO,
    Dashboard,
    click_nav,
    get_status,
    nav_labels,
    set_mode,
    wait_heading,
    wait_nav,
)


def test_dashboard_loads_with_simulated_feed(dashboard: Dashboard) -> None:
    status = get_status(dashboard.base_url)
    assert status["status"] == "stopped"
    assert status["mode"] == "paper"
    assert status["data"]["quality"] == "simulated"
    assert status["data"]["connected"] is True

    dashboard.open()
    page = dashboard.page
    assert "YEDTradingBot" in page.title()
    assert page.locator(".sidebar").is_visible()
    assert nav_labels(page) == NAV_BASICO
    wait_heading(page, "Tu bot, en simple")
    assert page.get_by_text("SIMULADO · NO ES MERCADO REAL").is_visible()
    dashboard.assert_clean("inicio básico")


def test_basico_avanzado_toggle(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    basico = page.locator(".mode-switch button", has_text="Básico")
    avanzado = page.locator(".mode-switch button", has_text="Avanzado")

    assert nav_labels(page) == NAV_BASICO
    assert basico.get_attribute("aria-pressed") == "true"
    assert avanzado.get_attribute("aria-pressed") == "false"

    avanzado.click()
    wait_heading(page, "Inicio")
    assert nav_labels(page) == NAV_AVANZADO
    assert avanzado.get_attribute("aria-pressed") == "true"
    assert page.evaluate("() => localStorage.getItem('yed.ui.mode')") == "avanzado"

    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    wait_heading(page, "Inicio")
    assert nav_labels(page) == NAV_AVANZADO

    click_nav(page, "Gráfico")
    wait_heading(page, "Gráfico")
    dashboard.wait_idle()
    basico.click()
    wait_heading(page, "Tu bot, en simple")
    assert nav_labels(page) == NAV_BASICO
    assert basico.get_attribute("aria-pressed") == "true"
    assert page.evaluate("() => localStorage.getItem('yed.ui.mode')") == "basico"
    dashboard.assert_clean("cambio de modo")


def test_all_pages_load_without_console_errors(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    assert nav_labels(page) == NAV_AVANZADO

    for label, heading in ADVANCED_PAGES:
        click_nav(page, label)
        wait_heading(page, heading)
        dashboard.wait_idle()
        assert page.locator("main.content").inner_text().strip(), f"{label} está vacía"
        dashboard.assert_clean(f"página {label}")

    set_mode(page, "Básico")
    wait_heading(page, "Tu bot, en simple")
    assert nav_labels(page) == NAV_BASICO
    for label, heading in BASIC_PAGES:
        click_nav(page, label)
        wait_heading(page, heading)
        dashboard.wait_idle()
        assert page.locator("main.content").inner_text().strip(), f"{label} está vacía"
        dashboard.assert_clean(f"página básica {label}")


def test_main_controls_and_config_form(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page

    assert page.get_by_role("button", name="Empezar", exact=True).is_visible()
    detener = page.get_by_role("button", name="Detener", exact=True)
    assert detener.is_visible()
    assert detener.is_disabled()
    assert page.locator('button[title="Iniciar motor"]').is_visible()
    assert page.locator('button[title="Detener motor"]').is_visible()
    assert page.get_by_text("BOT DETENIDO").is_visible()

    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    dashboard.wait_idle()

    guardar = page.locator(".page-actions button", has_text="Guardar cambios")
    guardar.wait_for(state="visible", timeout=10000)
    tabs = page.locator(".tab-row button").all_inner_texts()
    assert tabs == ["Estrategia", "Riesgo", "Horarios", "Instrumentos", "Avanzado"]
    assert page.get_by_label("Colchón de ruptura (ticks)", exact=True).is_visible()

    page.locator(".tab-row button", has_text="Riesgo").click()
    capital = page.get_by_label("Capital inicial (USD)", exact=True)
    capital.wait_for(state="visible", timeout=5000)
    assert capital.input_value() == "25000"
    assert guardar.is_visible()

    assert get_status(dashboard.base_url)["status"] == "stopped"
    dashboard.assert_clean("controles y configuración")


def test_config_retr33_toggle_locks_reference_and_shows_note(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    dashboard.wait_idle()

    row = page.locator(".switch-row", has_text="Retesteo 33% (experimental)")
    row.wait_for(state="visible", timeout=5000)
    toggle = row.locator("label.switch")
    checkbox = row.get_by_role("checkbox", name="Retesteo 33% (experimental)")
    assert not checkbox.is_checked()
    assert page.get_by_text("Candidato de investigación", exact=False).is_visible()

    toggle.click()
    assert checkbox.is_checked()
    reference = page.get_by_label("Referencia de entrada", exact=True)
    assert reference.is_disabled()
    assert reference.input_value() == "or_retracement"
    pct = page.get_by_label("Retroceso del Opening Range (%)", exact=True)
    assert pct.is_disabled()
    assert pct.input_value() == "33"
    assert page.get_by_text("Con Retesteo 33% activo", exact=False).is_visible()

    toggle.click()
    assert not checkbox.is_checked()
    assert not reference.is_disabled()
    assert reference.input_value() == "or_mid"
    dashboard.assert_clean("toggle retr33")


def test_no_horizontal_overflow_at_1280_and_900(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page

    def assert_no_overflow(context: str) -> None:
        metrics = page.evaluate(
            """() => {
                const doc = document.documentElement;
                const main = document.querySelector('.main');
                const content = document.querySelector('.content');
                return {
                    docScroll: doc.scrollWidth,
                    docClient: doc.clientWidth,
                    bodyScroll: document.body.scrollWidth,
                    mainScroll: main.scrollWidth,
                    mainClient: main.clientWidth,
                    contentScroll: content.scrollWidth,
                    contentClient: content.clientWidth,
                    innerWidth: window.innerWidth,
                };
            }"""
        )
        assert metrics["innerWidth"] == page.viewport_size["width"], context
        assert metrics["docScroll"] <= metrics["docClient"] + 1, f"{context}: {metrics}"
        assert metrics["bodyScroll"] <= metrics["docClient"] + 1, f"{context}: {metrics}"
        assert metrics["mainScroll"] <= metrics["mainClient"] + 1, f"{context}: {metrics}"
        assert metrics["contentScroll"] <= metrics["contentClient"] + 1, f"{context}: {metrics}"

    for width in (1280, 900):
        page.set_viewport_size({"width": width, "height": 800})
        set_mode(page, "Básico")
        wait_nav(page, NAV_BASICO)
        for label, heading in BASIC_PAGES:
            click_nav(page, label)
            wait_heading(page, heading)
            dashboard.wait_idle()
            assert_no_overflow(f"{width}px básico {label}")

        set_mode(page, "Avanzado")
        wait_nav(page, NAV_AVANZADO)
        for label, heading in ADVANCED_PAGES:
            click_nav(page, label)
            wait_heading(page, heading)
            dashboard.wait_idle()
            assert_no_overflow(f"{width}px avanzado {label}")

    dashboard.assert_clean("overflow")


def test_sidebar_nav_items_fill_the_sidebar(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_nav(page, NAV_AVANZADO)

    items = page.evaluate(
        """() => {
            const nav = document.querySelector('.nav').getBoundingClientRect();
            const sidebar = document.querySelector('.sidebar').getBoundingClientRect();
            return Array.from(document.querySelectorAll('.nav-item')).map((el) => {
                const rect = el.getBoundingClientRect();
                const label = el.querySelector('.nav-label');
                const labelRect = label ? label.getBoundingClientRect() : null;
                return {
                    label: el.getAttribute('aria-label'),
                    left: rect.left,
                    width: rect.width,
                    navLeft: nav.left,
                    navWidth: nav.width,
                    sidebarLeft: sidebar.left,
                    sidebarRight: sidebar.right,
                    labelLeft: labelRect ? labelRect.left : null,
                    labelRight: labelRect ? labelRect.right : null,
                };
            });
        }"""
    )
    assert len(items) == len(NAV_AVANZADO)
    for item in items:
        assert abs(item["left"] - item["navLeft"]) <= 1, item
        assert abs(item["width"] - item["navWidth"]) <= 1, item
        assert item["labelLeft"] >= item["sidebarLeft"], item
        assert item["labelRight"] <= item["sidebarRight"], item
    dashboard.assert_clean("barra lateral")


def test_simulated_broker_connect_and_disconnect(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    click_nav(page, "Operaciones")
    wait_heading(page, "Operaciones")
    dashboard.wait_idle()

    assert page.get_by_text("Sin conexión", exact=True).is_visible()
    page.get_by_role("button", name="Conectar broker simulado").click()
    page.get_by_text("Conectado", exact=True).wait_for(state="visible", timeout=5000)
    assert page.get_by_text("Todo cuadra", exact=True).is_visible()
    assert page.get_by_text("Sin posiciones ni órdenes abiertas en el broker.").is_visible()

    page.get_by_role("button", name="Desconectar").click()
    page.get_by_text("Sin conexión", exact=True).wait_for(state="visible", timeout=5000)
    assert page.get_by_text("Último resultado", exact=True).is_visible()
    dashboard.assert_clean("broker simulado")
