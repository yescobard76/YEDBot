"""Tests del estudio entrada límite vs mercado en la ruptura."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
sys.path.insert(0, str(ROOT / "var/entrada_limite"))

import measure_entrada_limite as m  # noqa: E402


def bar(ts: int, o: float, h: float, lo: float, c: float) -> m.BarRow:
    return m.BarRow(ts, o, h, lo, c, 0.0)


def test_limit_fills_only_after_signal_and_at_level() -> None:
    bars = [bar(100, 105, 106, 104, 105), bar(160, 104, 105, 99, 100)]
    touched, fill_ts, _, entry_ts, raw, eff, nofill = m.fill_b_limit(
        bars, 0, "long", 100.0, 95.0, 110.0, 200, 300
    )
    assert touched and fill_ts == 160 and entry_ts == 160
    assert raw == eff == 100.0 and nofill == ""


def test_target_before_limit_means_no_fill() -> None:
    bars = [bar(100, 105, 111, 104, 110)]
    touched, *_rest, nofill = m.fill_b_limit(
        bars, 0, "long", 100.0, 95.0, 110.0, 200, 300
    )
    assert not touched
    assert nofill == "target antes que el límite"


def test_limit_and_target_same_bar_is_no_fill() -> None:
    bars = [bar(100, 105, 111, 99, 100)]
    touched, *_rest, nofill = m.fill_b_limit(
        bars, 0, "long", 100.0, 95.0, 110.0, 200, 300
    )
    assert not touched
    assert nofill == "límite y target en la misma vela"


def test_expiry_without_touch() -> None:
    bars = [bar(100, 105, 108, 103, 104), bar(200, 104, 106, 102, 103)]
    touched, *_rest, nofill = m.fill_b_limit(
        bars, 0, "long", 100.0, 95.0, 110.0, 150, 300
    )
    assert not touched
    assert nofill == "expiró sin tocar"


def test_short_limit_fills_at_level() -> None:
    bars = [bar(100, 95, 96, 94, 95), bar(160, 96, 101, 95, 100)]
    touched, fill_ts, _, _entry_ts, raw, eff, nofill = m.fill_b_limit(
        bars, 0, "short", 100.0, 105.0, 90.0, 200, 300
    )
    assert touched and fill_ts == 160 and raw == eff == 100.0 and nofill == ""


def test_one_r_qty() -> None:
    qty, risk = m.qty_for(100.0, 99.0, "long")
    assert qty == 200
    assert abs(risk - 400.0) < 1e-9


def test_later_bar_gap_stop_exits_at_open() -> None:
    bars = [bar(100, 105, 106, 104, 105), bar(160, 98, 99, 97, 98)]
    ex_ts, ex_raw, reason, gap_stop, gap_target, ambiguous = m.simulate_exit(
        bars, 0, "long", 100.0, 110.0, 105.0, 300
    )
    assert (ex_ts, ex_raw, reason) == (220, 98, "stop_loss")
    assert gap_stop is True and gap_target is False and ambiguous is False


def test_later_bar_gap_target_exits_at_open() -> None:
    bars = [bar(100, 105, 106, 104, 105), bar(160, 112, 113, 111, 112)]
    ex_ts, ex_raw, reason, gap_stop, gap_target, ambiguous = m.simulate_exit(
        bars, 0, "long", 100.0, 110.0, 105.0, 300
    )
    assert (ex_ts, ex_raw, reason) == (220, 112, "take_profit")
    assert gap_stop is False and gap_target is True and ambiguous is False


def test_short_later_bar_gaps_exit_at_open() -> None:
    bars = [bar(100, 95, 96, 94, 95), bar(160, 102, 103, 101, 102)]
    ex_ts, ex_raw, reason, gap_stop, gap_target, ambiguous = m.simulate_exit(
        bars, 0, "short", 100.0, 90.0, 95.0, 300
    )
    assert (ex_ts, ex_raw, reason) == (220, 102, "stop_loss")
    assert gap_stop is True and gap_target is False and ambiguous is False

    bars = [bar(100, 95, 96, 94, 95), bar(160, 88, 89, 87, 88)]
    ex_ts, ex_raw, reason, gap_stop, gap_target, ambiguous = m.simulate_exit(
        bars, 0, "short", 100.0, 90.0, 95.0, 300
    )
    assert (ex_ts, ex_raw, reason) == (220, 88, "take_profit")
    assert gap_stop is False and gap_target is True and ambiguous is False


def test_later_bar_ambiguous_still_uses_stop() -> None:
    bars = [bar(100, 105, 106, 104, 105), bar(160, 105, 111, 99, 105)]
    ex_ts, ex_raw, reason, gap_stop, gap_target, ambiguous = m.simulate_exit(
        bars, 0, "long", 100.0, 110.0, 105.0, 300
    )
    assert (ex_ts, ex_raw, reason) == (220, 100.0, "stop_loss")
    assert gap_stop is False and gap_target is False and ambiguous is True


def test_verifier_later_bar_gap_exits_at_open() -> None:
    import verify_entrada_limite as v

    bars = [(100, 105.0, 106.0, 104.0, 105.0), (160, 98.0, 99.0, 97.0, 98.0)]
    ex_ts, ex_raw, reason, gap_stop, gap_target, ambiguous = v.simulate_exit(
        bars, 0, "long", 100.0, 110.0, 300
    )
    assert (ex_ts, ex_raw, reason) == (220, 98.0, "stop_loss")
    assert gap_stop is True and gap_target is False and ambiguous is False


@pytest.mark.skipif(
    not DATA.is_file(),
    reason="needs local real market data (data/real/bars_mnq_nq_es_1m_2023_2026.csv)",
)
def test_integration_verifier() -> None:
    result = subprocess.run(
        [sys.executable, "var/entrada_limite/verify_entrada_limite.py"],
        cwd=ROOT, text=True, capture_output=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "fills, targets, qty, costes" in result.stdout
