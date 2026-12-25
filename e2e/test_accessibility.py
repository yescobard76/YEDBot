"""Accessibility tests for the dashboard (axe-core WCAG 2.2 AA + keyboard).

Run with: python -m pytest e2e -q
"""

from __future__ import annotations

import json
import time
import urllib.request

from axe_playwright_python.sync_playwright import Axe

from support import (
    ADVANCED_PAGES,
    BASIC_PAGES,
    NAV_AVANZADO,
    NAV_BASICO,
    Dashboard,
    click_nav,
    get_json,
    post_json,
    set_mode,
    wait_heading,
    wait_nav,
)

WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
THEMES = [("Papel", "papel"), ("Noche", "noche")]

EN_NAV_BASICO = ["Home", "Trades", "History"]
EN_NAV_AVANZADO = ["Home", "Chart", "Replay", "Trades", "History", "Journal", "Calendar", "Report", "Data", "Stats", "Settings", "Console", "Help"]
EN_BASIC_PAGES = [
    ("Home", "Your bot, in plain words"),
    ("Trades", "Trades"),
    ("History", "History"),
]
EN_ADVANCED_PAGES = [
    ("Home", "Home"),
    ("Chart", "Chart"),
    ("Replay", "Replay"),
    ("Trades", "Trades"),
    ("History", "Trade history"),
    ("Journal", "Journal"),
    ("Calendar", "Calendar"),
    ("Report", "Report"),
    ("Data", "Data"),
    ("Stats", "Stats and performance"),
    ("Settings", "Settings"),
    ("Console", "Console and events"),
    ("Help", "Help"),
]


def _warm_update_cache(base_url: str) -> None:
    with urllib.request.urlopen(f"{base_url}/api/update/status", timeout=25) as response:
        response.read()


def _wait_idle(dashboard: Dashboard, timeout: int = 15000) -> None:
    page = dashboard.page
    page.wait_for_timeout(50)
    page.wait_for_function("() => window.__yedPendingFetches() === 0", timeout=timeout)
    page.wait_for_timeout(50)


def _set_theme(page, name: str, resolved: str) -> None:
    page.locator(".theme-trigger").click()
    page.locator(".theme-popover").wait_for(state="visible", timeout=5000)
    page.locator(f'.theme-popover .theme-option:has-text("{name}")').click()
    page.keyboard.press("Escape")
    page.locator(".theme-popover").wait_for(state="hidden", timeout=5000)
    page.wait_for_function(
        "(theme) => document.documentElement.getAttribute('data-theme') === theme",
        arg=resolved,
        timeout=5000,
    )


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


def _assert_no_wcag(page, axe: Axe, context: str) -> None:
    problems = _wcag_violations(page, axe)
    assert not problems, f"{context}:\n" + "\n".join(problems)


def _load_prefs(
    dashboard: Dashboard,
    *,
    theme: str,
    lang: str,
    mode: str,
    width: int,
    height: int,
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
        [theme, lang, mode],
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    page.locator("h1.page-title").first.wait_for(state="visible", timeout=15000)
    _wait_idle(dashboard)
    page.wait_for_function(
        "(theme) => document.documentElement.getAttribute('data-theme') === theme",
        arg=theme,
        timeout=5000,
    )


def _open_drawer(page) -> None:
    page.locator(".menu-btn").click()
    page.locator(".sidebar.open").wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)


def _click_nav(page, label: str, mobile: bool = False) -> None:
    if mobile:
        _open_drawer(page)
    page.locator(f'.nav-item[aria-label="{label}"]').click()
    if mobile:
        page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)
    page.wait_for_timeout(120)


def _set_mode(page, label: str, mobile: bool = False) -> None:
    if mobile:
        _open_drawer(page)
    page.locator(".mode-switch button", has_text=label).first.click()
    if mobile:
        page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)
    page.wait_for_timeout(180)


def _audit_stats(page, axe: Axe, dashboard: Dashboard, context: str, lang: str = "es") -> None:
    tabs = (
        ["Resumen", "Rendimiento", "Por dirección", "Por hora", "Por mes"]
        if lang == "es"
        else ["Summary", "Performance", "By direction", "By hour", "By month"]
    )
    for tab in tabs:
        btn = page.locator(".tab-row button", has_text=tab)
        if btn.count():
            btn.first.click()
            page.wait_for_timeout(220)
            _wait_idle(dashboard)
            _assert_no_wcag(page, axe, f"{context}/stats/{tab}")
    calendar_label = "Calendario de resultados" if lang == "es" else "Results calendar"
    page.locator(f'table[aria-label="{calendar_label}"]').wait_for(state="visible", timeout=5000)

    mc_btn = page.locator("button", has_text="Simular" if lang == "es" else "Simulate").last
    if mc_btn.count():
        mock_result = {
            "simulations": 2000,
            "horizon_sessions": 60,
            "block_sessions": 20,
            "risk_per_trade": 250,
            "max_loss": 500,
            "profit_target": 1000,
            "p_max_loss": 0.25,
            "p_target": 0.5,
            "p_neither": 0.25,
            "expected_max_drawdown": 420.5,
            "expected_max_drawdown_r": 1.68,
            "p95_max_drawdown": 800.0,
            "worst_max_drawdown": 1200.0,
            "expected_final_pnl": 350.25,
            "mean_trades": 12.4,
            "sessions": 40,
            "trades": 120,
        }

        def fulfill_montecarlo(route):
            route.fulfill(status=200, content_type="application/json", body=json.dumps(mock_result))

        page.route("**/api/stats/montecarlo", fulfill_montecarlo)
        try:
            mc_btn.click()
            page.locator('[role="progressbar"]').first.wait_for(state="visible", timeout=15000)
            _wait_idle(dashboard)
            _assert_no_wcag(page, axe, f"{context}/montecarlo-result")
            page.locator('input[type="number"]').first.fill("0")
            mc_btn.click()
            error_text = (
                "Escribe números positivos en riesgo, pérdida máxima y objetivo."
                if lang == "es"
                else "Enter positive numbers for risk, max loss and target."
            )
            page.get_by_text(error_text, exact=True).wait_for(state="visible", timeout=5000)
            _assert_no_wcag(page, axe, f"{context}/montecarlo-error")
        finally:
            page.unroute("**/api/stats/montecarlo", fulfill_montecarlo)


def _audit_config(page, axe: Axe, dashboard: Dashboard, context: str, lang: str = "es") -> None:
    tabs = (
        ["Estrategia", "Riesgo", "Horarios", "Instrumentos", "Avanzado"]
        if lang == "es"
        else ["Strategy", "Risk", "Schedule", "Instruments", "Advanced"]
    )
    for tab in tabs:
        btn = page.locator(".tab-row button", has_text=tab)
        if btn.count():
            btn.first.click()
            page.wait_for_timeout(260)
            _wait_idle(dashboard)
            _assert_no_wcag(page, axe, f"{context}/config/{tab}")
    titles = (
        ["Notificaciones", "Salud del sistema", "Copia de seguridad"]
        if lang == "es"
        else ["Notifications", "System health", "Backup"]
    )
    for title in titles:
        page.get_by_role("heading", name=title, exact=True).wait_for(state="visible", timeout=10000)


def _audit_trades_tabs(page, axe: Axe, dashboard: Dashboard, context: str, lang: str = "es") -> None:
    tabs = (
        ["Posiciones abiertas", "Órdenes pendientes", "Operaciones cerradas"]
        if lang == "es"
        else ["Open positions", "Pending orders", "Closed trades"]
    )
    for tab in tabs:
        btn = page.locator(".tab-row button", has_text=tab)
        if btn.count():
            btn.first.click()
            page.wait_for_timeout(220)
            _wait_idle(dashboard)
            _assert_no_wcag(page, axe, f"{context}/trades/{tab}")


def _audit_help(page, axe: Axe, dashboard: Dashboard, context: str) -> None:
    faq = page.locator("button[aria-controls^='faq-panel-']").first
    if faq.count():
        faq.click()
        page.wait_for_timeout(150)
        _assert_no_wcag(page, axe, f"{context}/help/faq-open")
    search = page.locator("#help-search")
    search.fill("zzzzzz")
    page.wait_for_timeout(200)
    _assert_no_wcag(page, axe, f"{context}/help/search-empty")
    search.fill("")
    page.wait_for_timeout(150)


def _audit_calculator_error(page, axe: Axe, dashboard: Dashboard, context: str) -> None:
    calc_input = page.locator('input[type="number"]').first
    if calc_input.count():
        calc_input.fill("0")
        page.wait_for_timeout(250)
        _assert_no_wcag(page, axe, f"{context}/calculator-error")


def _audit_shortcuts_dialog(page, axe: Axe, dashboard: Dashboard, context: str, lang: str = "es") -> None:
    label = "Atajos de teclado" if lang == "es" else "Keyboard shortcuts"
    page.locator(f'button[aria-label="{label}"]').first.click()
    dialog = page.get_by_role("dialog")
    dialog.wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)
    _assert_no_wcag(page, axe, f"{context}/shortcuts-dialog")
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden", timeout=5000)


def test_pages_have_no_wcag_violations(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    _warm_update_cache(dashboard.base_url)
    dashboard.open()
    axe = Axe()

    for theme_label, theme_value in THEMES:
        _set_theme(page, theme_label, theme_value)

        set_mode(page, "Avanzado")
        wait_nav(page, NAV_AVANZADO)
        click_nav(page, "Inicio")
        wait_heading(page, "Inicio")
        for label, heading in ADVANCED_PAGES:
            click_nav(page, label)
            wait_heading(page, heading)
            _wait_idle(dashboard)
            page.wait_for_timeout(120)
            _assert_no_wcag(page, axe, f"{theme_value}/avanzado/{label}")
            if label == "Estadísticas":
                _audit_stats(page, axe, dashboard, f"{theme_value}/avanzado/{label}")
            elif label == "Configuración":
                _audit_config(page, axe, dashboard, f"{theme_value}/avanzado/{label}")
            elif label == "Operaciones":
                _audit_trades_tabs(page, axe, dashboard, f"{theme_value}/avanzado/{label}")
            elif label == "Ayuda":
                _audit_help(page, axe, dashboard, f"{theme_value}/avanzado/{label}")
        _audit_shortcuts_dialog(page, axe, dashboard, f"{theme_value}/avanzado", "es")

        set_mode(page, "Básico")
        wait_nav(page, NAV_BASICO)
        click_nav(page, "Inicio")
        wait_heading(page, "Tu bot, en simple")
        for label, heading in BASIC_PAGES:
            click_nav(page, label)
            wait_heading(page, heading)
            _wait_idle(dashboard)
            page.wait_for_timeout(120)
            _assert_no_wcag(page, axe, f"{theme_value}/basico/{label}")
            if label == "Operaciones":
                _audit_calculator_error(page, axe, dashboard, f"{theme_value}/basico/{label}")

    dashboard.assert_clean("accesibilidad")


def test_english_pages_have_no_wcag_violations(dashboard: Dashboard) -> None:
    page = dashboard.page
    _warm_update_cache(dashboard.base_url)
    axe = Axe()

    for theme in ("papel", "noche"):
        _load_prefs(dashboard, theme=theme, lang="en", mode="avanzado", width=1280, height=800)
        for label, heading in EN_ADVANCED_PAGES:
            _click_nav(page, label)
            wait_heading(page, heading)
            _wait_idle(dashboard)
            page.wait_for_timeout(120)
            _assert_no_wcag(page, axe, f"en/{theme}/avanzado/{label}")
            if label == "Stats":
                _audit_stats(page, axe, dashboard, f"en/{theme}/avanzado/{label}", "en")
            elif label == "Settings":
                _audit_config(page, axe, dashboard, f"en/{theme}/avanzado/{label}", "en")
            elif label == "Trades":
                _audit_trades_tabs(page, axe, dashboard, f"en/{theme}/avanzado/{label}", "en")
            elif label == "Help":
                _audit_help(page, axe, dashboard, f"en/{theme}/avanzado/{label}")
        _audit_shortcuts_dialog(page, axe, dashboard, f"en/{theme}/avanzado", "en")

        _set_mode(page, "Basic")
        wait_nav(page, EN_NAV_BASICO)
        _click_nav(page, "Home")
        wait_heading(page, "Your bot, in plain words")
        for label, heading in EN_BASIC_PAGES:
            _click_nav(page, label)
            wait_heading(page, heading)
            _wait_idle(dashboard)
            page.wait_for_timeout(120)
            _assert_no_wcag(page, axe, f"en/{theme}/basico/{label}")
            if label == "Trades":
                _audit_calculator_error(page, axe, dashboard, f"en/{theme}/basico/{label}")

    dashboard.assert_clean("accesibilidad EN")


def test_mobile_pages_have_no_wcag_violations(dashboard: Dashboard) -> None:
    page = dashboard.page
    _warm_update_cache(dashboard.base_url)
    axe = Axe()

    for lang in ("es", "en"):
        advanced = ADVANCED_PAGES if lang == "es" else EN_ADVANCED_PAGES
        basic = BASIC_PAGES if lang == "es" else EN_BASIC_PAGES
        nav_advanced = NAV_AVANZADO if lang == "es" else EN_NAV_AVANZADO
        nav_basic = NAV_BASICO if lang == "es" else EN_NAV_BASICO
        mode_advanced = "Avanzado" if lang == "es" else "Advanced"
        mode_basic = "Básico" if lang == "es" else "Basic"
        home_label = "Inicio" if lang == "es" else "Home"
        home_heading = "Inicio" if lang == "es" else "Home"
        basic_home_heading = "Tu bot, en simple" if lang == "es" else "Your bot, in plain words"
        for theme in ("papel", "noche"):
            _load_prefs(dashboard, theme=theme, lang=lang, mode="avanzado", width=390, height=844)
            for label, heading in advanced:
                _click_nav(page, label, mobile=True)
                wait_heading(page, heading)
                _wait_idle(dashboard)
                page.wait_for_timeout(120)
                _assert_no_wcag(page, axe, f"mobile/{lang}/{theme}/avanzado/{label}")
                if label in ("Estadísticas", "Stats"):
                    _audit_stats(page, axe, dashboard, f"mobile/{lang}/{theme}/avanzado/{label}", lang)
                elif label in ("Configuración", "Settings"):
                    _audit_config(page, axe, dashboard, f"mobile/{lang}/{theme}/avanzado/{label}", lang)
                elif label in ("Operaciones", "Trades"):
                    _audit_trades_tabs(page, axe, dashboard, f"mobile/{lang}/{theme}/avanzado/{label}", lang)
                elif label in ("Ayuda", "Help"):
                    _audit_help(page, axe, dashboard, f"mobile/{lang}/{theme}/avanzado/{label}")
            _audit_shortcuts_dialog(page, axe, dashboard, f"mobile/{lang}/{theme}/avanzado", lang)

            _set_mode(page, mode_basic, mobile=True)
            wait_nav(page, nav_basic)
            _click_nav(page, home_label, mobile=True)
            wait_heading(page, basic_home_heading)
            for label, heading in basic:
                _click_nav(page, label, mobile=True)
                wait_heading(page, heading)
                _wait_idle(dashboard)
                page.wait_for_timeout(120)
                _assert_no_wcag(page, axe, f"mobile/{lang}/{theme}/basico/{label}")
                if label in ("Operaciones", "Trades"):
                    _audit_calculator_error(page, axe, dashboard, f"mobile/{lang}/{theme}/basico/{label}")

            _open_drawer(page)
            _assert_no_wcag(page, axe, f"mobile/{lang}/{theme}/drawer-open")
            page.keyboard.press("Escape")
            page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)

    dashboard.assert_clean("accesibilidad móvil")


def test_shortcuts_dialog_has_no_wcag_violations(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    _warm_update_cache(dashboard.base_url)
    dashboard.open()
    axe = Axe()

    trigger = page.locator('button[aria-label="Atajos de teclado"]')
    trigger.click()
    dialog = page.get_by_role("dialog")
    dialog.wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)
    _assert_no_wcag(page, axe, "diálogo de atajos")

    for _ in range(12):
        page.keyboard.press("Tab")
        info = _active(page)
        assert info and info["inModal"], f"el foco salió del diálogo de atajos: {info}"

    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden", timeout=5000)
    page.wait_for_timeout(150)
    info = _active(page)
    assert info and info["ariaLabel"] == "Atajos de teclado", f"el foco no volvió al botón: {info}"

    page.locator(".topbar .lang-switch button", has_text="EN").click()
    page.wait_for_timeout(200)
    trigger_en = page.locator('button[aria-label="Keyboard shortcuts"]')
    trigger_en.click()
    dialog.wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)
    _assert_no_wcag(page, axe, "shortcuts dialog EN")
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden", timeout=5000)
    dashboard.assert_clean("diálogo de atajos")


ACTIVE_JS = """() => {
  const el = document.activeElement;
  if (!el) return null;
  const style = getComputedStyle(el);
  const track = el.matches('.switch input') ? el.nextElementSibling : null;
  const trackStyle = track ? getComputedStyle(track) : null;
  return {
    tag: el.tagName,
    id: el.id || '',
    cls: String(el.className || ''),
    ariaLabel: el.getAttribute('aria-label') || '',
    text: (el.innerText || el.textContent || '').trim().slice(0, 60),
    visible: !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length),
    outline: style.outlineStyle + ' ' + style.outlineWidth,
    boxShadow: style.boxShadow,
    trackOutline: trackStyle ? trackStyle.outlineStyle + ' ' + trackStyle.outlineWidth : '',
    trackShadow: trackStyle ? trackStyle.boxShadow : '',
    inMain: !!el.closest('main.content'),
    inSidebar: !!el.closest('.sidebar'),
    inModal: !!el.closest('.modal'),
  };
}"""


def _active(page) -> dict | None:
    return page.evaluate(ACTIVE_JS)


def _focus_visible(info: dict) -> bool:
    if info["tag"] in ("MAIN", "BODY"):
        return True
    if info["cls"].startswith("modal") or info["id"] == "contenido":
        return True

    def has_outline(value: str) -> bool:
        parts = value.split()
        return len(parts) >= 2 and parts[0] != "none" and not parts[1].startswith("0px")

    return (
        has_outline(info["outline"])
        or info["boxShadow"] not in ("none", "")
        or has_outline(info["trackOutline"])
        or info["trackShadow"] not in ("none", "")
    )


def _wait_status(base_url: str, expected: str, timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if get_json(base_url, "/api/status").get("status") == expected:
            return
        time.sleep(0.2)
    raise AssertionError(f"el motor no llegó a {expected} a tiempo")


def _wait_bars(base_url: str, minimum: int = 6, timeout: float = 20.0) -> list[dict]:
    deadline = time.monotonic() + timeout
    bars: list[dict] = []
    while time.monotonic() < deadline:
        bars = get_json(base_url, "/api/chart/history?limit=6000").get("bars") or []
        if len(bars) >= minimum:
            return bars
        time.sleep(0.2)
    raise AssertionError(f"el gráfico no recibió velas a tiempo ({len(bars)})")


def test_keyboard_walkthrough(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    _warm_update_cache(dashboard.base_url)
    dashboard.open()

    # Skip link: first tab stop, Enter moves focus to main content.
    page.keyboard.press("Tab")
    info = _active(page)
    assert info and "skip-link" in info["cls"], f"el skip link no es el primer tab: {info}"
    assert _focus_visible(info), f"el skip link no muestra foco visible: {info}"
    page.keyboard.press("Enter")
    page.wait_for_timeout(150)
    info = _active(page)
    assert info and info["id"] == "contenido", f"el skip link no enfocó el contenido: {info}"
    page.keyboard.press("Tab")
    info = _active(page)
    assert info and info["inMain"], f"el tab tras el skip link no entró al contenido: {info}"

    # Tab order and visible focus on every advanced page.
    set_mode(page, "Avanzado")
    wait_nav(page, NAV_AVANZADO)
    for label, heading in ADVANCED_PAGES:
        click_nav(page, label)
        wait_heading(page, heading)
        _wait_idle(dashboard)
        page.evaluate("() => { document.activeElement && document.activeElement.blur(); }")
        seen: set[tuple[str, str, str, str, str]] = set()
        for i in range(15):
            page.keyboard.press("Tab")
            info = _active(page)
            assert info, f"{label}: sin elemento activo en el tab {i}"
            key = (info["tag"], info["id"], info["cls"], info["ariaLabel"], info["text"])
            if key in seen:
                break
            seen.add(key)
            assert info["visible"], f"{label}: tab {i} enfocó un elemento invisible: {info}"
            assert _focus_visible(info), f"{label}: tab {i} sin foco visible: {info}"

    # Help search works with the keyboard and Escape clears it without losing focus.
    click_nav(page, "Ayuda")
    wait_heading(page, "Ayuda")
    _wait_idle(dashboard)
    search = page.locator("#help-search")
    search.focus()
    page.keyboard.type("telegram")
    page.wait_for_timeout(250)
    hint = page.locator("#help-search-hint").inner_text()
    assert "resultados" in hint, f"la búsqueda de ayuda no actualizó el estado: {hint}"
    faq = page.locator("button[aria-controls^='faq-panel-']").first
    assert faq.get_attribute("aria-expanded") == "true", "la búsqueda no abrió la pregunta frecuente"
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    assert search.input_value() == "", "Escape no limpió la búsqueda de ayuda"
    info = _active(page)
    assert info and info["id"] == "help-search", f"Escape perdió el foco en la búsqueda: {info}"

    # Chart shortcuts: crosshair moves, Escape clears it, focus stays and Tab leaves the chart.
    try:
        post_json(dashboard.base_url, "/api/bot/start")
        _wait_status(dashboard.base_url, "running")
        bars = _wait_bars(dashboard.base_url)
        assert len(bars) >= 6
        post_json(dashboard.base_url, "/api/bot/stop")
        _wait_status(dashboard.base_url, "stopped")
    finally:
        post_json(dashboard.base_url, "/api/bot/stop")

    click_nav(page, "Gráfico")
    wait_heading(page, "Gráfico")
    _wait_idle(dashboard)
    page.locator(".segmented button", has_text="1m").click()
    page.wait_for_timeout(300)
    page.locator(".chart-ohlc-time").first.wait_for(state="visible", timeout=15000)
    shell = page.locator(".chart-shell")
    shell.focus()
    page.wait_for_timeout(150)
    info = _active(page)
    assert info and "chart-shell" in info["cls"], f"el gráfico no tomó el foco: {info}"
    before = page.locator(".chart-ohlc-time").inner_text()
    tag_before = page.locator(".chart-ohlc-tag").inner_text()
    page.keyboard.press("ArrowLeft")
    page.wait_for_timeout(150)
    left = page.locator(".chart-ohlc-time").inner_text()
    tag_left = page.locator(".chart-ohlc-tag").inner_text()
    assert left != before, "ArrowLeft no movió el cursor del gráfico"
    assert tag_left != tag_before, "ArrowLeft no activó el cursor del gráfico"
    page.keyboard.press("Home")
    page.wait_for_timeout(150)
    home = page.locator(".chart-ohlc-time").inner_text()
    assert home != left, "Home no movió el cursor a la primera vela"
    page.keyboard.press("End")
    page.wait_for_timeout(150)
    end = page.locator(".chart-ohlc-time").inner_text()
    assert end != home, "End no movió el cursor a la última vela"
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)
    assert page.locator(".chart-ohlc-tag").inner_text() == tag_before, "Escape no limpió el cursor"
    info = _active(page)
    assert info and "chart-shell" in info["cls"], f"el gráfico perdió el foco tras los atajos: {info}"
    page.keyboard.press("Tab")
    page.wait_for_timeout(150)
    info = _active(page)
    assert info and "chart-shell" not in info["cls"], f"el gráfico atrapó el foco en Tab: {info}"

    # Modals: focus stays inside and Escape restores it to the trigger.
    click_nav(page, "Configuración")
    wait_heading(page, "Configuración")
    _wait_idle(dashboard)
    reset_btn = page.get_by_role("button", name="Restaurar valores", exact=True)
    reset_btn.focus()
    page.keyboard.press("Enter")
    dialog = page.get_by_role("dialog")
    dialog.wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)
    info = _active(page)
    assert info and info["inModal"], f"el modal de reinicio no tomó el foco: {info}"
    for _ in range(10):
        page.keyboard.press("Tab")
        info = _active(page)
        assert info and info["inModal"], f"el foco salió del modal de reinicio: {info}"
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden", timeout=5000)
    page.wait_for_timeout(150)
    info = _active(page)
    assert info and "Restaurar valores" in info["text"], f"el modal no devolvió el foco: {info}"

    page.locator(".tab-row button", has_text="Avanzado").click()
    page.wait_for_timeout(350)
    _wait_idle(dashboard)
    page.locator('input[type="file"]').set_input_files(
        {"name": "backup.zip", "mimeType": "application/zip", "buffer": b"PK\x05\x06" + b"\x00" * 18}
    )
    dialog.wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)
    info = _active(page)
    assert info and info["inModal"], f"el modal de copia no tomó el foco: {info}"
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden", timeout=5000)
    page.wait_for_timeout(150)
    info = _active(page)
    assert info and info["visible"] and info["tag"] != "INPUT", f"el modal de copia no devolvió el foco: {info}"

    click_nav(page, "Operaciones")
    wait_heading(page, "Operaciones")
    _wait_idle(dashboard)
    cancel_btn = page.get_by_role("button", name="Cancelar órdenes", exact=True)
    cancel_btn.focus()
    page.keyboard.press("Enter")
    dialog.wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)
    page.keyboard.press("Escape")
    dialog.wait_for(state="hidden", timeout=5000)
    page.wait_for_timeout(150)
    info = _active(page)
    assert info and "Cancelar órdenes" in info["text"], f"el modal de órdenes no devolvió el foco: {info}"

    # Mobile drawer: focus trap, Escape restores focus, navigation closes it.
    page.set_viewport_size({"width": 390, "height": 844})
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    page.locator("h1.page-title").first.wait_for(state="visible", timeout=15000)
    _wait_idle(dashboard)
    menu = page.locator(".menu-btn")
    menu.focus()
    page.keyboard.press("Enter")
    page.locator(".sidebar.open").wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(250)
    info = _active(page)
    assert info and "sidebar-close" in info["cls"], f"el drawer no enfocó el botón de cerrar: {info}"
    for i in range(25):
        page.keyboard.press("Tab")
        info = _active(page)
        assert info and info["inSidebar"], f"el drawer dejó escapar el foco en el tab {i}: {info}"
    page.keyboard.press("Escape")
    page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)
    page.wait_for_timeout(200)
    info = _active(page)
    assert info and "menu-btn" in info["cls"], f"Escape no devolvió el foco al menú: {info}"

    menu.focus()
    page.keyboard.press("Enter")
    page.locator(".sidebar.open").wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(250)
    page.locator('.nav-item[aria-label="Ayuda"]').focus()
    page.keyboard.press("Enter")
    page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)
    wait_heading(page, "Ayuda")
    page.wait_for_timeout(200)
    info = _active(page)
    assert info and not info["inSidebar"], f"el foco quedó en el drawer cerrado: {info}"

    dashboard.assert_clean("teclado")
