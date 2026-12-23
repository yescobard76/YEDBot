"""Tests del estudio ORB MNQ/NQ/ES con el filtro de hora congelado."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "var/orb_nq_es/measure_orb_nq_es.py"
SPEC = importlib.util.spec_from_file_location("orb_nq_es_measure", MODULE_PATH)
assert SPEC and SPEC.loader
M = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = M
SPEC.loader.exec_module(M)


def make_row(
    *,
    instrument: str = "MNQ",
    family: str = "NQ",
    signal_id: str = "s1",
    net: float = 10.0,
    gross: float = 12.0,
    slip: float = 1.0,
    fees: float = 1.0,
    risk: float = 100.0,
    hour: int = 13,
    entry_ts: int = 1_700_000_000,
    exit_ts: int = 1_700_001_000,
) -> dict:
    return {
        "instrument": instrument,
        "family": family,
        "signal_id": signal_id,
        "session": "2023-01-10",
        "year": 2023,
        "direction": "long",
        "qty": 1,
        "entry_ts": entry_ts,
        "exit_ts": exit_ts,
        "duration_sec": 600,
        "signal_ts": entry_ts - 60,
        "signal_hour": hour,
        "entry_raw": 100.0,
        "entry_price": 100.25,
        "exit_raw": 101.0,
        "exit_price": 100.75,
        "stop": 99.0,
        "target": 103.0,
        "exit_reason": "take_profit",
        "risk_amount": risk,
        "gross": gross,
        "slip": slip,
        "fees": fees,
        "net": net,
        "r": net / risk,
        "filtered": hour in M.FILTER_HOURS,
        "gap_stop": False,
        "gap_target": False,
        "ambiguous_bar": False,
        "contract": "MNQH23",
        "expiry": "2023-03-17",
    }


def test_prereg_sealed() -> None:
    assert M.check_prereg()["sha256"] == M.EXPECTED_PRE


def test_costs_and_specs() -> None:
    assert M.SPECS["MNQ"].tick_value == 0.50
    assert M.SPECS["NQ"].tick_value == 5.00
    assert M.SPECS["ES"].tick_value == 12.50
    assert M.SPECS["MNQ"].commission == 0.94
    assert M.SPECS["NQ"].commission == 2.57
    assert M.SPECS["ES"].commission == 2.57


def test_only_filter_b() -> None:
    assert {13, 14, 15} == M.FILTER_HOURS
    rows = [make_row(hour=12), make_row(hour=13), make_row(hour=14), make_row(hour=15), make_row(hour=16)]
    kept = [row["signal_hour"] for row in M.filter_rows(rows)]
    assert kept == [13, 14, 15]


def test_effective_dedup_nq_family() -> None:
    mnq = make_row(instrument="MNQ", signal_id="same", net=5)
    nq = make_row(instrument="NQ", signal_id="same", net=7)
    nq_unique = make_row(instrument="NQ", signal_id="nq-only", net=3)
    es = make_row(instrument="ES", family="ES", signal_id="same", net=11)
    effective = M.effective_rows([mnq, nq, nq_unique, es])
    ids = [(row["instrument"], row["signal_id"]) for row in effective]
    assert ("NQ", "same") not in ids
    assert ("MNQ", "same") in ids
    assert ("NQ", "nq-only") in ids
    assert ("ES", "same") in ids
    assert len(effective) == 3


def test_metrics_and_dd() -> None:
    rows = [
        make_row(net=10, gross=12, exit_ts=10),
        make_row(net=-5, gross=-4, exit_ts=20),
        make_row(net=20, gross=22, exit_ts=30),
    ]
    m = M.metrics(rows)
    assert m["ops"] == 3
    assert m["wins"] == 2
    assert m["net"] == 25.0
    assert m["gross"] == 30.0
    assert abs(m["net_pf"] - 6.0) < 1e-9
    assert abs(m["avg_r"] - (25.0 / 300.0)) < 1e-4
    assert m["dd_r"] > 0


def test_gate_sample_and_edge() -> None:
    winners = [make_row(signal_id=f"w{i}", net=1, gross=2, exit_ts=i, hour=13) for i in range(140)]
    losers = [make_row(signal_id=f"l{i}", net=-1, gross=-1, exit_ts=1000 + i, hour=9) for i in range(10)]
    base = winners + losers
    filt = M.filter_rows(base)
    g = M.gate(base, filt)
    assert g["sample_ok"] is True
    assert g["pf_ok"] is True
    assert g["confirmed"] is True
    assert g["surviving_arm"] == "filter"
    short = M.gate(base, winners[:10])
    assert short["sample_ok"] is False
    assert short["confirmed"] is False
    assert "falta de muestra" in short["verdict"]


def test_final_table_winner_first() -> None:
    rows = [
        make_row(signal_id="w", net=10, hour=13),
        make_row(signal_id="l", net=-4, hour=13),
        make_row(signal_id="w2", net=6, hour=14),
    ]
    table = M.final_table(rows)
    assert table[0]["block"] == "Ganadoras"
    assert table[-1]["block"].startswith("Perdedoras")
    assert sum(item["ops"] for item in table if item["hour"] == "—") == 3


def test_settings_keep_strategy_frozen() -> None:
    live = M.Settings.model_validate_json(M.LIVE.read_text(encoding="utf-8"))
    for name in ("MNQ", "NQ", "ES"):
        settings = M.build_settings(M.SPECS[name])
        assert settings.instrument == name
        assert settings.strategy.model_dump() == live.strategy.model_dump()
        assert settings.risk.model_dump() == live.risk.model_dump()
        assert settings.orb.model_dump() == live.orb.model_dump()
        assert settings.smt.model_dump() == live.smt.model_dump()
        assert settings.execution.fill_model == "next_open"
        assert settings.execution.commission_per_contract_side == M.SPECS[name].commission
