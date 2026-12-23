"""End-to-end tests for the results calendar in Estadísticas → Por mes."""

from __future__ import annotations

from support import Dashboard, click_nav, get_json, set_mode, wait_heading


def _current_month_label(page) -> str:
    return page.evaluate(
        """() => {
            const raw = new Intl.DateTimeFormat('es-ES', {
                month: 'long', year: 'numeric', timeZone: 'America/New_York',
            }).format(new Date());
            return raw.charAt(0).toUpperCase() + raw.slice(1);
        }"""
    )


def _wait_month(page, expected: str) -> None:
    page.wait_for_function(
        """(expected) => {
            const el = document.querySelector('[data-testid="cal-month"]');
            return el !== null && el.textContent.trim() === expected;
        }""",
        arg=expected,
        timeout=5000,
    )


def test_results_calendar_renders_and_navigates_months(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Estadísticas")
    wait_heading(page, "Estadísticas y rendimiento")
    dashboard.wait_idle()

    page.locator(".tab-row button", has_text="Por mes").click()
    page.get_by_text("Calendario de resultados", exact=True).wait_for(state="visible", timeout=10000)
    dashboard.wait_idle()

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
    ]
    days = table.locator("tbody td button")
    assert 28 <= days.count() <= 31

    month_label = page.locator('[data-testid="cal-month"]')
    original = (month_label.text_content() or "").strip()
    assert original

    by_day = get_json(dashboard.base_url, "/api/stats").get("by_day") or []
    if by_day:
        latest = max(day["date"] for day in by_day)[:7]
        month_days = [day for day in by_day if day["date"].startswith(latest)]
    else:
        month_days = []
    expected_trades = sum(day["trades"] for day in month_days)
    assert page.locator('[data-testid="cal-trades"]').inner_text().strip() == str(expected_trades)
    if month_days:
        assert page.locator('[data-testid="cal-total"]').inner_text().strip() != "—"
        assert page.locator('[data-testid="cal-best"]').inner_text().strip() != "—"
        assert page.locator('[data-testid="cal-worst"]').inner_text().strip() != "—"
    else:
        assert page.locator('[data-testid="cal-total"]').inner_text().strip() == "$0.00"
        assert page.locator('[data-testid="cal-winrate"]').inner_text().strip() == "—"
        assert page.locator('[data-testid="cal-best"]').inner_text().strip() == "—"
        assert page.locator('[data-testid="cal-worst"]').inner_text().strip() == "—"
        assert page.get_by_text(
            "Todavía no hay operaciones cerradas. El calendario se llena cuando cierras operaciones."
        ).is_visible()

    previous = page.get_by_role("button", name="Mes anterior", exact=True)
    following = page.get_by_role("button", name="Mes siguiente", exact=True)
    today = page.get_by_role("button", name="Hoy", exact=True)

    previous.click()
    page.wait_for_function(
        """(old) => {
            const el = document.querySelector('[data-testid="cal-month"]');
            return el !== null && el.textContent.trim() !== old;
        }""",
        arg=original,
        timeout=5000,
    )
    previous_label = (month_label.text_content() or "").strip()
    assert previous_label != original
    assert 28 <= days.count() <= 31

    following.click()
    _wait_month(page, original)

    previous.click()
    page.wait_for_function(
        """(old) => {
            const el = document.querySelector('[data-testid="cal-month"]');
            return el !== null && el.textContent.trim() !== old;
        }""",
        arg=original,
        timeout=5000,
    )
    today.click()
    _wait_month(page, _current_month_label(page))
    assert 28 <= days.count() <= 31

    dashboard.assert_clean("calendario de resultados")
