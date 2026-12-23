"""Integration tests for the research gate in backtests."""

from __future__ import annotations

from pathlib import Path

import pytest

from server.backtest import run_backtest, run_presets, run_variants
from server.config import Settings
from server.confirmatory import research_gate_summary
from server.experiments import AttemptRegistry
from server.research_stats import deflated_sharpe_ratio
from server.timeutil import et_date, et_minutes, hm_to_minutes


def test_backtest_reports_research_gate_fields():
    result = run_backtest(Settings(), days=3, label="gate")
    metrics = result["metrics"]
    for key in (
        "dsr",
        "dsr_z",
        "attempts",
        "t_stat",
        "hlz_threshold",
        "hlz_pass",
        "min_btl_years",
        "min_btl_sessions",
        "min_btl_pass",
        "pbo",
        "random_entry_control",
        "research_pass",
    ):
        assert key in metrics
    assert metrics["attempts"] == 1
    assert metrics["hlz_threshold"] == 3.0
    assert metrics["pbo"] is None

    research = result["diagnostics"]["research"]
    for key in (
        "dsr",
        "dsr_z",
        "t_stat",
        "hlz_pass",
        "min_btl_years",
        "min_btl_sessions",
        "pbo",
        "pass",
        "random_entry_control",
    ):
        assert key in research
    assert metrics["research_pass"] == research["pass"]

    returns = [row["pnl"] / 25_000.0 for row in metrics["daily"]]
    expected = deflated_sharpe_ratio(returns, trials=1)
    assert metrics["dsr"] == expected["dsr"]
    assert metrics["dsr_z"] == expected["z"]


def test_random_entry_control_is_mandatory_and_consistent():
    result = run_backtest(Settings(), days=3, label="control")
    metrics = result["metrics"]
    control = metrics["random_entry_control"]
    assert control["beats_control"] == (
        metrics["net_profit"] > control["net_profit"]
    )
    assert control["edge_net_profit"] == pytest.approx(
        round(metrics["net_profit"] - control["net_profit"], 2)
    )
    assert control["edge_expectancy"] == pytest.approx(
        round(metrics["expectancy"] - control["expectancy"], 2)
    )
    assert control["seed"] == 20250102


def test_random_entry_control_keeps_session_direction_and_risk_geometry():
    settings = Settings()
    result = run_backtest(settings, days=3, label="control-geometry")
    control = result["diagnostics"]["research"]["random_entry_control"]
    real = result["trades"]
    simulated = {ctrl["meta"]["control_for"]: ctrl for ctrl in control["control_trades"]}
    assert len(simulated) == len(real)
    start_minute = hm_to_minutes(settings.orb.end)
    end_minute = hm_to_minutes(settings.risk.trade_window_end)
    for trade in real:
        ctrl = simulated[trade["id"]]
        assert et_date(ctrl["entry_ts"]) == et_date(trade["entry_ts"])
        assert ctrl["direction"] == trade["direction"]
        assert ctrl["qty"] == trade["qty"]
        assert abs(ctrl["entry_price"] - ctrl["stop"]) == pytest.approx(
            abs(trade["entry_price"] - trade["stop"]), abs=0.01
        )
        assert abs(ctrl["target"] - ctrl["entry_price"]) == pytest.approx(
            abs(trade["target"] - trade["entry_price"]), abs=0.01
        )
        minute = et_minutes(ctrl["entry_ts"], settings.orb.timezone)
        assert start_minute <= minute <= end_minute


def test_random_entry_control_is_deterministic():
    first = run_backtest(Settings(), days=3, label="det-1")
    second = run_backtest(Settings(), days=3, label="det-2")
    assert first["metrics"]["random_entry_control"] == second["metrics"][
        "random_entry_control"
    ]
    assert first["metrics"] == second["metrics"]


def test_variants_report_pbo_and_attempts():
    results = run_variants(Settings(), days=5)
    assert len(results) == 4
    pbo_values = {result["metrics"]["pbo"] for result in results}
    assert len(pbo_values) == 1
    pbo = pbo_values.pop()
    assert pbo is not None
    assert 0.0 <= pbo <= 1.0
    for result in results:
        assert result["metrics"]["attempts"] == 4
        assert result["metrics"]["pbo"] == pbo
        assert result["diagnostics"]["research"]["pbo_detail"]["splits"] >= 2


def test_presets_report_pbo_and_keep_comparison_rows_clean():
    payload = run_presets(
        Settings(), days=5, presets=["baseline", "sl_depth_6"]
    )
    assert payload["research"]["attempts"] == 2
    assert payload["research"]["pbo"] is not None
    assert len(payload["research"]["results"]) == 2
    for result in payload["results"]:
        assert result["metrics"]["pbo"] == payload["research"]["pbo"]
        assert result["metrics"]["attempts"] == 2
    for row in payload["comparison"]:
        assert "dsr" not in row
        assert "pbo" not in row


def test_backtest_uses_attempt_registry_count(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("YED_ATTEMPT_REGISTRY", str(tmp_path / "attempts.jsonl"))
    registry = AttemptRegistry()
    for key in ("H-1", "H-2", "H-3"):
        registry.record(key)

    result = run_backtest(Settings(), days=3, label="registry")
    assert result["metrics"]["attempts"] == 3
    returns = [row["pnl"] / 25_000.0 for row in result["metrics"]["daily"]]
    assert result["metrics"]["dsr"] == deflated_sharpe_ratio(returns, trials=3)[
        "dsr"
    ]

    single = run_backtest(Settings(), days=3, label="single", attempts=1)
    assert single["metrics"]["attempts"] == 1
    if result["metrics"]["dsr"] is not None and single["metrics"]["dsr"] is not None:
        assert result["metrics"]["dsr"] <= single["metrics"]["dsr"]


def test_variants_and_presets_use_at_least_their_own_trial_count(
    tmp_path: Path, monkeypatch
):
    monkeypatch.setenv("YED_ATTEMPT_REGISTRY", str(tmp_path / "attempts.jsonl"))
    results = run_variants(Settings(), days=3)
    assert all(result["metrics"]["attempts"] == 4 for result in results)
    payload = run_presets(Settings(), days=3, presets=["baseline", "sl_depth_6"])
    assert payload["research"]["attempts"] == 2

    registry = AttemptRegistry()
    for index in range(6):
        registry.record(f"H-{index}")
    results = run_variants(Settings(), days=3)
    assert all(result["metrics"]["attempts"] == 6 for result in results)


def test_confirmatory_research_summary_reads_metrics():
    results = run_variants(Settings(), days=3)
    summary = research_gate_summary(results)
    assert set(summary) == {"orb", "orb_smt", "orb_retest", "full"}
    for item in summary.values():
        assert "dsr" in item
        assert "beats_random_entry" in item
        assert "research_pass" in item
