"""Laboratorio gate: allowlist, YEDBot gates, pre-registration and learned ideas."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from server.db import Store
from server.experiments import AttemptRegistry
from server.lab_gate import (
    _GATE_LOCK,
    LabGateUnavailable,
    LabIdeaNotFound,
    default_gate_runner,
    evaluate_gate,
    render_prereg,
    run_gate,
    summary_text,
    test_idea as run_test_idea,
    validate_change,
    write_prereg,
)

LIVE = {
    "strategy": {"or_retracement_pct": 0.382, "tp_rr": 2.0, "retr33_enabled": False},
    "risk": {"max_trades_per_day": 5},
    "smt": {"require_recovery": True},
}


def _idea(idea_id: int = 1, **overrides: object) -> dict:
    idea = {
        "id": idea_id,
        "name": "Retrace 0.33",
        "hypothesis": "If we lower retracement to 0.33 then more trades fill.",
        "change_proposed": "Set strategy.or_retracement_pct to 0.33",
        "change_json": {"strategy": {"or_retracement_pct": 0.33}},
        "motivating_stat": "dimension=trend group=up n=25 mean_r=0.20",
        "status": "pending",
        "hypothesis_id": "",
    }
    idea.update(overrides)
    return idea


def _passing_outcome() -> dict:
    return {
        "gates": {
            "G1": {"pass": True, "value": "ok"},
            "G4": {"pass": True, "value": "ok"},
            "PASS": {"pass": True, "value": None},
        },
        "pass": True,
        "verdict": "PASS",
        "metrics": {
            "pf": 1.5,
            "dd": 1000.0,
            "oos_w5w6": 500.0,
            "cost2x_pf": 1.2,
            "monte_carlo": {"p_max_loss": 0.1},
        },
    }


def _failing_outcome(verdict: str = "FAIL") -> dict:
    return {
        "gates": {
            "G1": {"pass": True, "value": "ok"},
            "G4": {"pass": verdict != "INCONCLUSIVE", "value": "ok"},
            "PF": {"pass": False, "value": 1.1},
            "PASS": {"pass": False, "value": None},
        },
        "pass": False,
        "verdict": verdict,
        "metrics": {"pf": 1.1, "dd": 9000.0, "oos_w5w6": -50.0, "cost2x_pf": 0.9},
    }


def test_validate_change_allowlist_and_noop() -> None:
    change, reason = validate_change({"strategy": {"or_retracement_pct": 0.33}}, LIVE)
    assert change == {"strategy": {"or_retracement_pct": 0.33}}
    assert reason == ""

    change, reason = validate_change({"strategy": {"or_retracement_pct": 0.382}}, LIVE)
    assert change is None
    assert reason == "change equals live config"

    change, reason = validate_change({"execution": {"x": 1}}, LIVE)
    assert change is None
    assert "unknown section" in reason

    change, reason = validate_change({"strategy": {"nope": 1}}, LIVE)
    assert change is None
    assert "unknown parameter" in reason

    change, reason = validate_change({"strategy": {"or_retracement_pct": 9}}, LIVE)
    assert change is None
    assert "must be between" in reason

    change, reason = validate_change({"strategy": {"or_retracement_pct": "x"}}, LIVE)
    assert change is None
    assert "must be a number" in reason

    change, reason = validate_change({"strategy": {"require_recovery_close": "yes"}}, LIVE)
    assert change is None
    assert "must be true or false" in reason

    change, reason = validate_change({"risk": {"max_trades_per_day": 2.5}}, LIVE)
    assert change is None
    assert "must be an integer" in reason

    change, reason = validate_change({"risk": {"trade_window_start": "25:00"}}, LIVE)
    assert change is None
    assert "must be HH:MM" in reason

    change, reason = validate_change({"risk": {"trade_window_start": "9:5"}}, LIVE)
    assert change == {"risk": {"trade_window_start": "09:05"}}
    assert reason == ""

    change, reason = validate_change({"trend_filter": "ema50_1m_vwap"}, LIVE)
    assert change == {"trend_filter": "ema50_1m_vwap"}
    assert reason == ""

    change, reason = validate_change({"trend_filter": "ema50_1m_vwap", "strategy": {}}, LIVE)
    assert change is None
    assert "only key" in reason

    change, reason = validate_change({"trend_filter": "nope"}, LIVE)
    assert change is None
    assert "unknown trend filter" in reason

    change, reason = validate_change({}, LIVE)
    assert change is None
    assert reason == "change is empty"


def test_evaluate_gate_all_pass_and_failures() -> None:
    derived = {
        "pf": 1.5,
        "dd": 5000.0,
        "drop_best5_net": 100.0,
        "monte_carlo": {"p_max_loss": 0.1, "p_target": 0.5, "expected_max_drawdown": 4000.0},
    }
    cost2x = {"pf": 1.2, "dd": 6000.0}
    oos = {"net": 100.0, "profit_factor": 1.1}
    base = {"G1": {"pass": True}, "G4": {"pass": True}, "PASS": {"pass": False}}
    gates = evaluate_gate(derived, cost2x, base, oos, attempts=3)
    assert "PASS" in gates
    assert gates["PASS"]["pass"] is True
    for key in ("OOS", "MC", "PF", "DD", "COST2X", "DROP_TOP5"):
        assert gates[key]["pass"] is True, key

    gates = evaluate_gate(
        derived, cost2x, base, {"net": -1.0, "profit_factor": 1.1}, attempts=3
    )
    assert gates["OOS"]["pass"] is False
    assert gates["PASS"]["pass"] is False

    gates = evaluate_gate(
        derived, cost2x, base, {"net": 100.0, "profit_factor": None}, attempts=3
    )
    assert gates["OOS"]["pass"] is True

    bad_mc = dict(derived, monte_carlo={"p_max_loss": 0.3, "p_target": 0.5, "expected_max_drawdown": 4000.0})
    assert evaluate_gate(bad_mc, cost2x, base, oos, 1)["MC"]["pass"] is False
    bad_mc = dict(derived, monte_carlo={"p_max_loss": 0.1, "p_target": 0.05, "expected_max_drawdown": 4000.0})
    assert evaluate_gate(bad_mc, cost2x, base, oos, 1)["MC"]["pass"] is False
    bad_mc = dict(derived, monte_carlo={"p_max_loss": 0.1, "p_target": 0.5, "expected_max_drawdown": 9000.0})
    assert evaluate_gate(bad_mc, cost2x, base, oos, 1)["MC"]["pass"] is False

    assert evaluate_gate(dict(derived, pf=1.3), cost2x, base, oos, 1)["PF"]["pass"] is False
    assert evaluate_gate(dict(derived, dd=9000.0), cost2x, base, oos, 1)["DD"]["pass"] is False
    assert evaluate_gate(derived, {"pf": 1.05, "dd": 6000.0}, base, oos, 1)["COST2X"]["pass"] is False
    assert evaluate_gate(dict(derived, drop_best5_net=0.0), cost2x, base, oos, 1)["DROP_TOP5"]["pass"] is False
    failing_base = {"G1": {"pass": True}, "G4": {"pass": False}}
    assert evaluate_gate(derived, cost2x, failing_base, oos, 1)["PASS"]["pass"] is False


def test_render_and_write_prereg(tmp_path: Path) -> None:
    (tmp_path / "profiles" / "live_8765").mkdir(parents=True)
    (tmp_path / "profiles" / "live_8765" / "config.json").write_text("{}", encoding="utf-8")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "bars.csv").write_text("t,o,h,l,c,v\n", encoding="utf-8")
    idea = _idea(7)
    change = {"strategy": {"or_retracement_pct": 0.33}}
    now = 1_800_000_000
    doc = render_prereg(idea, "H-LAB-7-2026-12-25", change, 2, now)
    assert "H-LAB-7-2026-12-25" in doc
    assert "Holdout H1" in doc
    assert "| G1 |" in doc
    assert "Attempt number: 2" in doc
    assert "Bonferroni alpha: 0.025" in doc
    assert '"or_retracement_pct": 0.33' in doc

    doc_path, lock_path = write_prereg(
        tmp_path, idea, "H-LAB-7-2026-12-25", change, 2, now
    )
    assert doc_path == "reports/lab/H-LAB-7-2026-12-25.md"
    assert lock_path == "reports/lab/H-LAB-7-2026-12-25.lock.json"
    written = (tmp_path / doc_path).read_text(encoding="utf-8")
    assert written == doc
    lock = json.loads((tmp_path / lock_path).read_text(encoding="utf-8"))
    assert lock["schema"] == "lab-prereg-lock-v1"
    assert lock["hypothesis_id"] == "H-LAB-7-2026-12-25"
    assert lock["idea_id"] == 7
    assert lock["doc_sha256"] == hashlib.sha256(doc.encode("utf-8")).hexdigest()
    assert lock["live_config_sha256"] is not None
    assert lock["data_sha256"] is not None
    assert lock["attempts"] == 2
    assert lock["change"] == change


def test_summary_text() -> None:
    gates = {"G4": {"pass": True}, "PF": {"pass": False}, "PASS": {"pass": False}}
    metrics = {"pf": 1.1, "dd": 9000.0, "oos_w5w6": -50.0, "cost2x_pf": 0.9}
    text = summary_text("FAIL", gates, metrics, 2)
    assert text.startswith("FAIL: failed gates PF")
    assert "attempts 2" in text
    assert "Learned; do not repeat." in text
    inconclusive = summary_text("INCONCLUSIVE", {"G4": {"pass": False}}, metrics, 1)
    assert inconclusive.startswith("INCONCLUSIVE: G4 not met")
    passed = summary_text(
        "PASS",
        {"PASS": {"pass": True}},
        {"pf": 1.5, "dd": 1000.0, "oos_w5w6": 500.0, "cost2x_pf": 1.2},
        1,
    )
    assert passed.startswith("PASS: all gates passed")
    assert "live config unchanged" in passed


def test_run_gate_pass_records_attempt_and_proposal(tmp_path: Path) -> None:
    registry = AttemptRegistry(tmp_path / "attempts.jsonl")
    idea = _idea(1)
    calls: list[tuple[dict, int]] = []

    def runner(change: dict, attempts: int) -> dict:
        calls.append((dict(change), attempts))
        return _passing_outcome()

    outcome = run_gate(
        idea,
        root=tmp_path,
        runner=runner,
        registry=registry,
        now=1_800_000_000,
    )
    assert calls == [({"strategy": {"or_retracement_pct": 0.33}}, 1)]
    assert outcome["status"] == "passed"
    assert outcome["attempts"] == 1
    assert outcome["hypothesis_id"].startswith("H-LAB-1-")
    assert outcome["prereg_path"].startswith("reports/lab/H-LAB-1-")
    assert (tmp_path / outcome["prereg_path"]).is_file()
    assert outcome["result_json"]["verdict"] == "PASS"
    assert outcome["result_json"]["pass"] is True
    assert outcome["result_json"]["failed_gates"] == []
    assert outcome["result_json"]["proposal"]["status"] == "ready_for_pr"
    assert "Do not change the live config" in outcome["result_json"]["proposal"]["note"]
    assert registry.count() == 1
    assert registry.keys() == [outcome["hypothesis_id"]]
    assert "PASS: all gates passed" in outcome["result"]


def test_run_gate_fail_and_inconclusive(tmp_path: Path) -> None:
    registry = AttemptRegistry(tmp_path / "attempts.jsonl")
    failed = run_gate(
        _idea(2),
        root=tmp_path,
        runner=lambda change, attempts: _failing_outcome("FAIL"),
        registry=registry,
        now=1_800_000_000,
    )
    assert failed["status"] == "rejected"
    assert failed["result_json"]["verdict"] == "FAIL"
    assert failed["result_json"]["failed_gates"] == ["PF"]
    assert failed["result_json"]["proposal"] is None
    assert "FAIL: failed gates PF" in failed["result"]

    inconclusive = run_gate(
        _idea(3),
        root=tmp_path,
        runner=lambda change, attempts: _failing_outcome("INCONCLUSIVE"),
        registry=registry,
        now=1_800_000_000,
    )
    assert inconclusive["status"] == "rejected"
    assert inconclusive["result_json"]["verdict"] == "INCONCLUSIVE"
    assert "INCONCLUSIVE: G4 not met" in inconclusive["result"]
    assert registry.count() == 2


def test_run_gate_not_auto_testable_and_unavailable(tmp_path: Path) -> None:
    registry = AttemptRegistry(tmp_path / "attempts.jsonl")
    called = False

    def runner(change: dict, attempts: int) -> dict:
        nonlocal called
        called = True
        return _passing_outcome()

    outcome = run_gate(
        _idea(4, change_json={"execution": {"x": 1}}),
        root=tmp_path,
        runner=runner,
        registry=registry,
        now=1_800_000_000,
    )
    assert called is False
    assert outcome["status"] == "pending"
    assert outcome["note"] == "Not auto-testable: unknown section: execution"
    assert outcome["attempts"] == 0
    assert outcome["prereg_path"] == ""
    assert registry.count() == 0

    def unavailable(change: dict, attempts: int) -> dict:
        raise LabGateUnavailable("data/bars.csv not found")

    outcome = run_gate(
        _idea(5),
        root=tmp_path,
        runner=unavailable,
        registry=registry,
        now=1_800_000_000,
    )
    assert outcome["status"] == "pending"
    assert outcome["note"] == "Gate not run: data/bars.csv not found"
    assert outcome["prereg_path"].startswith("reports/lab/H-LAB-5-")
    assert outcome["hypothesis_id"].startswith("H-LAB-5-")
    assert outcome["result_json"]["note"] == "data/bars.csv not found"
    assert outcome["result_json"]["lock_path"].endswith(".lock.json")
    assert registry.count() == 0


def test_default_gate_runner_needs_w1_w6_data(tmp_path: Path) -> None:
    with pytest.raises(LabGateUnavailable, match=r"data/bars\.csv not found"):
        default_gate_runner({"strategy": {"or_retracement_pct": 0.33}}, 1, root=tmp_path)


def test_test_idea_updates_store_and_is_idempotent(tmp_path: Path) -> None:
    store = Store(tmp_path / "lab.db")
    try:
        idea = store.insert_lab_idea(
            name="Retrace 0.33",
            hypothesis="If we lower retracement to 0.33 then more trades fill.",
            change_proposed="Set strategy.or_retracement_pct to 0.33",
            change={"strategy": {"or_retracement_pct": 0.33}},
            motivating_stat="dimension=trend group=up n=25",
            stat_ref={"dimension": "trend", "group": "up"},
            created_ts=1_800_000_000,
        )
        registry = AttemptRegistry(tmp_path / "attempts.jsonl")
        calls = 0

        def runner(change: dict, attempts: int) -> dict:
            nonlocal calls
            calls += 1
            return _passing_outcome()

        result = run_test_idea(
            store,
            idea["id"],
            root=tmp_path,
            runner=runner,
            registry=registry,
            now=1_800_000_100,
        )
        assert result["ok"] is True
        assert result["already_tested"] is False
        assert result["idea"]["status"] == "passed"
        assert result["idea"]["attempts"] == 1
        assert result["idea"]["hypothesis_id"].startswith("H-LAB-")
        assert result["idea"]["prereg_path"].startswith("reports/lab/")
        assert result["idea"]["result_json"]["verdict"] == "PASS"
        assert result["idea"]["updated_ts"] == 1_800_000_100
        assert "PASS: all gates passed" in result["idea"]["result"]

        again = run_test_idea(
            store,
            idea["id"],
            root=tmp_path,
            runner=runner,
            registry=registry,
            now=1_800_000_200,
        )
        assert again["ok"] is True
        assert again["already_tested"] is True
        assert again["message"] == "Idea already tested."
        assert calls == 1
    finally:
        store.close()


def test_test_idea_duplicate_rejected_change(tmp_path: Path) -> None:
    store = Store(tmp_path / "lab.db")
    try:
        old = store.insert_lab_idea(
            name="Old retrace",
            hypothesis="Old",
            change_proposed="Set 0.33",
            change={"strategy": {"or_retracement_pct": 0.33}},
            status="rejected",
            created_ts=1_800_000_000,
        )
        store.update_lab_idea(old["id"], hypothesis_id="H-OLD")
        new = store.insert_lab_idea(
            name="New retrace",
            hypothesis="New",
            change_proposed="Set 0.33 again",
            change={"strategy": {"or_retracement_pct": 0.33}},
            created_ts=1_800_000_100,
        )
        called = False

        def runner(change: dict, attempts: int) -> dict:
            nonlocal called
            called = True
            return _passing_outcome()

        result = run_test_idea(
            store,
            new["id"],
            root=tmp_path,
            runner=runner,
            registry=AttemptRegistry(tmp_path / "attempts.jsonl"),
            now=1_800_000_200,
        )
        assert called is False
        assert result["ok"] is False
        assert result["idea"]["status"] == "pending"
        assert result["idea"]["result"] == "Already tested as H-OLD (rejected). Learned; do not repeat."
        assert result["idea"]["result_json"]["duplicate_of"] == old["id"]
    finally:
        store.close()


def test_test_idea_handles_errors_missing_and_busy(tmp_path: Path) -> None:
    store = Store(tmp_path / "lab.db")
    try:
        with pytest.raises(LabIdeaNotFound):
            run_test_idea(store, 999, root=tmp_path, runner=lambda c, a: _passing_outcome())

        idea = store.insert_lab_idea(
            name="Broken",
            hypothesis="Broken",
            change_proposed="Set 0.33",
            change={"strategy": {"or_retracement_pct": 0.33}},
            created_ts=1_800_000_000,
        )

        def boom(change: dict, attempts: int) -> dict:
            raise RuntimeError("boom")

        result = run_test_idea(
            store,
            idea["id"],
            root=tmp_path,
            runner=boom,
            registry=AttemptRegistry(tmp_path / "attempts.jsonl"),
            now=1_800_000_100,
        )
        assert result["ok"] is False
        assert result["idea"]["status"] == "pending"
        assert result["idea"]["result"] == "Gate error: boom"
        assert result["idea"]["result_json"] == {"error": "boom"}

        assert _GATE_LOCK.acquire(blocking=False)
        try:
            busy = run_test_idea(
                store,
                idea["id"],
                root=tmp_path,
                runner=lambda c, a: _passing_outcome(),
                registry=AttemptRegistry(tmp_path / "attempts.jsonl"),
            )
        finally:
            _GATE_LOCK.release()
        assert busy["ok"] is False
        assert busy["message"] == "Another gate is running. Try again later."
    finally:
        store.close()
