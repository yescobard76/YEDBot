"""Edge cases for the read-only forward panel."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from server.forward import panel as panel_module
from server.forward.identity import GENESIS, SNAPSHOT_SCHEMA
from server.forward.ledger import Ledger
from server.forward.panel import (
    _arm_summary,
    _capture_summary,
    _html,
    _session_hash,
    build_app,
    main,
    summarize_all,
    summarize_window,
)

WINDOW = "TEST-PANEL"
ARM = "control"


def _make_window(
    root: Path,
    window_id: str = WINDOW,
    *,
    arm: str = ARM,
    events: tuple[str, ...] = ("ARM_LISTENING",),
    snapshot_overrides: dict | None = None,
    config_bytes: bytes = b'{"mode": "paper"}\n',
) -> Path:
    window_root = root / window_id
    profile = window_root / "arms" / arm / "profile"
    profile.mkdir(parents=True, exist_ok=True)
    (profile / "config.json").write_bytes(config_bytes)
    snapshot = {
        "schema": SNAPSHOT_SCHEMA,
        "window_id": window_id,
        "arm": arm,
        "kind": "harness",
        "config_file_sha256": hashlib.sha256(config_bytes).hexdigest(),
        "code_sha256": "a" * 64,
        "initial_capital": 25_000.0,
    }
    snapshot.update(snapshot_overrides or {})
    (profile / "snapshot.json").write_text(json.dumps(snapshot), encoding="utf-8")
    (window_root / "window.json").write_text(
        json.dumps(
            {
                "window_id": window_id,
                "kind": "harness",
                "start_date": "2026-12-01",
                "arms": {arm: {"port": 8775}},
            }
        ),
        encoding="utf-8",
    )
    ledger = Ledger(window_root / "arms" / arm / "ledger.jsonl", window_id, arm)
    for event in events:
        ledger.append(event, {})
    return window_root


def _write_session(window_root: Path, day: str, *, arm: str = ARM, **overrides) -> dict:
    folder = window_root / "arms" / arm / "sessions"
    folder.mkdir(parents=True, exist_ok=True)
    artifact_dir = folder / day
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifacts = {}
    for key, name, content in (
        ("trades_sha256", "trades.jsonl", b'{"id": "t1"}\n'),
        ("equity_sha256", "equity.csv", b"seq,ts,equity,peak,drawdown\n"),
        ("signals_sha256", "signals.jsonl", b'{"signal_id": "s1"}\n'),
    ):
        (artifact_dir / name).write_bytes(content)
        artifacts[key] = hashlib.sha256(content).hexdigest()
    record = {
        "schema": "forward-session-v1",
        "window_id": WINDOW,
        "arm": arm,
        "session": day,
        "valid": True,
        "prev_session_sha256": GENESIS,
        "artifacts": artifacts,
        "trades": {"count": 1, "net_pnl": 10.0},
        "signals": {"count": 1},
        "cumulative": {"equity": 25_010.0, "max_drawdown": 5.0},
    }
    record.update(overrides)
    record["session_sha256"] = _session_hash(record)
    (folder / f"{day}.json").write_text(json.dumps(record), encoding="utf-8")
    return record


def test_capture_summary_handles_missing_broken_and_valid(tmp_path, monkeypatch) -> None:
    window_root = tmp_path / WINDOW
    window_root.mkdir()
    assert _capture_summary(window_root)["present"] is False

    capture = window_root / "capture"
    capture.mkdir()
    (capture / "manifest.json").write_text("{}", encoding="utf-8")

    monkeypatch.setattr(
        panel_module,
        "verify_capture",
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError("boom")),
    )
    broken = _capture_summary(window_root)
    assert broken["present"] is True
    assert broken["ok"] is False
    assert broken["errors"] == ["boom"]

    monkeypatch.setattr(
        panel_module,
        "verify_capture",
        lambda **kwargs: {
            "ok": True,
            "manifest": {
                "status": "captured",
                "manifest_sha256": "m" * 64,
                "sessions": {"count": 1},
                "streams": {"bars": {"rows": 3, "sha256": "s" * 64}, "bad": "x"},
            },
        },
    )
    ok = _capture_summary(window_root)
    assert ok["ok"] is True
    assert ok["status"] == "captured"
    assert ok["streams"] == {"bars": {"rows": 3, "sha256": "s" * 64}}


def test_arm_summary_reports_chain_hash_and_session_problems(tmp_path) -> None:
    window_root = _make_window(tmp_path)
    arm_dir = window_root / "arms" / ARM
    (arm_dir / "ledger.jsonl").write_text("not json\n", encoding="utf-8")
    (arm_dir / "supervisor.jsonl").write_text("not json\n", encoding="utf-8")
    sessions = arm_dir / "sessions"
    sessions.mkdir(parents=True)
    (sessions / "2026-12-01.json").write_text("{bad", encoding="utf-8")
    (sessions / "2026-12-02.json").write_text(
        json.dumps({"session": "2026-12-99", "valid": False}), encoding="utf-8"
    )

    summary = _arm_summary(tmp_path, WINDOW, ARM, 25_000.0, {"schema": SNAPSHOT_SCHEMA})

    assert summary["status"] == "NO_VALIDA"
    assert summary["chain_ok"] is False
    assert any("ledger.jsonl" in problem for problem in summary["chain_problems"])
    assert any("supervisor.jsonl" in problem for problem in summary["chain_problems"])
    assert any("JSON inválido" in problem for problem in summary["hash_problems"])
    assert any("fecha de sesión no coincide" in problem for problem in summary["hash_problems"])
    assert summary["session_chain_ok"] is False
    assert summary["snapshot_ok"] is False


def test_arm_summary_detects_missing_artifacts_and_bad_hashes(tmp_path) -> None:
    window_root = _make_window(tmp_path)
    record = _write_session(window_root, "2026-12-01")
    (window_root / "arms" / ARM / "sessions" / "2026-12-01" / "trades.jsonl").unlink()

    summary = _arm_summary(tmp_path, WINDOW, ARM, 25_000.0, {
        "schema": SNAPSHOT_SCHEMA,
        "window_id": WINDOW,
        "arm": ARM,
        "config_file_sha256": hashlib.sha256(b'{"mode": "paper"}\n').hexdigest(),
        "code_sha256": "a" * 64,
        "initial_capital": 25_000.0,
    })

    assert summary["sessions_sealed"] == 1
    assert summary["sessions_valid"] == 1
    assert summary["trades_total"] == 1
    assert summary["net_pnl"] == 10.0
    assert summary["equity"] == 25_010.0
    assert summary["max_drawdown"] == 5.0
    assert any("trades.jsonl: ausente" in problem for problem in summary["hash_problems"])
    assert summary["hash_ok"] is False
    assert record["session_sha256"]

    tampered = _write_session(window_root, "2026-12-02", prev_session_sha256="f" * 64)
    summary = _arm_summary(tmp_path, WINDOW, ARM, 25_000.0, {
        "schema": SNAPSHOT_SCHEMA,
        "window_id": WINDOW,
        "arm": ARM,
        "config_file_sha256": hashlib.sha256(b'{"mode": "paper"}\n').hexdigest(),
        "code_sha256": "a" * 64,
        "initial_capital": 25_000.0,
    })
    assert any("prev_session_sha256 no enlaza" in problem for problem in summary["session_chain_problems"])
    assert tampered["session"] == "2026-12-02"


def test_summarize_window_handles_invalid_window_and_arm_names(tmp_path) -> None:
    root = tmp_path / "root"
    window_root = root / WINDOW
    window_root.mkdir(parents=True)

    missing = summarize_window(window_root)
    assert missing["status"] == "NO_VALIDA"
    assert missing["error"] == "window.json inválido"
    assert missing["arms"] == {}

    (window_root / "window.json").write_text("{bad", encoding="utf-8")
    assert summarize_window(window_root)["status"] == "NO_VALIDA"

    (window_root / "window.json").write_text(
        json.dumps({"window_id": "OTRA", "arms": "nope"}), encoding="utf-8"
    )
    bad = summarize_window(window_root)
    assert bad["status"] == "NO_VALIDA"
    assert any("no coincide con el directorio" in problem for problem in bad["window_problems"])
    assert any("'arms' ausente o inválido" in problem for problem in bad["window_problems"])

    (window_root / "window.json").write_text(
        json.dumps({"window_id": WINDOW, "arms": {"nope": {}}}), encoding="utf-8"
    )
    invalid_arm = summarize_window(window_root)
    assert invalid_arm["status"] == "NO_VALIDA"
    assert any("brazo inválido" in problem for problem in invalid_arm["window_problems"])


def test_summarize_window_status_precedence(tmp_path) -> None:
    root = tmp_path / "root"
    _make_window(root, "W-INIT", events=("ARM_LISTENING",))
    assert summarize_window(root / "W-INIT")["status"] == "INICIADA"

    _make_window(root, "W-ACTIVE", events=("ARM_LISTENING", "SESSION_CLOSED"))
    assert summarize_window(root / "W-ACTIVE")["status"] == "ACTIVA"

    _make_window(root, "W-STOP", events=("ARM_LISTENING", "SESSION_CLOSED", "STOPPED"))
    assert summarize_window(root / "W-STOP")["status"] == "DETENIDA"

    _make_window(root, "W-BAD", events=("ARM_LISTENING", "VIOLATION"))
    assert summarize_window(root / "W-BAD")["status"] == "NO_VALIDA"


def test_summarize_window_uses_snapshot_capital_and_ignores_bad_snapshot(tmp_path) -> None:
    root = tmp_path / "root"
    window_root = _make_window(root, "W-CAP", snapshot_overrides={"initial_capital": 31_000.0})
    summary = summarize_window(window_root)
    assert summary["arms"][ARM]["equity"] == 31_000.0

    snapshot_path = window_root / "arms" / ARM / "profile" / "snapshot.json"
    snapshot_path.write_text("[]", encoding="utf-8")
    summary = summarize_window(window_root)
    assert summary["arms"][ARM]["equity"] == 25_000.0
    assert summary["arms"][ARM]["snapshot_ok"] is False


def test_summarize_all_skips_missing_root_and_non_windows(tmp_path) -> None:
    assert summarize_all(tmp_path / "missing") == []
    root = tmp_path / "root"
    root.mkdir()
    (root / "file.txt").write_text("x", encoding="utf-8")
    (root / "empty-dir").mkdir()
    _make_window(root, WINDOW)
    summaries = summarize_all(root)
    assert [item["window_id"] for item in summaries] == [WINDOW]


def test_html_renders_problems_violations_and_capture_states() -> None:
    empty = _html([])
    assert "No hay ventanas forward." in empty

    summary = {
        "window_id": "W1",
        "status": "NO_VALIDA",
        "window": {"kind": "forward", "start_date": "2026-12-01", "note": "nota"},
        "window_problems": ["window.json: problema <x>"],
        "capture": {"present": True, "ok": False, "status": None, "errors": ["captura rota"]},
        "arms": {
            ARM: {
                "status": "NO_VALIDA",
                "sessions_valid": 0,
                "sessions_sealed": 1,
                "signals_total": 0,
                "trades_total": 0,
                "net_pnl": 0.0,
                "equity": 25_000.0,
                "max_drawdown": 0.0,
                "chain_ok": False,
                "hash_ok": False,
                "violations": [{"seq": 2, "ts": "t", "detail": {"path": "/x"}}],
                "integrity_failures": [{"seq": 3, "ts": "t", "detail": {"reason": "r"}}],
            }
        },
    }
    html = _html([summary])
    assert "ROTA" in html
    assert "problema &lt;x&gt;" in html
    assert "VIOLATION seq 2" in html
    assert "INTEGRITY_FAIL seq 3" in html
    assert "captura rota" in html
    assert "class='bad'" in html

    ok_summary = {
        **summary,
        "window_problems": [],
        "capture": {"present": True, "ok": True, "status": "captured", "errors": []},
        "arms": {ARM: {**summary["arms"][ARM], "violations": [], "integrity_failures": []}},
    }
    html_ok = _html([ok_summary])
    assert "OK (captured)" in html_ok
    assert "Sin incidentes registrados" in html_ok

    absent = {**ok_summary, "capture": {"present": False, "ok": None, "status": None, "errors": []}}
    assert "AUSENTE" in _html([absent])


def test_panel_app_endpoints_and_read_only_guard(tmp_path) -> None:
    root = tmp_path / "root"
    _make_window(root, WINDOW)
    app = build_app(root)

    with TestClient(app) as client:
        summary = client.get("/api/forward/summary")
        assert summary.status_code == 200
        body = summary.json()
        assert body["read_only"] is True
        assert [item["window_id"] for item in body["windows"]] == [WINDOW]

        assert client.head("/api/forward/summary").status_code == 200
        one = client.get(f"/api/forward/windows/{WINDOW}")
        assert one.status_code == 200
        assert one.json()["window_id"] == WINDOW
        assert client.head(f"/api/forward/windows/{WINDOW}").status_code == 200

        assert client.get("/api/forward/windows/bad%20id").status_code == 400
        assert client.head("/api/forward/windows/bad%20id").status_code == 400
        assert client.get("/api/forward/windows/MISSING").status_code == 404
        assert client.head("/api/forward/windows/MISSING").status_code == 404

        assert client.post("/api/forward/summary").status_code == 405
        assert client.delete(f"/api/forward/windows/{WINDOW}").status_code == 405

        index = client.get("/")
        assert index.status_code == 200
        assert WINDOW in index.text
        assert client.head("/").status_code == 200


def test_panel_main_runs_uvicorn(tmp_path, monkeypatch) -> None:
    calls: list[dict] = []

    def fake_run(app, **kwargs):
        calls.append({"app": app, **kwargs})

    monkeypatch.setattr(panel_module.uvicorn, "run", fake_run)
    assert main(["--port", "9999", "--root", str(tmp_path)]) == 0
    assert calls[0]["host"] == "127.0.0.1"
    assert calls[0]["port"] == 9999
    assert calls[0]["log_level"] == "info"
    assert calls[0]["app"].title == "YED forward panel (read-only)"
