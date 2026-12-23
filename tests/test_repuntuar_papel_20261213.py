"""Tests de la re-puntuación del paper y del parche next_open."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "var/repuntuar_papel/verify_repuntuar_papel.py"


def load_verify():
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("repuntuar_verify_test", VERIFY)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


verify = load_verify()
needs_data = pytest.mark.skipif(
    not verify.DATA.is_file(),
    reason="needs local real market data (data/real/bars_mnq_nq_es_1m_2023_2026.csv)",
)


def test_snapshot_y_config():
    assert verify.sha256(verify.CONFIG) == verify.EXPECTED_CONFIG
    rows = verify.load_snapshot()
    assert len(rows) == 244
    assert all(r["mode"] == "paper" for r in rows)
    assert all(r["meta_obj"]["config_sha256"] == verify.SNAPSHOT_CONFIG for r in rows)


@needs_data
def test_data_hash_matches():
    assert verify.sha256(verify.DATA) == verify.EXPECTED_DATA


@needs_data
def test_metricas_reconstruidas():
    rows = verify.load_snapshot()
    bars, meta = verify.load_bars()
    got = verify.measure(rows, bars, meta.get("prev"))
    assert got["ops"] == 244
    assert got["missing_bars"] == 0
    assert got["cost_mismatch"] == 0
    assert got["paper"]["net"] == 14621.78
    assert got["paper"]["pf_usd"] == 1.219
    assert got["paper"]["pf_r"] == 1.2078
    assert got["paper"]["dd_r"] == 10.9868
    assert got["next_open"]["net"] == -637.72
    assert got["next_open"]["pf_usd"] == 0.9912
    assert got["next_open"]["pf_r"] == 0.982
    assert got["next_open"]["dd_r"] == 20.3848
    assert got["delta_net"] == 15259.5
    assert got["delta_per_op"] == 62.54


def test_parche_aplica_sin_tocar_config():
    check = subprocess.run(
        ["git", "apply", "-R", "--check", "--ignore-whitespace", "var/arreglo_fill/next_open.patch"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert check.returncode == 0, check.stderr
    assert verify.sha256(verify.PATCH) == verify.EXPECTED_PATCH
    text = verify.PATCH.read_text(encoding="utf-8")
    assert text.count("@@ -") == 1
    assert "-    \"fill_model\": \"signal_price\"" in text
    assert "+    \"fill_model\": \"next_open\"" in text
    assert json.loads(verify.CONFIG.read_text(encoding="utf-8"))["execution"]["fill_model"] == "next_open"


def test_borde_sin_barra_y_gap():
    from server.config import Settings
    from server.execution import ExecutionEngine
    from server.models import Bar, Signal

    settings = Settings.model_validate(json.loads(verify.CONFIG.read_text(encoding="utf-8")))
    settings.execution.fill_model = "next_open"
    ts = 1_700_000_000
    sig = Signal(
        id="edge", ts=ts, direction="long", entry_price=100.0, stop=99.0,
        target=120.0, qty=1, risk_amount=400.0, signal_type="edge",
        entry_reason="edge", reference_level=100.0, breakout_level=101.0,
    )
    no_bar = ExecutionEngine(settings, mode="backtest")
    no_bar.arm(sig)
    assert no_bar.position is None
    # Sin barra no hay on_bar: no hay fill y no hay excepción.
    assert no_bar.pending_entry is not None

    fe = ExecutionEngine(settings, mode="backtest")
    fe.arm(sig)
    bar = Bar(ts=ts + 60, open=110.0, high=111.0, low=109.0, close=110.5)
    fe.on_bar(bar)
    assert fe.position is not None
    assert fe.position.entry_price == 110.25
    assert fe.position.entry_ts == bar.ts


@needs_data
def test_informe_y_verificador():
    payload = json.loads(verify.RESULT.read_text(encoding="utf-8"))
    rows = verify.load_snapshot()
    bars, meta = verify.load_bars()
    got = verify.measure(rows, bars, meta.get("prev"))
    verify.check_saved(payload, got)
    verify.check_report(payload)
    assert verify.main() == 0
