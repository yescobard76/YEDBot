"""Tests del estudio de ejecución: límites, P&L, métricas y preregistro."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "var/ejecucion_2025_2023_2024/measure_ejecucion.py"


def load_measure():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("ejecucion_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


measure = load_measure()


def test_preregistro_sellado():
    assert measure.check_prereg()["sha256"] == "c799ce3b2ad2cbcc2c3aedc10a3ce0c1cf71b4812996e7ad9b6fadd9ea329e32"


def test_limite_largo_toca_y_precio_mejor():
    row = {"direction": "long", "signal_ts": 40, "entry_ts": 160, "exit_ts": 1000, "signal_entry": 100.0}
    bars = {100: (101.0, 102.0, 99.0, 100.5)}
    assert measure.fill_limit(bars, row, 100.0) == (100, 100.0)
    bars = {100: (99.0, 100.0, 98.0, 99.5)}
    assert measure.fill_limit(bars, row, 100.0) == (100, 99.0)


def test_limite_largo_no_toca_en_cinco_barras():
    row = {"direction": "long", "signal_ts": 40, "entry_ts": 160, "exit_ts": 1000, "signal_entry": 100.0}
    bars = {100 + i * 60: (101.0, 102.0, 100.5, 101.0) for i in range(5)}
    assert measure.fill_limit(bars, row, 100.0) is None


def test_limite_corto_toca():
    row = {"direction": "short", "signal_ts": 40, "entry_ts": 160, "exit_ts": 1000, "signal_entry": 100.0}
    assert measure.fill_limit({100: (99.0, 101.0, 98.0, 100.0)}, row, 100.0) == (100, 100.0)
    assert measure.fill_limit({100: (101.0, 102.0, 100.0, 101.0)}, row, 100.0) == (100, 101.0)


def test_ventana_empieza_en_senal_no_en_entry():
    row = {"direction": "long", "signal_ts": 40, "entry_ts": 200, "exit_ts": 1000, "signal_entry": 100.0}
    # La barra de signal+60 llena; no se espera a entry_ts.
    assert measure.fill_limit({100: (101.0, 102.0, 99.0, 100.0)}, row, 100.0) == (100, 100.0)
    # Una barra en signal+360 queda fuera de la ventana.
    row = {"direction": "long", "signal_ts": 40, "entry_ts": 400, "exit_ts": 1000, "signal_entry": 100.0}
    assert measure.fill_limit({400: (101.0, 102.0, 99.0, 100.0)}, row, 100.0) is None


def test_pnl_con_slip_y_comision():
    row = {"direction": "long", "qty": 2, "raw_exit": 105.0}
    assert measure.compute_pnl(row, 100.0, 2) == 16.24


def test_metrics_fill_rate_y_pf():
    rows = [
        {"filled": True, "pnl": 10.0, "fill_base": 100.0, "entry_eff": 100.5},
        {"filled": True, "pnl": -5.0, "fill_base": 101.0, "entry_eff": 101.5},
        {"filled": False, "pnl": 0.0, "fill_base": None, "entry_eff": None},
    ]
    got = measure.metrics(rows)
    assert got["signals"] == 3
    assert got["filled"] == 2
    assert got["fill_rate"] == 66.67
    assert got["net"] == 5.0
    assert got["profit_factor"] == 2.0
