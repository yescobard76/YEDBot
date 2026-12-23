"""Runner forward one-shot: un brazo, una sesión, sin HTTP.

El brazo HTTP existente sirve para observación, pero no arranca el motor. Este
runner construye el motor desde el perfil congelado, llama a
``TradingEngine.start(compare_dataset=False)``, espera a que el feed termine y
cierra. No abre ningún puerto ni toca el 8765.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path
from typing import Any

from .identity import read_snapshot
from .ledger import Ledger
from .loader import ForwardIntegrityError, load_strict
from .paths import (
    ledger_path,
    profile_dir,
    validate_arm,
    validate_window_id,
    window_dir,
)


def default_feed_path(window_id: str, session_date: str | None) -> Path:
    """Feed canónico: la sesión sellada si existe; si no, el agregado."""
    capture = window_dir(window_id) / "capture"
    if session_date:
        session_feed = capture / "sessions" / session_date / "bars.csv"
        if session_feed.exists():
            return session_feed
    return capture / "bars_forward.csv"


def prepare_settings(
    settings: Any,
    *,
    feed_path: Path | str,
    session_date: str | None,
) -> Any:
    """Ajusta solo el feed en memoria; no reescribe el config congelado."""
    settings.feed.provider = "csv"
    settings.feed.csv_path = str(Path(feed_path))
    settings.feed.forward_window = True
    settings.feed.loop_sessions = False
    if session_date:
        settings.feed.start_date = session_date
    return settings


async def _wait_until_stopped(engine: Any) -> None:
    while getattr(engine, "status", "stopped") == "running":
        task = getattr(engine, "_task", None)
        if task is not None and task.done():
            break
        await asyncio.sleep(0.05)


async def run_engine(engine: Any, *, timeout: float | None = None) -> dict[str, Any]:
    """Arranca, espera el fin del feed y cierra; nunca sirve HTTP."""
    try:
        ok, message = await engine.start(compare_dataset=False)
    except Exception as exc:  # noqa: BLE001
        try:
            await engine.stop()
        except Exception:  # noqa: BLE001
            pass
        return {"ok": False, "status": "start_error", "message": str(exc)}

    if not ok:
        try:
            await engine.stop()
        except Exception:  # noqa: BLE001
            pass
        return {"ok": False, "status": "start_refused", "message": message}

    try:
        if timeout is not None and timeout > 0:
            await asyncio.wait_for(_wait_until_stopped(engine), timeout=timeout)
        else:
            await _wait_until_stopped(engine)
    except asyncio.TimeoutError:
        return {
            "ok": False,
            "status": "timeout",
            "message": f"el feed no terminó en {timeout}s",
        }
    finally:
        await engine.stop()

    return {"ok": True, "status": "stopped", "message": message}


def run_one_shot(
    *,
    window_id: str,
    arm: str,
    session_date: str | None = None,
    feed_path: Path | str | None = None,
    timeout: float | None = None,
) -> int:
    """Ejecuta un brazo y devuelve un código de salida sin abrir puertos."""
    window_id = validate_window_id(window_id)
    arm = validate_arm(arm)
    profile = profile_dir(window_id, arm)

    os.environ["YED_PROFILE_DIR"] = str(profile)
    os.environ["YED_CONFIG_PATH"] = str(profile / "config.json")
    os.environ["YED_DB_PATH"] = str(profile / "yedbot.db")
    os.environ["YED_OPEN"] = "0"

    ledger = Ledger(ledger_path(window_id, arm), window_id, arm)
    try:
        snapshot = read_snapshot(profile)
        settings = load_strict(profile, snapshot)
    except ForwardIntegrityError as exc:
        ledger.append(
            "INTEGRITY_FAIL",
            {
                "stage": "runner_startup",
                "problems": exc.problems,
                "defaults_used": False,
            },
        )
        print("FORWARD_INTEGRITY_FAIL: el runner no arranca", file=sys.stderr)
        for problem in exc.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 3
    except Exception as exc:  # noqa: BLE001
        ledger.append("RUNNER_FAIL", {"stage": "profile", "error": str(exc)})
        print(f"FORWARD_RUNNER_FAIL: {exc}", file=sys.stderr)
        return 3

    feed = Path(feed_path) if feed_path is not None else default_feed_path(
        window_id, session_date
    )
    if not feed.exists():
        ledger.append(
            "RUNNER_FAIL",
            {"stage": "feed", "error": f"feed ausente: {feed}"},
        )
        print(f"FORWARD_RUNNER_FAIL: feed ausente: {feed}", file=sys.stderr)
        return 4

    prepare_settings(settings, feed_path=feed, session_date=session_date)
    ledger.append(
        "RUNNER_START",
        {
            "pid": os.getpid(),
            "session_date": session_date,
            "feed": str(feed),
            "mode": settings.mode,
            "fill_model": settings.execution.fill_model,
            "max_contracts": settings.risk.max_contracts,
            "max_sl_ticks": settings.risk.max_sl_ticks,
            "db_path": str(profile / "yedbot.db"),
            "http": False,
        },
    )

    # Importar después de fijar YED_* para que server.config resuelva el perfil
    # aislado y nunca la DB del 8765.
    from server.db import Store
    from server.engine import TradingEngine

    # Pasar la ruta explícita evita reutilizar el ``DB_PATH`` evaluado al
    # importar ``server.config`` si el runner se invoca varias veces en el
    # mismo proceso (la CLI normal ya corre en un proceso por brazo).
    store = Store(profile / "yedbot.db")
    try:
        engine = TradingEngine(store, settings)
        if engine.feed_error:
            ledger.append(
                "RUNNER_FAIL",
                {"stage": "feed_load", "error": engine.feed_error},
            )
            print(f"FORWARD_RUNNER_FAIL: {engine.feed_error}", file=sys.stderr)
            return 4

        result = asyncio.run(run_engine(engine, timeout=timeout))
        ledger.append(
            "RUNNER_FINISHED",
            {
                "ok": result["ok"],
                "status": result["status"],
                "message": result["message"],
                "engine_status": engine.status,
                "http": False,
            },
        )
        if not result["ok"]:
            print(f"FORWARD_RUNNER_FAIL: {result['message']}", file=sys.stderr)
            return 5 if result["status"] == "timeout" else 4
        print(
            f"forward runner {window_id}/{arm} terminado · "
            f"feed {feed} · DB {store.path}"
        )
        return 0
    finally:
        store.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Runner forward one-shot sin HTTP.")
    parser.add_argument("--window-id", required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument(
        "--session-date",
        default=None,
        help="Sesión YYYY-MM-DD; si falta se usa el feed agregado desde su inicio.",
    )
    parser.add_argument("--feed", type=Path, default=None)
    parser.add_argument(
        "--timeout",
        type=float,
        default=3600.0,
        help="Segundos máximos de espera; 0 desactiva el límite.",
    )
    args = parser.parse_args(argv)
    return run_one_shot(
        window_id=args.window_id,
        arm=args.arm,
        session_date=args.session_date,
        feed_path=args.feed,
        timeout=None if args.timeout <= 0 else args.timeout,
    )


if __name__ == "__main__":
    raise SystemExit(main())
