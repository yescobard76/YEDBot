"""End-to-end tests for the Primeros pasos card on Inicio (Básico)."""

from __future__ import annotations

from support import Dashboard, get_json, wait_heading

STEPS = [
    ("datos", "Elige tus datos", "Elegir datos"),
    ("bot", "Pon el bot a andar", "Ir al bot"),
    ("operaciones", "Mira tus operaciones", "Ver historial"),
]


def _expected_steps(status: dict) -> dict[str, bool]:
    data = status.get("data") or {}
    stats = status.get("stats") or {}
    session = status.get("session") or {}
    trades = stats.get("trades") or 0
    recent = status.get("recent_trades") or []
    return {
        "datos": data.get("kind") in ("csv", "live"),
        "bot": bool(
            status.get("has_run")
            or status.get("status") in ("running", "paused")
            or session.get("date")
            or trades > 0
        ),
        "operaciones": trades > 0 or len(recent) > 0,
    }


def test_first_steps_card_reflects_state_and_hides(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    wait_heading(page, "Tu bot, en simple")

    card = page.locator("section.card").filter(
        has=page.locator(".card-title", has_text="Primeros pasos")
    )
    card.wait_for(state="visible", timeout=10000)
    assert card.locator(".card-title").inner_text().strip() == "Primeros pasos"

    done = _expected_steps(get_json(dashboard.base_url, "/api/status"))
    completed = sum(done.values())

    if completed == len(STEPS):
        assert card.get_by_text("¡Listo!", exact=True).is_visible()
    else:
        assert card.get_by_text(f"{completed} de {len(STEPS)}", exact=True).is_visible()
        for key, title, action in STEPS:
            item = card.locator("li", has_text=title)
            assert item.is_visible(), title
            if done[key]:
                assert item.get_by_text("Listo", exact=True).is_visible(), title
                assert item.get_by_role("button", name=action, exact=True).count() == 0, title
            else:
                assert item.get_by_role("button", name=action, exact=True).is_visible(), title

    hide = card.get_by_role("button", name="Ocultar", exact=True)
    assert hide.is_visible()
    hide.click()
    card.wait_for(state="hidden", timeout=5000)
    assert page.evaluate("() => localStorage.getItem('yed.firstSteps.hidden')") == "1"

    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    wait_heading(page, "Tu bot, en simple")
    dashboard.wait_idle()
    assert page.locator("section.card").filter(
        has=page.locator(".card-title", has_text="Primeros pasos")
    ).count() == 0
    dashboard.assert_clean("primeros pasos")
