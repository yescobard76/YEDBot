"""End-to-end smoke test for the Diario (Journal) page."""

from __future__ import annotations

from support import Dashboard, click_nav, set_mode, wait_heading


def test_journal_page_opens_from_sidebar_palette_and_shortcut(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")

    click_nav(page, "Diario")
    wait_heading(page, "Diario")
    dashboard.wait_idle()
    assert page.locator('.nav-item[aria-label="Diario"]').get_attribute("aria-current") == "page"
    assert page.get_by_text("Notas y etiquetas de tus operaciones cerradas.", exact=True).is_visible()
    assert page.get_by_role("heading", name="Etiquetas", exact=True).is_visible()
    assert page.get_by_label("Buscar en notas", exact=True).is_visible()
    assert page.get_by_text("0 de 0 operaciones", exact=True).is_visible()
    assert page.get_by_text("Sin operaciones cerradas", exact=True).is_visible()
    assert page.get_by_text(
        "Aún no hay etiquetas. Abre una operación y añade etiquetas como fomo, news o plan.",
        exact=True,
    ).is_visible()

    click_nav(page, "Inicio")
    wait_heading(page, "Inicio")
    page.keyboard.press("6")
    wait_heading(page, "Diario")
    dashboard.wait_idle()

    click_nav(page, "Inicio")
    wait_heading(page, "Inicio")
    page.keyboard.press("Control+k")
    page.get_by_role("dialog", name="Paleta de comandos").wait_for(state="visible", timeout=5000)
    combo = page.get_by_role("combobox", name="Buscar comandos")
    combo.fill("diario")
    option = page.get_by_role("option", name="Diario", exact=True)
    option.wait_for(state="visible", timeout=5000)
    page.keyboard.press("Enter")
    wait_heading(page, "Diario")
    dashboard.wait_idle()

    page.locator(".topbar .lang-switch button", has_text="EN").click()
    wait_heading(page, "Journal")
    dashboard.wait_idle()
    assert page.get_by_label("Search notes", exact=True).is_visible()
    assert page.get_by_text("No closed trades", exact=True).is_visible()
    assert page.get_by_role("heading", name="Tags", exact=True).is_visible()
    page.locator(".topbar .lang-switch button", has_text="ES").click()
    wait_heading(page, "Diario")
    dashboard.wait_idle()
    dashboard.assert_clean("diario")
