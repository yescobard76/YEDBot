"""Pruebas del flag M2 ``risk.size_at_fill`` (sizing al fill).

Cubren el default apagado, el recálculo con el stop efectivo, la cancelación
con qty < 1 y la compatibilidad del hash canónico. No ejecutan motores ni
tocan perfiles, DB o red.
"""

from __future__ import annotations

import pytest

from server.config import Settings, apply_settings
from server.execution import ExecutionEngine
from server.models import Bar, Signal


def signal(*, qty: int = 5, entry: float = 20_000.0, stop: float = 19_900.0) -> Signal:
    return Signal(
        id="sig-1",
        ts=0,
        direction="long",
        entry_price=entry,
        stop=stop,
        target=entry + 300.0,
        qty=qty,
        risk_amount=250.0,
        signal_type="ORB",
        entry_reason="test",
        reference_level=entry,
        breakout_level=entry,
    )


def bar(ts: int = 60, open_: float = 20_000.0) -> Bar:
    return Bar(ts, open_, open_ + 10.0, open_ - 10.0, open_)


def fill(settings: Settings, sig: Signal) -> ExecutionEngine:
    engine = ExecutionEngine(settings, mode="backtest")
    engine.arm(sig)
    engine.on_bar(bar())
    return engine


def test_flag_defaults_off_and_is_patchable():
    assert Settings().risk.size_at_fill is False
    patched = apply_settings(Settings(), {"risk": {"size_at_fill": True}})
    assert patched.risk.size_at_fill is True
    # El resto del bloque de riesgo no cambia al activar el flag.
    assert patched.risk.risk_per_trade_pct == Settings().risk.risk_per_trade_pct
    assert patched.risk.max_contracts == Settings().risk.max_contracts


def test_flag_off_keeps_signal_qty():
    engine = fill(Settings(), signal(qty=5))
    assert engine.position is not None
    assert engine.position.qty == 5
    assert engine.position.meta["planned_qty"] == 5
    assert engine.size_at_fill_zero == []
    # Fill next_open con slippage adverso de 1 tick.
    assert engine.position.entry_price == pytest.approx(20_000.25)


def test_flag_on_resizes_to_fill_stop():
    settings = apply_settings(Settings(), {"risk": {"size_at_fill": True}})
    engine = fill(settings, signal(qty=5))
    assert engine.position is not None
    # fill 20.000,25 y stop 19.900 => 401 ticks => floor(250 / 200,5) = 1.
    assert engine.position.entry_price == pytest.approx(20_000.25)
    assert engine.position.qty == 1
    assert engine.position.risk_amount == pytest.approx(200.5)
    assert engine.position.meta["planned_qty"] == 5
    assert engine.position.risk_amount <= 250.0


def test_flag_on_cancels_entry_when_qty_is_zero():
    settings = apply_settings(Settings(), {"risk": {"size_at_fill": True}})
    engine = fill(settings, signal(qty=5, stop=18_000.0))
    assert engine.position is None
    assert engine.pending_entry is None
    assert len(engine.size_at_fill_zero) == 1
    record = engine.size_at_fill_zero[0]
    assert record["signal_id"] == "sig-1"
    assert record["fill_status"] == "size_at_fill_zero"
    assert record["qty"] == 0
    assert record["planned_qty"] == 5
    assert record["stop_ticks_fill"] == pytest.approx(8001.0)
    assert engine.closed_trades == []


def test_size_at_fill_refuses_paper_without_real_equity():
    settings = apply_settings(Settings(), {"risk": {"size_at_fill": True}})
    for mode in ("paper", "live"):
        with pytest.raises(ValueError, match="equity real"):
            ExecutionEngine(settings, mode=mode)


def test_size_at_fill_paper_uses_the_account_equity_source():
    settings = apply_settings(Settings(), {"risk": {"size_at_fill": True}})
    engine = ExecutionEngine(
        settings, mode="paper", equity_source=lambda: 50_000.0
    )
    engine.arm(signal(qty=5))
    engine.on_bar(bar())
    assert engine.position is not None
    # Con 50.000 de equity el presupuesto es 500: 2 contratos, no 1.
    assert engine.position.qty == 2


def test_size_at_fill_refuses_non_positive_equity():
    settings = apply_settings(Settings(), {"risk": {"size_at_fill": True}})
    for bad in (0.0, float("nan")):
        engine = ExecutionEngine(
            settings, mode="paper", equity_source=lambda value=bad: value
        )
        engine.arm(signal(qty=5))
        with pytest.raises(RuntimeError, match="sizing"):
            engine.on_bar(bar())
        assert engine.position is None


def test_canonical_hash_ignores_false_but_not_true():
    from server.experiments import canonical_config, config_sha256

    base = Settings()
    assert "size_at_fill" not in canonical_config(base)["risk"]
    enabled = apply_settings(base, {"risk": {"size_at_fill": True}})
    assert canonical_config(enabled)["risk"]["size_at_fill"] is True
    assert config_sha256(base) != config_sha256(enabled)
