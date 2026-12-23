"""Sombra en vivo: sigue el diario de barras y anota señales sin ejecutar.

Uso:
    python var/live_feed/shadow.py --follow var/live_feed/state/bars_live.jsonl
    python var/live_feed/shadow.py --replay diario.jsonl --once
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from var.live_feed.shadow_core import ShadowCore, load_settings, write_json  # noqa: E402

LOGGER = logging.getLogger("live_feed.shadow")


def load_seen_signals(path: Path) -> set[str]:
    """IDs ya escritos, para no repetirlos después de un reinicio."""
    seen: set[str] = set()
    if not path.exists():
        return seen
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if record.get("id"):
                seen.add(str(record["id"]))
    return seen


def last_session_records(path: Path, end_offset: int | None = None) -> list[dict]:
    """Última sesión del diario, leída desde el final (sin cargar 18 meses)."""
    records: list[dict] = []
    session: str | None = None
    with path.open("rb") as fh:
        fh.seek(0, 2)
        pos = fh.tell() if end_offset is None else min(end_offset, fh.tell())
        buf = b""
        while pos > 0:
            step = min(1 << 20, pos)
            pos -= step
            fh.seek(pos)
            chunk = fh.read(step) + buf
            parts = chunk.split(b"\n")
            buf = parts.pop(0)
            for raw in reversed(parts):
                if not raw.strip():
                    continue
                try:
                    record = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                current = record.get("session")
                if session is None:
                    session = current
                if current != session:
                    return sorted(records, key=lambda r: (r["ts"], r["symbol"] != "NQ"))
                records.append(record)
        if buf.strip():
            try:
                record = json.loads(buf)
            except json.JSONDecodeError:
                record = None
            if record and (session is None or record.get("session") == session):
                records.append(record)
    return sorted(records, key=lambda r: (r["ts"], r["symbol"] != "NQ"))


def _open_source(path: Path, from_start: bool, offset: int | None = None):
    fh = path.open("r", encoding="utf-8")
    if from_start:
        return fh
    if offset is not None:
        fh.seek(offset)
    else:
        fh.seek(0, 2)
    return fh


def prime_session(
    core: ShadowCore,
    source: Path,
    signal_path: Path,
    state_path: Path,
    on_signal,
) -> int:
    """Seed the current session and return the journal offset to tail from."""
    offset = source.stat().st_size
    core.mark_seen(load_seen_signals(signal_path))
    primed = last_session_records(source, end_offset=offset)
    today = datetime.now(ET).date()
    allowed = {today.isoformat(), (today - timedelta(days=1)).isoformat()}
    last_session = primed[-1]["session"] if primed else None
    if primed and last_session in allowed:
        for record in primed:
            for signal in core.feed(record):
                on_signal(signal)
        LOGGER.info("sesión %s sembrada con %s barras y %s señales conocidas",
                    core.day, len(primed), len(core.seen_ids))
    else:
        # Un diario viejo no debe resucitar señales de días pasados.
        LOGGER.info("sin siembra: última sesión %s fuera de hoy/ayer", last_session)
    write_json(state_path, core.status())
    return offset


def process_lines(core: ShadowCore, lines, on_signal, state_path: Path) -> int:
    processed = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            LOGGER.warning("línea JSON inválida en el diario")
            continue
        for signal in core.feed(record):
            on_signal(signal)
        processed += 1
        if processed % 5 == 0:
            write_json(state_path, core.status())
    write_json(state_path, core.status())
    return processed


def main() -> int:
    parser = argparse.ArgumentParser(description="Sombra de señales en vivo")
    parser.add_argument("--config", default="profiles/live_8765/config.json")
    parser.add_argument("--follow", default=str(HERE / "state" / "bars_live.jsonl"))
    parser.add_argument("--replay", default="")
    parser.add_argument("--from-start", action="store_true")
    parser.add_argument("--no-prime", action="store_true")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--signals", default=str(HERE / "state" / "shadow_signals.jsonl"))
    parser.add_argument("--state", default=str(HERE / "state" / "shadow_state.json"))
    parser.add_argument("--log", default=str(HERE / "state" / "shadow.log"))
    args = parser.parse_args()

    Path(args.log).parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(args.log, encoding="utf-8"), logging.StreamHandler()],
    )
    config_path = Path(args.config)
    settings = load_settings(config_path)
    core = ShadowCore(settings, config_path)
    state_path = Path(args.state)
    signal_path = Path(args.signals)
    signal_path.parent.mkdir(parents=True, exist_ok=True)

    def on_signal(signal: dict) -> None:
        with signal_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(signal, ensure_ascii=False) + "\n")
        LOGGER.info(
            "señal %s %s @ %.2f (sombra, sin operar)",
            signal["session"], signal["direction"], signal["entry_price"],
        )

    if args.replay:
        with Path(args.replay).open("r", encoding="utf-8") as fh:
            count = process_lines(core, fh, on_signal, state_path)
        LOGGER.info("replay sombra: %s barras, %s señales", count, len(core.signals))
        return 0

    source = Path(args.follow)
    existed = source.exists()
    deadline = time.time() + 120
    while not source.exists() and time.time() < deadline:
        LOGGER.info("esperando el diario %s", source)
        time.sleep(1)
    if not source.exists():
        LOGGER.error("no existe el diario %s", source)
        return 2
    # Si el diario nace con esta sombra, se lee desde el principio; si ya
    # existía, se sigue desde el final para no repetir señales viejas.
    # Sembrar la sesión en curso: si la sombra se reinicia a media mañana,
    # necesita el OR y el histórico del día, no solo las barras nuevas.
    start_offset: int | None = None
    if not args.once and not args.no_prime:
        start_offset = prime_session(core, source, signal_path, state_path, on_signal)

    fh = _open_source(source, args.from_start or not existed, start_offset)
    LOGGER.info("sombra siguiendo %s", source)
    if args.once:
        process_lines(core, fh.readlines(), on_signal, state_path)
        fh.close()
        return 0
    try:
        while True:
            line = fh.readline()
            if not line:
                time.sleep(0.5)
                continue
            process_lines(core, [line], on_signal, state_path)
    except KeyboardInterrupt:
        LOGGER.info("sombra detenida")
    finally:
        fh.close()
        write_json(state_path, core.status())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
