"""End-to-end tests for the ES/EN language switch."""

from __future__ import annotations

from support import Dashboard, click_nav, set_mode, wait_heading, wait_nav

NAV_BASICO_EN = ["Home", "Trades", "History"]
NAV_AVANZADO_EN = ["Home", "Chart", "Replay", "Trades", "History", "Journal", "Calendar", "Report", "Data", "Stats", "Settings", "Console", "Help"]
NAV_AVANZADO_ES = [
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


def test_language_switch_translates_pages_and_persists(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    wait_heading(page, "Tu bot, en simple")

    page.locator(".topbar .lang-switch button", has_text="EN").click()
    wait_heading(page, "Your bot, in plain words")
    wait_nav(page, NAV_BASICO_EN)
    assert page.evaluate("() => localStorage.getItem('yed.ui.lang')") == "en"
    assert page.evaluate("() => document.documentElement.lang") == "en"
    assert page.get_by_text("First steps", exact=True).is_visible()
    assert page.get_by_text("Session", exact=True).is_visible()

    page.locator(".mode-switch button", has_text="Advanced").click()
    wait_heading(page, "Home")
    wait_nav(page, NAV_AVANZADO_EN)

    click_nav(page, "Help")
    wait_heading(page, "Help")
    dashboard.wait_idle()
    assert page.get_by_role("heading", name="Glossary", exact=True).is_visible()
    assert page.get_by_role("heading", name="Frequently asked questions", exact=True).is_visible()
    assert page.get_by_role("heading", name="Keyboard shortcuts", exact=True).is_visible()

    click_nav(page, "Settings")
    wait_heading(page, "Settings")
    dashboard.wait_idle()
    page.locator(".tab-row button", has_text="Advanced").click()
    page.get_by_text("Backup", exact=True).wait_for(state="visible", timeout=10000)
    assert page.get_by_text("Notifications", exact=True).is_visible()
    assert page.get_by_text("System health", exact=True).is_visible()
    assert page.get_by_role("button", name="Download backup", exact=True).is_visible()

    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    wait_heading(page, "Home")
    wait_nav(page, NAV_AVANZADO_EN)
    dashboard.wait_idle()
    assert page.evaluate("() => localStorage.getItem('yed.ui.lang')") == "en"
    assert page.evaluate("() => document.documentElement.lang") == "en"

    page.locator(".topbar .lang-switch button", has_text="ES").click()
    wait_heading(page, "Inicio")
    wait_nav(page, NAV_AVANZADO_ES)
    assert page.evaluate("() => localStorage.getItem('yed.ui.lang')") == "es"
    assert page.evaluate("() => document.documentElement.lang") == "es"
    dashboard.assert_clean("idioma")


def test_language_switch_updates_visible_messages(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page

    click_nav(page, "Operaciones")
    wait_heading(page, "Operaciones")
    dashboard.wait_idle()
    page.get_by_role("button", name="Conectar broker simulado").click()
    page.wait_for_function(
        "() => document.querySelector('.toast')?.innerText.includes('Broker simulado conectado')",
        timeout=5000,
    )

    page.locator(".topbar .lang-switch button", has_text="EN").click()
    page.wait_for_function(
        "() => document.querySelector('.toast')?.innerText.includes('Simulated broker connected')",
        timeout=5000,
    )
    page.get_by_role("button", name="Disconnect").click()
    page.wait_for_function(
        "() => document.querySelector('.toast')?.innerText.includes('Broker disconnected')",
        timeout=5000,
    )
    page.locator(".topbar .lang-switch button", has_text="ES").click()
    page.wait_for_function(
        "() => document.querySelector('.toast')?.innerText.includes('Broker desconectado')",
        timeout=5000,
    )

    set_mode(page, "Avanzado")
    wait_heading(page, "Operaciones")
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    dashboard.wait_idle()
    page.locator(".tab-row button", has_text="Avanzado").click()
    page.get_by_role("button", name="Descargar copia", exact=True).click()
    page.wait_for_function(
        "() => document.querySelector('.banner.success')?.innerText.includes('Copia descargada:')",
        timeout=10000,
    )
    page.locator(".topbar .lang-switch button", has_text="EN").click()
    page.wait_for_function(
        "() => document.querySelector('.banner.success')?.innerText.includes('Backup downloaded:')",
        timeout=5000,
    )
    page.locator(".topbar .lang-switch button", has_text="ES").click()
    dashboard.assert_clean("mensajes al cambiar idioma")
