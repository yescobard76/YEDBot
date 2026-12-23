"""End-to-end tests for the chart OHLC readout, keyboard crosshair and last-candle button."""

from __future__ import annotations

import time

from support import Dashboard, click_nav, get_json, post_json, set_mode, wait_heading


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


def _et_time(page, ts: int) -> str:
    return page.evaluate(
        """(ts) => {
            const parts = new Intl.DateTimeFormat('en-CA', {
                timeZone: 'America/New_York',
                year: 'numeric', month: '2-digit', day: '2-digit',
                hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
            }).formatToParts(new Date(ts * 1000));
            const part = (type) => parts.find((p) => p.type === type)?.value || '';
            return `${part('year')}-${part('month')}-${part('day')} ${part('hour')}:${part('minute')}:${part('second')} ET`;
        }""",
        ts,
    )


def _wait_readout(page, tag: str, time_text: str) -> None:
    page.wait_for_function(
        """([tag, time]) => {
            const tagEl = document.querySelector('.chart-ohlc-tag');
            const timeEl = document.querySelector('.chart-ohlc-time');
            return tagEl !== null && timeEl !== null
                && tagEl.textContent.trim() === tag
                && timeEl.textContent.trim() === time;
        }""",
        arg=[tag, time_text],
        timeout=5000,
    )


def test_chart_ohlc_readout_keyboard_and_last_candle(dashboard: Dashboard) -> None:
    dashboard.open()
    page = dashboard.page
    try:
        page.get_by_role("button", name="Empezar", exact=True).click()
        _wait_status(dashboard.base_url, "running")
        bars = _wait_bars(dashboard.base_url)
        post_json(dashboard.base_url, "/api/bot/stop")
        _wait_status(dashboard.base_url, "stopped")
        bars = get_json(dashboard.base_url, "/api/chart/history?limit=6000")["bars"]
        assert len(bars) >= 6
        assert [bar["t"] for bar in bars] == sorted(bar["t"] for bar in bars)

        set_mode(page, "Avanzado")
        wait_heading(page, "Inicio")
        click_nav(page, "Gráfico")
        wait_heading(page, "Gráfico")
        dashboard.wait_idle()

        page.locator(".segmented button", has_text="1m").click()
        page.wait_for_function(
            """() => {
                const active = document.querySelector('.segmented button[aria-pressed="true"]');
                return active !== null && active.textContent.trim() === '1m';
            }""",
            timeout=5000,
        )

        readout = page.locator(".chart-ohlc")
        readout.wait_for(state="visible", timeout=10000)
        tag = readout.locator(".chart-ohlc-tag")
        time_label = readout.locator(".chart-ohlc-time")
        last_time = _et_time(page, bars[-1]["t"])
        _wait_readout(page, "Última vela", last_time)
        values = [value.strip() for value in readout.locator(".chart-ohlc-value").all_inner_texts()]
        last_bar = bars[-1]
        assert values[:4] == [f"{last_bar[key]:,.2f}" for key in ("o", "h", "l", "c")]

        shell = page.locator(".chart-shell")
        shell.focus()
        page.wait_for_function(
            "() => document.activeElement === document.querySelector('.chart-shell')",
            timeout=5000,
        )
        page.evaluate(
            "() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
        )
        page.keyboard.press("ArrowLeft")
        _wait_readout(page, "Vela", _et_time(page, bars[-2]["t"]))
        page.keyboard.press("ArrowLeft")
        _wait_readout(page, "Vela", _et_time(page, bars[-3]["t"]))
        page.keyboard.press("ArrowRight")
        _wait_readout(page, "Vela", _et_time(page, bars[-2]["t"]))
        page.keyboard.press("Home")
        _wait_readout(page, "Vela", _et_time(page, bars[0]["t"]))
        assert (tag.text_content() or "").strip() == "Vela"

        last_button = page.get_by_role("button", name="Ir a la última vela", exact=True)
        assert last_button.is_enabled()
        last_button.click()
        _wait_readout(page, "Última vela", last_time)
        assert (time_label.text_content() or "").strip() == last_time
    finally:
        post_json(dashboard.base_url, "/api/bot/stop")
    dashboard.assert_clean("gráfico")
