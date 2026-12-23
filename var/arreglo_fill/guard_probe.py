"""Prueba el guard de sesión para `pending_entry`.

`--before` ejecuta el `TradingEngine` actual: tras aplicar el parche debe pasar
(cancela al cambio de día y al cierre); antes del parche fallaba. `--after`
copia `server/engine.py`, aplica **el `pending_guard.patch` real** y lo importa;
si el parche ya está aplicado, no hace nada y sale 0. No toca la config, la DB,
el motor ni el 8765.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from server.config import Settings  # noqa: E402
from server.engine import TradingEngine  # noqa: E402
from server.execution import ExecutionEngine  # noqa: E402
from server.models import Bar, Signal  # noqa: E402
from server.strategy.strategy import Assess  # noqa: E402
from server.timeutil import timestamp_for  # noqa: E402

ENGINE = ROOT / "server/engine.py"
PATCH = ROOT / "var/arreglo_fill/pending_guard.patch"
CONFIG = ROOT / "profiles/live_8765/config.json"


def settings() -> Settings:
    cfg = Settings.model_validate(json.loads(CONFIG.read_text(encoding="utf-8")))
    cfg.execution.fill_model = "next_open"
    return cfg


def fake_engine(execution: ExecutionEngine) -> SimpleNamespace:
    return SimpleNamespace(
        execution=execution,
        settings=execution.settings,
        session_date=None,
        nq=[],
        mnq=[],
        es=[],
        assess=Assess(),
        _reset_timeline=lambda: None,
        _rejected=set(),
        _restored_day=None,
        day_realized=0.0,
        trades_today=0,
        consecutive_losses=0,
        day_start_equity=25_000.0,
        equity=25_000.0,
        _emit=lambda *args, **kwargs: None,
    )


def armed_execution(day: date, hhmm: str) -> ExecutionEngine:
    execution = ExecutionEngine(settings(), mode="backtest")
    signal = Signal(
        id=f"guard-{hhmm}",
        ts=timestamp_for(day, hhmm),
        direction="long",
        entry_price=100.0,
        stop=99.0,
        target=120.0,
        qty=1,
        risk_amount=400.0,
        signal_type="guard",
        entry_reason="guard probe",
        reference_level=100.0,
        breakout_level=101.0,
    )
    execution.arm(signal)
    execution.cancel_calls = 0
    original_cancel = execution.cancel_all

    def tracked_cancel(reason: str = "Cancelación manual") -> int:
        execution.cancel_calls += 1
        return original_cancel(reason)

    execution.cancel_all = tracked_cancel  # type: ignore[method-assign]
    return execution


def run_day_change(engine_cls: Any) -> tuple[int, bool, bool]:
    day = date(2026, 1, 2)
    execution = armed_execution(day, "15:29")
    engine_cls._new_session(
        fake_engine(execution),
        day,
        Bar(ts=timestamp_for(day, "15:29"), open=100.0, high=101.0, low=99.0, close=100.5),
    )
    # No hay más barras de la sesión. La primera del día siguiente llega aquí.
    next_day = date(2026, 1, 5)
    execution.on_bar(
        Bar(ts=timestamp_for(next_day, "09:30"), open=101.0, high=102.0, low=100.0, close=101.5)
    )
    return execution.cancel_calls, execution.pending_entry is None, execution.position is None


def run_close(engine_cls: Any) -> tuple[int, bool, bool]:
    day = date(2026, 1, 2)
    execution = armed_execution(day, "15:29")
    bar = Bar(ts=timestamp_for(day, "15:56"), open=101.0, high=102.0, low=100.0, close=101.5)
    fake = fake_engine(execution)
    guard = getattr(engine_cls, "_cancel_pending_at_session_close", None)
    if guard is not None:
        guard(fake, bar)
    execution.on_bar(bar)
    return execution.cancel_calls, execution.pending_entry is None, execution.position is None


def patched_engine() -> Any:
    with tempfile.TemporaryDirectory(prefix="engine_guard_") as tmp:
        target = Path(tmp) / "server/engine.py"
        target.parent.mkdir(parents=True)
        shutil.copy2(ENGINE, target)
        applied = subprocess.run(
            ["git", "apply", "--unsafe-paths", str(PATCH)],
            cwd=tmp,
            capture_output=True,
            text=True,
        )
        if applied.returncode != 0:
            raise RuntimeError(f"pending_guard.patch no aplica en temporal: {applied.stderr}")
        source = target.read_text(encoding="utf-8")
    fd, name = tempfile.mkstemp(suffix=".py", prefix="engine_guard_")
    try:
        with open(fd, "w", encoding="utf-8") as handle:
            handle.write(source)
        spec = importlib.util.spec_from_file_location("server.engine_guard_probe", name)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        module.__package__ = "server"
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module.TradingEngine
    finally:
        Path(name).unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--before", action="store_true")
    parser.add_argument("--after", action="store_true")
    args = parser.parse_args()
    if args.before:
        day_calls, day_cleared, day_no_position = run_day_change(TradingEngine)
        close_calls, close_cleared, close_no_position = run_close(TradingEngine)
        print(
            "BEFORE "
            f"day_calls={day_calls} day_pending_cleared={day_cleared} day_no_position={day_no_position} "
            f"close_calls={close_calls} close_pending_cleared={close_cleared} close_no_position={close_no_position}"
        )
        if (
            day_calls == 1
            and day_cleared
            and day_no_position
            and close_calls == 1
            and close_cleared
            and close_no_position
        ):
            print("GREEN: el motor actual ya tiene guard; no abre al día siguiente ni después del cierre")
            return 0
        if day_calls == 0 and not day_no_position and close_calls == 0 and not close_no_position:
            print("RED: la orden vieja abre al día siguiente y después del cierre")
            return 1
        print("INCONSISTENTE: el guard no cubrió los dos casos")
        return 2
    if args.after:
        if 'cancel_all("Cambio de sesión")' in ENGINE.read_text(encoding="utf-8"):
            print("SKIP: el guard ya está aplicado en el motor; usa --before")
            return 0
        engine_cls = patched_engine()
        day_calls, day_cleared, day_no_position = run_day_change(engine_cls)
        close_calls, close_cleared, close_no_position = run_close(engine_cls)
        print(
            "AFTER "
            f"day_calls={day_calls} day_pending_cleared={day_cleared} day_no_position={day_no_position} "
            f"close_calls={close_calls} close_pending_cleared={close_cleared} close_no_position={close_no_position}"
        )
        if (
            day_calls == 1
            and day_cleared
            and day_no_position
            and close_calls == 1
            and close_cleared
            and close_no_position
        ):
            print("GREEN: no abre al día siguiente ni después del cierre")
            return 0
        print("RED: el guard parcheado no bloqueó los dos casos")
        return 1
    parser.error("usa --before o --after")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
