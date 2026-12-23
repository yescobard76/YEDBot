from __future__ import annotations

import hashlib
import importlib.util
import math
from pathlib import Path

from server.config import Settings, apply_settings
from server.execution import ExecutionEngine
from server.models import Bar, Signal

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "var/sizing_riesgo_fijo/measure_sizing_riesgo_fijo.py"
PRE = ROOT / "var/sizing_riesgo_fijo/PREREGISTRO_SIZING_RIESGO_FIJO_20261213.md"
CONFIG = ROOT / "profiles/live_8765/config.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module():
    spec = importlib.util.spec_from_file_location("sizing_riesgo_fijo", MODULE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_prereg_and_config_hashes():
    assert sha(PRE) == "8bd21514e5ec18c31d92729900a4db6e6bba8d27ddfad0822aff82cdf963cdeb"
    assert sha(CONFIG) == "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"


def test_fixed_risk_formula_boundaries():
    cases = [
        ("MNQ", 100.0, 0.50, 8),
        ("MNQ", 800.0, 0.50, 1),
        ("MNQ", 801.0, 0.50, 0),
        ("NQ", 80.0, 5.00, 1),
        ("NQ", 81.0, 5.00, 0),
        ("ES", 32.0, 12.50, 1),
        ("ES", 33.0, 12.50, 0),
    ]
    for _, stop_ticks, tick_value, expected in cases:
        qty = int(math.floor(400.0 / (stop_ticks * tick_value) + 1e-9))
        assert qty == expected
        assert qty < 1 or qty * stop_ticks * tick_value <= 400.0 + 1e-9


def test_effective_dedup_keeps_es():
    module = load_module()
    rows = [
        {"family": "NQ", "signal_id": "s1", "instrument": "MNQ"},
        {"family": "NQ", "signal_id": "s1", "instrument": "NQ"},
        {"family": "NQ", "signal_id": "s2", "instrument": "NQ"},
        {"family": "ES", "signal_id": "s1", "instrument": "ES"},
    ]
    got = module.effective_rows(rows)
    assert [(r["family"], r["signal_id"], r["instrument"]) for r in got] == [
        ("NQ", "s1", "MNQ"),
        ("NQ", "s2", "NQ"),
        ("ES", "s1", "ES"),
    ]


def test_discard_counts_by_year_and_arm():
    module = load_module()
    rows = [
        {"year": 2023, "filtered": False, "reason": "qty<1"},
        {"year": 2023, "filtered": True, "reason": "qty<1"},
        {"year": 2024, "filtered": True, "reason": "fill_zero"},
    ]
    base = module.discard_counts(rows)
    filt = module.discard_counts(rows, "filter")
    assert base["total"] == 3
    assert base["by_year"]["2023"] == 2
    assert base["qty_lt_1"] == 2 and base["fill_zero"] == 1
    assert filt["total"] == 2
    assert filt["by_year"]["2024"] == 1


def test_gate_rejects_short_sample_even_with_pf_edge():
    module = load_module()
    def row(net: float):
        return {
            "instrument": "MNQ", "signal_id": f"s{net}", "family": "NQ",
            "entry_ts": 0, "exit_ts": 0, "risk_amount": 400.0,
            "net": net, "gross": net, "qty": 1, "slip": 0.0, "fees": 0.0,
        }
    base = [row(-10.0) for _ in range(20)] + [row(5.0)]
    filt = [row(20.0) for _ in range(20)]
    result = module.gate(base, filt)
    assert result["sample_ok"] is False
    assert result["pf_ok"] is True
    assert result["confirmed"] is False
    assert result["surviving_arm"] == "baseline"
    assert result["verdict"] == "falta de muestra; no aprobado"


def _fill_signal(qty: int, entry: float, stop: float, risk: float) -> tuple[ExecutionEngine, Signal]:
    settings = apply_settings(
        Settings(),
        {"execution": {"tick_size": 0.25, "tick_value": 5.0, "slippage_ticks": 1}},
    )
    sig = Signal(
        id="sig-1", ts=0, direction="long", entry_price=entry, stop=stop,
        target=entry + 2 * (entry - stop), qty=qty, risk_amount=risk,
        signal_type="ORB", entry_reason="test", reference_level=entry,
        breakout_level=entry,
    )
    engine = ExecutionEngine(settings, mode="backtest")
    engine.arm(sig)
    engine.on_bar(Bar(60, entry, entry + 10, entry - 10, entry))
    return engine, sig


def test_fill_budget_is_1r_not_effective_signal_risk():
    # Stop de 64 ticks: el signal arriesga 320, pero el presupuesto es 1R=400.
    # El fill amplía a 65 ticks (325); con presupuesto 320 se cancelaría.
    engine, _ = _fill_signal(qty=1, entry=20_000.0, stop=19_984.0, risk=400.0)
    assert engine.position is not None
    assert engine.position.qty == 1
    assert engine.position.risk_amount == 325.0
    assert engine.size_at_fill_zero == []


def test_fill_zero_only_when_fill_exceeds_1r():
    # Con el flag apagado se conserva la cantidad de la señal aunque el fill
    # amplíe el riesgo efectivo por encima de 1R.
    engine, _ = _fill_signal(qty=1, entry=20_000.0, stop=19_980.0, risk=400.0)
    assert engine.position is not None
    assert engine.position.qty == 1
    assert engine.position.risk_amount == 405.0
    assert engine.size_at_fill_zero == []

    # Con size_at_fill el presupuesto es 1% de la equity (250 USD): 81 ticks
    # x 5 USD = 405 USD no caben y la entrada se cancela.
    settings = apply_settings(
        Settings(),
        {
            "execution": {"tick_size": 0.25, "tick_value": 5.0, "slippage_ticks": 1},
            "risk": {"size_at_fill": True},
        },
    )
    sig = Signal(
        id="sig-1", ts=0, direction="long", entry_price=20_000.0, stop=19_980.0,
        target=20_040.0, qty=1, risk_amount=400.0, signal_type="ORB",
        entry_reason="test", reference_level=20_000.0, breakout_level=20_000.0,
    )
    engine = ExecutionEngine(settings, mode="paper", equity_source=lambda: 25_000.0)
    engine.arm(sig)
    engine.on_bar(Bar(60, 20_000.0, 20_010.0, 19_990.0, 20_000.0))
    assert engine.position is None
    assert len(engine.size_at_fill_zero) == 1
    assert engine.size_at_fill_zero[0]["stop_ticks_fill"] == 81.0


def test_research_engine_enforces_fill_budget():
    module = load_module()
    settings = module.build_settings(module.SPECS["NQ"])
    engine = module.FixedRiskExecution(settings, mode="backtest")
    sig = Signal(
        id="sig-1", ts=0, direction="long", entry_price=20_000.0, stop=19_980.0,
        target=20_040.0, qty=1, risk_amount=400.0, signal_type="ORB",
        entry_reason="test", reference_level=20_000.0, breakout_level=20_000.0,
    )
    engine.arm(sig)
    engine.on_bar(Bar(60, 20_000.0, 20_010.0, 19_990.0, 20_000.0))
    assert engine.position is None
    assert len(engine.size_at_fill_zero) == 1
    assert engine.size_at_fill_zero[0]["stop_ticks_fill"] == 81.0


def test_research_engine_clamps_qty_to_fill_budget():
    module = load_module()
    settings = module.build_settings(module.SPECS["MNQ"])
    engine = module.FixedRiskExecution(settings, mode="backtest")
    sig = Signal(
        id="sig-1", ts=0, direction="long", entry_price=20_000.0, stop=19_975.0,
        target=20_050.0, qty=8, risk_amount=400.0, signal_type="ORB",
        entry_reason="test", reference_level=20_000.0, breakout_level=20_000.0,
    )
    engine.arm(sig)
    engine.on_bar(Bar(60, 20_000.0, 20_010.0, 19_990.0, 20_000.0))
    assert engine.position is not None
    assert engine.position.qty == 7
    assert engine.position.meta["planned_qty"] == 8
    assert engine.position.risk_amount == 353.5


def test_research_engine_does_not_increase_qty_on_favorable_gap():
    module = load_module()
    settings = module.build_settings(module.SPECS["MNQ"])
    engine = module.FixedRiskExecution(settings, mode="backtest")
    sig = Signal(
        id="sig-1", ts=0, direction="long", entry_price=20_000.0, stop=19_975.0,
        target=20_050.0, qty=8, risk_amount=400.0, signal_type="ORB",
        entry_reason="test", reference_level=20_000.0, breakout_level=20_000.0,
    )
    engine.arm(sig)
    engine.on_bar(Bar(60, 19_980.0, 19_990.0, 19_979.0, 19_985.0))
    assert engine.position is not None
    assert engine.position.qty == 8


def test_metrics_keep_usd_and_r():
    module = load_module()
    rows = [
        {"instrument": "MNQ", "signal_id": "a", "entry_ts": 0, "exit_ts": 1, "risk_amount": 400.0,
         "gross": 200.0, "net": 190.0, "qty": 2, "slip": 0.0, "fees": 0.0},
        {"instrument": "MNQ", "signal_id": "b", "entry_ts": 2, "exit_ts": 3, "risk_amount": 200.0,
         "gross": -100.0, "net": -110.0, "qty": 1, "slip": 0.0, "fees": 0.0},
    ]
    m = module.metrics(rows)
    assert m["ops"] == 2 and m["wins"] == 1
    assert m["net"] == 80.0
    assert abs(m["net_r"] - (0.475 - 0.55)) < 1e-9
    assert m["net_pf"] == round(190.0 / 110.0, 4)
    assert abs(m["avg_r"] - ((0.475 - 0.55) / 2)) < 1e-9
