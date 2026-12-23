"""Risk pack: daily loss brake, volatility sizing, and prop-firm rules."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from server.config import PropFirmConfig, Settings, apply_settings
from server.db import Store
from server.engine import TradingEngine
from server.market.feed import Tick
from server.market.synthetic import build_session
from server.models import Bar, Position, Signal
from server.risk import RiskManager
from server.timeutil import timestamp_for

DAY = date(2025, 6, 3)


def _signal(
    signal_id: str = "risk-pack",
    *,
    entry: float = 20_000.0,
    stop: float = 19_990.0,
    target: float = 20_030.0,
) -> Signal:
    return Signal(
        id=signal_id,
        ts=0,
        direction="long",
        entry_price=entry,
        stop=stop,
        target=target,
        qty=0,
        risk_amount=0.0,
        signal_type="ORB",
        entry_reason="test",
        reference_level=0.0,
        breakout_level=0.0,
    )


def _tick(ts: int, bar: Bar) -> Tick:
    return Tick(ts=ts, bars={"NQ": bar, "MNQ": bar, "ES": bar})


def _evaluate(risk: RiskManager, signal: Signal, hhmm: str = "10:30", **overrides):
    params = {
        "equity": 50_000.0,
        "open_positions": 0,
        "day_pnl": 0.0,
        "day_start_equity": 50_000.0,
        "trades_today": 0,
        "now_ts": timestamp_for(DAY, hhmm),
        "last_exit_ts": None,
        "consecutive_losses": 0,
        "has_pending_entry": False,
    }
    params.update(overrides)
    return risk.evaluate(signal, **params)


# --------------------------------------------------------------- daily brake
def test_daily_loss_limit_uses_day_start_equity_and_prop_limit() -> None:
    risk = RiskManager(Settings())
    assert risk.daily_loss_limit(25_000.0) == pytest.approx(750.0)
    assert risk.daily_loss_remaining(-200.0, 25_000.0) == pytest.approx(550.0)
    assert risk.daily_loss_remaining(-900.0, 25_000.0) == 0.0
    assert risk.daily_loss_hit(-750.0, 25_000.0) is True
    assert risk.daily_loss_hit(-749.99, 25_000.0) is False

    topstep = RiskManager(Settings(prop={"enabled": True, "profile": "topstep_50k"}))
    assert topstep.daily_loss_limit(50_000.0) == pytest.approx(1_000.0)


def test_snapshot_shows_daily_loss_budget_and_open_pnl(tmp_path) -> None:
    store = Store(tmp_path / "snap.db")
    engine = TradingEngine(store, Settings())
    engine.day_start_equity = 25_000.0
    engine.equity = 25_000.0
    engine.day_realized = -200.0
    snap = engine.snapshot()
    risk = snap["risk"]
    assert risk["daily_loss_limit"] == 750.0
    assert risk["daily_loss_remaining"] == 550.0
    assert risk["open_pnl"] == 0.0
    assert risk["daily_loss_hit"] is False
    assert risk["daily_brake"] is False
    assert risk["prop"] == {"enabled": False}

    engine.execution.position = Position(
        id="p1",
        symbol="MNQ",
        direction="long",
        qty=1,
        entry_price=20_000.0,
        entry_ts=0,
        stop=19_990.0,
        target=20_030.0,
        initial_stop=19_990.0,
        risk_amount=20.0,
        signal_id="s1",
        signal_type="ORB",
        entry_reason="test",
        mode="paper",
    )
    engine.mnq = [Bar(0, 20_000.0, 20_001.0, 19_999.0, 19_995.0)]
    risk = engine.snapshot()["risk"]
    assert risk["open_pnl"] == -10.0
    assert risk["daily_pnl"] == -210.0
    assert risk["daily_loss_remaining"] == 540.0
    store.close()


def test_engine_daily_loss_brake_pauses_and_blocks_resume(tmp_path) -> None:
    settings = Settings()
    store = Store(tmp_path / "brake.db")
    engine = TradingEngine(store, settings)
    data = build_session(DAY, settings)
    engine.session_date = DAY.isoformat()
    engine.status = "running"
    engine.day_start_equity = 25_000.0
    engine.equity = 25_000.0
    engine.day_realized = -750.0
    bar = data["MNQ"][0]
    engine._process(_tick(data["NQ"][0].ts, bar))

    assert engine.status == "paused"
    assert engine.risk.daily_brake is True
    snap = engine.snapshot()
    assert snap["risk"]["daily_brake"] is True
    assert snap["risk"]["daily_loss_hit"] is True
    assert snap["risk"]["daily_loss_remaining"] == 0.0
    assert snap["risk"]["blocked_reason"].startswith("Límite de pérdida diaria")
    ok, message = engine.resume()
    assert ok is False
    assert "pérdida diaria" in message.lower()
    assert any("Límite de pérdida diaria" in e["message"] for e in store.list_events(limit=20))
    store.close()


def test_engine_daily_loss_brake_closes_open_position(tmp_path) -> None:
    settings = Settings(risk={"cooldown_minutes": 0})
    store = Store(tmp_path / "brake-pos.db")
    engine = TradingEngine(store, settings)
    engine.session_date = DAY.isoformat()
    engine.status = "running"
    engine.day_start_equity = 25_000.0
    engine.equity = 25_000.0
    engine.day_realized = -700.0
    ts = timestamp_for(DAY, "10:30")
    signal = _signal(entry=20_000.0, stop=19_990.0, target=20_030.0)
    signal.ts = ts
    signal.qty = 5
    signal.risk_amount = 100.0
    engine.execution.arm(signal)
    engine._process(_tick(ts, Bar(ts, 20_000.0, 20_001.0, 19_999.0, 20_000.0)))
    assert engine.execution.position is not None

    ts2 = ts + 60
    engine._process(_tick(ts2, Bar(ts2, 19_999.0, 19_999.0, 19_994.0, 19_995.0)))

    assert engine.execution.position is None
    assert engine.execution.closed_trades[-1].exit_reason == "daily_loss_limit"
    assert engine.status == "paused"
    assert engine.risk.daily_brake is True
    assert engine.day_realized <= -750.0
    store.close()


def test_new_session_clears_daily_brake_and_resumes(tmp_path) -> None:
    settings = Settings()
    store = Store(tmp_path / "brake-next.db")
    engine = TradingEngine(store, settings)
    engine.session_date = DAY.isoformat()
    engine.status = "paused"
    engine.risk.trigger_daily_brake("Límite de pérdida diaria alcanzado")
    next_day = date(2025, 6, 4)
    data = build_session(next_day, settings)
    engine._process(_tick(data["NQ"][0].ts, data["MNQ"][0]))

    assert engine.risk.daily_brake is False
    assert engine.status == "running"
    assert engine.session_date == next_day.isoformat()
    assert engine.snapshot()["risk"]["daily_brake"] is False
    store.close()


# ----------------------------------------------------------- volatility sizing
def test_vol_sizing_is_off_by_default() -> None:
    settings = Settings()
    assert settings.risk.vol_sizing_enabled is False
    risk = RiskManager(settings)
    assert risk.volatility_scale(1.0, 2.0) == 1.0
    assert risk.size(25_000.0, 100, vol_scale=1.5)[:2] == (5, pytest.approx(250.0))


def test_volatility_scale_is_inverse_vol_with_floor_and_cap() -> None:
    risk = RiskManager(Settings(risk={"vol_sizing_enabled": True}))
    assert risk.volatility_scale(1.0, 2.0) == pytest.approx(1.5)
    assert risk.volatility_scale(2.0, 1.0) == pytest.approx(0.5)
    assert risk.volatility_scale(1.0, 1.0) == pytest.approx(1.0)
    assert risk.volatility_scale(0.1, 2.0) == pytest.approx(1.5)
    assert risk.volatility_scale(10.0, 1.0) == pytest.approx(0.5)
    assert risk.volatility_scale(0.0, 1.0) == 1.0
    assert risk.volatility_scale(None, 1.0) == 1.0


def test_vol_sizing_scales_contracts_and_respects_cap() -> None:
    risk = RiskManager(Settings(risk={"vol_sizing_enabled": True, "max_contracts": 10}))
    qty_high, amount_high, _ = risk.size(25_000.0, 100, vol_scale=1.5)
    qty_base, _, _ = risk.size(25_000.0, 100, vol_scale=1.0)
    qty_low, _, _ = risk.size(25_000.0, 100, vol_scale=0.5)
    assert qty_base == 5
    assert qty_high == 7
    assert qty_low == 2
    assert amount_high == pytest.approx(350.0)

    capped = RiskManager(Settings(risk={"vol_sizing_enabled": True, "max_contracts": 5}))
    assert capped.size(25_000.0, 100, vol_scale=1.5)[0] == 5


def test_evaluate_passes_vol_scale_to_size() -> None:
    settings = Settings(risk={"vol_sizing_enabled": True, "max_contracts": 10})
    risk = RiskManager(settings)
    signal = _signal(entry=20_000.0, stop=19_975.0, target=20_100.0)
    decision = _evaluate(risk, signal, equity=25_000.0, day_start_equity=25_000.0, vol_scale=1.5)
    assert decision.ok is True
    assert decision.qty == 7


def test_vol_sizing_config_validation() -> None:
    with pytest.raises(ValidationError):
        Settings(risk={"vol_lookback_bars": 60, "vol_reference_bars": 60})
    with pytest.raises(ValidationError):
        Settings(risk={"vol_min_scale": 1.2})
    with pytest.raises(ValidationError):
        Settings(risk={"vol_max_scale": 0.8})


def test_engine_vol_scale_uses_recent_vs_reference_atr(tmp_path) -> None:
    settings = Settings(
        risk={"vol_sizing_enabled": True, "vol_lookback_bars": 5, "vol_reference_bars": 20}
    )
    store = Store(tmp_path / "vol.db")
    engine = TradingEngine(store, settings)
    start = timestamp_for(DAY, "09:00")
    quiet = [Bar(start + i * 60, 100.0, 100.5, 99.5, 100.0) for i in range(16)]
    wide = [Bar(start + (16 + i) * 60, 100.0, 103.0, 97.0, 100.0) for i in range(5)]
    engine.mnq = quiet + wide
    assert 0.5 <= engine._vol_scale() < 1.0
    engine.mnq = list(reversed(quiet + wide))
    assert 1.0 < engine._vol_scale() <= 1.5
    store.close()


# --------------------------------------------------------------- prop rules
def test_prop_profiles_match_topstep_and_apex_50k() -> None:
    topstep = PropFirmConfig(profile="topstep_50k")
    assert topstep.account_size == 50_000.0
    assert topstep.profit_target == 3_000.0
    assert topstep.max_loss == 2_000.0
    assert topstep.trailing_mode == "end_of_day"
    assert topstep.trailing_cap == 50_000.0
    assert topstep.consistency_pct == 55.0
    assert topstep.daily_loss_limit == 1_000.0
    assert topstep.max_contracts == 50
    assert topstep.news_window_minutes == 10
    assert topstep.news_times == ["08:30", "14:00"]
    assert topstep.forced_close_time == "16:10"
    assert topstep.last_entry_time == "16:08"

    apex = PropFirmConfig(profile="apex_50k")
    assert apex.account_size == 50_000.0
    assert apex.profit_target == 3_000.0
    assert apex.max_loss == 2_000.0
    assert apex.trailing_mode == "intraday"
    assert apex.trailing_cap == 53_000.0
    assert apex.consistency_pct == 50.0
    assert apex.daily_loss_limit == 0.0
    assert apex.max_contracts == 60
    assert apex.news_window_minutes == 0
    assert apex.forced_close_time == "16:55"
    assert apex.last_entry_time == "16:53"


def test_apply_settings_profile_switch_and_override() -> None:
    switched = apply_settings(Settings(), {"prop": {"enabled": True, "profile": "topstep_50k"}})
    assert switched.prop.enabled is True
    assert switched.prop.max_contracts == 50
    assert switched.prop.daily_loss_limit == 1_000.0

    overridden = apply_settings(switched, {"prop": {"daily_loss_limit": 500.0}})
    assert overridden.prop.profile == "topstep_50k"
    assert overridden.prop.daily_loss_limit == 500.0
    assert overridden.prop.max_contracts == 50

    apex = apply_settings(overridden, {"prop": {"profile": "apex_50k"}})
    assert apex.prop.profile == "apex_50k"
    assert apex.prop.trailing_mode == "intraday"
    assert apex.prop.daily_loss_limit == 0.0
    assert apex.prop.enabled is True


def test_topstep_trailing_max_loss_trails_end_of_day_only() -> None:
    risk = RiskManager(Settings(prop={"enabled": True, "profile": "topstep_50k"}))
    risk.prop_start_day("2025-06-03", 50_000.0)
    assert risk.prop_floor == 48_000.0
    assert risk.prop_update(50_900.0) == ""
    assert risk.prop_floor == 48_000.0
    risk.prop_end_day("2025-06-03", 50_900.0, 900.0)
    assert risk.prop_floor == 48_900.0
    risk.prop_start_day("2025-06-04", 50_900.0)
    assert risk.prop_floor == 48_900.0
    assert "Pérdida máxima" in risk.prop_update(48_900.0)
    assert risk.prop_failed is True


def test_topstep_trailing_floor_locks_at_starting_balance() -> None:
    risk = RiskManager(Settings(prop={"enabled": True, "profile": "topstep_50k"}))
    risk.prop_start_day("2025-06-03", 50_000.0)
    risk.prop_end_day("2025-06-03", 52_500.0, 2_500.0)
    assert risk.prop_floor == 50_000.0


def test_apex_trailing_max_loss_trails_intraday_with_cap() -> None:
    risk = RiskManager(Settings(prop={"enabled": True, "profile": "apex_50k"}))
    risk.prop_start_day("2025-06-03", 50_000.0)
    assert risk.prop_floor == 48_000.0
    assert risk.prop_update(50_900.0) == ""
    assert risk.prop_floor == 48_900.0
    assert risk.prop_update(50_200.0) == ""
    assert risk.prop_floor == 48_900.0
    assert "Pérdida máxima" in risk.prop_update(48_900.0)

    capped = RiskManager(Settings(prop={"enabled": True, "profile": "apex_50k"}))
    capped.prop_start_day("2025-06-03", 50_000.0)
    capped.prop_update(55_500.0)
    assert capped.prop_floor == 53_000.0


def test_consistency_rule_blocks_best_day_above_limit() -> None:
    signal = _signal()
    topstep = RiskManager(Settings(prop={"enabled": True, "profile": "topstep_50k"}))
    assert topstep.prop_consistency_limit() == pytest.approx(1_650.0)
    assert _evaluate(topstep, signal, day_pnl=1_649.0).ok is True
    blocked = _evaluate(topstep, signal, day_pnl=1_650.0)
    assert blocked.ok is False
    assert "consistencia" in blocked.reason.lower()

    apex = RiskManager(Settings(prop={"enabled": True, "profile": "apex_50k"}))
    assert apex.prop_consistency_limit() == pytest.approx(1_500.0)
    blocked_apex = _evaluate(apex, signal, day_pnl=1_500.0)
    assert blocked_apex.ok is False
    assert "consistencia" in blocked_apex.reason.lower()


def test_prop_daily_loss_limit_and_contract_cap() -> None:
    topstep = RiskManager(Settings(prop={"enabled": True, "profile": "topstep_50k"}))
    assert topstep.daily_loss_limit(50_000.0) == pytest.approx(1_000.0)
    assert topstep.max_contracts() == 5

    wide = RiskManager(
        Settings(risk={"max_contracts": 100}, prop={"enabled": True, "profile": "topstep_50k"})
    )
    assert wide.max_contracts() == 50
    assert wide.size(50_000.0, 10)[0] == 50

    apex = RiskManager(
        Settings(risk={"max_contracts": 100}, prop={"enabled": True, "profile": "apex_50k"})
    )
    assert apex.daily_loss_limit(50_000.0) == pytest.approx(1_500.0)
    assert apex.max_contracts() == 60


def test_news_window_blocks_entries() -> None:
    risk = RiskManager(Settings(prop={"enabled": True, "profile": "topstep_50k"}))
    assert risk.in_news_window(timestamp_for(DAY, "13:50")) is True
    assert risk.in_news_window(timestamp_for(DAY, "13:49")) is False
    assert risk.in_news_window(timestamp_for(DAY, "14:10")) is True
    assert risk.in_news_window(timestamp_for(DAY, "14:11")) is False

    signal = _signal()
    inside = _evaluate(risk, signal, "14:05")
    assert inside.ok is False
    assert "noticias" in inside.reason.lower()
    assert _evaluate(risk, signal, "13:45").ok is True


def test_forced_close_time_blocks_new_entries() -> None:
    settings = Settings(
        risk={"trade_window_end": "16:30"},
        prop={"enabled": True, "profile": "topstep_50k"},
    )
    risk = RiskManager(settings)
    signal = _signal()
    assert _evaluate(risk, signal, "16:07").ok is True
    blocked = _evaluate(risk, signal, "16:08")
    assert blocked.ok is False
    assert "cierre forzado" in blocked.reason.lower()


def test_engine_cancels_pending_entry_in_news_window(tmp_path) -> None:
    settings = Settings(
        risk={"initial_capital": 50_000.0},
        prop={"enabled": True, "profile": "topstep_50k"},
    )
    store = Store(tmp_path / "news.db")
    engine = TradingEngine(store, settings)
    engine.session_date = DAY.isoformat()
    engine.status = "running"
    ts = timestamp_for(DAY, "14:05")
    signal = _signal()
    signal.ts = ts + 120
    engine.execution.arm(signal)
    engine._process(_tick(ts, Bar(ts, 20_000.0, 20_001.0, 19_999.0, 20_000.0)))

    assert engine.execution.pending_entry is None
    assert any("Ventana de noticias" in e["message"] for e in store.list_events(limit=20))
    store.close()


def test_engine_forced_close_uses_prop_time(tmp_path) -> None:
    settings = Settings(
        risk={
            "initial_capital": 50_000.0,
            "close_at_session_end": False,
            "session_close_time": "16:30",
        },
        prop={"enabled": True, "profile": "topstep_50k"},
    )
    store = Store(tmp_path / "close.db")
    engine = TradingEngine(store, settings)
    engine.session_date = DAY.isoformat()
    engine.status = "running"
    engine.execution.position = Position(
        id="p1",
        symbol="MNQ",
        direction="long",
        qty=1,
        entry_price=20_000.0,
        entry_ts=timestamp_for(DAY, "10:00"),
        stop=19_990.0,
        target=20_030.0,
        initial_stop=19_990.0,
        risk_amount=20.0,
        signal_id="s1",
        signal_type="ORB",
        entry_reason="test",
        mode="paper",
    )
    ts = timestamp_for(DAY, "16:10")
    engine._process(_tick(ts, Bar(ts, 20_000.0, 20_001.0, 19_999.0, 20_000.0)))

    assert engine.execution.position is None
    assert engine.execution.closed_trades[-1].exit_reason == "session_close"
    assert engine.risk.prop_floor == 48_000.0
    store.close()


def test_engine_prop_trailing_loss_closes_and_pauses(tmp_path) -> None:
    settings = Settings(
        risk={"initial_capital": 50_000.0, "max_daily_loss_pct": 50.0},
        prop={"enabled": True, "profile": "apex_50k"},
    )
    store = Store(tmp_path / "prop.db")
    engine = TradingEngine(store, settings)
    engine.session_date = DAY.isoformat()
    engine.status = "running"
    engine.risk.prop_start_day(DAY.isoformat(), 50_000.0)
    engine.execution.position = Position(
        id="p1",
        symbol="MNQ",
        direction="long",
        qty=5,
        entry_price=20_000.0,
        entry_ts=timestamp_for(DAY, "10:00"),
        stop=18_000.0,
        target=22_000.0,
        initial_stop=18_000.0,
        risk_amount=20_000.0,
        signal_id="s1",
        signal_type="ORB",
        entry_reason="test",
        mode="paper",
    )
    ts = timestamp_for(DAY, "10:30")
    engine._process(_tick(ts, Bar(ts, 19_000.0, 19_001.0, 18_999.0, 19_000.0)))

    assert engine.risk.prop_failed is True
    assert engine.execution.position is None
    assert engine.execution.closed_trades[-1].exit_reason == "prop_max_loss"
    assert engine.status == "paused"
    snap = engine.snapshot()
    assert snap["risk"]["prop"]["failed"] is True
    assert snap["risk"]["blocked_reason"].startswith("Cuenta de prop firm fallida")
    ok, message = engine.resume()
    assert ok is False
    assert "prop firm" in message.lower()
    store.close()
