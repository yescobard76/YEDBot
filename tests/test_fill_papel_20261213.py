"""Tests de la auditoría del fill del 8765 en papel (2026-12-13)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "var/auditoria_fill/verify_fill_papel.py"


def load_verify():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("fill_papel_verify_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


verify = load_verify()
needs_data = pytest.mark.skipif(
    not verify.DATA.is_file(),
    reason="needs local real market data (data/real/bars_mnq_nq_es_1m_2023_2026.csv)",
)


def test_snapshot_sellado():
    assert verify.sha256(verify.CONFIG) == "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
    rows = verify.load_rows()
    assert len(rows) == 235
    assert all(row["mode"] == "paper" for row in rows)
    assert all(row["meta_obj"]["config_sha256"] == verify.SNAPSHOT_CONFIG for row in rows)


@needs_data
def test_data_hash_matches():
    assert verify.sha256(verify.DATA) == "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"


@needs_data
def test_emparejamiento_empirico():
    rows = verify.load_rows()
    got = verify.measure(rows, verify.load_bars())
    assert got["ops"] == 235
    assert got["missing_bars"] == 0
    assert got["signal_matches"] == 235
    assert got["next_matches"] == 4
    assert got["both"] == 4
    assert got["next_only"] == 0
    assert got["neither"] == 0
    assert got["trigger_before_entry"] == 235


@needs_data
def test_economia_del_fill():
    rows = verify.load_rows()
    got = verify.measure(rows, verify.load_bars())
    assert got["paper_net"] == 14445.62
    assert got["next_net"] == -284.88
    assert got["delta"] == 14730.5
    assert got["per_op"] == 62.68
    assert got["paper_pf_usd"] == 1.2277
    assert got["next_pf_usd"] == 0.9959
    assert got["paper_pf_r"] == 1.2159
    assert got["next_pf_r"] == 0.9866


def test_ruta_compartida_en_el_informe():
    text = verify.REPORT.read_text(encoding="utf-8")
    assert "server/engine.py:44-50" in text
    assert "server/backtest.py:560" in text
    assert "misma clase" in text
    assert "harness de investigación" in text
    assert "fill_model=signal_price" in text


@needs_data
def test_informe_y_verificador():
    payload = json.loads(verify.RESULT.read_text(encoding="utf-8"))
    rows = verify.load_rows()
    got = verify.measure(rows, verify.load_bars())
    verify.check_saved(payload, got)
    verify.check_report(payload)
    assert verify.main() == 0
