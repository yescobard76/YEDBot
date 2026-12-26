"""End-to-end tests for the panel themes: default, picker, persistence, axe and print."""

from __future__ import annotations

import re

from axe_playwright_python.sync_playwright import Axe

from support import (
    NAV_AVANZADO,
    Dashboard,
    click_nav,
    set_mode,
    wait_heading,
    wait_nav,
)

WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]

THEMES = [
    ("Papel", "papel", "#f6f1e6", "solid"),
    ("Menta", "menta", "#eefaf3", "solid"),
    ("Cielo", "cielo", "#eef6ff", "solid"),
    ("Durazno", "durazno", "#fff3ea", "solid"),
    ("Atardecer", "atardecer", "#ffe9d6", "gradient"),
    ("Mar", "mar", "#e6f7fb", "gradient"),
    ("Selva", "selva", "#eef8e4", "gradient"),
    ("Noche", "noche", "#0b1220", "dark"),
]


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


def _select_theme(page, name: str, theme_id: str) -> None:
    page.locator(".theme-trigger").click()
    page.locator(".theme-popover").wait_for(state="visible", timeout=5000)
    page.locator(f'.theme-popover .theme-option:has-text("{name}")').click()
    page.keyboard.press("Escape")
    page.locator(".theme-popover").wait_for(state="hidden", timeout=5000)
    page.wait_for_function(
        "(theme) => document.documentElement.getAttribute('data-theme') === theme",
        arg=theme_id,
        timeout=5000,
    )


def _meta_theme_color(page) -> str | None:
    return page.locator('meta[name="theme-color"]').get_attribute("content")


def _has_image(value: str) -> bool:
    return value.replace("none", "").replace(",", "").strip() != ""


def _rgb(hex_color: str) -> str:
    raw = hex_color.lstrip("#")
    r, g, b = (int(raw[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgb({r}, {g}, {b})"


def _parse_rgb(value: str) -> tuple[int, int, int]:
    match = re.search(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", value)
    assert match, f"color no reconocido: {value}"
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def _luminance(rgb: tuple[int, int, int]) -> float:
    channels = []
    for value in rgb:
        channel = value / 255
        channels.append(channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def _contrast(a: str, b: str) -> float:
    la = _luminance(_parse_rgb(a))
    lb = _luminance(_parse_rgb(b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


CHART_TOKENS_JS = """() => {
  const root = getComputedStyle(document.documentElement);
  const resolve = (value) => {
    const probe = document.createElement('span');
    probe.style.color = value;
    document.body.appendChild(probe);
    const rgb = getComputedStyle(probe).color;
    probe.remove();
    return rgb;
  };
  const tokens = ['--chart-up', '--chart-down', '--chart-equity', '--chart-text', '--chart-grid', '--surface', '--bg'];
  const out = {};
  for (const token of tokens) out[token] = resolve(root.getPropertyValue(token).trim());
  return out;
}"""


def test_default_theme_is_light_even_with_dark_system(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(color_scheme="dark", reduced_motion="reduce")
    dashboard.open()

    assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "papel"
    assert page.evaluate("() => document.documentElement.style.colorScheme") == "light"
    assert _meta_theme_color(page) == "#f6f1e6"
    body_bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    assert body_bg == _rgb("#f6f1e6"), body_bg
    assert not _has_image(page.evaluate("() => getComputedStyle(document.body).backgroundImage"))
    dashboard.assert_clean("tema por defecto")


def test_theme_picker_changes_theme_and_persists(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    dashboard.open()

    trigger = page.locator(".theme-trigger")
    trigger.click()
    popover = page.locator(".theme-popover")
    popover.wait_for(state="visible", timeout=5000)
    radios = popover.locator(".theme-option")
    assert radios.count() == 8
    heights = radios.evaluate_all("els => els.map((el) => el.getBoundingClientRect().height)")
    assert all(height >= 44 for height in heights), heights
    assert popover.locator('input[type="radio"]:checked').get_attribute("value") == "papel"

    popover.locator('.theme-option:has-text("Atardecer")').click()
    page.wait_for_function(
        "() => document.documentElement.getAttribute('data-theme') === 'atardecer'", timeout=5000
    )
    assert _meta_theme_color(page) == "#ffe9d6"
    assert page.evaluate("() => localStorage.getItem('yed.ui.theme')") == "atardecer"
    assert "gradient(" in page.evaluate("() => getComputedStyle(document.body).backgroundImage")
    page.keyboard.press("Escape")
    popover.wait_for(state="hidden", timeout=5000)

    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    page.locator("h1.page-title").first.wait_for(state="visible", timeout=15000)
    dashboard.wait_idle()
    assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "atardecer"
    assert _meta_theme_color(page) == "#ffe9d6"

    _select_theme(page, "Noche", "noche")
    assert _meta_theme_color(page) == "#0b1220"
    assert page.evaluate("() => document.documentElement.style.colorScheme") == "dark"
    page.wait_for_function(
        "(bg) => getComputedStyle(document.body).backgroundColor === bg",
        arg=_rgb("#0b1220"),
        timeout=3000,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".app", timeout=15000)
    page.locator("h1.page-title").first.wait_for(state="visible", timeout=15000)
    dashboard.wait_idle()
    assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "noche"
    assert _meta_theme_color(page) == "#0b1220"
    dashboard.assert_clean("selector de temas")


def test_theme_picker_keyboard(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    dashboard.open()

    trigger = page.locator(".theme-trigger")
    trigger.focus()
    page.keyboard.press("Enter")
    popover = page.locator(".theme-popover")
    popover.wait_for(state="visible", timeout=5000)
    page.keyboard.press("Tab")
    focused = page.evaluate(
        "() => ({ value: document.activeElement && document.activeElement.value, type: document.activeElement && document.activeElement.type })"
    )
    assert focused == {"value": "papel", "type": "radio"}, focused
    page.keyboard.press("ArrowDown")
    page.wait_for_function(
        "() => document.documentElement.getAttribute('data-theme') === 'menta'", timeout=5000
    )
    assert page.evaluate("() => localStorage.getItem('yed.ui.theme')") == "menta"
    page.keyboard.press("Escape")
    popover.wait_for(state="hidden", timeout=5000)
    assert page.evaluate("() => document.activeElement && document.activeElement.className.includes('theme-trigger')")
    dashboard.assert_clean("teclado de temas")


def test_all_themes_have_no_wcag_violations_and_readable_charts(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    dashboard.open()
    axe = Axe()
    set_mode(page, "Avanzado")
    wait_nav(page, NAV_AVANZADO)
    click_nav(page, "Inicio")
    wait_heading(page, "Inicio")
    dashboard.wait_idle()

    for name, theme_id, color, kind in THEMES:
        _select_theme(page, name, theme_id)
        assert _meta_theme_color(page) == color, f"{theme_id}: theme-color"
        page.wait_for_function(
            "(bg) => getComputedStyle(document.body).backgroundColor === bg",
            arg=_rgb(color),
            timeout=3000,
        )
        body = page.evaluate(
            "() => ({ bg: getComputedStyle(document.body).backgroundColor, image: getComputedStyle(document.body).backgroundImage })"
        )
        assert body["bg"] == _rgb(color), f"{theme_id}: body bg {body['bg']}"
        if kind in ("gradient", "dark"):
            assert "gradient(" in body["image"], f"{theme_id}: gradient missing"
        else:
            assert not _has_image(body["image"]), f"{theme_id}: unexpected background image"

        dashboard.wait_idle()
        page.wait_for_timeout(120)
        _assert_no_wcag(page, axe, f"tema {theme_id}/inicio")

        click_nav(page, "Estadísticas")
        wait_heading(page, "Estadísticas y rendimiento")
        dashboard.wait_idle()
        page.wait_for_timeout(150)
        _assert_no_wcag(page, axe, f"tema {theme_id}/estadisticas")

        chart = page.evaluate(CHART_TOKENS_JS)
        for token in ("--chart-up", "--chart-down", "--chart-equity", "--chart-text"):
            for bg in ("--surface", "--bg"):
                ratio = _contrast(chart[token], chart[bg])
                assert ratio >= 4.5, f"{theme_id}: {token} sobre {bg} = {ratio:.2f}"
        assert "0.08" in chart["--chart-grid"], f"{theme_id}: --chart-grid {chart['--chart-grid']}"

        click_nav(page, "Inicio")
        wait_heading(page, "Inicio")
        dashboard.wait_idle()

    dashboard.assert_clean("temas y accesibilidad")


def test_mobile_theme_picker_and_print(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.set_viewport_size({"width": 390, "height": 844})
    page.emulate_media(reduced_motion="reduce")
    dashboard.open()
    axe = Axe()

    page.locator(".menu-btn").click()
    page.locator(".sidebar.open").wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)
    picker = page.locator(".sidebar-theme-picker .theme-picker")
    picker.wait_for(state="visible", timeout=5000)
    options = picker.locator(".theme-option")
    assert options.count() == 8
    heights = options.evaluate_all("els => els.map((el) => el.getBoundingClientRect().height)")
    assert all(height >= 44 for height in heights), heights
    _assert_no_wcag(page, axe, "móvil/drawer con selector de temas")

    picker.locator('.theme-option:has-text("Noche")').click()
    page.wait_for_function(
        "() => document.documentElement.getAttribute('data-theme') === 'noche'", timeout=5000
    )
    assert page.evaluate("() => localStorage.getItem('yed.ui.theme')") == "noche"
    assert page.locator(".sidebar.open").is_visible()
    _assert_no_wcag(page, axe, "móvil/drawer con Noche")
    page.keyboard.press("Escape")
    page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)

    page.emulate_media(media="print")
    page.wait_for_function(
        "() => getComputedStyle(document.body).backgroundColor === 'rgb(255, 255, 255)'",
        timeout=3000,
    )
    printed = page.evaluate(
        "() => ({ bg: getComputedStyle(document.body).backgroundColor, image: getComputedStyle(document.body).backgroundImage, token: getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() })"
    )
    assert printed["bg"] == "rgb(255, 255, 255)", printed
    assert not _has_image(printed["image"]), printed
    assert printed["token"] == "#ffffff", printed
    dashboard.assert_clean("temas móvil e impresión")


def test_print_hides_chrome_on_panel_pages(dashboard: Dashboard) -> None:
    page = dashboard.page
    page.emulate_media(reduced_motion="reduce")
    dashboard.open()

    page.emulate_media(media="print")
    page.wait_for_timeout(150)
    assert not page.locator(".sidebar").is_visible()
    assert not page.locator(".topbar").is_visible()
    assert not page.locator(".legal-footer").is_visible()
    assert page.locator("h1.page-title").is_visible()
    page.emulate_media(media="screen")
    page.wait_for_timeout(100)
    assert page.locator(".sidebar").is_visible()

    set_mode(page, "Avanzado")
    wait_nav(page, NAV_AVANZADO)
    click_nav(page, "Datos")
    wait_heading(page, "Datos")
    dashboard.wait_idle()
    page.emulate_media(media="print")
    page.wait_for_timeout(150)
    assert not page.locator(".sidebar").is_visible()
    assert not page.locator(".topbar").is_visible()
    assert page.locator("h1.page-title").is_visible()
    page.emulate_media(media="screen")
    dashboard.assert_clean("impresión")
