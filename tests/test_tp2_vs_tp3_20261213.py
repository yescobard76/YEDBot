"""Tests del estudio TP3 vs TP2 vs TP3,5: sello, cohorte, targets y verificación."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "var/tp2_vs_tp3/verify_tp2_vs_tp3.py"


def load_verify():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("tp2_vs_tp3_verify_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


verify = load_verify()
needs_data = pytest.mark.skipif(
    not verify.DATA.is_file(),
    reason="needs local real market data (data/real/bars_mnq_nq_es_1m_2023_2026.csv)",
)


def test_preregistro_sellado():
    assert verify.check_prereg()["sha256"] == "b2da581abfbbf7242d0a39de858f3aa442d9f4779cb7848ee93ccb906d5d95be"


def test_hash_de_entradas():
    assert verify.sha256(verify.LIVE) == "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"


@needs_data
def test_data_hash_matches():
    assert verify.sha256(verify.DATA) == "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"


def test_cohorte_identico_y_targets():
    rows = verify.load_rows(verify.TRADES_CSV)
    by_signal = {}
    for row in rows:
        by_signal.setdefault(str(row["signal_id"]), {})[str(row["arm"])] = row
    assert len(by_signal) > 0
    for signal_id, arms in by_signal.items():
        assert set(arms) == {"tp3", "tp2", "tp35"}, signal_id
        base = arms["tp3"]
        for arm in ("tp2", "tp35"):
            for key in ("entry_ts", "direction", "qty", "stop", "signal_entry", "session"):
                assert base[key] == arms[arm][key], (signal_id, arm, key)
            assert abs(arms[arm]["target"] - verify.target_for(arms[arm], verify.ARMS[arm])) <= 1e-6, (signal_id, arm)


def test_tp3_reproduce_el_scan():
    scan = {str(row["signal_id"]): row for row in verify.load_rows(verify.SCAN_CSV)}
    tp3 = {str(row["signal_id"]): row for row in verify.load_rows(verify.TRADES_CSV) if row["arm"] == "tp3"}
    assert set(scan) == set(tp3)
    for signal_id, expected in scan.items():
        got = tp3[signal_id]
        for key in ("entry_ts", "exit_ts", "direction", "qty", "stop", "target", "entry_price", "exit_price", "exit_reason"):
            assert expected[key] == got[key], (signal_id, key)
        assert abs(float(expected["pnl"]) - float(got["engine_pnl"])) <= 0.02


@needs_data
def test_verificador_independiente_completo():
    assert verify.main() == 0
