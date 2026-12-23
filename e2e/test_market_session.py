"""End-to-end tests for the Sesión card on Inicio (Básico)."""

from __future__ import annotations

import re

from support import Dashboard, get_json, wait_heading


def _minutes(hhmm: str) -> int:
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def test_market_session_card_shows_state_and_et_time(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    wait_heading(page, "Tu bot, en simple")

    card = page.locator("section.card").filter(
        has=page.locator(".card-title", has_text="Sesión")
    )
    card.wait_for(state="visible", timeout=10000)
    dashboard.wait_idle()
    assert card.locator(".card-title").inner_text().strip() == "Sesión"

    market = get_json(dashboard.base_url, "/api/market/status")
    text = card.inner_text()
    assert f"Sesión: {market['session_start']}–{market['session_end']} ET" in text

    match = re.search(r"Hora ET: (\d{2}:\d{2})", text)
    assert match, text
    expected = market["now_et"][11:16]
    diff = abs(_minutes(match.group(1)) - _minutes(expected))
    assert min(diff, 1440 - diff) <= 1, f"{match.group(1)} vs {expected}"

    state = market["state"]
    if state == "replay":
        assert card.get_by_text("Replay simulado", exact=True).is_visible()
        assert card.get_by_text("Replay", exact=True).is_visible()
    elif state == "csv":
        assert card.get_by_text("CSV histórico", exact=True).is_visible()
        assert card.get_by_text("CSV", exact=True).is_visible()
    elif state == "open":
        assert card.get_by_text("Mercado abierto", exact=True).is_visible()
        assert card.get_by_text("Abierto", exact=True).is_visible()
    else:
        assert card.get_by_text("Mercado cerrado", exact=False).first.is_visible()
        assert card.get_by_text("Cerrado", exact=True).is_visible()

    dashboard.assert_clean("sesión de mercado")
