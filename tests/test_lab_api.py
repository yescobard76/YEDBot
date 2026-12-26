"""Laboratorio HTTP API: slices, ideas, free agent run and gate test."""

from __future__ import annotations

import json
import threading
import time
from datetime import date
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import lab_agent, lab_gate, lab_jobs
from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.lab_agent import LabLLMUnavailable, LabRateLimited, LabTimeout
from server.timeutil import timestamp_for


@pytest.fixture(autouse=True)
def _fresh_lab_runner():
    lab_jobs.reset_runner()
    yield
    lab_jobs.reset_runner()


def _trade(index: int) -> dict:
    entry_ts = timestamp_for(date(2026, 1, 6), "10:00")
    win = index < 15
    return {
        "id": f"lab-trade-{index}",
        "mode": "paper",
        "signal_id": f"lab-signal-{index}",
        "symbol": "MNQ",
        "direction": "long",
        "qty": 1,
        "entry_ts": entry_ts,
        "entry_price": 20_000.0,
        "exit_ts": entry_ts + 600,
        "exit_price": 20_100.0 if win else 19_900.0,
        "stop": 19_900.0,
        "target": 20_100.0,
        "pnl": 100.0 if win else -100.0,
        "gross_pnl": 101.24 if win else -98.76,
        "fees": 1.24,
        "r_multiple": 1.0 if win else -1.0,
        "risk_amount": 100.0,
        "signal_type": "ORB+SMT+Retest",
        "entry_reason": "lab api",
        "exit_reason": "take_profit" if win else "stop_loss",
        "duration_sec": 600,
        "contract": "MNQZ5",
        "expiry": "2025-12-19",
        "meta": {"atr": 10.0, "rsi": 60.0, "ema": 100.0, "vwap": 99.0, "smt_label": "confirmed"},
    }


def _make_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    trades: int = 25,
) -> tuple[TestClient, Store]:
    monkeypatch.setenv("YED_LAB_ROOT", str(tmp_path))
    monkeypatch.setenv("YED_ATTEMPT_REGISTRY", str(tmp_path / "attempts.jsonl"))
    for name in ("LAB_LLM_BASE_URL", "LAB_LLM_API_KEY", "LAB_LLM_MODEL", "LAB_LLM_TIMEOUT"):
        monkeypatch.delenv(name, raising=False)
    store = Store(tmp_path / "lab.db")
    for index in range(trades):
        store.insert_trade(_trade(index))
    engine = TradingEngine(store, Settings())
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    return TestClient(app), store


def _idea_payload(**overrides: object) -> dict:
    payload = {
        "name": "Retrace 0.33",
        "hypothesis": "If we lower retracement to 0.33 then more trades fill because trend up has n=25.",
        "change_proposed": "Set strategy.or_retracement_pct to 0.33",
        "change": {"strategy": {"or_retracement_pct": 0.33}},
        "motivating_stat": "dimension=trend group=up n=25 mean_r=0.20 pf=1.50 t=1.00",
        "stat_ref": {"dimension": "trend", "group": "up"},
    }
    payload.update(overrides)
    return payload


def _passing_outcome() -> dict:
    return {
        "gates": {
            "G1": {"pass": True, "value": "ok"},
            "G4": {"pass": True, "value": "ok"},
            "PASS": {"pass": True, "value": None},
        },
        "pass": True,
        "verdict": "PASS",
        "metrics": {"pf": 1.5, "dd": 1000.0, "oos_w5w6": 500.0, "cost2x_pf": 1.2},
    }


def _start_run(client: TestClient) -> dict:
    response = client.post("/api/lab/run")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is True
    assert body["status"] == "running"
    assert body["job_id"]
    return body


def _wait_job(client: TestClient, job_id: str, timeout: float = 5.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = client.get("/api/lab/run/status", params={"job_id": job_id})
        assert response.status_code == 200, response.text
        body = response.json()
        if body["status"] != "running":
            return body
        time.sleep(0.01)
    raise AssertionError(f"lab job {job_id} did not finish in {timeout}s")


def _run_and_wait(client: TestClient) -> dict:
    started = _start_run(client)
    return _wait_job(client, started["job_id"])


def test_lab_slices_endpoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        response = client.get("/api/lab/slices")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["trades"] == 25
        assert body["min_n"] == 20
        assert body["bars_used"] is False
        assert set(body["slices"]) == {
            "weekday",
            "hour",
            "atr",
            "rsi",
            "trend",
            "smt",
            "direction",
            "exit_reason",
        }
        weekday = body["slices"]["weekday"][0]
        assert weekday["key"] == "tue"
        assert weekday["n"] == 25
        assert weekday["mean_r"] == pytest.approx(0.2)
        assert weekday["profit_factor"] == pytest.approx(1.5)
        assert weekday["insufficient"] is False
        assert weekday["note"] == ""
        assert body["slices"]["trend"][0]["key"] == "up"
        assert body["slices"]["atr"][0]["key"] == "mid"

        all_time = client.get("/api/lab/slices", params={"period": "all"})
        assert all_time.status_code == 200
        assert all_time.json()["trades"] == 25
    finally:
        store.close()


def test_lab_ideas_empty_and_llm_info(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        response = client.get("/api/lab/ideas")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["items"] == []
        assert body["learned"] == []
        assert body["last_run"] is None
        assert body["last_attempt"] is None
        llm = body["llm"]
        assert llm["configured"] is True
        assert llm["source"] == "default"
        assert llm["model"] == "openai-fast"
        assert llm["cost"] == "$0"
        assert llm["api_key_set"] is False
        assert "pollinations" in llm["base_url"]
    finally:
        store.close()


def test_lab_run_saves_ideas_and_lists_learned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        content = json.dumps(
            {
                "ideas": [
                    _idea_payload(),
                    _idea_payload(name="Bad ref", stat_ref={"dimension": "trend", "group": "down"}),
                ]
            }
        )
        monkeypatch.setattr(lab_agent, "chat_completion", lambda messages, cfg: content)
        body = _run_and_wait(client)
        assert body["ok"] is True
        assert body["status"] == "done"
        assert body["ideas_added"] == 1
        assert body["dropped"] == 1
        assert body["model"] == "openai-fast"
        assert body["ideas"][0]["name"] == "Retrace 0.33"
        assert body["ideas"][0]["status"] == "pending"
        assert body["ideas"][0]["source"] == "agent"
        assert body["last_run"]["status"] == "ok"
        assert body["last_run"]["ideas_added"] == 1
        assert body["last_attempt"] == body["last_run"]

        listed = client.get("/api/lab/ideas").json()
        assert len(listed["items"]) == 1
        assert listed["learned"] == []
        assert listed["last_run"]["status"] == "ok"

        store.update_lab_idea(body["ideas"][0]["id"], status="rejected", result="failed OOS")
        listed = client.get("/api/lab/ideas").json()
        assert len(listed["learned"]) == 1
        assert listed["learned"][0]["result"] == "failed OOS"
    finally:
        store.close()


def test_lab_run_accepts_list_shaped_model_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        content = json.dumps([_idea_payload()])
        monkeypatch.setattr(lab_agent, "chat_completion", lambda messages, cfg: content)
        body = _run_and_wait(client)
        assert body["ok"] is True
        assert body["ideas_added"] == 1
        assert body["last_run"]["status"] == "ok"
        listed = client.get("/api/lab/ideas").json()
        assert [item["name"] for item in listed["items"]] == ["Retrace 0.33"]
    finally:
        store.close()


def test_lab_run_model_failure_returns_ok_false(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        def fail(messages: object, cfg: object) -> str:
            raise LabLLMUnavailable("Free model is busy or rate limited.")

        monkeypatch.setattr(lab_agent, "chat_completion", fail)
        body = _run_and_wait(client)
        assert body["ok"] is False
        assert body["status"] == "error"
        assert body["code"] == "unavailable"
        assert body["retry_after"] is None
        assert "busy" in body["message"]
        assert body["ideas_added"] == 0
        assert body["ideas"] == []
        assert body["last_run"] is None
        assert body["last_attempt"]["status"] == "error"
        assert client.get("/api/lab/ideas").json()["items"] == []
    finally:
        store.close()


def test_lab_run_no_data_returns_ok_true(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch, trades=0)
    try:
        called = False

        def chat(messages: object, cfg: object) -> str:
            nonlocal called
            called = True
            return "{}"

        monkeypatch.setattr(lab_agent, "chat_completion", chat)
        body = _run_and_wait(client)
        assert called is False
        assert body["ok"] is True
        assert body["status"] == "done"
        assert body["ideas_added"] == 0
        assert "Not enough data" in body["message"]
        assert body["last_run"]["status"] == "no_data"
    finally:
        store.close()


def test_lab_run_status_before_any_job_is_404(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        response = client.get("/api/lab/run/status")
        assert response.status_code == 404
        assert response.json()["detail"] == "Lab run job not found."
    finally:
        store.close()


def test_lab_run_returns_at_once_and_status_returns_the_job(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    release = threading.Event()
    try:
        content = json.dumps({"ideas": [_idea_payload()]})

        def slow_chat(messages: object, cfg: object) -> str:
            release.wait(5)
            return content

        monkeypatch.setattr(lab_agent, "chat_completion", slow_chat)
        started_at = time.monotonic()
        started = _start_run(client)
        elapsed = time.monotonic() - started_at
        assert elapsed < 1.0
        assert started["ideas"] == []
        assert started["ideas_added"] == 0
        assert started["llm"]["model"] == "openai-fast"

        running = client.get("/api/lab/run/status", params={"job_id": started["job_id"]})
        assert running.status_code == 200
        assert running.json()["status"] == "running"
        assert running.json()["job_id"] == started["job_id"]

        wrong = client.get("/api/lab/run/status", params={"job_id": "other"})
        assert wrong.status_code == 404

        release.set()
        done = _wait_job(client, started["job_id"])
        assert done["status"] == "done"
        assert done["ok"] is True
        assert done["ideas_added"] == 1
        assert done["ideas"][0]["name"] == "Retrace 0.33"
        assert done["last_run"]["status"] == "ok"
        assert done["last_attempt"] == done["last_run"]
        assert done["llm"]["cost"] == "$0"

        latest = client.get("/api/lab/run/status")
        assert latest.status_code == 200
        assert latest.json()["job_id"] == started["job_id"]
        assert latest.json()["status"] == "done"
    finally:
        release.set()
        store.close()


def test_lab_run_rate_limited_returns_code_and_retry_after(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        def limited(messages: object, cfg: object) -> str:
            raise LabRateLimited(31)

        monkeypatch.setattr(lab_agent, "chat_completion", limited)
        body = _run_and_wait(client)
        assert body["ok"] is False
        assert body["status"] == "error"
        assert body["code"] == "rate_limited"
        assert body["retry_after"] == 31
        assert body["message"] == "Free model is busy. Retry in 31 s."
        assert "Pollinations" not in body["message"]
        assert body["last_attempt"]["status"] == "error"
        assert body["last_attempt"]["message"] == "Free model is busy. Retry in 31 s."
        assert body["last_run"] is None
        assert body["ideas"] == []
        assert client.get("/api/lab/ideas").json()["items"] == []
    finally:
        store.close()


def test_lab_run_timeout_returns_code_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        def slow(messages: object, cfg: object) -> str:
            raise LabTimeout()

        monkeypatch.setattr(lab_agent, "chat_completion", slow)
        body = _run_and_wait(client)
        assert body["ok"] is False
        assert body["status"] == "error"
        assert body["code"] == "timeout"
        assert body["retry_after"] is None
        assert body["message"] == "The free model did not answer in time."
        assert body["last_attempt"]["message"] == "The free model did not answer in time."
    finally:
        store.close()


def test_lab_run_keeps_one_job_at_a_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    release = threading.Event()
    calls = 0
    try:
        content = json.dumps({"ideas": [_idea_payload()]})

        def slow_chat(messages: object, cfg: object) -> str:
            nonlocal calls
            calls += 1
            release.wait(5)
            return content

        monkeypatch.setattr(lab_agent, "chat_completion", slow_chat)
        first = _start_run(client)
        second = _start_run(client)
        assert second["job_id"] == first["job_id"]
        assert second["status"] == "running"

        release.set()
        done = _wait_job(client, first["job_id"])
        assert done["status"] == "done"
        assert calls == 1

        third = _start_run(client)
        assert third["job_id"] != first["job_id"]
        release.set()
        finished = _wait_job(client, third["job_id"])
        assert finished["status"] == "done"
    finally:
        release.set()
        store.close()


def test_lab_test_idea_404(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        response = client.post("/api/lab/ideas/999/test")
        assert response.status_code == 404
        assert response.json()["detail"] == "Lab idea 999 not found"
    finally:
        store.close()


def test_lab_test_idea_missing_data_is_pending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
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
        response = client.post(f"/api/lab/ideas/{idea['id']}/test")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["ok"] is False
        assert body["already_tested"] is False
        assert body["message"] == "Gate not run: data/bars.csv not found; the gate needs the W1-W6 development data."
        stored = body["idea"]
        assert stored["status"] == "pending"
        assert stored["attempts"] == 0
        assert stored["hypothesis_id"].startswith("H-LAB-")
        assert stored["prereg_path"].startswith("reports/lab/")
        assert (tmp_path / stored["prereg_path"]).is_file()
        assert list((tmp_path / "reports" / "lab").glob("*.lock.json"))
        assert not (tmp_path / "attempts.jsonl").exists()
    finally:
        store.close()


def test_lab_test_idea_passed_with_fake_runner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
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
        monkeypatch.setattr(
            lab_gate,
            "default_gate_runner",
            lambda change, attempts, root=None: _passing_outcome(),
        )
        response = client.post(f"/api/lab/ideas/{idea['id']}/test")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["ok"] is True
        assert body["already_tested"] is False
        stored = body["idea"]
        assert stored["status"] == "passed"
        assert stored["attempts"] == 1
        assert stored["result_json"]["verdict"] == "PASS"
        assert stored["result_json"]["proposal"]["status"] == "ready_for_pr"
        assert "PASS: all gates passed" in stored["result"]
        records = [
            json.loads(line)
            for line in (tmp_path / "attempts.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        assert len(records) == 1
        assert records[0]["key"] == stored["hypothesis_id"]

        again = client.post(f"/api/lab/ideas/{idea['id']}/test")
        assert again.status_code == 200
        assert again.json()["already_tested"] is True
        assert again.json()["message"] == "Idea already tested."
    finally:
        store.close()


def test_lab_test_idea_not_auto_testable_and_duplicate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, store = _make_client(tmp_path, monkeypatch)
    try:
        manual = store.insert_lab_idea(
            name="Manual idea",
            hypothesis="Change execution.",
            change_proposed="Change execution",
            change={"execution": {"x": 1}},
            created_ts=1_800_000_000,
        )
        response = client.post(f"/api/lab/ideas/{manual['id']}/test")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["ok"] is False
        assert body["idea"]["status"] == "pending"
        assert body["message"] == "Not auto-testable: unknown section: execution"
        assert body["idea"]["attempts"] == 0
        assert body["idea"]["prereg_path"] == ""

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
        duplicate = client.post(f"/api/lab/ideas/{new['id']}/test")
        assert duplicate.status_code == 200, duplicate.text
        dup_body = duplicate.json()
        assert dup_body["ok"] is False
        assert dup_body["message"] == "Already tested as H-OLD (rejected). Learned; do not repeat."
        assert dup_body["idea"]["status"] == "pending"
        assert dup_body["idea"]["result_json"]["duplicate_of"] == old["id"]
    finally:
        store.close()
