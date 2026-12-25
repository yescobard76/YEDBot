"""End-to-end test for the system health card in Configuración → Avanzado."""

from __future__ import annotations

from support import Dashboard, click_nav, set_mode, wait_heading


def test_system_health_card_shows_real_status(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    dashboard.wait_idle()

    page.locator(".tab-row button", has_text="Avanzado").click()
    page.get_by_text("Salud del sistema", exact=True).wait_for(state="visible", timeout=10000)
    dashboard.wait_idle()

    health = page.get_by_role("list", name="Indicadores del sistema")
    for label in (
        "Versión",
        "Tiempo activo",
        "Motor",
        "Datos",
        "Última vela",
        "Base de datos",
        "Carpeta de datos",
        "Disco libre",
        "Actualización",
    ):
        assert health.get_by_text(label, exact=True).is_visible(), label

    assert health.get_by_text("Detenido", exact=True).is_visible()
    assert health.get_by_text("Replay simulado", exact=True).is_visible()

    actualizar = page.get_by_role("button", name="Actualizar", exact=True)
    assert actualizar.is_visible()
    with page.expect_response(lambda res: "/api/system/status" in res.url and res.status == 200):
        actualizar.click()
    dashboard.wait_idle()
    dashboard.assert_clean("salud del sistema")
