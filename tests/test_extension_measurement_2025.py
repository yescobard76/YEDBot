"""Tests de la medición 2025 de f520: preregistro, PF, meses y concentración."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "var/extension_2025/measure_2025.py"


def load_measure():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("measure_2025_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


measure = load_measure()


def test_preregistro_sellado():
    prereg = measure.check_prereg()
    assert prereg["sha256"] == "f5ef39970d8f6448c7101b0f102a241263c997c66db5a300079fbddfa25f180d"


def test_metrics_pf_r_y_dd():
    rows = [
        {"trade_id": "a", "exit_ts": 4, "entry_ts": 1, "pnl_1x": 10.0, "r_1x": 1.0},
        {"trade_id": "b", "exit_ts": 3, "entry_ts": 2, "pnl_1x": -5.0, "r_1x": -0.5},
        {"trade_id": "c", "exit_ts": 2, "entry_ts": 3, "pnl_1x": 0.0, "r_1x": 0.0},
        {"trade_id": "d", "exit_ts": 1, "entry_ts": 4, "pnl_1x": 20.0, "r_1x": 2.0},
    ]
    got = measure.metrics(rows, "pnl_1x", "r_1x")
    assert got["ops"] == 4
    assert got["wins"] == 2
    assert got["net"] == 25.0
    assert got["profit_factor"] == 6.0
    assert got["max_dd_r"] == 0.5
    assert got["worst_loss_streak"] == 1


def test_monthly_positive_months():
    rows = [
        {"session": "2025-01-15", "pnl_1x": 100.0, "pnl_2x": 90.0},
        {"session": "2025-02-10", "pnl_1x": -40.0, "pnl_2x": -50.0},
        {"session": "2025-03-05", "pnl_1x": 60.0, "pnl_2x": 50.0},
    ]
    got = measure.monthly(rows)
    assert got["total_months"] == 12
    assert got["positive_months"] == 2
    by_month = {m["month"]: m for m in got["months"]}
    assert by_month["2025-01"]["net_1x"] == 100.0
    assert by_month["2025-02"]["net_1x"] == -40.0
    assert by_month["2025-04"]["ops"] == 0


def test_concentration_top_winners():
    rows = [
        {"session": "2025-01-06", "gross": 10.0, "pnl_1x": 10.0},
        {"session": "2025-01-07", "gross": 10.0, "pnl_1x": 10.0},
        {"session": "2025-01-08", "gross": 10.0, "pnl_1x": 10.0},
        {"session": "2025-01-09", "gross": 10.0, "pnl_1x": 10.0},
        {"session": "2025-01-10", "gross": 10.0, "pnl_1x": 10.0},
        {"session": "2025-02-03", "gross": -20.0, "pnl_1x": -20.0},
    ]
    got = measure.concentration(rows)
    assert got["gross_profit"] == 50.0
    assert got["top1_gross_share"] == pytest.approx(20.0)
    assert got["top5_gross_share"] == pytest.approx(100.0)
    assert got["net_profit"] == 30.0
    assert got["best_week"] == "2025-W02"
    assert got["positive_weeks"] == 1
