"""Estado de la sesión de mercado (solo lectura, reloj de Nueva York)."""

from __future__ import annotations

import time
from datetime import date
from typing import Any

from .market.sessions import SESSION_END, SESSION_START, early_close_time, is_trading_day
from .timeutil import et_date, et_minutes, hm_to_minutes, local_dt, next_weekday, timestamp_for

TZ_NAME = "America/New_York"


def _now() -> float:
    return time.time()


def _next_trading_day(day: date) -> date:
    candidate = next_weekday(day)
    while not is_trading_day(candidate):
        candidate = next_weekday(candidate)
    return candidate


def _session_end_for(day: date) -> str:
    early = early_close_time(day)
    if early is not None and hm_to_minutes(early) < hm_to_minutes(SESSION_END):
        return early
    return SESSION_END


def build_market_status(engine: Any, *, now: float | None = None) -> dict[str, Any]:
    """Devuelve si la sesión está abierta y cuándo abre la próxima.

    Usa el calendario de ``server.market.sessions`` y las utilidades de
    ``server.timeutil``: días hábiles, feriados, cierres anticipados y la zona
    horaria configurada del ORB (por defecto Nueva York).
    """
    now_ts = _now() if now is None else now
    settings = getattr(engine, "settings", None)
    tz_name = str(getattr(getattr(settings, "orb", None), "timezone", None) or TZ_NAME)
    day = et_date(int(now_ts), tz_name)
    trading = is_trading_day(day)
    start_min = hm_to_minutes(SESSION_START)
    end_min = hm_to_minutes(_session_end_for(day))
    now_min = et_minutes(int(now_ts), tz_name)
    is_open = trading and start_min <= now_min < end_min

    next_day = day if trading and now_min < start_min else _next_trading_day(day)
    next_open_ts = timestamp_for(next_day, SESSION_START, tz_name)

    feed = getattr(engine, "feed", None)
    feed_kind = str(
        getattr(feed, "kind", None)
        or getattr(getattr(settings, "feed", None), "provider", None)
        or "simulated"
    )
    if feed_kind not in ("simulated", "csv", "live"):
        feed_kind = "simulated"
    if feed_kind == "simulated":
        state = "replay"
    elif feed_kind == "csv":
        state = "csv"
    else:
        state = "open" if is_open else "closed"

    return {
        "now_et": local_dt(int(now_ts), tz_name).isoformat(timespec="seconds"),
        "session_start": SESSION_START,
        "session_end": SESSION_END,
        "is_open": is_open,
        "next_open": local_dt(next_open_ts, tz_name).isoformat(timespec="seconds"),
        "feed_kind": feed_kind,
        "state": state,
    }
