"""End-to-end tests for the Monte Carlo card in Estadísticas."""

from __future__ import annotations

from support import (
    Dashboard,
    clear_expected_http_errors,
    click_nav,
    set_mode,
    wait_heading,
)


def _open_monte_carlo(dashboard: Dashboard):
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Estadísticas")
    wait_heading(page, "Estadísticas y rendimiento")
    dashboard.wait_idle()

    card = page.locator("section.card").filter(
        has=page.locator(".card-title", has_text="Monte Carlo")
    )
    card.wait_for(state="visible", timeout=10000)
    dashboard.wait_idle()
    return card


def test_monte_carlo_card_runs_or_explains_missing_sessions(dashboard: Dashboard) -> None:
    card = _open_monte_carlo(dashboard)
    page = dashboard.page

    assert card.get_by_text(
        "Simulación de riesgo con tus operaciones cerradas.", exact=True
    ).is_visible()
    assert card.get_by_text(
        "Mezcla tus operaciones al azar en bloques de 20 sesiones. Es una estimación, no una promesa.",
        exact=True,
    ).is_visible()
    assert card.get_by_label("Riesgo por operación ($)", exact=True).is_visible()
    assert card.get_by_label("Pérdida máxima ($)", exact=True).is_visible()
    assert card.get_by_label("Objetivo de ganancia ($)", exact=True).is_visible()
    assert card.get_by_label("Sesiones (horizonte)", exact=True).is_visible()
    assert card.get_by_label("Simulaciones", exact=True).is_visible()

    with page.expect_response(lambda res: "/api/stats/montecarlo" in res.url) as response_info:
        card.get_by_role("button", name="Simular", exact=True).click()
    response = response_info.value
    dashboard.wait_idle()

    if response.status == 200:
        result = card.locator('[role="status"]')
        result.wait_for(state="visible", timeout=10000)
        for label in ("Toca la pérdida máxima", "Llega al objetivo", "Se queda en medio"):
            assert result.get_by_role("progressbar", name=label).is_visible(), label
        assert result.get_by_text("Drawdown máximo esperado", exact=True).is_visible()
        assert result.get_by_text("Drawdown P95", exact=True).is_visible()
        assert result.get_by_text("PnL final esperado", exact=True).is_visible()
        assert result.get_by_text("Operaciones medias", exact=True).is_visible()
        text = result.inner_text()
        assert "sesiones" in text and "operaciones" in text
    else:
        assert response.status == 400
        alert = card.locator('.banner.danger[role="alert"]')
        alert.wait_for(state="visible", timeout=5000)
        text = alert.inner_text()
        assert (
            "Se necesitan al menos 5 sesiones con operaciones cerradas para simular. Hay "
            in text
        )
        assert card.get_by_role("progressbar").count() == 0
        clear_expected_http_errors(dashboard, "/api/stats/montecarlo")

    dashboard.assert_clean("monte carlo")


def test_monte_carlo_card_validates_inputs_without_calling_api(dashboard: Dashboard) -> None:
    card = _open_monte_carlo(dashboard)
    page = dashboard.page
    requests: list[str] = []
    page.on(
        "request",
        lambda req: requests.append(req.url) if "/api/stats/montecarlo" in req.url else None,
    )

    card.get_by_label("Sesiones (horizonte)", exact=True).fill("0")
    card.get_by_role("button", name="Simular", exact=True).click()

    alert = card.locator('.banner.danger[role="alert"]')
    alert.wait_for(state="visible", timeout=5000)
    assert "Las sesiones deben ser un número entero entre 1 y 250." in alert.inner_text()
    assert requests == []
    assert card.get_by_role("progressbar").count() == 0
    dashboard.assert_clean("monte carlo validación")
