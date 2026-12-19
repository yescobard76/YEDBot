"""Pruebas de las métricas del medidor 2023-2024 y del cierre 16:05."""

from __future__ import annotations

import importlib.util
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "var/extension_2023_2024/measure_2023_2024.py"
spec = importlib.util.spec_from_file_location("measure_2023_2024", MODULE_PATH)
assert spec is not None and spec.loader is not None
measure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(measure)

VERIFY_PATH = ROOT / "var/extension_2023_2024/verify_2023_2024.py"
vspec = importlib.util.spec_from_file_location("verify_2023_2024", VERIFY_PATH)
assert vspec is not None and vspec.loader is not None
verify = importlib.util.module_from_spec(vspec)
vspec.loader.exec_module(verify)


def _row(i: int, pnl_1x: float, r_1x: float, pnl_2x: float, r_2x: float) -> dict:
    return {
        "trade_id": f"t{i}",
        "entry_ts": i,
        "exit_ts": i,
        "pnl_1x": pnl_1x,
        "r_1x": r_1x,
        "pnl_2x": pnl_2x,
        "r_2x": r_2x,
    }


def test_metrics_normal_and_double() -> None:
    rows = [
        _row(1, 100, 1.0, 99, 0.99),
        _row(2, -50, -0.5, -51, -0.51),
        _row(3, 200, 2.0, 199, 1.99),
        _row(4, -100, -1.0, -101, -1.01),
    ]
    normal = measure.metrics(rows, "pnl_1x", "r_1x")
    assert normal["ops"] == 4
    assert normal["wins"] == 2
    assert normal["net"] == 150
    assert normal["profit_factor"] == 2.0
    assert normal["avg_r"] == 0.375
    assert normal["max_dd_r"] == 1.0
    assert normal["worst_loss_streak"] == 1
    double = measure.metrics(rows, "pnl_2x", "r_2x")
    assert double["ops"] == 4
    assert double["wins"] == 2
    assert double["net"] == 146
    assert abs(double["profit_factor"] - 298 / 152) <= 0.0001
    assert double["avg_r"] == 0.365
    assert double["max_dd_r"] == 1.01
    assert double["worst_loss_streak"] == 1


def test_drawdown_r_and_streak() -> None:
    rows = [
        _row(1, 1, 1.0, 1, 1.0),
        _row(2, -2, -2.0, -2, -2.0),
        _row(3, 0.5, 0.5, 0.5, 0.5),
    ]
    out = measure.metrics(rows, "pnl_1x", "r_1x")
    assert out["max_dd_r"] == 2.0
    assert out["worst_loss_streak"] == 1
    assert out["profit_factor"] == 0.75


def test_no_losses_and_empty() -> None:
    no_loss = [_row(1, 1, 1.0, 1, 1.0), _row(2, 2, 2.0, 2, 2.0)]
    out = measure.metrics(no_loss, "pnl_1x", "r_1x")
    assert out["profit_factor"] is None
    assert out["max_dd_r"] == 0.0
    assert out["worst_loss_streak"] == 0
    empty = measure.metrics([], "pnl_1x", "r_1x")
    assert empty["ops"] == 0
    assert empty["net"] == 0
    assert empty["profit_factor"] is None
    assert empty["avg_r"] is None
    assert empty["max_dd_r"] == 0.0
    assert empty["worst_loss_streak"] == 0


def test_double_slip_is_one_usd_per_contract() -> None:
    assert measure.double_pnl(100.0, 1) == 99.0
    assert measure.double_pnl(100.0, 2) == 98.0
    assert measure.double_pnl(-50.0, 3) == -53.0


def test_replay_1605_last_bar() -> None:
    def ts(hour: int, minute: int) -> int:
        return int(datetime(2024, 1, 2, hour, minute, tzinfo=verify.ET).timestamp())

    bars = {ts(15, minute): (100.0, 101.0, 99.0, 100.0) for minute in range(45, 60)}
    reason, price, exit_ts, gap_stop, gap_target = verify.replay_exit(
        ts(15, 45), 90.0, 110.0, "long", bars
    )
    assert reason == "session_close"
    assert price == 100.0
    assert exit_ts == ts(16, 0)
    assert gap_stop is False
    assert gap_target is False
