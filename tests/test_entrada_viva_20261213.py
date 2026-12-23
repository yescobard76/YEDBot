"""Tests del estudio entrada viva vs A vs B (2026-12-13)."""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "var/entrada_viva/verify_entrada_viva.py"


def load_verify():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("entrada_viva_verify_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


verify = load_verify()
needs_data = pytest.mark.skipif(
    not verify.DATA.is_file(),
    reason="needs local real market data (data/real/bars_mnq_nq_es_1m_2023_2026.csv)",
)


def test_preregistro_y_entradas_selladas():
    assert verify.sha256(verify.PRE) == "4a3f93a65d799676e857b6f66990f6426b059d3c4f5c6a9e4e1f4273e65f557e"
    assert verify.sha256(verify.LIVE) == "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
    assert verify.sha256(verify.REF) == "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"


@needs_data
def test_data_hash_matches():
    assert verify.sha256(verify.DATA) == "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"


def test_baseline_viva_297():
    rows = verify.load(verify.REF)
    m = verify.metrics(rows)
    assert m["ops"] == 297
    assert abs(m["pf_r"] - 0.9693) < 1e-9
    assert abs(m["net"] + 881.44) < 0.02
    assert abs(m["dd_r"] - 21.019) < 1e-9


def test_a_y_b():
    a = verify.metrics(verify.load(verify.A_TRADES))
    b_rows = [r for r in verify.load(verify.B_TRADES) if str(r.get("filled")).lower() == "true"]
    b = verify.metrics(b_rows)
    assert a["ops"] == 246 and abs(a["pf_r"] - 1.1584) < 1e-9
    assert b["ops"] == 213 and abs(b["pf_r"] - 1.0645) < 1e-9
    assert len(b_rows) == 213 and 246 - len(b_rows) == 33


def test_entrada_literal_es_el_cierre_del_toque():
    rows = verify.load(verify.SIGNAL)
    check = verify.check_signal_price(rows)
    assert check["bad_entry"] == 0
    assert check["bad_net"] == 0
    assert abs(check["mean_entry_slip_ticks"] - 1.0) < 1e-9
    assert all(abs(float(r["entry_raw"]) - float(r["signal_entry"])) <= 0.5 for r in rows)


def test_auditoria_no_inventa_herencia():
    payload = json.loads(verify.RESULT.read_text(encoding="utf-8"))
    audit = verify.check_audit(payload)
    assert audit["live"] == 7
    assert audit["a"] == 0
    assert audit["other"] == 1
    assert audit["redo_a"] == 0
    assert audit["redo_config"] == 1


@needs_data
def test_informe_y_verificador():
    check = verify.check_report()
    assert not check["missing"]
    assert check["lines"] > 100
    assert verify.main() == 0
