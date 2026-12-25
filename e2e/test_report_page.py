"""End-to-end tests for the Reporte (period report) page."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

from axe_playwright_python.sync_playwright import Axe

from support import Dashboard, click_nav, get_json, set_mode, wait_heading, wait_nav, NAV_AVANZADO

ET = ZoneInfo("America/New_York")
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


def _month_bounds(now: datetime) -> tuple[str, str]:
    start = now.replace(day=1)
    return start.strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")


def _previous_month_bounds(now: datetime) -> tuple[str, str]:
    last = now.replace(day=1) - timedelta(days=1)
    first = last.replace(day=1)
    return first.strftime("%Y-%m-%d"), last.strftime("%Y-%m-%d")


def _trade(
    trade_id: str,
    exit_ts: int,
    pnl: float,
    fees: float,
    *,
    direction: str = "long",
    exit_reason: str = "take_profit",
    r_multiple: float = 2.0,
) -> dict:
    return {
        "id": trade_id,
        "mode": "paper",
        "symbol": "MNQ",
        "direction": direction,
        "qty": 1,
        "entry_ts": exit_ts - 600,
        "entry_price": 20000.0,
        "exit_ts": exit_ts,
        "exit_price": 20100.0,
        "stop": 19950.0,
        "target": 20150.0,
        "pnl": pnl,
        "gross_pnl": pnl + fees,
        "fees": fees,
        "r_multiple": r_multiple,
        "risk_amount": 100.0,
        "signal_type": "ORB",
        "entry_reason": "ORB breakout",
        "exit_reason": exit_reason,
        "duration_sec": 600,
        "notes": "",
        "tags": [],
        "screenshot": "",
    }


def _fixture_trades() -> list[dict]:
    now = datetime.now(ET)
    base = now.replace(day=1, hour=10, minute=0, second=0, microsecond=0)
    prev = (now.replace(day=1) - timedelta(days=1)).replace(
        hour=10, minute=0, second=0, microsecond=0
    )
    return [
        _trade("t1", int(base.timestamp()), 200.0, 2.0, r_multiple=2.0),
        _trade(
            "t2",
            int((base + timedelta(hours=1)).timestamp()),
            -50.0,
            1.5,
            direction="short",
            exit_reason="stop_loss",
            r_multiple=-1.0,
        ),
        _trade(
            "t3",
            int((base + timedelta(hours=2)).timestamp()),
            100.0,
            2.5,
            exit_reason="session_close",
            r_multiple=1.0,
        ),
        _trade("t4", int(prev.timestamp()), 500.0, 2.0, r_multiple=3.0),
    ]


def _mock_trades(page, trades: list[dict]) -> list[dict]:
    requests: list[dict] = []

    def handler(route):
        url = route.request.url
        query = parse_qs(urlparse(url).query)
        requests.append(query)
        date_from = (query.get("date_from") or [None])[0]
        date_to = (query.get("date_to") or [None])[0]
        limit = int((query.get("limit") or ["500"])[0])
        offset = int((query.get("offset") or ["0"])[0])
        filtered = []
        for trade in trades:
            day = datetime.fromtimestamp(trade["exit_ts"], ET).strftime("%Y-%m-%d")
            if date_from and day < date_from:
                continue
            if date_to and day > date_to:
                continue
            filtered.append(trade)
        filtered.sort(key=lambda item: item["exit_ts"], reverse=True)
        items = filtered[offset : offset + limit]
        route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps(
                {"items": items, "total": len(filtered), "limit": limit, "offset": offset}
            ),
        )

    page.route(re.compile(r"/api/trades\?"), handler)
    return requests


def _metric(page, label: str) -> str:
    label_el = page.locator(".metric-label").filter(
        has_text=re.compile(f"^{re.escape(label)}$")
    )
    return label_el.locator("xpath=..").locator(".metric-value").inner_text().strip()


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


def _open_report(page, mobile: bool = False) -> None:
    if mobile:
        page.locator(".menu-btn").click()
        page.locator(".sidebar.open").wait_for(state="visible", timeout=5000)
        page.wait_for_timeout(150)
    page.locator('.nav-item[aria-label="Reporte"]').click()
    if mobile:
        page.locator(".sidebar.open").wait_for(state="hidden", timeout=5000)
    wait_heading(page, "Reporte")


def test_report_page_opens_from_sidebar_palette_and_shortcut(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    wait_nav(page, NAV_AVANZADO)

    click_nav(page, "Reporte")
    wait_heading(page, "Reporte")
    dashboard.wait_idle()
    assert page.locator('.nav-item[aria-label="Reporte"]').get_attribute("aria-current") == "page"
    assert page.get_by_text("Cómo va el bot en el periodo que elijas.", exact=True).is_visible()
    assert page.get_by_role("button", name="Imprimir / PDF", exact=True).is_enabled()
    assert page.get_by_role("button", name="Descargar CSV", exact=True).is_disabled()
    assert page.get_by_role("button", name="Este mes", exact=True).get_attribute("aria-pressed") == "true"
    assert page.get_by_role("button", name="Mes pasado", exact=True).is_visible()
    assert page.get_by_role("button", name="Últimos 3 meses", exact=True).is_visible()
    assert page.get_by_role("button", name="Todo", exact=True).is_visible()
    assert page.get_by_text("Aún no hay operaciones en este periodo", exact=True).is_visible()

    now = datetime.now(ET)
    month_from, month_to = _month_bounds(now)
    assert page.get_by_test_id("report-range").inner_text().strip() == f"{month_from} → {month_to} (ET)"

    page.get_by_role("button", name="Mes pasado", exact=True).click()
    dashboard.wait_idle()
    prev_from, prev_to = _previous_month_bounds(now)
    assert page.get_by_role("button", name="Mes pasado", exact=True).get_attribute("aria-pressed") == "true"
    assert page.get_by_test_id("report-range").inner_text().strip() == f"{prev_from} → {prev_to} (ET)"
    assert page.get_by_text("Aún no hay operaciones en este periodo", exact=True).is_visible()

    page.get_by_role("button", name="Todo", exact=True).click()
    dashboard.wait_idle()
    assert page.get_by_test_id("report-range").inner_text().strip() == "Todo el historial"
    assert page.get_by_text("Aún no hay operaciones en este periodo", exact=True).is_visible()

    click_nav(page, "Inicio")
    wait_heading(page, "Inicio")
    page.keyboard.press("r")
    wait_heading(page, "Reporte")
    dashboard.wait_idle()

    click_nav(page, "Inicio")
    wait_heading(page, "Inicio")
    page.keyboard.press("Control+k")
    page.get_by_role("dialog", name="Paleta de comandos").wait_for(state="visible", timeout=5000)
    combo = page.get_by_role("combobox", name="Buscar comandos")
    combo.fill("reporte")
    option = page.get_by_role("option", name="Reporte", exact=True)
    option.wait_for(state="visible", timeout=5000)
    page.keyboard.press("Enter")
    wait_heading(page, "Reporte")
    dashboard.wait_idle()

    page.locator(".topbar .lang-switch button", has_text="EN").click()
    wait_heading(page, "Report")
    dashboard.wait_idle()
    assert page.get_by_text("How the bot is doing in the period you pick.", exact=True).is_visible()
    assert page.get_by_role("button", name="Print / PDF", exact=True).is_visible()
    assert page.get_by_role("button", name="Download CSV", exact=True).is_visible()
    assert page.get_by_role("button", name="This month", exact=True).is_visible()
    assert page.get_by_role("button", name="Last month", exact=True).is_visible()
    assert page.get_by_role("button", name="Last 3 months", exact=True).is_visible()
    assert page.get_by_role("button", name="All", exact=True).is_visible()
    assert page.get_by_text("No trades in this period yet", exact=True).is_visible()
    page.locator(".topbar .lang-switch button", has_text="ES").click()
    wait_heading(page, "Reporte")
    dashboard.wait_idle()
    dashboard.assert_clean("reporte")


def test_report_page_shows_metrics_curve_table_csv_and_print(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    set_mode(page, "Avanzado")
    wait_heading(page, "Inicio")
    trades = _fixture_trades()
    requests = _mock_trades(page, trades)

    click_nav(page, "Reporte")
    wait_heading(page, "Reporte")
    dashboard.wait_idle()
    page.get_by_role("heading", name="Operaciones del periodo", exact=True).wait_for(
        state="visible", timeout=10000
    )

    status = get_json(dashboard.base_url, "/api/status")
    initial = float(status["risk"]["initial_capital"])
    max_dd_pct = f"{(50.0 / (initial + 200.0)) * 100:.2f}%"
    assert _metric(page, "Operaciones") == "3"
    assert _metric(page, "Ganadoras") == "2"
    assert _metric(page, "Perdedoras") == "1"
    assert _metric(page, "Win rate") == "66.7%"
    assert _metric(page, "Profit factor") == "6.00"
    assert _metric(page, "P&L neto") == "+$250.00"
    assert _metric(page, "Comisiones") == "$6.00"
    assert _metric(page, "Max drawdown") == max_dd_pct
    assert _metric(page, "Ganancia media") == "+$150.00"
    assert _metric(page, "Pérdida media") == "-$50.00"
    assert _metric(page, "Mejor operación") == "+$200.00"
    assert _metric(page, "Peor operación") == "-$50.00"

    chart = page.locator('svg[role="img"]')
    assert chart.count() == 1
    chart_label = chart.get_attribute("aria-label") or ""
    assert "Curva de equity: inicio" in chart_label
    assert "3 operaciones" in chart_label
    assert page.get_by_text("Inicio: $25,000.00", exact=True).is_visible()
    assert page.get_by_text("Final: $25,250.00", exact=True).is_visible()

    region = page.locator('div[role="region"][aria-label="Tabla de operaciones del periodo"]')
    rows = region.locator("tbody tr")
    assert rows.count() == 3
    first = rows.nth(0).inner_text()
    second = rows.nth(1).inner_text()
    third = rows.nth(2).inner_text()
    assert "+$100.00" in first and "LARGA" in first and "Cierre de sesión" in first
    assert "-$50.00" in second and "CORTA" in second and "Stop loss" in second
    assert "+$200.00" in third and "LARGA" in third and "Take profit" in third
    latest_day = datetime.fromtimestamp(trades[2]["exit_ts"], ET).strftime("%Y-%m-%d")
    assert latest_day in first

    with page.expect_download() as download_info:
        page.get_by_role("button", name="Descargar CSV", exact=True).click()
    download = download_info.value
    today = datetime.now(ET).strftime("%Y-%m-%d")
    assert download.suggested_filename == f"yedbot_operaciones_{today}.csv"
    raw = Path(download.path()).read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    csv_lines = raw.decode("utf-8-sig").split("\r\n")
    assert csv_lines[0].startswith("Fecha;Hora;Instrumento;Direccion;Cantidad;Entrada;Salida;")
    assert "ResultadoUSD;Comisiones;R;DuracionSeg;" in csv_lines[0]
    assert len(csv_lines) == 5
    assert ";200.00;2.00;2.00;600;" in csv_lines[1]
    assert ";-50.00;1.50;-1.00;600;" in csv_lines[2]
    assert ";100.00;2.50;1.00;600;" in csv_lines[3]

    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed += 1; }; }")
    page.get_by_role("button", name="Imprimir / PDF", exact=True).click()
    assert page.evaluate("() => window.__printed") == 1

    page.evaluate("() => { const el = document.createElement('div'); el.id = 'test-update-strip'; el.className = 'update-strip'; el.textContent = 'update'; document.body.prepend(el); }")
    page.emulate_media(media="print")
    page.wait_for_timeout(150)
    assert not page.locator(".sidebar").is_visible()
    assert page.locator(".update-strip").evaluate_all("els => els.every(el => getComputedStyle(el).display === 'none')")
    assert not page.locator(".topbar").is_visible()
    assert not page.locator(".page-head").is_visible()
    print_head = page.locator("header").filter(has_text="Reporte de rendimiento")
    assert print_head.is_visible()
    head_text = print_head.inner_text()
    assert "YEDTradingBot" in head_text
    assert "Periodo: Este mes" in head_text
    assert "Generado" in head_text
    assert page.get_by_role("heading", name="Resumen", exact=True).is_visible()
    assert page.get_by_role("heading", name="Operaciones del periodo", exact=True).is_visible()
    assert page.locator("table").is_visible()
    page.emulate_media(media="screen")
    page.wait_for_timeout(100)
    page.evaluate("() => document.getElementById('test-update-strip')?.remove()")
    assert page.locator(".sidebar").is_visible()

    page.get_by_role("button", name="Mes pasado", exact=True).click()
    dashboard.wait_idle()
    prev_from, prev_to = _previous_month_bounds(datetime.now(ET))
    assert page.get_by_test_id("report-range").inner_text().strip() == f"{prev_from} → {prev_to} (ET)"
    assert _metric(page, "Operaciones") == "1"
    assert _metric(page, "Profit factor") == "∞"
    assert _metric(page, "Pérdida media") == "—"
    assert _metric(page, "P&L neto") == "+$500.00"
    assert any(q.get("date_from") == [prev_from] and q.get("date_to") == [prev_to] for q in requests)

    page.get_by_role("button", name="Últimos 3 meses", exact=True).click()
    dashboard.wait_idle()
    assert _metric(page, "Operaciones") == "4"
    assert _metric(page, "P&L neto") == "+$750.00"

    page.get_by_role("button", name="Todo", exact=True).click()
    dashboard.wait_idle()
    assert _metric(page, "Operaciones") == "4"
    assert page.get_by_test_id("report-range").inner_text().strip().endswith("(ET)")
    assert any("date_from" not in q for q in requests)
    dashboard.assert_clean("reporte datos")


def test_report_page_populated_is_accessible_and_fits_mobile(dashboard: Dashboard) -> None:
    page = dashboard.page
    _mock_trades(page, _fixture_trades())
    axe = Axe()

    for theme in ("papel", "noche"):
        for width, height, mobile in ((1280, 800, False), (390, 844, True)):
            _load_prefs(dashboard, theme=theme, lang="es", width=width, height=height)
            _open_report(page, mobile=mobile)
            dashboard.wait_idle()
            page.get_by_role("heading", name="Operaciones del periodo", exact=True).wait_for(
                state="visible", timeout=10000
            )
            page.wait_for_timeout(120)
            results = axe.run(
                page,
                options={
                    "runOnly": {"type": "tag", "values": WCAG_TAGS},
                    "resultTypes": ["violations"],
                },
            )
            problems = []
            for violation in results.response.get("violations", []):
                targets = []
                for node in violation.get("nodes", []):
                    target = node.get("target", [])
                    targets.append(" ".join(target) if isinstance(target, list) else str(target))
                problems.append(
                    f"{violation['id']} ({violation.get('impact')}): {violation['help']} -> {', '.join(targets)}"
                )
            assert not problems, f"{theme}/{width}px:\n" + "\n".join(problems)
            if mobile:
                metrics = page.evaluate(OVERFLOW_JS)
                assert metrics["docScroll"] <= metrics["docClient"] + 1, metrics
                assert metrics["mainScroll"] <= metrics["mainClient"] + 1, metrics
                assert metrics["contentScroll"] <= metrics["contentClient"] + 1, metrics
                assert not metrics["offenders"], metrics["offenders"]
                for button in page.locator("button").filter(has_text=re.compile("Este mes|Mes pasado|Últimos 3 meses|Todo")).all():
                    box = button.bounding_box()
                    assert box is not None and box["height"] >= 43.5, box
    dashboard.assert_clean("reporte accesible")
