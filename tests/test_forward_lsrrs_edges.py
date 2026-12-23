"""Edge cases for the L/S/R/RS phase 0 helpers."""

from __future__ import annotations

import copy
import re
from datetime import date
from types import SimpleNamespace

import pytest

from server.config import Settings
from server.forward import lsrrs
from server.forward.lsrrs import (
    _MISSING,
    ARM_IDS,
    COST_REGIMES,
    AlignedSessions,
    CostRegime,
    IncompleteAlignmentError,
    LsrrsError,
    NoFillAccountingError,
    SessionResult,
    SignalRecord,
    SizingPolicy,
    TradeRecord,
    _ci_bounds,
    _finite,
    _get_path,
    account_no_fills,
    align_sessions,
    build_arm_config,
    get_cost_regime,
    load_arm_profile,
    locked_settings,
    moving_block_bootstrap,
    normalize_session,
    parse_arm_payload,
    power_stats,
    reconcile_no_fill_ids,
    verify_arm_differences,
    verify_settings,
)


def _base() -> dict:
    return {
        "mode": "paper",
        "live": {"live_enabled": False},
        "risk": {"initial_capital": 25_000.0},
        "strategy": {},
        "execution": {},
        "feed": {},
    }


def test_finite_and_normalize_session_edges() -> None:
    assert _finite("2.5", "x") == 2.5
    with pytest.raises(ValueError, match="no es numérico"):
        _finite("abc", "x")
    with pytest.raises(ValueError, match="no es finito"):
        _finite(float("inf"), "x")
    with pytest.raises(ValueError, match="no es finito"):
        _finite(float("nan"), "x")

    assert normalize_session(date(2026, 12, 3)) == "2026-12-03"
    assert normalize_session(" 2026-12-03 ") == "2026-12-03"
    with pytest.raises(ValueError, match="sesión inválida"):
        normalize_session("03/12/2026")


def test_get_path_returns_missing_for_absent_or_non_mapping() -> None:
    assert _get_path({"a": {"b": 1}}, "a.b") == 1
    assert _get_path({"a": {"b": 1}}, "a.c") is _MISSING
    assert _get_path({"a": 1}, "a.b") is _MISSING
    assert _get_path({"a": {"b": 1}}, "a.b.c") is _MISSING


def test_cost_regime_validation_and_lookup() -> None:
    with pytest.raises(ValueError, match="necesita id"):
        CostRegime("", 0.62, 1)
    with pytest.raises(ValueError, match="comisión no puede ser negativa"):
        CostRegime("x", -1.0, 1)
    with pytest.raises(ValueError, match="slippage no puede ser negativo"):
        CostRegime("x", 0.62, -1)
    with pytest.raises(ValueError, match="tick_value debe ser positivo"):
        CostRegime("x", 0.62, 1, tick_value=0.0)
    with pytest.raises(ValueError, match="qty no puede ser negativa"):
        COST_REGIMES["1x"].trade_cost(-1)

    assert get_cost_regime(COST_REGIMES["2x"]) is COST_REGIMES["2x"]
    assert get_cost_regime(" 2X ") is COST_REGIMES["2x"]
    with pytest.raises(ValueError, match="régimen de coste desconocido"):
        get_cost_regime("3x")


def test_sizing_policy_validation_and_fixed_missing_budget() -> None:
    with pytest.raises(ValueError, match="modo de sizing inválido"):
        SizingPolicy("otro", 2)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="max_contracts debe ser >= 1"):
        SizingPolicy("dynamic_equity_pct", 0)
    with pytest.raises(ValueError, match="risk_per_trade_pct debe ser positivo"):
        SizingPolicy("dynamic_equity_pct", 2, risk_per_trade_pct=0.0)
    with pytest.raises(ValueError, match="fixed_risk_usd debe ser positivo"):
        SizingPolicy("fixed_risk_usd", 2, fixed_risk_usd=0.0)
    with pytest.raises(ValueError, match="solo se usa en modo fixed_risk_usd"):
        SizingPolicy("dynamic_equity_pct", 2, fixed_risk_usd=250.0)

    policy = SizingPolicy("fixed_risk_usd", 2, fixed_risk_usd=250.0)
    with pytest.raises(ValueError, match="riesgo por contrato debe ser positivo"):
        policy._qty_for_risk(0.0, 25_000.0)
    object.__setattr__(policy, "fixed_risk_usd", None)
    with pytest.raises(ValueError, match="fixed_risk_usd es obligatorio"):
        policy._qty_for_risk(100.0, 25_000.0)


def test_locked_settings_and_verify_settings_edges() -> None:
    with pytest.raises(KeyError, match="brazo desconocido"):
        locked_settings("X")

    payload = build_arm_config(_base(), "L")
    assert verify_settings(payload, "L") == []
    assert verify_settings(Settings.model_validate(payload), "L") == []

    missing = copy.deepcopy(payload)
    del missing["risk"]["max_contracts"]
    assert any("risk.max_contracts: ausente" in problem for problem in verify_settings(missing, "L"))

    bad_float = copy.deepcopy(payload)
    bad_float["execution"]["tick_size"] = "no-numero"
    assert any("execution.tick_size: esperado" in problem for problem in verify_settings(bad_float, "L"))

    bad_int = copy.deepcopy(payload)
    bad_int["risk"]["max_sl_ticks"] = 999
    assert any("risk.max_sl_ticks: esperado" in problem for problem in verify_settings(bad_int, "L"))


def test_build_arm_config_rejects_unknown_arm_and_out_of_lock(monkeypatch) -> None:
    with pytest.raises(KeyError, match="brazo desconocido"):
        build_arm_config(_base(), "X")

    monkeypatch.setattr(lsrrs, "verify_settings", lambda settings, arm_id: ["fuera"])
    with pytest.raises(LsrrsError, match="config fuera del lock"):
        build_arm_config(_base(), "L")


def test_parse_arm_payload_validation_errors() -> None:
    valid = build_arm_config(_base(), "L")
    with pytest.raises(KeyError, match="brazo desconocido"):
        parse_arm_payload(valid, "X")
    with pytest.raises(LsrrsError, match="objeto JSON"):
        parse_arm_payload(["no"], "L")  # type: ignore[arg-type]

    no_sizing = copy.deepcopy(valid)
    del no_sizing["sizing"]
    with pytest.raises(LsrrsError, match="falta el bloque sizing"):
        parse_arm_payload(no_sizing, "L")

    unknown = copy.deepcopy(valid)
    unknown["sizing"]["extra"] = 1
    with pytest.raises(LsrrsError, match="claves de sizing desconocidas"):
        parse_arm_payload(unknown, "L")

    missing_key = copy.deepcopy(valid)
    del missing_key["sizing"]["mode"]
    with pytest.raises(LsrrsError, match="sizing sin mode"):
        parse_arm_payload(missing_key, "L")

    invalid_config = copy.deepcopy(valid)
    invalid_config["risk"]["max_contracts"] = 0
    with pytest.raises(LsrrsError, match="config inválida"):
        parse_arm_payload(invalid_config, "L")

    invalid_sizing = copy.deepcopy(valid)
    invalid_sizing["sizing"]["mode"] = "otro"
    with pytest.raises(LsrrsError, match="sizing inválido"):
        parse_arm_payload(invalid_sizing, "L")

    wrong_mode = copy.deepcopy(valid)
    wrong_mode["sizing"]["mode"] = "fixed_risk_usd"
    wrong_mode["sizing"]["fixed_risk_usd"] = 250.0
    with pytest.raises(LsrrsError, match=re.escape("sizing.mode")):
        parse_arm_payload(wrong_mode, "L")

    wrong_contracts = copy.deepcopy(valid)
    wrong_contracts["risk"]["max_contracts"] = 2
    with pytest.raises(LsrrsError, match="max_contracts"):
        parse_arm_payload(wrong_contracts, "L")

    wrong_pct = copy.deepcopy(valid)
    wrong_pct["sizing"]["risk_per_trade_pct"] = 2.0
    with pytest.raises(LsrrsError, match="risk_per_trade_pct"):
        parse_arm_payload(wrong_pct, "L")

    wrong_fixed = copy.deepcopy(valid)
    wrong_fixed["sizing"]["fixed_risk_usd"] = 100.0
    with pytest.raises(LsrrsError, match="fixed_risk_usd"):
        parse_arm_payload(wrong_fixed, "L")


def test_load_arm_profile_errors_and_success(tmp_path) -> None:
    with pytest.raises(LsrrsError, match="no se puede leer"):
        load_arm_profile(tmp_path / "missing.json", "L")

    bad = tmp_path / "bad.json"
    bad.write_text("{bad", encoding="utf-8")
    with pytest.raises(LsrrsError, match="no se puede leer"):
        load_arm_profile(bad, "L")

    good = tmp_path / "good.json"
    import json

    good.write_text(json.dumps(build_arm_config(_base(), "S")), encoding="utf-8")
    loaded = load_arm_profile(good, "S")
    assert loaded.arm_id == "S"
    assert loaded.sizing.mode == "fixed_risk_usd"


def test_verify_arm_differences_reports_missing_and_wrong_diffs() -> None:
    configs = {arm: build_arm_config(_base(), arm) for arm in ARM_IDS}
    assert verify_arm_differences(configs) == []

    missing = {arm: configs[arm] for arm in ARM_IDS if arm != "RS"}
    assert verify_arm_differences(missing) == ["falta el perfil RS"]

    wrong = copy.deepcopy(configs)
    wrong["R"]["strategy"]["or_retracement_pct"] = 0.382
    problems = verify_arm_differences(wrong)
    assert any("L->R" in problem for problem in problems)


def test_aligned_sessions_series_and_rows_edges() -> None:
    aligned = AlignedSessions(
        sessions=("2026-12-01", "2026-12-02"),
        nets={"L": {"2026-12-01": 10.0}, "S": {"2026-12-01": 5.0, "2026-12-02": 1.0}},
        missing={"L": ("2026-12-02",), "S": ()},
    )
    assert aligned.complete is False
    with pytest.raises(KeyError, match="brazo ausente"):
        aligned.series("X")
    with pytest.raises(IncompleteAlignmentError, match="faltan sesiones"):
        aligned.series("L")
    assert aligned.series("S") == [5.0, 1.0]
    assert aligned.rows() == [
        {"session": "2026-12-01", "net_usd": {"L": 10.0, "S": 5.0}},
        {"session": "2026-12-02", "net_usd": {"L": None, "S": 1.0}},
    ]


def test_align_sessions_rejects_empty_and_duplicate_arm_names() -> None:
    with pytest.raises(ValueError, match="nombre de brazo vacío"):
        align_sessions({"": []})

    duplicate = SimpleNamespace(items=lambda: [("L", []), ("L", [])])
    with pytest.raises(ValueError, match="brazo duplicado"):
        align_sessions(duplicate)  # type: ignore[arg-type]


def test_signal_and_trade_record_validation() -> None:
    with pytest.raises(ValueError, match="signal_id vacío"):
        SignalRecord("  ", "2026-12-01", True)
    with pytest.raises(ValueError, match="filled debe ser bool"):
        SignalRecord("s1", "2026-12-01", "yes")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="signal_id vacío"):
        TradeRecord("  ", "2026-12-01", 10.0)
    with pytest.raises(ValueError, match="qty debe ser >= 1"):
        TradeRecord("s1", "2026-12-01", 10.0, qty=0)
    with pytest.raises(ValueError, match="sesión inválida"):
        SessionResult("bad", 1.0)
    trade = TradeRecord(" s1 ", "2026-12-01", 10.0, qty=2)
    assert trade.signal_id == "s1"
    assert trade.net("1x") == pytest.approx(10.0 - COST_REGIMES["1x"].trade_cost(2))


def test_account_no_fills_reports_unexpected_duplicate_and_mismatched_trades() -> None:
    signals = {
        "L": [SignalRecord("s1", "2026-12-01", True)],
        "S": [SignalRecord("s1", "2026-12-01", True)],
    }
    trades = {
        "L": [
            TradeRecord("s1", "2026-12-02", 10.0),
            TradeRecord("s1", "2026-12-02", 10.0),
            TradeRecord("extra", "2026-12-01", 5.0),
        ],
        "S": [],
    }

    report = account_no_fills(signals, trades)

    assert report["complete"] is False
    assert report["arms"]["L"]["duplicate_trades"] == ["s1"]
    assert report["arms"]["L"]["unexpected_trades"] == ["extra"]
    assert set(report["arms"]["L"]["session_mismatches"]) == {"s1"}
    assert any("trades sin señal" in problem for problem in report["problems"])
    assert any("trades duplicados" in problem for problem in report["problems"])
    assert any("trade en sesión distinta" in problem for problem in report["problems"])
    assert any("fills sin trade" in problem for problem in report["problems"])

    with pytest.raises(NoFillAccountingError, match="signal_id duplicados"):
        account_no_fills({"L": [SignalRecord("s1", "2026-12-01", True), SignalRecord("s1", "2026-12-01", False)]})

    assert reconcile_no_fill_ids({"arms": {"L": {"no_fill_ids": []}}}) == [
        "faltan brazos para conciliar L/S",
        "faltan brazos para conciliar R/RS",
    ]
    mismatch = reconcile_no_fill_ids(
        {
            "arms": {
                "L": {"no_fill_ids": ["a"]},
                "S": {"no_fill_ids": ["b"]},
                "R": {"no_fill_ids": []},
                "RS": {"no_fill_ids": []},
            }
        }
    )
    assert mismatch == ["L/S: no-fill IDs distintos ['a'] != ['b']"]


def test_bootstrap_and_power_edges() -> None:
    with pytest.raises(ValueError, match="delta vacío"):
        moving_block_bootstrap([])
    with pytest.raises(ValueError, match="bloque inválido"):
        moving_block_bootstrap([1.0, 2.0], block=0)
    with pytest.raises(ValueError, match="bloque inválido"):
        moving_block_bootstrap([1.0, 2.0], block=3)
    with pytest.raises(ValueError, match="resamples debe ser >= 1"):
        moving_block_bootstrap([1.0, 2.0], block=1, resamples=0)
    assert moving_block_bootstrap([1.0, 2.0, 3.0], block=2, resamples=5, seed=1) == sorted(
        moving_block_bootstrap([1.0, 2.0, 3.0], block=2, resamples=5, seed=1)
    )

    with pytest.raises(ValueError, match="bootstrap vacío"):
        _ci_bounds([])

    with pytest.raises(ValueError, match="target_sessions debe ser >= 1"):
        power_stats([1.0, 2.0], target_sessions=0)

    zero = power_stats([-1.0, 1.0, -1.0, 1.0], block=2, resamples=200, seed=7)
    assert zero["n80_exact"] is None
    assert zero["n80_sessions"] is None

    constant = power_stats([1.0, 1.0, 1.0], block=2, resamples=50, seed=7)
    assert constant["se_mean_usd"] == 0.0
    assert constant["power_at_target"] == 1.0
    assert constant["n80_sessions"] == 0
