"""End-to-end check for the notifications card in Configuración."""

from __future__ import annotations

from support import Dashboard, click_nav, set_mode, wait_heading


def test_notifications_card_in_advanced_tab(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    dashboard.wait_idle()

    page.locator(".tab-row button", has_text="Avanzado").click()
    page.get_by_text("Notificaciones", exact=True).wait_for(state="visible", timeout=5000)
    page.get_by_text("Las notificaciones están apagadas.").wait_for(
        state="visible", timeout=5000
    )
    assert page.get_by_label("Proveedor", exact=True).is_visible()
    assert page.get_by_role("button", name="Probar").is_disabled()
    dashboard.assert_clean("notificaciones")
