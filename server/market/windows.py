"""Ventanas temporales permitidas para el forward.

El holdout H1, las ventanas de desarrollo W1-W6, 2024 y el burn-in están
cerrados. Cualquier carga forward debe pasar por este guard **antes** de
construir barras: abrir el dataset con ``allow_holdout`` no es una alternativa.
"""

from __future__ import annotations

from datetime import date

from .sessions import is_trading_day

FORWARD_START = date(2026, 12, 1)
FORWARD_END = date(2029, 11, 30)

HOLDOUT_START = date(2026, 7, 1)
HOLDOUT_END = date(2026, 10, 30)
BURN_IN_START = date(2026, 11, 23)
BURN_IN_END = date(2026, 11, 30)

# Muestras que no pueden aparecer en una carga forward. El orden importa para
# que el mensaje nombre la ventana más específica.
FORBIDDEN_WINDOWS: tuple[tuple[str, date, date], ...] = (
    ("H1", HOLDOUT_START, HOLDOUT_END),
    ("W1-W6", date(2025, 1, 10), date(2026, 6, 30)),
    ("EXTERNAL_2024", date(2024, 1, 2), date(2024, 12, 30)),
    ("BURN_IN", BURN_IN_START, BURN_IN_END),
)


class ForwardWindowError(ValueError):
    """Una fecha o ventana no pertenece al forward permitido."""


def _as_date(value: date | str) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise ForwardWindowError(
            f"fecha inválida: {value!r} (usa YYYY-MM-DD)"
        ) from exc


def guard_forward_day(
    day: date | str,
    *,
    start: date = FORWARD_START,
    end: date = FORWARD_END,
) -> date:
    """Valida una sesión forward y rechaza H1, W1-W6, 2024 y burn-in.

    El guard se evalúa antes de leer o construir barras. Acepta únicamente
    sesiones de trading dentro de ``[start, end]``.
    """
    value = _as_date(day)
    for name, forbidden_start, forbidden_end in FORBIDDEN_WINDOWS:
        if forbidden_start <= value <= forbidden_end:
            if name == "H1":
                raise ForwardWindowError(
                    "holdout sellado: "
                    f"{value.isoformat()} pertenece a H1 "
                    f"({HOLDOUT_START.isoformat()} -> {HOLDOUT_END.isoformat()})"
                )
            raise ForwardWindowError(
                f"muestra prohibida {name}: {value.isoformat()} está en "
                f"{forbidden_start.isoformat()} -> {forbidden_end.isoformat()}"
            )
    if value < start or value > end:
        raise ForwardWindowError(
            f"fecha fuera de la ventana forward: {value.isoformat()}; "
            f"se permite {start.isoformat()} -> {end.isoformat()}"
        )
    if not is_trading_day(value):
        raise ForwardWindowError(f"{value.isoformat()} no es una sesión de trading")
    return value


def guard_forward_window(
    start: date | str,
    end: date | str,
    *,
    allowed_start: date = FORWARD_START,
    allowed_end: date = FORWARD_END,
) -> tuple[date, date]:
    """Valida una ventana completa antes de cargar o capturar datos."""
    first = guard_forward_day(start, start=allowed_start, end=allowed_end)
    last = guard_forward_day(end, start=allowed_start, end=allowed_end)
    if first > last:
        raise ForwardWindowError("la fecha inicial no puede ser posterior a la final")
    return first, last
