"""Riesgo: límites diarios, sizing, prop firm, ventana de noticias y rechazos."""

from __future__ import annotations

import math
from datetime import date

import pytest

from server.config import Settings
from server.models import Signal
from server.risk import RiskManager
from server.timeutil import timestamp_for


def _signal(**overrides) -> Signal:
    payload = {
        "id": "sig-1",
        "ts": timestamp_for(date(2026, 12, 1), "10:00"),
        "direction": "long",
        "entry_price": 100.0,
        "stop": 99.0,
        "target": 103.0,
        "qty": 1,
        "risk_amount": 2.0,
        "signal_type": "ORB",
        "entry_reason": "ruptura",
        "reference_level": 100.0,
        "breakout_level": 100.0,
        "meta": {"orb_high": 100.0, "orb_low": 99.0},
    }
    payload.update(overrides)
    return Signal(**payload)


def _evaluate_kwargs(**overrides) -> dict:
    payload = {
        "equity": 25_000.0,
        "open_positions": 0,
        "day_pnl": 0.0,
        "day_start_equity": 25_000.0,
        "trades_today": 0,
        "now_ts": timestamp_for(date(2026, 12, 1), "10:00"),
        "last_exit_ts": None,
        "consecutive_losses": 0,
        "has_pending_entry": False,
    }
    payload.update(overrides)
    return payload


def test_daily_profit_limit_is_optional_and_uses_initial_capital() -> None:
    assert RiskManager(Settings()).daily_profit_limit() is None
    settings = Settings.model_validate({"risk": {"max_daily_profit_pct": 2.0}})
    assert RiskManager(settings).daily_profit_limit() == 500.0


def test_daily_loss_remaining_never_goes_negative() -> None:
    risk = RiskManager(Settings())
    assert risk.daily_loss_remaining(-50.0, 25_000.0) == 700.0
    assert risk.daily_loss_remaining(-800.0, 25_000.0) == 0.0


def test_volatility_scale_ignores_invalid_inputs() -> None:
    settings = Settings.model_validate({"risk": {"vol_sizing_enabled": True}})
    risk = RiskManager(settings)
    assert risk.volatility_scale(None, 10.0) == 1.0
    assert risk.volatility_scale(10.0, None) == 1.0
    assert risk.volatility_scale(float("nan"), 10.0) == 1.0
    assert risk.volatility_scale(10.0, float("inf")) == 1.0
    assert risk.volatility_scale(0.0, 10.0) == 1.0
    assert risk.volatility_scale(10.0, -1.0) == 1.0
    assert risk.volatility_scale(5.0, 10.0) == 1.5
    assert risk.volatility_scale(20.0, 10.0) == 0.5


def test_size_rejects_zero_tick_value_and_insufficient_capital() -> None:
    zero_tick = Settings.model_validate({"execution": {"tick_value": 0.0}})
    qty, amount, reason = RiskManager(zero_tick).size(25_000.0, 4.0)
    assert (qty, amount) == (0, 0.0)
    assert reason == "Valor de tick inválido"

    qty, amount, reason = RiskManager(Settings()).size(0.0, 4.0)
    assert (qty, amount) == (0, 0.0)
    assert "Capital/riesgo insuficiente" in reason


def test_prop_entry_cutoff_prefers_last_entry_time_and_falls_back_to_close() -> None:
    plain = RiskManager(Settings())
    assert plain.prop_entry_cutoff_time() == "15:55"

    no_close = Settings.model_validate({"risk": {"close_at_session_end": False}})
    assert RiskManager(no_close).prop_entry_cutoff_time() == ""

    prop = Settings.model_validate(
        {
            "prop": {
                "enabled": True,
                "profile": "topstep_50k",
                "last_entry_time": "16:08",
                "forced_close_time": "16:10",
            }
        }
    )
    assert RiskManager(prop).prop_entry_cutoff_time() == "16:08"
    assert RiskManager(prop).prop_forced_close_time() == "15:55"

    prop_no_entry = Settings.model_validate(
        {
            "prop": {
                "enabled": True,
                "profile": "apex_50k",
                "last_entry_time": "",
                "forced_close_time": "15:30",
            }
        }
    )
    assert RiskManager(prop_no_entry).prop_entry_cutoff_time() == "15:30"


def test_in_news_window_requires_enabled_prop_and_configured_times() -> None:
    assert RiskManager(Settings()).in_news_window(timestamp_for(date(2026, 12, 1), "08:35")) is False

    prop = Settings.model_validate(
        {"prop": {"enabled": True, "profile": "topstep_50k"}}
    )
    risk = RiskManager(prop)
    assert risk.in_news_window(timestamp_for(date(2026, 12, 1), "08:35")) is True
    assert risk.in_news_window(timestamp_for(date(2026, 12, 1), "08:41")) is False


def test_prop_methods_are_noops_when_disabled() -> None:
    risk = RiskManager(Settings())
    risk.prop_start_day("2026-12-01", 50_000.0)
    assert risk.prop_floor is None
    assert risk.prop_update(40_000.0) == ""
    assert risk.prop_failed is False
    risk.prop_end_day("2026-12-01", 51_000.0, 1_000.0)
    assert risk.prop_floor is None
    assert risk.prop_best_day_pnl == 0.0
    assert risk.prop_status() == {"enabled": False}


def test_prop_end_day_initializes_the_floor_when_missing() -> None:
    prop = Settings.model_validate(
        {
            "prop": {
                "enabled": True,
                "account_size": 50_000.0,
                "max_loss": 2_000.0,
                "trailing_mode": "end_of_day",
                "trailing_cap": 0.0,
            }
        }
    )
    risk = RiskManager(prop)
    risk.prop_end_day("2026-12-01", 51_000.0, 1_000.0)
    assert risk.prop_floor == 49_000.0
    assert risk.prop_best_day_pnl == 1_000.0


def test_evaluate_rejects_emergency_brake_and_failed_prop() -> None:
    risk = RiskManager(Settings())
    risk.trigger_emergency("fallo de red", 123)
    decision = risk.evaluate(_signal(), **_evaluate_kwargs())
    assert decision.ok is False
    assert decision.reason == "Parada de emergencia activa: fallo de red"

    risk.clear_emergency()
    risk.trigger_daily_brake("pérdida diaria")
    decision = risk.evaluate(_signal(), **_evaluate_kwargs())
    assert decision.ok is False
    assert decision.reason == "Freno diario activo: pérdida diaria"

    prop = Settings.model_validate({"prop": {"enabled": True}})
    prop_risk = RiskManager(prop)
    prop_risk.prop_failed = True
    prop_risk.prop_failed_reason = "límite tocado"
    decision = prop_risk.evaluate(_signal(), **_evaluate_kwargs())
    assert decision.ok is False
    assert decision.reason == "Cuenta de prop firm fallida: límite tocado"


def test_evaluate_rejects_pending_positions_stop_cap_and_outside_window() -> None:
    risk = RiskManager(Settings())
    decision = risk.evaluate(_signal(), **_evaluate_kwargs(has_pending_entry=True))
    assert decision.reason == "Ya existe una orden de entrada pendiente"

    decision = risk.evaluate(_signal(), **_evaluate_kwargs(open_positions=1))
    assert decision.reason == "Máximo de posiciones simultáneas alcanzado"

    wide_stop = _signal(entry_price=100.0, stop=40.0)
    decision = risk.evaluate(wide_stop, **_evaluate_kwargs())
    assert decision.reason == "Stop de 240 ticks excede el máximo (200)"

    late = timestamp_for(date(2026, 12, 1), "16:00")
    decision = risk.evaluate(_signal(), **_evaluate_kwargs(now_ts=late))
    assert decision.reason == "Fuera de la ventana de operación (09:00–15:30 ET)"


def test_evaluate_rejects_daily_profit_target_and_consecutive_losses() -> None:
    settings = Settings.model_validate(
        {"risk": {"max_daily_profit_pct": 1.0, "no_trade_after_consecutive_losses": 2}}
    )
    risk = RiskManager(settings)
    decision = risk.evaluate(_signal(), **_evaluate_kwargs(day_pnl=300.0))
    assert decision.reason == "Objetivo de beneficio diario alcanzado (300.00 USD)"

    decision = risk.evaluate(_signal(), **_evaluate_kwargs(consecutive_losses=2))
    assert decision.reason == "2 pérdidas consecutivas: entradas bloqueadas"


def test_evaluate_rejects_when_prop_floor_is_touched() -> None:
    prop = Settings.model_validate(
        {
            "prop": {
                "enabled": True,
                "account_size": 50_000.0,
                "max_loss": 2_000.0,
                "consistency_pct": 0.0,
                "forced_close_time": "",
                "last_entry_time": "",
                "news_window_minutes": 0,
            }
        }
    )
    risk = RiskManager(prop)
    risk.prop_floor = 48_000.0
    decision = risk.evaluate(_signal(), **_evaluate_kwargs(equity=47_000.0))
    assert decision.ok is False
    assert "Pérdida máxima de prop firm alcanzada" in decision.reason


def test_min_stop_or_reason_rejects_non_finite_ratio() -> None:
    settings = Settings.model_validate({"risk": {"min_stop_or_ratio": 0.25}})
    risk = RiskManager(settings)
    signal = _signal(entry_price=float("nan"))
    decision = risk.evaluate(signal, **_evaluate_kwargs())
    assert decision.ok is False
    assert decision.reason == "Relación stop/ORB inválida"


def test_evaluate_passes_and_open_risk_pct_handles_zero_equity() -> None:
    risk = RiskManager(Settings())
    decision = risk.evaluate(_signal(), **_evaluate_kwargs())
    assert decision.ok is True
    assert decision.qty == 5
    assert decision.risk_amount == 10.0
    assert decision.stop_ticks == 4.0
    assert risk.open_risk_pct(10.0, 25_000.0) == 0.04
    assert risk.open_risk_pct(10.0, 0.0) == 0.0
    assert math.isfinite(decision.stop_ticks)
