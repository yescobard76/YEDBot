"""End-to-end tests for the notification event toggles in Configuración → Avanzado."""

from __future__ import annotations

from pathlib import Path

from support import Dashboard, click_nav, get_json, set_mode, wait_heading

REPO_ROOT = Path(__file__).resolve().parents[1]
EVENTS = [
    ("entry", "Entrada ejecutada"),
    ("exit", "Operación cerrada"),
    ("stop", "Motor detenido"),
    ("emergency", "Parada de emergencia"),
    ("daily_loss", "Límite de pérdida diaria"),
    ("error", "Errores del motor"),
]


def _open_notifications(dashboard: Dashboard):
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    dashboard.wait_idle()
    page.locator(".tab-row button", has_text="Avanzado").click()
    card = page.locator("section.notify-card")
    card.wait_for(state="visible", timeout=10000)
    card.get_by_text("Avisos que quieres recibir", exact=True).wait_for(state="visible", timeout=10000)
    dashboard.wait_idle()
    return card


def _toggle(card, label: str):
    return card.locator(".switch-row", has_text=label).locator("label.switch")


def _checkbox(card, label: str):
    return card.get_by_role("checkbox", name=label, exact=True)


def _save(card, page) -> None:
    with page.expect_response(lambda res: "/api/notify/config" in res.url and res.status == 200):
        card.get_by_role("button", name="Guardar notificaciones", exact=True).click()
    card.get_by_text("Notificaciones guardadas.", exact=True).wait_for(state="visible", timeout=5000)


def test_notify_event_toggles_save_and_persist(dashboard: Dashboard) -> None:
    real_notify = REPO_ROOT / "data" / "notify.json"
    existed_before = real_notify.exists()
    before_bytes = real_notify.read_bytes() if existed_before else None

    dashboard.open()
    page = dashboard.page
    card = _open_notifications(dashboard)

    assert card.get_by_text(
        "6 de 6 marcados · elige qué eventos te llegan por Telegram o ntfy.", exact=True
    ).is_visible()
    for _, label in EVENTS:
        assert _checkbox(card, label).is_checked(), label

    _toggle(card, "Operación cerrada").click()
    assert not _checkbox(card, "Operación cerrada").is_checked()
    assert card.get_by_text(
        "5 de 6 marcados · elige qué eventos te llegan por Telegram o ntfy.", exact=True
    ).is_visible()

    _save(card, page)
    dashboard.wait_idle()

    status = get_json(dashboard.base_url, "/api/notify/status")
    assert status["events"] == ["entry", "stop", "emergency", "daily_loss", "error"]
    assert status["provider"] == "off"
    system = get_json(dashboard.base_url, "/api/system/status")
    assert system["storage"]["data_path"] != "data"
    assert real_notify.exists() == existed_before
    if existed_before:
        assert real_notify.read_bytes() == before_bytes

    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    wait_heading(page, "Inicio")
    dashboard.wait_idle()
    card = _open_notifications(dashboard)

    assert card.get_by_text(
        "5 de 6 marcados · elige qué eventos te llegan por Telegram o ntfy.", exact=True
    ).is_visible()
    assert not _checkbox(card, "Operación cerrada").is_checked()
    for kind, label in EVENTS:
        if kind != "exit":
            assert _checkbox(card, label).is_checked(), label
    assert card.get_by_text("Las notificaciones están apagadas.", exact=True).is_visible()

    _toggle(card, "Operación cerrada").click()
    assert _checkbox(card, "Operación cerrada").is_checked()
    assert card.get_by_text(
        "6 de 6 marcados · elige qué eventos te llegan por Telegram o ntfy.", exact=True
    ).is_visible()
    _save(card, page)
    dashboard.wait_idle()
    assert get_json(dashboard.base_url, "/api/notify/status")["events"] == [kind for kind, _ in EVENTS]
    dashboard.assert_clean("notificaciones eventos")
