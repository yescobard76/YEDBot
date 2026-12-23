"""Estadísticas: serie histórica bruta/neta, rachas, calendario y drawdown."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone

from server.config import Settings
from server.stats import (
    compute_stats,
    equity_curve,
    historical_series,
    max_drawdown,
)
from server.timeutil import timestamp_for


def _trade(**overrides) -> dict:
    payload = {
        "id": "t1",
        "direction": "long",
        "qty": 1,
        "entry_ts": timestamp_for(date(2026, 12, 1), "10:00"),
        "exit_ts": timestamp_for(date(2026, 12, 1), "10:30"),
        "entry_price": 100.25,
        "exit_price": 110.0,
        "pnl": 17.62,
        "gross_pnl": 19.5,
        "fees": 1.88,
        "r_multiple": 2.0,
        "signal_type": "ORB",
        "duration_sec": 1800,
        "meta": {"signal_entry": 100.0},
    }
    payload.update(overrides)
    return payload


def test_historical_series_reconciles_gross_net_and_costs() -> None:
    settings = Settings()
    result = historical_series([_trade()], settings)

    assert result["commission_per_contract_side"] == 0.94
    assert result["slippage_ticks"] == 1
    by_key = {item["key"]: item for item in result["series"]}
    assert by_key["bruto"]["net_profit"] == 20.5
    assert by_key["neto"]["net_profit"] == 17.62
    assert by_key["neto_doble"]["net_profit"] == 16.62
    assert by_key["bruto"]["win_rate"] == 100.0
    assert by_key["bruto"]["profit_factor"] is None
    assert result["breakdown"] == {
        "bruto": 20.5,
        "commission": -1.88,
        "slippage": -1.0,
        "entry_price": 0.0,
        "neto": 17.62,
        "neto_doble": 16.62,
    }


def test_historical_series_falls_back_to_pnl_plus_fees_without_gross_pnl() -> None:
    trade = _trade(gross_pnl=None, pnl=10.0, fees=1.24, meta={})
    result = historical_series([trade], Settings())
    assert result["breakdown"]["bruto"] == 12.24
    assert result["breakdown"]["neto"] == 9.36
    assert result["breakdown"]["entry_price"] == 0.0


def test_historical_series_parses_meta_json_string_and_ignores_invalid_json() -> None:
    valid = _trade(meta=json.dumps({"signal_entry": 99.0}))
    result = historical_series([valid], Settings())
    # next_open = 100.25 - 0.25 = 100.0; signal 99.0 -> entrar 1 pt peor = -2 USD
    assert result["breakdown"]["entry_price"] == -2.0
    assert result["breakdown"]["bruto"] == 22.5

    broken = _trade(meta="{no es json")
    result = historical_series([broken], Settings())
    assert result["breakdown"]["entry_price"] == 0.0
    assert result["breakdown"]["bruto"] == 20.5


def test_historical_series_short_entry_effect_uses_direction() -> None:
    trade = _trade(
        direction="short",
        entry_price=99.75,
        meta={"signal_entry": 100.5},
    )
    result = historical_series([trade], Settings())
    # next_open = 99.75 + 0.25 = 100.0; short a 100.0 vs señal 100.5 = -1 USD
    assert result["breakdown"]["entry_price"] == -1.0
    assert result["breakdown"]["bruto"] == 21.5


def test_historical_series_entry_effect_scales_with_configured_point_value() -> None:
    settings = Settings.model_validate(
        {"execution": {"tick_size": 0.25, "tick_value": 1.25, "point_value": 5.0}}
    )
    trade = _trade(
        entry_price=101.25,
        gross_pnl=0.0,
        meta={"signal_entry": 100.0},
    )
    result = historical_series([trade], settings)
    # next_open = 101.0; 1 pt peor * 5 USD/pt = -5 USD; slip = 1.25 * 2 = 2.5
    assert result["breakdown"]["entry_price"] == -5.0
    assert result["breakdown"]["bruto"] == 7.5
    assert result["breakdown"]["slippage"] == -2.5


def test_compute_stats_handles_an_empty_history() -> None:
    stats = compute_stats([], 25_000.0)
    assert stats["trades"] == 0
    assert stats["win_rate"] == 0.0
    assert stats["profit_factor"] is None
    assert stats["expectancy"] == 0.0
    assert stats["max_drawdown"] == 0.0
    assert stats["equity_curve"] == [{"ts": 0, "equity": 25000.0}]
    assert stats["sharpe"] is None
    assert stats["sortino"] is None
    assert stats["best_win_streak"] == 0
    assert stats["worst_loss_streak"] == 0
    assert stats["by_day"] == []


def test_compute_stats_streaks_and_breakeven_trades() -> None:
    pnls = [10.0, -5.0, -3.0, 0.0, 4.0, 6.0, 8.0]
    trades = [
        _trade(
            id=f"t{i}",
            pnl=pnl,
            gross_pnl=pnl,
            fees=0.0,
            exit_ts=timestamp_for(date(2026, 12, 1), "10:00") + i * 60,
        )
        for i, pnl in enumerate(pnls)
    ]
    stats = compute_stats(trades, 1000.0)
    assert stats["trades"] == 7
    assert stats["wins"] == 4
    assert stats["losses"] == 2
    assert stats["breakeven"] == 1
    assert stats["best_win_streak"] == 3
    assert stats["worst_loss_streak"] == 2
    assert stats["current_win_streak"] == 3
    assert stats["current_loss_streak"] == 0
    assert stats["profit_factor"] == round(28.0 / 8.0, 2)


def test_compute_stats_uses_the_session_calendar_for_sharpe_and_sortino() -> None:
    sessions = [date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 3)]
    trades = [
        _trade(
            id="win",
            pnl=10.0,
            gross_pnl=10.0,
            fees=0.0,
            exit_ts=timestamp_for(date(2026, 12, 2), "10:30"),
        ),
        _trade(
            id="loss",
            pnl=-5.0,
            gross_pnl=-5.0,
            fees=0.0,
            exit_ts=timestamp_for(date(2026, 12, 3), "10:30"),
        ),
    ]
    stats = compute_stats(trades, 1000.0, sessions=sessions)
    assert [item["key"] for item in stats["daily"]] == [
        "2026-12-01",
        "2026-12-02",
        "2026-12-03",
    ]
    assert [item["pnl"] for item in stats["daily"]] == [0.0, 10.0, -5.0]
    assert stats["sharpe"] == 4.24
    assert stats["sortino"] == 9.17


def test_compute_stats_groups_by_hour_direction_signal_weekday_and_month() -> None:
    trades = [
        _trade(
            id="long",
            direction="long",
            signal_type="ORB",
            pnl=10.0,
            exit_ts=timestamp_for(date(2026, 12, 1), "10:30"),
        ),
        _trade(
            id="short",
            direction="short",
            signal_type="SMT",
            pnl=-5.0,
            exit_ts=timestamp_for(date(2026, 12, 1), "11:15"),
        ),
        _trade(
            id="no-direction",
            direction=None,
            signal_type=None,
            pnl=2.0,
            exit_ts=timestamp_for(date(2026, 12, 2), "10:05"),
        ),
    ]
    stats = compute_stats(trades, 1000.0)
    assert [(b["label"], b["trades"], b["win_rate"]) for b in stats["by_hour"]] == [
        ("10:00", 2, 100.0),
        ("11:00", 1, 0.0),
    ]
    assert [(b["label"], b["trades"]) for b in stats["by_direction"]] == [
        ("Larga", 1),
        ("Corta", 1),
    ]
    assert [(b["label"], b["trades"]) for b in stats["by_signal"]] == [
        ("ORB", 2),
        ("SMT", 1),
    ]
    assert [(b["label"], b["trades"]) for b in stats["by_weekday"]] == [
        ("Mar", 2),
        ("Mié", 1),
    ]
    assert stats["monthly"][0]["key"] == "2026-12"
    assert stats["monthly"][0]["trades"] == 3
    assert stats["monthly"][0]["win_rate"] == 66.7


def test_compute_stats_groups_by_day_with_et_dates_and_skips_days_without_trades() -> None:
    winter_utc = int(datetime(2026, 12, 2, 3, 30, tzinfo=timezone.utc).timestamp())
    summer_utc = int(datetime(2026, 7, 2, 3, 30, tzinfo=timezone.utc).timestamp())
    trades = [
        _trade(id="win", pnl=10.0, exit_ts=timestamp_for(date(2026, 12, 1), "10:30")),
        _trade(id="loss", pnl=-4.0, exit_ts=timestamp_for(date(2026, 12, 1), "11:15")),
        _trade(id="winter-late", pnl=6.0, exit_ts=winter_utc),
        _trade(id="summer-late", pnl=2.0, exit_ts=summer_utc),
        _trade(id="next-day", pnl=-1.0, exit_ts=timestamp_for(date(2026, 12, 3), "09:45")),
    ]
    stats = compute_stats(trades, 1000.0)
    assert stats["by_day"] == [
        {"date": "2026-07-01", "trades": 1, "pnl": 2.0, "wins": 1, "win_rate": 100.0},
        {"date": "2026-12-01", "trades": 3, "pnl": 12.0, "wins": 2, "win_rate": 66.7},
        {"date": "2026-12-03", "trades": 1, "pnl": -1.0, "wins": 0, "win_rate": 0.0},
    ]
    assert "2026-12-02" not in [day["date"] for day in stats["by_day"]]


def test_equity_curve_sorts_by_exit_and_max_drawdown_tracks_peak_and_trough() -> None:
    trades = [
        _trade(id="late", pnl=-100.0, exit_ts=300, entry_ts=250),
        _trade(id="early", pnl=200.0, exit_ts=200, entry_ts=100),
    ]
    curve = equity_curve(trades, 1000.0)
    assert curve == [
        {"ts": 250, "equity": 1000.0},
        {"ts": 200, "equity": 1200.0},
        {"ts": 300, "equity": 1100.0},
    ]
    dd_abs, dd_pct, trough = max_drawdown(
        [{"equity": 1000.0}, {"equity": 1200.0}, {"equity": 900.0}, {"equity": 1100.0}],
        1000.0,
    )
    assert (dd_abs, dd_pct, trough) == (300.0, 25.0, 900.0)
