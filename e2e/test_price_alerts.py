"""End-to-end tests for the price alerts card in Gráfico and Operaciones."""

from __future__ import annotations

import time

from support import (
    NAV_AVANZADO,
    Dashboard,
    click_nav,
    get_json,
    post_json,
    set_mode,
    wait_heading,
    wait_nav,
)

STORAGE_KEY = "yed.price.alerts"


def _wait_status(base_url: str, expected: str, timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if get_json(base_url, "/api/status").get("status") == expected:
            return
        time.sleep(0.2)
    raise AssertionError(f"el motor no llegó a {expected} a tiempo")


def _frozen_price(base_url: str) -> float:
    """Deja el motor detenido con un precio de replay mayor que 0 en el snapshot."""
    status = get_json(base_url, "/api/status")
    price = float((status.get("quotes") or {}).get("MNQ", {}).get("last") or 0)
    if price <= 0:
        post_json(base_url, "/api/bot/start")
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            status = get_json(base_url, "/api/status")
            price = float((status.get("quotes") or {}).get("MNQ", {}).get("last") or 0)
            if price > 0:
                break
            time.sleep(0.2)
        else:
            post_json(base_url, "/api/bot/stop")
            raise AssertionError("el motor no entregó un precio de replay a tiempo")
    if get_json(base_url, "/api/status").get("status") != "stopped":
        post_json(base_url, "/api/bot/stop")
        _wait_status(base_url, "stopped")
    return price


def _alerts_card(page):
    card = page.locator("section.card").filter(
        has=page.locator(".card-title", has_text="Alertas de precio")
    )
    card.wait_for(state="visible", timeout=10000)
    return card


def _stored_alerts(page) -> list[dict]:
    return page.evaluate("(key) => JSON.parse(localStorage.getItem(key) || '[]')", STORAGE_KEY)


def test_price_alert_add_persist_and_delete(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    wait_heading(page, "Tu bot, en simple")

    click_nav(page, "Operaciones")
    wait_heading(page, "Operaciones")
    dashboard.wait_idle()
    card = _alerts_card(page)
    assert card.get_by_text("Todavía no tienes alertas de precio.", exact=True).is_visible()
    assert card.get_by_role("button", name="Sube", exact=True).get_attribute("aria-pressed") == "true"
    assert card.get_by_role("button", name="Baja", exact=True).get_attribute("aria-pressed") == "false"

    card.get_by_label("Precio", exact=True).fill("99999")
    card.get_by_label("Nota (opcional)", exact=True).fill("rompe el máximo")
    card.get_by_role("button", name="Agregar alerta", exact=True).click()

    card.get_by_role("button", name="Baja", exact=True).click()
    card.get_by_label("Precio", exact=True).fill("1")
    card.get_by_label("Nota (opcional)", exact=True).fill("soporte")
    card.get_by_role("button", name="Agregar alerta", exact=True).click()

    assert card.get_by_label("Precio", exact=True).input_value() == ""
    assert card.get_by_label("Nota (opcional)", exact=True).input_value() == ""

    items = card.locator("ul li")
    assert items.count() == 2
    first = items.nth(0)
    assert first.get_by_text("99,999", exact=True).is_visible()
    assert first.get_by_text("Sube", exact=True).is_visible()
    assert first.get_by_text("rompe el máximo", exact=True).is_visible()
    second = items.nth(1)
    assert second.get_by_text("1", exact=True).is_visible()
    assert second.get_by_text("Baja", exact=True).is_visible()
    assert second.get_by_text("soporte", exact=True).is_visible()

    stored = _stored_alerts(page)
    assert [(alert["direction"], alert["price"], alert["note"]) for alert in stored] == [
        ("above", 99999, "rompe el máximo"),
        ("below", 1, "soporte"),
    ]
    assert all(alert["triggeredAt"] is None for alert in stored)

    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    wait_heading(page, "Tu bot, en simple")
    dashboard.wait_idle()
    click_nav(page, "Operaciones")
    wait_heading(page, "Operaciones")
    dashboard.wait_idle()
    card = _alerts_card(page)
    assert card.locator("ul li").count() == 2
    assert card.get_by_text("rompe el máximo", exact=True).is_visible()
    assert card.get_by_text("soporte", exact=True).is_visible()

    set_mode(page, "Avanzado")
    wait_nav(page, NAV_AVANZADO)
    click_nav(page, "Gráfico")
    wait_heading(page, "Gráfico")
    dashboard.wait_idle()
    card = _alerts_card(page)
    assert card.locator("ul li").count() == 2
    assert card.get_by_text("rompe el máximo", exact=True).is_visible()
    assert card.get_by_text("soporte", exact=True).is_visible()

    card.get_by_role("button", name="Eliminar alerta de 99,999", exact=True).click()
    assert card.locator("ul li").count() == 1
    assert card.get_by_text("rompe el máximo", exact=True).count() == 0
    assert card.get_by_text("soporte", exact=True).is_visible()
    assert [alert["price"] for alert in _stored_alerts(page)] == [1]

    card.get_by_role("button", name="Eliminar alerta de 1", exact=True).click()
    card.get_by_text("Todavía no tienes alertas de precio.", exact=True).wait_for(
        state="visible", timeout=5000
    )
    assert _stored_alerts(page) == []
    dashboard.assert_clean("alertas de precio")


def test_price_alert_triggers_with_replay_price_and_rearms(dashboard: Dashboard) -> None:
    price = _frozen_price(dashboard.base_url)
    alert_price = int(price) - 100
    assert alert_price > 0
    label = f"{alert_price:,}"

    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_nav(page, NAV_AVANZADO)
    click_nav(page, "Gráfico")
    wait_heading(page, "Gráfico")
    dashboard.wait_idle()

    card = _alerts_card(page)
    card.get_by_text(f"NQ {price:,.2f}", exact=True).wait_for(state="visible", timeout=10000)

    card.get_by_label("Precio", exact=True).fill(str(alert_price))
    card.get_by_label("Nota (opcional)", exact=True).fill("nivel de prueba")
    card.get_by_role("button", name="Agregar alerta", exact=True).click()

    item = card.locator("ul li").first
    item.get_by_text("Tocada", exact=True).wait_for(state="visible", timeout=5000)
    assert item.get_by_text(label, exact=True).is_visible()
    assert item.get_by_text("nivel de prueba", exact=True).is_visible()

    toast = page.locator(".alert-toast", has_text="Alerta de precio")
    toast.wait_for(state="visible", timeout=5000)
    assert f"NQ llegó a {label} (alerta de subida) · nivel de prueba" in toast.inner_text()

    stored = _stored_alerts(page)
    assert len(stored) == 1
    assert stored[0]["triggeredAt"] is not None
    assert stored[0]["pendingReset"] is False

    rearm = card.get_by_role("button", name=f"Reactivar alerta de {label}", exact=True)
    rearm.click()
    item.get_by_text("Tocada", exact=True).wait_for(state="hidden", timeout=5000)
    assert card.get_by_role("button", name=f"Reactivar alerta de {label}", exact=True).count() == 0
    assert item.get_by_text(label, exact=True).is_visible()

    stored = _stored_alerts(page)
    assert stored[0]["triggeredAt"] is None
    assert stored[0]["pendingReset"] is True
    dashboard.assert_clean("alerta de precio tocada")
