"""Filtro de noticias macro de EE.UU. para el motor ORB, APAGADO por defecto.

Modulo independiente y de solo lectura:

  - No importa ni modifica `server.engine`, `server.config`, `server.db` ni el
    servidor HTTP. El motor no lo llama. Por eso, con el flag apagado, el motor
    se comporta exactamente igual que antes de que este archivo existiera.
  - No abre el puerto 8765, no arranca procesos y no escribe en `data/` ni en
    `profiles/`. El unico archivo que puede escribir es la tabla de auditoria
    que el llamador indique de forma explicita.
  - Lee el calendario ya construido (`news_calendar_2023_2026.csv` o SQLite).

Interruptor unico: `news_filter_enabled`. Con `False` toda sesion es OPERABLE
y el motivo lo dice.
"""

from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Iterable, Sequence

# ---------------------------------------------------------------- interruptor
news_filter_enabled = False

# Ventana fijada antes de medir. No se cambia despues.
QUARANTINE_BEFORE_MIN = 15
QUARANTINE_AFTER_MIN = 30
TRADING_WINDOW_START = time(9, 30)
TRADING_WINDOW_END = time(15, 55)

STATE_OPERABLE = "OPERABLE"
STATE_QUARANTINE = "CUARENTENA"
STATE_BLOCKED = "BLOQUEADO"


@dataclass(frozen=True)
class NewsEvent:
    date_et: date
    time_et: time | None
    event: str
    category: str
    impact: str
    critical: bool

    @property
    def label(self) -> str:
        clock = self.time_et.strftime("%H:%M") if self.time_et else "sin hora"
        return f"{clock} ET {self.event} [{self.category}]"


@dataclass(frozen=True)
class DayDecision:
    day: date
    state: str
    reason: str
    events: tuple[str, ...] = ()
    windows: tuple[tuple[time, time], ...] = ()


def load_events(path: str | Path) -> list[NewsEvent]:
    """Lee el CSV del calendario. No escribe nada."""
    events: list[NewsEvent] = []
    with Path(path).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["currency"] != "USD":
                continue
            clock = None
            if row["time_et"]:
                hour, minute = row["time_et"].split(":")
                clock = time(int(hour), int(minute))
            events.append(
                NewsEvent(
                    date_et=date.fromisoformat(row["date_et"]),
                    time_et=clock,
                    event=row["event"],
                    category=row["category"],
                    impact=row["impact"],
                    critical=row["critical"] == "1",
                )
            )
    return events


def _in_window(moment: time) -> bool:
    return TRADING_WINDOW_START <= moment <= TRADING_WINDOW_END


def quarantine_windows(events: Iterable[NewsEvent]) -> list[tuple[time, time]]:
    windows: list[tuple[time, time]] = []
    for item in events:
        if item.critical or item.impact != "High" or item.time_et is None:
            continue
        if not _in_window(item.time_et):
            continue
        start_dt = datetime.combine(item.date_et, item.time_et) - timedelta(minutes=QUARANTINE_BEFORE_MIN)
        end_dt = datetime.combine(item.date_et, item.time_et) + timedelta(minutes=QUARANTINE_AFTER_MIN)
        windows.append((start_dt.time(), end_dt.time()))
    return sorted(windows)


def evaluate_day(day: date, events: Sequence[NewsEvent], enabled: bool = news_filter_enabled) -> DayDecision:
    """Estado del dia. Con el flag apagado siempre es OPERABLE."""
    day_events = [item for item in events if item.date_et == day]
    if not enabled:
        return DayDecision(
            day=day,
            state=STATE_OPERABLE,
            reason="news_filter_enabled=False (filtro apagado; el motor no cambia)",
            events=tuple(item.label for item in day_events),
        )
    critical = [item for item in day_events if item.critical]
    if critical:
        return DayDecision(
            day=day,
            state=STATE_BLOCKED,
            reason="evento critico: " + "; ".join(item.label for item in critical),
            events=tuple(item.label for item in day_events),
        )
    windows = quarantine_windows(day_events)
    if windows:
        return DayDecision(
            day=day,
            state=STATE_QUARANTINE,
            reason="ventana 15/30 min: " + "; ".join(f"{start.strftime('%H:%M')}-{end.strftime('%H:%M')}" for start, end in windows),
            events=tuple(item.label for item in day_events),
            windows=tuple(windows),
        )
    return DayDecision(
        day=day,
        state=STATE_OPERABLE,
        reason="sin evento alto entre 09:30 y 15:55 ET" if day_events else "sin evento USD alto",
        events=tuple(item.label for item in day_events),
    )


def in_quarantine(moment: datetime, decision: DayDecision) -> bool:
    """True si el instante cae en alguna ventana de cuarentena del dia."""
    if decision.state != STATE_QUARANTINE:
        return False
    clock = moment.time()
    return any(start <= clock <= end for start, end in decision.windows)


def build_decisions(calendar_csv: str | Path, days: Iterable[date], enabled: bool = news_filter_enabled) -> list[DayDecision]:
    events = load_events(calendar_csv)
    return [evaluate_day(day, events, enabled=enabled) for day in sorted(set(days))]


def write_audit(db_path: str | Path, decisions: Iterable[DayDecision]) -> Path:
    """Escribe la tabla de auditoria diaria. Solo el archivo indicado."""
    path = Path(db_path)
    if path.exists():
        path.unlink()
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        CREATE TABLE daily_audit (
            date_et TEXT PRIMARY KEY,
            state TEXT NOT NULL,
            reason TEXT NOT NULL,
            events TEXT NOT NULL,
            windows TEXT NOT NULL,
            filter_enabled INTEGER NOT NULL
        );
        """
    )
    rows = []
    for item in decisions:
        rows.append(
            (
                item.day.isoformat(),
                item.state,
                item.reason,
                " | ".join(item.events),
                " | ".join(f"{start.strftime('%H:%M')}-{end.strftime('%H:%M')}" for start, end in item.windows),
                0 if not news_filter_enabled else 1,
            )
        )
    connection.executemany("INSERT INTO daily_audit VALUES (?,?,?,?,?,?)", rows)
    connection.commit()
    connection.close()
    return path
