from __future__ import annotations

import hashlib
import importlib.util
import math
from pathlib import Path

from server.config import Settings, apply_settings
from server.execution import ExecutionEngine
from server.models import Bar, Signal

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "var/mes_micro/measure_mes_micro.py"
PRE = ROOT / "var/mes_micro/PREREGISTRO_MES_MICRO_20261213.md"
CONFIG = ROOT / "profiles/live_8765/config.json"
PRE_SHA = "9ed8d090bfe057c3264780d617b9e83cd863944bb486bb9f43badd971ca3c497"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module():
    spec = importlib.util.spec_from_file_location("mes_micro", MODULE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_prereg_and_config_hashes():
    assert sha(PRE) == PRE_SHA
    assert sha(CONFIG) == "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"


def test_mes_spec_uses_es_prices_and_tenth_multiplier():
    module = load_module()
    mes = module.SPECS["MES"]
    assert mes.data_symbol == "ES"
    assert mes.primary == "ES" and mes.comparison == "NQ"
    assert mes.tick_size == 0.25
    assert mes.tick_value == 1.25
    assert mes.point_value == 5.0
    assert mes.commission == 0.37
    assert mes.tick_value * 4 == mes.point_value
    assert mes.point_value * 10 == 50.0


def test_fixed_risk_formula_boundaries_with_mes():
    cases = [
        ("MNQ", 100.0, 0.50, 8),
        ("NQ", 80.0, 5.00, 1),
        ("NQ", 81.0, 5.00, 0),
        ("MES", 100.0, 1.25, 3),
        ("MES", 320.0, 1.25, 1),
        ("MES", 321.0, 1.25, 0),
    ]
    for name, stop_ticks, tick_value, expected in cases:
        qty = int(math.floor(400.0 / (stop_ticks * tick_value) + 1e-9))
        assert qty == expected, name
        assert qty < 1 or qty * stop_ticks * tick_value <= 400.0 + 1e-9


def test_effective_dedup_keeps_mes_whole():
    module = load_module()
    rows = [
        {"family": "NQ", "signal_id": "s1", "instrument": "MNQ"},
        {"family": "NQ", "signal_id": "s1", "instrument": "NQ"},
        {"family": "NQ", "signal_id": "s2", "instrument": "NQ"},
        {"family": "MES", "signal_id": "s1", "instrument": "MES"},
        {"family": "MES", "signal_id": "s2", "instrument": "MES"},
    ]
    got = module.effective_rows(rows)
    assert [(r["family"], r["signal_id"], r["instrument"]) for r in got] == [
        ("NQ", "s1", "MNQ"),
        ("NQ", "s2", "NQ"),
        ("MES", "s1", "MES"),
        ("MES", "s2", "MES"),
    ]


def _row(ts: int, net: float, instrument: str = "MNQ", qty: int = 1) -> dict:
    return {
        "instrument": instrument, "signal_id": f"s{ts}", "family": "NQ" if instrument != "MES" else "MES",
        "entry_ts": ts, "exit_ts": ts + 60, "duration_sec": 60, "signal_ts": ts - 60,
        "signal_hour": 13, "qty": qty, "risk_amount": 400.0,
        "gross": net + 1.0, "slip": 0.5, "fees": 0.5, "net": net,
    }


def test_final_table_is_per_trade_winners_first_then_losers():
    module = load_module()
    rows = [
        _row(200, -10.0, "MNQ"),
        _row(100, 50.0, "NQ"),
        _row(150, 20.0, "MES"),
        _row(300, 5.0, "MES"),
    ]
    got = module.final_table(rows)
    assert [r["block"] for r in got] == ["Ganadoras", "Ganadoras", "Ganadoras", "Perdedoras"]
    # Orden por entry_ts dentro de cada bloque, no por PnL.
    assert [r["instrument"] for r in got[:3]] == ["NQ", "MES", "MES"]
    assert [r["gross"] for r in got[:3]] == [51.0, 21.0, 6.0]
    assert got[0]["gross_r"] == 51.0 / 400.0
    assert got[-1]["net"] == -10.0
    assert got[-1]["qty"] == 1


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


def test_gate_uses_effective_count_and_r_not_usd():
    module = load_module()
    base = [_row(1000 + n, -10.0) for n in range(20)] + [_row(2000, 5.0)]
    filt = [_row(3000 + n, 20.0) for n in range(100)]
    result = module.gate(base, filt)
    assert result["sample_ok"] is False
    assert result["ops_effective"] == 100
    assert result["pf_ok"] is True
    assert result["avg_r_ok"] is True
    assert result["confirmed"] is False
