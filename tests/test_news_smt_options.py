"""Tests for the optional news filter, news-bar slippage and SMT as a label."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from server.backtest import run_backtest
from server.config import Settings
from server.execution import ExecutionEngine
from server.market.synthetic import build_session
from server.models import Bar, Signal
from server.strategy.strategy import ORBStrategy
from server.timeutil import timestamp_for


def _run(settings: Settings, day: date):
    data = build_session(day, settings)
    strategy = ORBStrategy(settings)
    last = None
    for i in range(3, len(data["NQ"])):
        last = strategy.evaluate(data["NQ"][:i], data["ES"][:i], True)
        if last.signal is not None:
            return i, last
    return None, last


def _signal(ts: int) -> Signal:
    return Signal(
        id="s1",
        ts=ts,
        direction="long",
        entry_price=100.0,
        stop=99.0,
        target=103.0,
        qty=1,
        risk_amount=50.0,
        signal_type="ORB",
        entry_reason="test",
        reference_level=0.0,
        breakout_level=0.0,
    )


def test_news_defaults_are_off() -> None:
    settings = Settings()
    assert settings.news.filter_enabled is False
    assert settings.news.slippage_extra_ticks == 0
    assert settings.news.calendar_sha256 == ""
    assert settings.strategy.require_smt is True
    with pytest.raises(ValidationError):
        Settings(news={"slippage_extra_ticks": -1})
    with pytest.raises(ValidationError):
        Settings(news={"slippage_extra_ticks": 21})


def test_calendar_digest_is_empty_when_news_is_off() -> None:
    settings = Settings(news={"calendar_path": "missing.csv"})
    assert settings.news.calendar_sha256 == ""


def test_load_settings_keeps_config_when_calendar_is_missing(tmp_path, monkeypatch) -> None:
    import json

    from server.config import load_settings

    config_path = tmp_path / "config.json"
    payload = Settings().model_dump()
    payload["news"]["filter_enabled"] = True
    payload["news"]["calendar_path"] = "missing.csv"
    config_path.write_text(json.dumps(payload), encoding="utf-8")
    before = config_path.read_bytes()
    monkeypatch.setattr("server.config.CONFIG_PATH", config_path)
    loaded = load_settings()
    assert loaded.news.filter_enabled is True
    assert loaded.news.calendar_path == "missing.csv"
    assert config_path.read_bytes() == before
    assert not (tmp_path / "config.json.broken").exists()


def test_calendar_digest_changes_config_identity(tmp_path) -> None:
    from server.experiments import config_sha256

    calendar = tmp_path / "calendar.csv"
    header = (
        "date_et,weekday,time_et,zone_et,time_ct,zone_ct,time_utc,utc_iso,"
        "event,currency,impact,category,critical,event_id,snapshot_utc,snapshot_url\n"
    )
    row = (
        "2025-06-03,Tue,10:00,EDT,09:00,CDT,14:00,2025-06-03T14:00:00Z,"
        "JOLTS Job Openings,USD,High,OTHER_HIGH,0,1,20250603000000,http://example.com\n"
    )
    calendar.write_text(header + row, encoding="utf-8")
    settings = Settings(news={"filter_enabled": True, "calendar_path": str(calendar)})
    first = config_sha256(settings)
    assert settings.news.calendar_sha256

    calendar.write_text(header + row.replace("JOLTS Job Openings", "JOLTS Job Openings "), encoding="utf-8")
    changed = Settings(news={"filter_enabled": True, "calendar_path": str(calendar)})
    assert changed.news.calendar_sha256 != settings.news.calendar_sha256
    assert config_sha256(changed) != first


def test_apply_settings_news_patch() -> None:
    from server.config import apply_settings

    updated = apply_settings(
        Settings(), {"news": {"filter_enabled": True, "slippage_extra_ticks": 3}}
    )
    assert updated.news.filter_enabled is True
    assert updated.news.slippage_extra_ticks == 3


def test_engine_update_settings_reloads_news_calendar(tmp_path, monkeypatch) -> None:
    import asyncio

    from server.db import Store
    from server.engine import TradingEngine

    config_path = tmp_path / "config.json"
    config_path.write_text(Settings().model_dump_json(indent=2), encoding="utf-8")
    monkeypatch.setattr("server.config.CONFIG_PATH", config_path)
    store = Store(tmp_path / "news.db")
    engine = TradingEngine(store, Settings())
    assert engine.execution._news is None
    ok, _ = asyncio.run(engine.update_settings({"news": {"slippage_extra_ticks": 2}}))
    assert ok is True
    assert engine.execution.settings is engine.settings
    assert engine.execution._news is not None
    store.close()


def test_engine_update_settings_rejects_missing_calendar_without_mutation(
    tmp_path, monkeypatch
) -> None:
    import asyncio

    from server.db import Store
    from server.engine import TradingEngine

    config_path = tmp_path / "config.json"
    config_path.write_text(Settings().model_dump_json(indent=2), encoding="utf-8")
    monkeypatch.setattr("server.config.CONFIG_PATH", config_path)
    store = Store(tmp_path / "news.db")
    engine = TradingEngine(store, Settings())
    before = engine.settings.model_dump()
    ok, message = asyncio.run(
        engine.update_settings(
            {"news": {"filter_enabled": True, "calendar_path": "missing.csv"}}
        )
    )
    assert ok is False
    assert "Configuración inválida" in message
    assert engine.settings.model_dump() == before
    assert engine.execution.settings is engine.settings
    assert engine.execution._news is None
    store.close()


def test_engine_update_settings_rejects_bad_calendar_without_mutation(
    tmp_path, monkeypatch
) -> None:
    import asyncio

    from server.db import Store
    from server.engine import TradingEngine

    bad = tmp_path / "bad.csv"
    bad.write_text("date_et,time_et\n2025-06-03,10:00\n", encoding="utf-8")
    config_path = tmp_path / "config.json"
    config_path.write_text(Settings().model_dump_json(indent=2), encoding="utf-8")
    monkeypatch.setattr("server.config.CONFIG_PATH", config_path)
    store = Store(tmp_path / "news.db")
    engine = TradingEngine(store, Settings())
    before = engine.settings.model_dump()
    ok, message = asyncio.run(
        engine.update_settings(
            {"news": {"filter_enabled": True, "calendar_path": str(bad)}}
        )
    )
    assert ok is False
    assert "Configuración inválida" in message
    assert engine.settings.model_dump() == before
    assert engine.execution.settings is engine.settings
    assert engine.execution._news is None
    store.close()


def test_news_filter_blocks_critical_day() -> None:
    day = date(2025, 5, 2)
    index, base = _run(Settings(), day)
    assert index is not None and base.signal is not None

    filtered = Settings(news={"filter_enabled": True})
    data = build_session(day, filtered)
    assess = ORBStrategy(filtered).evaluate(data["NQ"][:index], data["ES"][:index], True)
    assert assess.signal is None
    assert assess.reject_code == "news_blocked"
    assert "noticia" in assess.reject


def test_news_filter_blocks_entry_inside_quarantine_window() -> None:
    day = date(2026, 3, 30)
    index, base = _run(Settings(), day)
    assert index is not None and base.signal is not None

    filtered = Settings(news={"filter_enabled": True})
    data = build_session(day, filtered)
    assess = ORBStrategy(filtered).evaluate(data["NQ"][:index], data["ES"][:index], True)
    assert assess.signal is None
    assert assess.reject_code == "news_window"


def test_news_filter_allows_entry_outside_quarantine_window() -> None:
    day = date(2025, 6, 3)
    index, assess = _run(Settings(news={"filter_enabled": True}), day)
    assert index is not None and assess.signal is not None


def test_news_filter_missing_calendar_fails() -> None:
    settings = Settings(news={"filter_enabled": True, "calendar_path": "missing.csv"})
    assert settings.news.calendar_sha256 == ""
    with pytest.raises(FileNotFoundError):
        ORBStrategy(settings)
    slippage = Settings(news={"slippage_extra_ticks": 2, "calendar_path": "missing.csv"})
    with pytest.raises(FileNotFoundError):
        ExecutionEngine(slippage)


def test_news_bar_adds_extra_slippage() -> None:
    day = date(2025, 6, 3)
    inside = timestamp_for(day, "10:00")
    outside = timestamp_for(day, "11:00")
    settings = Settings(
        news={"slippage_extra_ticks": 2},
        execution={"slippage_ticks": 1, "max_slippage_ticks": 10},
    )

    engine = ExecutionEngine(settings)
    engine.arm(_signal(inside))
    engine.on_bar(Bar(inside, 100.0, 100.5, 99.5, 100.0, 100))
    assert engine.position is not None
    assert engine.position.entry_price == pytest.approx(100.0 + 3 * 0.25)

    engine = ExecutionEngine(settings)
    engine.arm(_signal(outside))
    engine.on_bar(Bar(outside, 100.0, 100.5, 99.5, 100.0, 100))
    assert engine.position is not None
    assert engine.position.entry_price == pytest.approx(100.0 + 1 * 0.25)


def test_news_slippage_uses_et_calendar_with_other_orb_timezone() -> None:
    day = date(2025, 6, 3)
    inside = timestamp_for(day, "10:00")
    settings = Settings(
        orb={"timezone": "America/Chicago"},
        news={"slippage_extra_ticks": 2},
        execution={"slippage_ticks": 1, "max_slippage_ticks": 10},
    )
    engine = ExecutionEngine(settings)
    engine.arm(_signal(inside))
    engine.on_bar(Bar(inside, 100.0, 100.5, 99.5, 100.0, 100))
    assert engine.position is not None
    assert engine.position.entry_price == pytest.approx(100.0 + 3 * 0.25)


def test_news_filter_blocks_delayed_fill_inside_window() -> None:
    day = date(2025, 6, 3)
    inside = timestamp_for(day, "10:00")
    outside = timestamp_for(day, "11:00")
    settings = Settings(news={"filter_enabled": True})

    engine = ExecutionEngine(settings)
    engine.arm(_signal(inside - 300))
    engine.on_bar(Bar(inside, 100.0, 100.5, 99.5, 100.0, 100))
    assert engine.position is None
    assert engine.pending_entry is None

    engine = ExecutionEngine(settings)
    engine.arm(_signal(inside - 300))
    engine.on_bar(Bar(outside, 100.0, 100.5, 99.5, 100.0, 100))
    assert engine.position is not None


def test_news_slippage_is_capped_by_max_slippage_ticks() -> None:
    day = date(2025, 6, 3)
    inside = timestamp_for(day, "10:00")
    settings = Settings(
        news={"slippage_extra_ticks": 5},
        execution={"slippage_ticks": 1, "max_slippage_ticks": 2},
    )
    engine = ExecutionEngine(settings)
    engine.arm(_signal(inside))
    engine.on_bar(Bar(inside, 100.0, 100.5, 99.5, 100.0, 100))
    assert engine.position is not None
    assert engine.position.entry_price == pytest.approx(100.0 + 2 * 0.25)


def test_news_bar_adds_extra_slippage_on_stop_exit() -> None:
    day = date(2025, 6, 3)
    inside = timestamp_for(day, "10:00")
    settings = Settings(
        news={"slippage_extra_ticks": 2},
        execution={"slippage_ticks": 1, "max_slippage_ticks": 10},
    )
    engine = ExecutionEngine(settings)
    engine.arm(_signal(inside))
    engine.on_bar(Bar(inside, 100.0, 100.5, 99.5, 100.0, 100))
    engine.on_bar(Bar(inside + 60, 100.0, 100.2, 98.5, 99.0, 100))
    trade = engine.closed_trades[-1]
    assert trade.exit_reason == "stop_loss"
    assert trade.exit_price == pytest.approx(99.0 - 3 * 0.25)


def test_smt_label_mode_allows_signal_without_smt() -> None:
    day = date(2025, 6, 3)
    label_settings = Settings(smt={"pivot_depth": 20}, strategy={"require_smt": False})
    index, assess = _run(label_settings, day)
    assert index is not None and assess.signal is not None
    assert assess.signal.meta["smt_label"] == "none"
    assert assess.signal.meta["smt_required"] is False
    assert assess.signal.smt_bias is None
    assert "SMT" not in assess.signal.signal_type

    strict = Settings(smt={"pivot_depth": 20})
    data = build_session(day, strict)
    blocked = ORBStrategy(strict).evaluate(data["NQ"][:index], data["ES"][:index], True)
    assert blocked.signal is None
    assert blocked.smt_diagnostics.get("enabled") is True
    assert blocked.smt_diagnostics.get("matching") == 0


def test_smt_label_mode_keeps_smt_label_when_present() -> None:
    day = date(2025, 6, 3)
    index, assess = _run(Settings(strategy={"require_smt": False}), day)
    assert index is not None and assess.signal is not None
    assert assess.signal.meta["smt_label"] == "confirmed"
    assert assess.signal.meta["smt_required"] is False
    assert assess.signal.smt_bias == "bullish"
    assert "SMT" in assess.signal.signal_type


def test_default_smt_required_behavior_is_unchanged() -> None:
    day = date(2025, 6, 3)
    index, assess = _run(Settings(), day)
    assert index is not None and assess.signal is not None
    assert assess.signal.meta["smt_label"] == "confirmed"
    assert assess.signal.meta["smt_required"] is True


def test_backtest_reports_smt_label_counts() -> None:
    result = run_backtest(
        Settings(smt={"pivot_depth": 20}, strategy={"require_smt": False}),
        days=3,
        start=date(2025, 6, 3),
        label="smt-label",
    )
    summary = result["funnel"]["summary"]
    assert summary["signals_without_smt"] >= 1
    assert summary["signals_with_smt"] == 0
    assert summary["by_smt_status"].get("sin_divergencia", 0) >= 1


def test_backtest_news_filter_blocks_critical_day() -> None:
    result = run_backtest(
        Settings(news={"filter_enabled": True}),
        days=3,
        start=date(2025, 5, 2),
        label="news-filter",
    )
    summary = result["funnel"]["summary"]
    assert summary["by_terminal_reason"].get("news_blocked") == 1
    assert summary["signals"] == 2


def test_backtest_accepts_news_slippage() -> None:
    result = run_backtest(
        Settings(news={"slippage_extra_ticks": 2}),
        days=3,
        start=date(2025, 6, 3),
        label="news-slippage",
    )
    assert result["metrics"]["trades"] >= 1
