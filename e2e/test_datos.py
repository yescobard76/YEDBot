"""End-to-end tests for the Datos (dataset status) page."""

from __future__ import annotations

import json
import re
from pathlib import Path

from axe_playwright_python.sync_playwright import Axe

from support import (
    NAV_AVANZADO,
    Dashboard,
    click_nav,
    get_json,
    set_mode,
    wait_heading,
    wait_nav,
)

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "dataset_status"
WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]

OVERFLOW_JS = """() => {
    const doc = document.documentElement;
    const main = document.querySelector('.main');
    const content = document.querySelector('.content');
    const box = content.getBoundingClientRect();
    const offenders = [];
    for (const el of content.querySelectorAll('*')) {
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) continue;
        if (r.right <= box.right + 1 && r.left >= box.left - 1) continue;
        let parent = el.parentElement;
        let clipped = false;
        while (parent && parent !== content) {
            const style = getComputedStyle(parent);
            if (/(auto|scroll|hidden)/.test(style.overflowX)) { clipped = true; break; }
            parent = parent.parentElement;
        }
        if (clipped) continue;
        offenders.push(`${el.tagName}.${String(el.className || '').slice(0, 40)}`);
    }
    return {
        docScroll: doc.scrollWidth,
        docClient: doc.clientWidth,
        mainScroll: main.scrollWidth,
        mainClient: main.clientWidth,
        contentScroll: content.scrollWidth,
        contentClient: content.clientWidth,
        offenders: offenders.slice(0, 8),
    };
}"""


def _fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _load_prefs(
    dashboard: Dashboard, *, theme: str, lang: str, width: int, height: int
) -> None:
    page = dashboard.page
    page.set_viewport_size({"width": width, "height": height})
    page.emulate_media(reduced_motion="reduce")
    if not page.url.startswith(dashboard.base_url):
        dashboard.open()
    page.evaluate(
        """([theme, lang, mode]) => {
            localStorage.setItem('yed.ui.theme', theme);
            localStorage.setItem('yed.ui.lang', lang);
            localStorage.setItem('yed.ui.mode', mode);
        }""",
        [theme, lang, "avanzado"],
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    page.locator("h1.page-title").first.wait_for(state="visible", timeout=15000)
    dashboard.wait_idle()
    page.wait_for_function(
        "(theme) => document.documentElement.getAttribute('data-theme') === theme",
        arg=theme,
        timeout=5000,
    )


def _open_datos(page, mobile: bool = False) -> None:
    if mobile:
        page.locator(".menu-btn").click()
        page.locator(".sidebar.open").wait_for(state="visible", timeout=5000)
        page.wait_for_timeout(150)
    page.locator('.nav-item[aria-label="Datos"]').click()
    if mobile:
        page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)
    wait_heading(page, "Datos")


def _wcag_violations(page, axe: Axe) -> list[str]:
    results = axe.run(
        page,
        options={"runOnly": {"type": "tag", "values": WCAG_TAGS}, "resultTypes": ["violations"]},
    )
    problems: list[str] = []
    for violation in results.response.get("violations", []):
        targets = []
        for node in violation.get("nodes", []):
            target = node.get("target", [])
            targets.append(" ".join(target) if isinstance(target, list) else str(target))
        problems.append(
            f"{violation['id']} ({violation.get('impact')}): {violation['help']} -> {', '.join(targets)}"
        )
    return problems


def test_datos_page_empty_state_navigation_and_language(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    wait_nav(page, NAV_AVANZADO)

    click_nav(page, "Datos")
    wait_heading(page, "Datos")
    dashboard.wait_idle()
    assert page.locator('.nav-item[aria-label="Datos"]').get_attribute("aria-current") == "page"
    assert page.get_by_text("Estado del dataset nuevo de Databento. Solo lectura.", exact=True).is_visible()
    assert page.get_by_text("Solo lectura", exact=True).is_visible()
    assert page.get_by_role("heading", name="Sin datos nuevos todavía", exact=True).is_visible()
    assert page.get_by_text("Aún no hay datos nuevos. Llegan desde enero 2027.", exact=True).is_visible()
    assert page.get_by_text("2027-01-04", exact=True).first.is_visible()
    assert page.get_by_role("heading", name="Holdout H1", exact=True).is_visible()
    assert page.get_by_text("Sellado", exact=True).is_visible()
    assert page.get_by_text("2026-07-01 → 2026-10-30", exact=True).first.is_visible()
    assert page.get_by_role("heading", name="Qué espera esta página", exact=True).is_visible()
    assert page.get_by_text("databento · GLBX.MDP3", exact=True).is_visible()
    assert page.get_by_text("MNQ · NQ · ES", exact=True).is_visible()
    assert page.get_by_role("heading", name="Archivos", exact=True).is_visible()
    assert page.get_by_text("No existe", exact=True).count() == 4
    assert page.get_by_text("reports/backtest/databento_provenance.json", exact=True).is_visible()
    assert page.get_by_text("data/real/bars_mnq_nq_es_1m_summary.json", exact=True).is_visible()
    assert page.get_by_role("heading", name="Resumen del dataset", exact=True).count() == 0

    status = get_json(dashboard.base_url, "/api/dataset/status")
    assert status["status"] == "empty"
    assert status["status_text"] == "Sin datos nuevos todavía"
    assert status["read_only"] is True
    assert status["exists"] == {
        "provenance": False,
        "qa": False,
        "validator": False,
        "summary": False,
    }
    assert status["holdout"] == {
        "label": "H1",
        "sealed": True,
        "start": "2026-07-01",
        "end": "2026-10-30",
    }
    assert status["next_eligible_session"] == "2027-01-04"

    click_nav(page, "Inicio")
    wait_heading(page, "Inicio")
    page.keyboard.press("d")
    wait_heading(page, "Datos")
    dashboard.wait_idle()

    click_nav(page, "Inicio")
    wait_heading(page, "Inicio")
    page.keyboard.press("Control+k")
    page.get_by_role("dialog", name="Paleta de comandos").wait_for(state="visible", timeout=5000)
    combo = page.get_by_role("combobox", name="Buscar comandos")
    combo.fill("datos")
    option = page.get_by_role("option", name="Datos", exact=True)
    option.wait_for(state="visible", timeout=5000)
    page.keyboard.press("Enter")
    wait_heading(page, "Datos")
    dashboard.wait_idle()

    page.locator(".topbar .lang-switch button", has_text="EN").click()
    wait_heading(page, "Data")
    dashboard.wait_idle()
    assert page.get_by_text("Status of the new Databento dataset. Read only.", exact=True).is_visible()
    assert page.get_by_text("Read only", exact=True).is_visible()
    assert page.get_by_role("heading", name="No new data yet", exact=True).is_visible()
    assert page.get_by_text("No new data yet. It arrives from January 2027.", exact=True).is_visible()
    assert page.get_by_role("heading", name="Files", exact=True).is_visible()
    assert page.get_by_role("heading", name="Holdout H1", exact=True).is_visible()
    assert page.get_by_text("Sealed", exact=True).is_visible()
    assert page.get_by_text("Next eligible session", exact=True).first.is_visible()
    assert page.get_by_text("Missing", exact=True).count() == 4
    page.locator(".topbar .lang-switch button", has_text="ES").click()
    wait_heading(page, "Datos")
    dashboard.wait_idle()
    dashboard.assert_clean("datos vacío")


def test_datos_page_ready_and_review_with_mocked_status(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")

    ready = _fixture("status_ready.json")
    review = _fixture("status_review.json")
    state = {"body": ready}

    def handler(route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(state["body"]))

    page.route("**/api/dataset/status", handler)
    try:
        click_nav(page, "Datos")
        wait_heading(page, "Datos")
        dashboard.wait_idle()
        page.get_by_role("heading", name="Datos listos", exact=True).wait_for(
            state="visible", timeout=10000
        )
        assert page.get_by_text(
            "Los cuatro archivos del pipeline están completos, la QA pasó y el validador está en verde.",
            exact=True,
        ).is_visible()

        summary = page.get_by_role("heading", name="Resumen del dataset", exact=True).locator("xpath=..")
        assert summary.count() == 1
        assert page.get_by_text("Databento", exact=True).is_visible()
        assert page.get_by_text("GLBX.MDP3 · ohlcv-1m", exact=True).is_visible()
        assert page.get_by_text("2025-07-01 → 2025-07-03", exact=True).is_visible()
        assert page.get_by_text("3,240", exact=True).first.is_visible()
        assert page.get_by_text("2 desarrollo · 1 holdout", exact=True).is_visible()
        assert page.get_by_text("ES 1,080 · MNQ 1,080 · NQ 1,080", exact=True).is_visible()

        assert page.get_by_role("heading", name="QA contra segunda fuente", exact=True).is_visible()
        assert page.get_by_text("9 de 9 puertas pasan", exact=True).is_visible()
        assert page.get_by_label("QA1: Pasa").is_visible()
        assert page.get_by_label("QA9: Pasa").is_visible()
        assert page.get_by_text("kibot", exact=True).is_visible()
        assert page.get_by_text("Todas las puertas QA1-QA9 pasan.", exact=True).is_visible()

        assert page.get_by_role("heading", name="Validador del CSV", exact=True).is_visible()
        assert page.get_by_text("CSV válido", exact=True).count() == 2
        assert page.get_by_text("Series alineadas", exact=True).is_visible()
        assert page.get_by_text("1,080", exact=True).first.is_visible()
        assert page.get_by_text("3 / 3", exact=True).first.is_visible()

        assert page.get_by_role("heading", name="Procedencia", exact=True).is_visible()
        assert page.get_by_role("region", name="Peticiones a Databento").is_visible()
        assert page.get_by_text("Definiciones", exact=True).is_visible()
        assert page.get_by_text("Barras", exact=True).is_visible()
        assert page.get_by_text("MNQ.FUT, NQ.FUT, ES.FUT", exact=True).is_visible()
        assert page.get_by_text("MNQU5, NQU5, ESU5", exact=True).is_visible()
        hashes = page.get_by_role("region", name="Hashes")
        assert hashes.is_visible()
        assert hashes.locator("td").filter(has_text=re.compile(r"^[0-9a-f]{64}$")).count() == 7
        assert page.get_by_text("Contenido del manifiesto", exact=True).is_visible()
        assert page.get_by_label("P1: Pasa").is_visible()
        assert page.get_by_label("P9: Pendiente").is_visible()
        assert page.get_by_label("P10: Pasa").is_visible()
        assert page.get_by_label("P11: Pendiente").is_visible()
        assert page.get_by_text("Avisos del manifiesto: STYPE_OUT_INSTRUMENT_ID", exact=True).is_visible()
        assert page.get_by_text("1.0.0 · spec 1.0", exact=True).is_visible()

        assert page.get_by_text("Listo", exact=True).count() == 4
        assert page.get_by_role("heading", name="Holdout H1", exact=True).is_visible()
        assert page.get_by_text("Sellado", exact=True).is_visible()
        assert page.get_by_text("2026-07-01 → 2026-10-30", exact=True).first.is_visible()

        page.locator(".topbar .lang-switch button", has_text="EN").click()
        page.get_by_role("heading", name="Data ready", exact=True).wait_for(
            state="visible", timeout=10000
        )
        dashboard.wait_idle()
        assert page.get_by_role("heading", name="Dataset summary", exact=True).is_visible()
        assert page.get_by_role("heading", name="QA against a second source", exact=True).is_visible()
        assert page.get_by_role("heading", name="CSV validator", exact=True).is_visible()
        assert page.get_by_role("heading", name="Provenance", exact=True).is_visible()
        assert page.get_by_role("heading", name="Files", exact=True).is_visible()
        assert page.get_by_text("Sealed", exact=True).is_visible()
        assert page.get_by_text("9 of 9 gates pass", exact=True).is_visible()
        assert page.get_by_text("All QA1-QA9 gates pass.", exact=True).is_visible()
        page.locator(".topbar .lang-switch button", has_text="ES").click()
        page.get_by_role("heading", name="Datos listos", exact=True).wait_for(
            state="visible", timeout=10000
        )
        dashboard.wait_idle()

        state["body"] = review
        page.get_by_role("button", name="Actualizar", exact=True).click()
        page.get_by_role("heading", name="Revisar QA", exact=True).wait_for(
            state="visible", timeout=10000
        )
        dashboard.wait_idle()
        assert page.get_by_text(
            "Hay archivos nuevos, pero la QA o el validador piden revisión antes de usar los datos.",
            exact=True,
        ).is_visible()
        assert page.get_by_text("0 de 9 puertas pasan · 9 pendientes", exact=True).is_visible()
        assert page.get_by_label("QA1: Pendiente").is_visible()
        assert page.get_by_text("Sin segunda fuente", exact=True).is_visible()
        assert page.get_by_text("CSV válido", exact=True).count() == 2
        dashboard.assert_clean("datos con datos")
    finally:
        page.unroute("**/api/dataset/status", handler)


def test_datos_page_is_accessible_and_fits_mobile(dashboard: Dashboard) -> None:
    page = dashboard.page
    axe = Axe()
    ready = _fixture("status_ready.json")

    for theme in ("papel", "noche"):
        for width, height, mobile in ((1280, 800, False), (390, 844, True)):
            _load_prefs(dashboard, theme=theme, lang="es", width=width, height=height)
            _open_datos(page, mobile=mobile)
            dashboard.wait_idle()
            page.get_by_role("heading", name="Sin datos nuevos todavía", exact=True).wait_for(
                state="visible", timeout=10000
            )
            page.wait_for_timeout(120)
            problems = _wcag_violations(page, axe)
            assert not problems, f"vacío {theme}/{width}px:\n" + "\n".join(problems)
            if mobile:
                metrics = page.evaluate(OVERFLOW_JS)
                assert metrics["docScroll"] <= metrics["docClient"] + 1, metrics
                assert metrics["mainScroll"] <= metrics["mainClient"] + 1, metrics
                assert metrics["contentScroll"] <= metrics["contentClient"] + 1, metrics
                assert not metrics["offenders"], metrics["offenders"]
                box = page.get_by_role("button", name="Actualizar", exact=True).bounding_box()
                assert box is not None and box["height"] >= 43.5, box

    def handler(route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(ready))

    page.route("**/api/dataset/status", handler)
    try:
        for theme in ("papel", "noche"):
            for width, height, mobile in ((1280, 800, False), (390, 844, True)):
                _load_prefs(dashboard, theme=theme, lang="es", width=width, height=height)
                _open_datos(page, mobile=mobile)
                dashboard.wait_idle()
                page.get_by_role("heading", name="Datos listos", exact=True).wait_for(
                    state="visible", timeout=10000
                )
                page.wait_for_timeout(120)
                problems = _wcag_violations(page, axe)
                assert not problems, f"listo {theme}/{width}px:\n" + "\n".join(problems)
                if mobile:
                    metrics = page.evaluate(OVERFLOW_JS)
                    assert metrics["docScroll"] <= metrics["docClient"] + 1, metrics
                    assert metrics["mainScroll"] <= metrics["mainClient"] + 1, metrics
                    assert metrics["contentScroll"] <= metrics["contentClient"] + 1, metrics
                    assert not metrics["offenders"], metrics["offenders"]
                    box = page.get_by_role("button", name="Actualizar", exact=True).bounding_box()
                    assert box is not None and box["height"] >= 43.5, box
                region = page.get_by_role("region", name="Peticiones a Databento")
                assert region.get_attribute("tabindex") == "0"
    finally:
        page.unroute("**/api/dataset/status", handler)
    dashboard.assert_clean("datos accesible")
