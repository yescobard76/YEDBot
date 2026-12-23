"""End-to-end check for the notifications card in Configuración."""

from __future__ import annotations

from support import Dashboard, clear_expected_http_errors, click_nav, set_mode, wait_heading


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


def test_notifications_invalid_config_shows_clear_error(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    dashboard.wait_idle()

    page.locator(".tab-row button", has_text="Avanzado").click()
    page.get_by_text("Notificaciones", exact=True).wait_for(state="visible", timeout=10000)
    dashboard.wait_idle()
    assert page.get_by_text("Las notificaciones están apagadas.").is_visible()

    card = page.locator("section.notify-card")
    provider = page.get_by_label("Proveedor", exact=True)
    test_button = page.get_by_role("button", name="Probar", exact=True)

    provider.select_option("telegram")
    assert test_button.is_enabled()
    with page.expect_response(lambda res: "/api/notify/config" in res.url) as response_info:
        test_button.click()
    assert response_info.value.status == 400
    error = card.locator(".banner.danger")
    error.wait_for(state="visible", timeout=5000)
    assert "Falta el token del bot de Telegram." in error.inner_text()
    assert page.get_by_text("Las notificaciones están apagadas.").is_visible()

    provider.select_option("ntfy")
    page.get_by_label("URL del tema", exact=True).fill("not-a-url")
    with page.expect_response(lambda res: "/api/notify/config" in res.url) as response_info:
        test_button.click()
    assert response_info.value.status == 400
    page.wait_for_function(
        """() => {
            const el = document.querySelector('.notify-card .banner.danger');
            return el !== null && el.textContent.includes('La URL de ntfy debe empezar por http:// o https://.');
        }""",
        timeout=5000,
    )
    assert page.get_by_text("Las notificaciones están apagadas.").is_visible()
    assert not dashboard.blocked_requests
    clear_expected_http_errors(dashboard, "/api/notify/config", count=2)
    dashboard.wait_idle()
    dashboard.assert_clean("notificaciones inválidas")
