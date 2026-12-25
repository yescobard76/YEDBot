"""End-to-end smoke test for the Laboratorio card."""

from __future__ import annotations

from support import Dashboard, get_json, set_mode, wait_heading


def test_lab_card_shows_slices_and_skips_autorun_on_simulated_feed(
    dashboard: Dashboard,
) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    dashboard.wait_idle()

    page.get_by_role("heading", name="Laboratorio", exact=True).wait_for(
        state="visible", timeout=10000
    )
    assert page.get_by_text("Tajadas con datos").is_visible()
    assert page.get_by_text("El agente no corre con datos simulados.").is_visible()
    assert page.get_by_role("button", name="Probar ahora").is_visible()

    ideas = get_json(dashboard.base_url, "/api/lab/ideas")
    assert ideas["items"] == []
    assert ideas["last_run"] is None
    slices = get_json(dashboard.base_url, "/api/lab/slices")
    assert slices["trades"] == 0
    dashboard.assert_clean("laboratorio")


def test_lab_card_shows_in_basic_mode_near_the_top(
    dashboard: Dashboard,
) -> None:
    dashboard.open()
    page = dashboard.page
    wait_heading(page, "Tu bot, en simple")
    dashboard.wait_idle()

    lab = page.get_by_role("heading", name="Laboratorio", exact=True)
    lab.wait_for(state="visible", timeout=10000)
    assert page.get_by_text("Tajadas con datos").is_visible()
    assert page.get_by_text("El agente no corre con datos simulados.").is_visible()
    assert page.get_by_role("button", name="Probar ahora").is_visible()
    status = page.get_by_role("heading", name="El bot está detenido", exact=True)
    explain = page.get_by_role("heading", name="¿Qué hace este bot?", exact=True)
    lab_y = lab.bounding_box()["y"]
    assert status.bounding_box()["y"] < lab_y
    assert lab_y < explain.bounding_box()["y"]
    assert lab_y < 800
    dashboard.assert_clean("laboratorio básico")
