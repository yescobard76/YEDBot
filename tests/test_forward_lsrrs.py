"""Tests sintéticos de la fase 0 L/S/R/RS.

Cubren la política fija 250/cap 2, los cuatro perfiles, la alineación por
sesión, los costes 1x/2x, la potencia bootstrap y la contabilidad de no-fills.
No leen 8765, H1 ni sesiones de la ventana de 742; no ejecutan motor, replay,
backtest ni paper.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from server.experiments import config_sha256
from server.forward.lsrrs import (
    ARM_IDS,
    ARM_SPECS,
    COST_REGIMES,
    EXPECTED_DIFFS,
    FIXED_RISK_CAP,
    FIXED_RISK_USD,
    RESERVED_FEED_PATH,
    RESERVED_WINDOW_ID,
    IncompleteAlignmentError,
    LsrrsError,
    NoFillAccountingError,
    SessionResult,
    SignalRecord,
    SizingPolicy,
    TradeRecord,
    account_no_fills,
    aggregate_trade_sessions,
    align_sessions,
    build_arm_config,
    diff_configs,
    load_arm_profile,
    net_from_gross,
    parse_arm_payload,
    power_stats,
    reconcile_no_fill_ids,
    rescale_net_from_1x,
    verify_arm_differences,
)

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = (
    ROOT / "reports" / "auditoria_8765_rentabilidad_20261129" / "fase0_lsrrs"
)
MANIFEST = ARTIFACTS / "FASE0_LSRRS.json"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _base() -> dict:
    return {
        "mode": "paper",
        "live": {"live_enabled": False},
        "risk": {"initial_capital": 25_000.0},
        "strategy": {},
        "execution": {},
        "feed": {},
    }


# --------------------------------------------------------------------------- sizing


@pytest.mark.parametrize(
    ("stop_ticks", "expected"),
    [
        (300, 1),  # 150 USD de riesgo: 250/150 = 1
        (251, 1),  # 125,5 USD: 250/125,5 = 1
        (250, 2),  # 125 USD: 250/125 = 2
        (125, 2),  # 62,5 USD: 4 -> cap 2
        (5, 2),  # 2,5 USD: 100 -> cap 2
    ],
)
def test_fixed_risk_qty_uses_250_and_cap_2(stop_ticks: float, expected: int) -> None:
    policy = SizingPolicy(
        mode="fixed_risk_usd",
        max_contracts=FIXED_RISK_CAP,
        fixed_risk_usd=FIXED_RISK_USD,
    )
    assert policy.qty(equity=25_000.0, stop_ticks=stop_ticks) == expected
    assert policy.qty(equity=1.0, stop_ticks=stop_ticks) == expected
    assert policy.qty(equity=10_000_000.0, stop_ticks=stop_ticks) == expected


def test_fixed_risk_has_minimum_one_contract() -> None:
    policy = SizingPolicy(
        mode="fixed_risk_usd",
        max_contracts=2,
        fixed_risk_usd=250.0,
    )
    # 600 ticks = 300 USD por contrato: el floor daría 0, pero la fórmula
    # congelada exige max(1, ...).
    assert policy.qty(equity=25_000.0, stop_ticks=600) == 1


def test_fixed_risk_uses_prices_and_point_value() -> None:
    policy = SizingPolicy("fixed_risk_usd", 2, 1.0, 250.0)
    # 62,5 puntos = 250 ticks = 125 USD -> 2 contratos.
    assert (
        policy.qty_for_prices(equity=25_000.0, entry_price=20_000.0, stop_price=19_937.5)
        == 2
    )
    # 80 puntos = 160 USD -> 1 contrato.
    assert (
        policy.qty_for_prices(equity=25_000.0, entry_price=20_000.0, stop_price=19_920.0)
        == 1
    )


def test_fixed_risk_is_not_current_equity_pct() -> None:
    fixed = SizingPolicy("fixed_risk_usd", 2, 1.0, 250.0)
    dynamic = SizingPolicy("dynamic_equity_pct", 8, 1.0, None)
    # Stop 200 ticks = 100 USD/contrato.
    assert fixed.qty(equity=30_000.0, stop_ticks=200) == 2
    assert dynamic.qty(equity=30_000.0, stop_ticks=200) == 3


def test_dynamic_sizing_matches_production_semantics() -> None:
    policy = SizingPolicy("dynamic_equity_pct", 8, 1.0, None)
    assert policy.qty(equity=25_000.0, stop_ticks=300) == 1
    assert policy.qty(equity=14_999.0, stop_ticks=300) == 0
    assert policy.qty(equity=10_000_000.0, stop_ticks=5) == 8
    assert policy.qty(equity=-1.0, stop_ticks=300) == 0


def test_sizing_rejects_invalid_parameters() -> None:
    with pytest.raises(ValueError, match="fixed_risk_usd"):
        SizingPolicy("fixed_risk_usd", 2, 1.0, None)
    with pytest.raises(ValueError, match="positivo"):
        SizingPolicy("fixed_risk_usd", 2, 1.0, 0.0)
    with pytest.raises(ValueError, match="max_contracts"):
        SizingPolicy("fixed_risk_usd", 0, 1.0, 250.0)
    with pytest.raises(ValueError, match="solo se usa"):
        SizingPolicy("dynamic_equity_pct", 8, 1.0, 250.0)


def test_sizing_rejects_zero_or_negative_risk() -> None:
    policy = SizingPolicy("fixed_risk_usd", 2, 1.0, 250.0)
    with pytest.raises(ValueError, match="stop_ticks"):
        policy.qty(equity=25_000.0, stop_ticks=0)
    with pytest.raises(ValueError, match="coincidir"):
        policy.qty_for_prices(equity=25_000.0, entry_price=20_000.0, stop_price=20_000.0)


# --------------------------------------------------------------------------- profiles


def test_arm_configs_are_locked_and_deterministic() -> None:
    base = _base()
    snapshot = copy.deepcopy(base)
    configs = {arm: build_arm_config(base, arm) for arm in ARM_IDS}
    assert base == snapshot
    assert configs == {arm: build_arm_config(base, arm) for arm in ARM_IDS}

    for arm, payload in configs.items():
        loaded = parse_arm_payload(payload, arm)
        spec = ARM_SPECS[arm]
        assert loaded.settings.mode == "paper"
        assert loaded.settings.live.live_enabled is False
        assert loaded.settings.execution.fill_model == "next_open"
        assert loaded.settings.risk.max_contracts == spec.sizing.max_contracts
        assert loaded.settings.risk.max_sl_ticks == 300
        assert loaded.settings.strategy.setup_validity_minutes == 210
        assert loaded.settings.strategy.retest_tolerance_ticks == 24
        assert loaded.settings.strategy.tp_rr == 2.0
        assert loaded.settings.strategy.entry_reference == "or_retracement"
        assert loaded.settings.strategy.entry_trigger == "touch"
        assert loaded.settings.strategy.or_retracement_pct == spec.retracement_pct
        assert loaded.sizing == spec.sizing
        assert payload["feed"]["csv_path"] == RESERVED_FEED_PATH
        assert payload["feed"]["series_mode"] == "raw"
        assert payload["feed"]["loop_sessions"] is False


def test_arm_differences_are_exact() -> None:
    configs = {arm: build_arm_config(_base(), arm) for arm in ARM_IDS}
    assert verify_arm_differences(configs) == []
    for (left, right), expected in EXPECTED_DIFFS.items():
        actual = tuple(item["path"] for item in diff_configs(configs[left], configs[right]))
        assert actual == expected
    # El candidato cambia las dos palancas, sin tocar nada más.
    l_to_rs = {item["path"] for item in diff_configs(configs["L"], configs["RS"])}
    assert l_to_rs == {
        "risk.max_contracts",
        "sizing.fixed_risk_usd",
        "sizing.mode",
        "strategy.or_retracement_pct",
    }


def test_arm_differences_detects_extra_change() -> None:
    configs = {arm: build_arm_config(_base(), arm) for arm in ARM_IDS}
    configs["S"]["strategy"]["tp_rr"] = 2.5
    problems = verify_arm_differences(configs)
    assert problems
    assert any("L->S" in problem for problem in problems)


def test_build_arm_config_rejects_unknown_arm() -> None:
    with pytest.raises(KeyError):
        build_arm_config(_base(), "X")


def test_parse_arm_payload_requires_sizing_block() -> None:
    payload = build_arm_config(_base(), "S")
    payload.pop("sizing")
    with pytest.raises(LsrrsError, match="sizing"):
        parse_arm_payload(payload, "S")


def test_parse_arm_payload_rejects_unknown_sizing_key() -> None:
    payload = build_arm_config(_base(), "S")
    payload["sizing"]["unexpected"] = 1
    with pytest.raises(LsrrsError, match="desconocidas"):
        parse_arm_payload(payload, "S")


def test_parse_arm_payload_rejects_wrong_budget_and_cap() -> None:
    payload = build_arm_config(_base(), "S")
    payload["sizing"]["fixed_risk_usd"] = 249.0
    with pytest.raises(LsrrsError, match="fixed_risk_usd"):
        parse_arm_payload(payload, "S")

    payload = build_arm_config(_base(), "S")
    payload["risk"]["max_contracts"] = 3
    with pytest.raises(LsrrsError, match="max_contracts"):
        parse_arm_payload(payload, "S")


def test_parse_arm_payload_rejects_dynamic_fixed_budget() -> None:
    payload = build_arm_config(_base(), "L")
    payload["sizing"]["fixed_risk_usd"] = 250.0
    with pytest.raises(LsrrsError, match="fixed_risk_usd"):
        parse_arm_payload(payload, "L")


# --------------------------------------------------------------------------- costs


def test_costs_1x_and_2x_are_exact_double() -> None:
    assert COST_REGIMES["1x"].round_trip_per_contract == pytest.approx(2.24)
    assert COST_REGIMES["2x"].round_trip_per_contract == pytest.approx(4.48)
    assert COST_REGIMES["2x"].round_trip_per_contract == pytest.approx(
        2.0 * COST_REGIMES["1x"].round_trip_per_contract
    )
    assert net_from_gross(100.0, qty=2, regime="1x") == pytest.approx(95.52)
    assert net_from_gross(100.0, qty=2, regime="2x") == pytest.approx(91.04)
    assert rescale_net_from_1x(95.52, qty=2, regime="2x") == pytest.approx(91.04)


def test_aggregate_trade_sessions_sums_per_session() -> None:
    trades = [
        TradeRecord("s1", "2029-12-17", 20.0, 1),
        TradeRecord("s2", "2029-12-17", -10.0, 1),
        TradeRecord("s3", "2029-12-18", 5.0, 2),
    ]
    sessions = aggregate_trade_sessions(trades, "1x")
    assert set(sessions) == {"2029-12-17", "2029-12-18"}
    assert sessions["2029-12-17"].net_usd == pytest.approx(20.0 - 2.24 - 10.0 - 2.24)
    assert sessions["2029-12-18"].net_usd == pytest.approx(5.0 - 4.48)


# --------------------------------------------------------------------------- alignment


def _complete_results() -> dict[str, list[SessionResult]]:
    return {
        "L": [
            SessionResult("2029-12-17", 10.0),
            SessionResult("2029-12-18", 0.0),
            SessionResult("2029-12-19", -5.0),
        ],
        "S": [
            SessionResult("2029-12-17", 12.0),
            SessionResult("2029-12-18", 0.0),
            SessionResult("2029-12-19", -4.0),
        ],
        "R": [
            SessionResult("2029-12-17", 11.0),
            SessionResult("2029-12-18", 2.0),
            SessionResult("2029-12-19", -3.0),
        ],
        "RS": [
            SessionResult("2029-12-17", 11.0),
            SessionResult("2029-12-18", 2.0),
            SessionResult("2029-12-19", -3.0),
        ],
    }


def test_alignment_keeps_zero_sessions_and_reports_gaps() -> None:
    results = _complete_results()
    results["S"] = [row for row in results["S"] if row.session != "2029-12-18"]
    aligned = align_sessions(results)
    assert aligned.sessions == ("2029-12-17", "2029-12-18", "2029-12-19")
    assert aligned.complete is False
    assert aligned.missing["S"] == ("2029-12-18",)
    assert aligned.missing["L"] == ()
    assert aligned.series("L") == [10.0, 0.0, -5.0]
    with pytest.raises(IncompleteAlignmentError, match="faltan sesiones"):
        aligned.series("S")
    with pytest.raises(IncompleteAlignmentError, match="alineación incompleta"):
        aligned.delta("L", "R")


def test_alignment_complete_delta() -> None:
    aligned = align_sessions(_complete_results())
    assert aligned.complete is True
    assert aligned.delta("L", "S") == [2.0, 0.0, 1.0]
    assert aligned.delta("S", "RS") == [-1.0, 2.0, 1.0]
    assert aligned.delta("L", "R") == [1.0, 2.0, 2.0]


def test_alignment_rejects_duplicate_session() -> None:
    results = _complete_results()
    results["L"].append(SessionResult("2029-12-17", 1.0))
    with pytest.raises(ValueError, match="duplicada"):
        align_sessions(results)


def test_session_result_rejects_invalid_date() -> None:
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        SessionResult("2029-12-17T10:00", 1.0)


# --------------------------------------------------------------------------- no-fills


def _signals(no_fill: str = "s2") -> dict[str, list[SignalRecord]]:
    rows = [
        SignalRecord("s1", "2029-12-17", True),
        SignalRecord(no_fill, "2029-12-18", False),
        SignalRecord("s3", "2029-12-19", True),
    ]
    return {arm: list(rows) for arm in ARM_IDS}


def _trades(extra: str | None = None) -> dict[str, list[TradeRecord]]:
    rows = [
        TradeRecord("s1", "2029-12-17", 10.0, 1),
        TradeRecord("s3", "2029-12-19", -5.0, 1),
    ]
    if extra:
        rows.append(TradeRecord(extra, "2029-12-18", 1.0, 1))
    return {arm: list(rows) for arm in ARM_IDS}


def test_no_fill_accounting_counts_ids_and_rate() -> None:
    report = account_no_fills(_signals(), _trades())
    assert report["complete"] is True
    for arm in ARM_IDS:
        item = report["arms"][arm]
        assert item["signals"] == 3
        assert item["fills"] == 2
        assert item["no_fills"] == 1
        assert item["no_fill_ids"] == ["s2"]
        assert item["fill_rate"] == pytest.approx(2 / 3)
        assert item["imputed"] == []
        assert item["complete"] is True
    assert reconcile_no_fill_ids(report) == []


def test_no_fill_imputed_is_detected_and_not_complete() -> None:
    signals = _signals()
    trades = _trades(extra="s2")
    report = account_no_fills(signals, trades)
    assert report["complete"] is False
    assert report["arms"]["L"]["imputed"] == ["s2"]
    assert report["arms"]["L"]["complete"] is False
    assert any("imputados" in problem for problem in report["problems"])


def test_no_fill_reconciliation_detects_id_mismatch() -> None:
    signals = _signals()
    signals["R"] = [
        SignalRecord("s1", "2029-12-17", True),
        SignalRecord("r2", "2029-12-18", False),
        SignalRecord("s3", "2029-12-19", True),
    ]
    signals["RS"] = [
        SignalRecord("s1", "2029-12-17", True),
        SignalRecord("rs2", "2029-12-18", False),
        SignalRecord("s3", "2029-12-19", True),
    ]
    report = account_no_fills(signals, _trades())
    problems = reconcile_no_fill_ids(report)
    assert any("R/RS" in problem for problem in problems)


def test_no_fill_duplicate_signal_id_raises() -> None:
    signals = _signals()
    signals["L"].append(SignalRecord("s1", "2029-12-20", True))
    with pytest.raises(NoFillAccountingError, match="duplicados"):
        account_no_fills(signals, _trades())


def test_no_fill_fill_without_trade_is_unreconciled() -> None:
    signals = _signals()
    trades = _trades()
    trades["L"] = [row for row in trades["L"] if row.signal_id != "s3"]
    report = account_no_fills(signals, trades)
    assert report["complete"] is False
    assert report["arms"]["L"]["unreconciled_fills"] == ["s3"]


# --------------------------------------------------------------------------- power


def _delta() -> list[float]:
    return [0.0] * 20 + [6.0, -2.0, 4.0, -1.0] * 10


def test_power_bootstrap_is_deterministic() -> None:
    first = power_stats(_delta(), block=10, resamples=800, seed=7)
    second = power_stats(_delta(), block=10, resamples=800, seed=7)
    assert first == second
    assert first["sessions"] == len(_delta())
    assert first["ci95_mean_usd"][0] <= first["ci95_mean_usd"][1]
    assert 0.0 <= first["p_two_sided"] <= 1.0
    assert first["expected_total_usd_at_target"] == pytest.approx(
        first["mean_session_usd"] * 1_287
    )
    assert first["n80_sessions"] >= 1


def test_power_n80_scales_inverse_square_with_effect() -> None:
    delta = _delta()
    mean = sum(delta) / len(delta)
    # Doblar la media sin cambiar la desviación: sumar la media a cada sesión.
    higher_mean = [value + mean for value in delta]
    base = power_stats(delta, block=10, resamples=800, seed=7)
    doubled = power_stats(higher_mean, block=10, resamples=800, seed=7)
    assert doubled["mean_session_usd"] == pytest.approx(2.0 * base["mean_session_usd"])
    assert doubled["sd_session_usd"] == pytest.approx(base["sd_session_usd"])
    assert doubled["n80_exact"] == pytest.approx(base["n80_exact"] / 4.0)
    assert doubled["power_at_target"] >= base["power_at_target"]


def test_power_constant_series_has_zero_se_and_full_power() -> None:
    stats = power_stats([5.0] * 40, block=10, resamples=200, seed=1)
    assert stats["se_mean_usd"] == 0.0
    assert stats["n80_sessions"] == 0
    assert stats["power_at_target"] == 1.0
    assert stats["p_two_sided"] == 0.0
    assert stats["mde_total_usd_at_target"] == 0.0


def test_power_rejects_short_or_empty_series() -> None:
    with pytest.raises(ValueError, match="dos sesiones"):
        power_stats([1.0])
    with pytest.raises(ValueError, match="bloque"):
        power_stats([1.0, 2.0], block=5)


# --------------------------------------------------------------------------- artifacts


@pytest.mark.skipif(
    not MANIFEST.exists(),
    reason="phase 0 artifacts are local only; run scripts/prepare_lsrrs_fase0.py",
)
def test_materialized_profiles_match_manifest_and_are_immutable() -> None:
    assert MANIFEST.exists(), "falta FASE0_LSRRS.json; ejecuta prepare_lsrrs_fase0.py"
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["schema"] == "lsrrs-phase0-v1"
    assert manifest["status"] == "phase0_implemented_not_executed"
    assert manifest["can_execute"] is False
    assert manifest["source_base"]["live_profile_read"] is False
    assert manifest["policy"]["fixed_risk_usd"] == 250.0
    assert manifest["policy"]["max_contracts"] == 2
    assert set(manifest["arms"]) == set(ARM_IDS)
    assert all(manifest["invariants"].values())
    assert (ARTIFACTS / "FASE0_LSRRS.md").exists()

    configs: dict[str, dict] = {}
    for arm in ARM_IDS:
        path = ARTIFACTS / "profiles" / arm / "config.json"
        raw = path.read_bytes()
        meta = manifest["arms"][arm]
        assert _sha(raw) == meta["config_file_sha256"]
        loaded = load_arm_profile(path, arm)
        assert loaded.sizing == ARM_SPECS[arm].sizing
        assert config_sha256(loaded.settings) == meta["config_sha256"]
        configs[arm] = json.loads(raw)

    assert verify_arm_differences(configs) == []
    assert not (ROOT / "data" / "forward" / RESERVED_WINDOW_ID).exists()
    assert not (ROOT / RESERVED_FEED_PATH).exists()
    assert manifest["guards"]["window_created"] is False
    assert manifest["guards"]["capture_created"] is False
    assert manifest["guards"]["engine_started"] is False
    assert manifest["guards"]["http_8765_used"] is False
    assert manifest["guards"]["holdout_h1_read"] is False
    assert manifest["guards"]["window_742_sessions_used"] is False
