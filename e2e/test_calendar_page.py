"""End-to-end smoke test for the Calendario (P&L calendar) page."""

from __future__ import annotations

from support import Dashboard, click_nav, set_mode, wait_heading


def _month_label(page) -> str:
    return (page.locator('[data-testid="calendar-month"]').text_content() or "").strip()


def _wait_month(page, expected: str) -> None:
    page.wait_for_function(
        """(expected) => {
            const el = document.querySelector('[data-testid="calendar-month"]');
            return el !== null && el.textContent.trim() === expected;
        }""",
        arg=expected,
        timeout=5000,
    )


def test_calendar_page_opens_from_sidebar_palette_and_shortcut(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")

    click_nav(page, "Calendario")
    wait_heading(page, "Calendario")
    dashboard.wait_idle()
    assert page.locator('.nav-item[aria-label="Calendario"]').get_attribute("aria-current") == "page"
    assert page.get_by_text(
        "Resultados por día: P&L neto y operaciones cerradas.", exact=True
    ).is_visible()

    table = page.locator('table[aria-label="Calendario de resultados"]')
    assert table.is_visible()
    assert table.locator("thead th").all_text_contents() == [
        "Lun",
        "Mar",
        "Mié",
        "Jue",
        "Vie",
        "Sáb",
        "Dom",
        "Semana",
    ]
    days = table.locator("tbody td button")
    assert 28 <= days.count() <= 31
    assert table.locator("tbody tr").count() in (4, 5, 6)

    assert page.locator('[data-testid="calendar-total"]').inner_text().strip() == "$0.00"
    assert page.locator('[data-testid="calendar-best"]').inner_text().strip() == "—"
    assert page.locator('[data-testid="calendar-worst"]').inner_text().strip() == "—"
    assert page.locator('[data-testid="calendar-green-days"]').inner_text().strip() == "0"
    assert page.locator('[data-testid="calendar-red-days"]').inner_text().strip() == "0"
    assert page.locator('[data-testid="calendar-trading-days"]').inner_text().strip() == "0"
    assert page.get_by_text(
        "Todavía no hay operaciones cerradas. El calendario se llena cuando cierras operaciones.",
        exact=True,
    ).is_visible()
    assert page.get_by_text(
        "Haz clic en un día del calendario para ver sus operaciones.", exact=True
    ).is_visible()

    days.first.click()
    assert page.get_by_text("Sin operaciones ese día.", exact=True).is_visible()
    assert days.first.get_attribute("aria-pressed") == "true"

    original = _month_label(page)
    assert original
    page.get_by_role("button", name="Mes anterior", exact=True).click()
    page.wait_for_function(
        """(old) => {
            const el = document.querySelector('[data-testid="calendar-month"]');
            return el !== null && el.textContent.trim() !== old;
        }""",
        arg=original,
        timeout=5000,
    )
    previous = _month_label(page)
    assert previous != original
    assert 28 <= days.count() <= 31
    page.get_by_role("button", name="Mes siguiente", exact=True).click()
    _wait_month(page, original)
    page.get_by_role("button", name="Hoy", exact=True).click()
    _wait_month(page, original)
    assert (
        page.locator(
            'table[aria-label="Calendario de resultados"] tbody td button[aria-current="date"]'
        ).count()
        == 1
    )

    click_nav(page, "Inicio")
    wait_heading(page, "Inicio")
    page.keyboard.press("c")
    wait_heading(page, "Calendario")
    dashboard.wait_idle()

    click_nav(page, "Inicio")
    wait_heading(page, "Inicio")
    page.keyboard.press("Control+k")
    page.get_by_role("dialog", name="Paleta de comandos").wait_for(state="visible", timeout=5000)
    combo = page.get_by_role("combobox", name="Buscar comandos")
    combo.fill("calendario")
    option = page.get_by_role("option", name="Calendario", exact=True)
    option.wait_for(state="visible", timeout=5000)
    page.keyboard.press("Enter")
    wait_heading(page, "Calendario")
    dashboard.wait_idle()

    page.locator(".topbar .lang-switch button", has_text="EN").click()
    wait_heading(page, "Calendar")
    dashboard.wait_idle()
    assert page.get_by_text(
        "Daily results: net P&L and closed trades.", exact=True
    ).is_visible()
    assert page.get_by_role("columnheader", name="Week", exact=True).is_visible()
    assert page.get_by_role("button", name="Previous month", exact=True).is_visible()
    assert page.get_by_role("button", name="Next month", exact=True).is_visible()
    assert page.get_by_role("button", name="Today", exact=True).is_visible()
    assert page.get_by_text("Month total", exact=True).is_visible()
    assert page.get_by_text("Green days", exact=True).is_visible()
    assert page.get_by_text("Red days", exact=True).is_visible()
    assert page.get_by_text("Trading days", exact=True).is_visible()
    assert page.get_by_text(
        "Click a day on the calendar to see its trades.", exact=True
    ).is_visible()
    page.locator(".topbar .lang-switch button", has_text="ES").click()
    wait_heading(page, "Calendario")
    dashboard.wait_idle()
    dashboard.assert_clean("calendario")
