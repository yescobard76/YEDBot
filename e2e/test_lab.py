"""End-to-end smoke test for the Laboratorio card."""

from __future__ import annotations

import json

from support import Dashboard, get_json, set_mode, wait_heading

LLM = {
    "configured": True,
    "source": "default",
    "base_url": "https://text.pollinations.ai/openai",
    "model": "openai-fast",
    "api_key_set": False,
    "cost": "$0",
    "note": "",
}

IDEA = {
    "id": 1,
    "created_ts": 1_800_000_000,
    "date": "2026-12-25",
    "name": "Retroceso 0.33",
    "hypothesis": "Si bajamos el retroceso a 0.33, entran más operaciones.",
    "change_proposed": "strategy.or_retracement_pct = 0.33",
    "change_json": {"strategy": {"or_retracement_pct": 0.33}},
    "motivating_stat": "dimension=trend group=up n=25 mean_r=0.20 pf=1.50 t=1.00",
    "stat_ref": {"dimension": "trend", "group": "up"},
    "status": "pending",
    "result": "",
    "result_json": {},
    "prereg_path": "",
    "hypothesis_id": "",
    "attempts": 0,
    "updated_ts": 1_800_000_000,
    "source": "agent",
}

LAST_RUN = {
    "at": 1_800_000_000,
    "date": "2026-12-25",
    "status": "ok",
    "message": "Saved 1 new idea.",
    "ideas_added": 1,
    "model": "openai-fast",
    "source": "default",
}


def _ideas(items: list[dict] | None = None, last_run: dict | None = None) -> dict:
    return {
        "items": items or [],
        "learned": [],
        "last_run": last_run,
        "last_attempt": last_run,
        "llm": LLM,
    }


def _run_payload(**overrides: object) -> dict:
    payload = {
        "ok": True,
        "message": "Lab run started.",
        "ideas_added": 0,
        "ideas": [],
        "dropped": 0,
        "model": "openai-fast",
        "last_run": None,
        "last_attempt": None,
        "llm": LLM,
        "status": "running",
        "job_id": "job-e2e",
        "code": None,
        "retry_after": None,
    }
    payload.update(overrides)
    return payload


def _open_lab(dashboard: Dashboard):
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    dashboard.wait_idle()
    page.get_by_role("heading", name="Laboratorio", exact=True).wait_for(
        state="visible", timeout=10000
    )
    return page.locator(
        "section.card",
        has=page.get_by_role("heading", name="Laboratorio", exact=True),
    )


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


def test_lab_run_shows_thinking_polls_and_shows_result(dashboard: Dashboard) -> None:
    page = dashboard.page
    state = {"ideas": 0, "status": 0, "done": False}

    def handle_ideas(route) -> None:
        state["ideas"] += 1
        body = _ideas([IDEA], LAST_RUN) if state["done"] else _ideas()
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    def handle_run(route) -> None:
        route.fulfill(
            status=200, content_type="application/json", body=json.dumps(_run_payload())
        )

    def handle_status(route) -> None:
        state["status"] += 1
        if state["status"] == 1:
            body = _run_payload()
        else:
            state["done"] = True
            body = _run_payload(
                status="done",
                message="Saved 1 new idea.",
                ideas_added=1,
                ideas=[IDEA],
                last_run=LAST_RUN,
                last_attempt=LAST_RUN,
            )
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    page.route("**/api/lab/ideas", handle_ideas)
    page.route("**/api/lab/run", handle_run)
    page.route("**/api/lab/run/status*", handle_status)
    card = _open_lab(dashboard)

    page.get_by_role("button", name="Probar ahora").click()
    card.get_by_text("La IA está pensando…").wait_for(state="visible", timeout=5000)
    assert card.locator(".spinner").first.is_visible()
    assert page.get_by_role("button", name="Pensando…").is_disabled()

    card.get_by_text("Retroceso 0.33").wait_for(state="visible", timeout=10000)
    assert state["status"] >= 2
    assert card.get_by_text("La IA está pensando…").count() == 0
    assert page.get_by_role("button", name="Probar ahora").is_enabled()
    assert "Saved 1 new idea." in card.inner_text()
    dashboard.assert_clean("laboratorio async")


def test_lab_run_shows_friendly_rate_limit_countdown(dashboard: Dashboard) -> None:
    card = _open_lab(dashboard)
    page = dashboard.page
    short = "Free model is busy. Retry in 3 s."

    def handle_run(route) -> None:
        body = _run_payload(
            ok=False,
            status="error",
            code="rate_limited",
            retry_after=3,
            message=short,
            last_attempt={**LAST_RUN, "status": "error", "message": short, "ideas_added": 0},
        )
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    page.route("**/api/lab/run", handle_run)
    page.get_by_role("button", name="Probar ahora").click()
    alert = card.get_by_role("alert")
    alert.wait_for(state="visible", timeout=5000)
    assert "La IA gratis está ocupada. Espera 3 s y prueba otra vez." in alert.inner_text()
    assert page.get_by_role("button", name="Probar ahora").is_disabled()
    assert "Free model is busy" not in card.inner_text()

    page.wait_for_function(
        """() => Array.from(document.querySelectorAll('button'))
            .some((b) => b.textContent && b.textContent.trim() === 'Probar ahora' && !b.disabled)""",
        timeout=7000,
    )
    assert card.get_by_role("alert").count() == 0
    dashboard.assert_clean("laboratorio rate limit")


def test_lab_run_shows_friendly_message_on_524(dashboard: Dashboard) -> None:
    card = _open_lab(dashboard)
    page = dashboard.page

    def handle_run(route) -> None:
        route.fulfill(
            status=524,
            content_type="text/html",
            body="<html><body>Error 524: A timeout occurred</body></html>",
        )

    page.route("**/api/lab/run", handle_run)
    page.get_by_role("button", name="Probar ahora").click()
    alert = card.get_by_role("alert")
    alert.wait_for(state="visible", timeout=5000)
    assert alert.inner_text().strip() == "No llegó la respuesta. Prueba otra vez."
    assert "Error 524" not in card.inner_text()
    dashboard.bad_responses[:] = [
        entry for entry in dashboard.bad_responses if "/api/lab/run" not in entry
    ]
    dashboard.console_errors[:] = [
        entry for entry in dashboard.console_errors if "524" not in entry
    ]
    dashboard.assert_clean("laboratorio 524")


def test_lab_run_shows_english_rate_limit_message(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.add_init_script("window.localStorage.setItem('yed.ui.lang', 'en')")
    dashboard.open()
    page.locator(".mode-switch button", has_text="Advanced").click()
    wait_heading(page, "Home")
    dashboard.wait_idle()
    page.get_by_role("heading", name="Lab", exact=True).wait_for(state="visible", timeout=10000)

    def handle_run(route) -> None:
        body = _run_payload(
            ok=False,
            status="error",
            code="rate_limited",
            retry_after=5,
            message="Free model is busy. Retry in 5 s.",
        )
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    page.route("**/api/lab/run", handle_run)
    card = page.locator(
        "section.card",
        has=page.get_by_role("heading", name="Lab", exact=True),
    )
    page.get_by_role("button", name="Run now").click()
    alert = card.get_by_role("alert")
    alert.wait_for(state="visible", timeout=5000)
    assert "The free AI is busy. Wait 5 s and try again." in alert.inner_text()
    assert page.get_by_role("button", name="Run now").is_disabled()
    dashboard.assert_clean("laboratorio english")
