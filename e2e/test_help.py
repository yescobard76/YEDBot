"""End-to-end tests for the Ayuda page: sidebar entry, search and shortcuts."""

from __future__ import annotations

from support import Dashboard, click_nav, set_mode, wait_heading


def _wait_hint(page, fragment: str) -> None:
    page.wait_for_function(
        """(fragment) => {
            const el = document.querySelector('#help-search-hint');
            return el !== null && el.textContent.includes(fragment);
        }""",
        arg=fragment,
        timeout=5000,
    )


def test_help_page_opens_from_sidebar_and_filters_search(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")

    click_nav(page, "Ayuda")
    wait_heading(page, "Ayuda")
    dashboard.wait_idle()
    assert page.locator('.nav-item[aria-label="Ayuda"]').get_attribute("aria-current") == "page"

    for section_id, title in (
        ("help-empezar", "Empezar"),
        ("help-glosario", "Glosario"),
        ("help-faq", "Preguntas frecuentes"),
        ("help-atajos", "Atajos de teclado"),
    ):
        section = page.locator(f"#{section_id}")
        assert section.is_visible(), section_id
        assert section.get_by_role("heading", name=title, exact=True).is_visible(), title

    shortcuts = page.locator("#help-atajos")
    assert shortcuts.get_by_text("Ir a una página", exact=True).is_visible()
    assert shortcuts.get_by_text("En el gráfico", exact=True).is_visible()
    assert shortcuts.get_by_text("Mover el cursor una vela", exact=True).is_visible()
    assert shortcuts.get_by_text("Ir a la última vela", exact=True).is_visible()
    assert shortcuts.locator("kbd", has_text="← / →").is_visible()
    assert shortcuts.locator("kbd", has_text="End").is_visible()
    assert shortcuts.locator("kbd", has_text="?").is_visible()

    search = page.locator("#help-search")
    assert search.is_visible()
    glossary = page.locator("#help-glosario")
    faq = page.locator("#help-faq")
    hint = page.locator("#help-search-hint")

    search.fill("drawdown")
    _wait_hint(page, "1 de 18 resultados")
    assert glossary.get_by_text("Drawdown", exact=True).is_visible()
    assert glossary.get_by_text("ORB", exact=True).count() == 0
    assert faq.get_by_text("Ninguna pregunta coincide con tu búsqueda.", exact=True).is_visible()
    assert page.get_by_role("button", name="Limpiar búsqueda", exact=True).is_visible()

    search.fill("telegram")
    _wait_hint(page, "1 de 18 resultados")
    question = faq.get_by_role("button", name="¿Cómo activo las notificaciones?", exact=True)
    assert question.is_visible()
    assert question.get_attribute("aria-expanded") == "true"
    answer = faq.locator("#faq-panel-notificaciones")
    assert answer.is_visible()
    assert "Telegram" in answer.inner_text()
    assert glossary.get_by_text("Ningún término coincide con tu búsqueda.", exact=True).is_visible()

    search.fill("zzzz")
    _wait_hint(page, "Sin resultados")
    assert "Sin resultados para «zzzz»" in hint.inner_text()
    assert glossary.get_by_text("Ningún término coincide con tu búsqueda.", exact=True).is_visible()
    assert faq.get_by_text("Ninguna pregunta coincide con tu búsqueda.", exact=True).is_visible()

    page.get_by_role("button", name="Limpiar búsqueda", exact=True).click()
    assert search.input_value() == ""
    assert glossary.get_by_text("ORB", exact=True).is_visible()
    assert faq.get_by_role("button", name="¿Es dinero real?", exact=True).is_visible()
    assert "Filtra el glosario y las preguntas frecuentes" in hint.inner_text()
    dashboard.assert_clean("ayuda")
