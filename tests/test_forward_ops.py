"""Arnés forward: loader, identidad, init_window, runner, supervisor, app y autorun."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from server.config import Settings
from server.experiments import config_sha256
from server.forward import app as app_module
from server.forward import autorun, identity, init_window, paths, runner, supervisor
from server.forward.identity import (
    GENESIS,
    SNAPSHOT_SCHEMA,
    config_file_path,
    file_sha256,
    init_arm,
    read_snapshot,
    resolve_config_path,
    verify_snapshot,
)
from server.forward.ledger import Ledger, read_records
from server.forward.loader import ForwardIntegrityError, config_hash, load_strict
from server.forward.panel import _session_hash, summarize_window

WINDOW = "TEST-FORWARD-OPS"
ARM = "control"
FIXED_CODE = {
    "sha256": "a" * 64,
    "algorithm": "sha256-tree-v1",
    "roots": ["server", "tests"],
    "files": 1,
}


def _profile(tmp_path: Path, payload: dict | None = None, **snapshot_overrides):
    payload = payload if payload is not None else {"mode": "paper", "live": {"live_enabled": False}}
    profile = tmp_path / "profile"
    profile.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
    (profile / "config.json").write_bytes(raw)
    try:
        settings = Settings.model_validate(payload)
        config_digest = config_sha256(settings)
    except Exception:
        config_digest = "0" * 64
    snapshot = {
        "schema": SNAPSHOT_SCHEMA,
        "window_id": WINDOW,
        "arm": ARM,
        "kind": "harness",
        "config_path": "config.json",
        "config_file_sha256": hashlib.sha256(raw).hexdigest(),
        "config_sha256": config_digest,
        "code_sha256": FIXED_CODE["sha256"],
        "code_files": FIXED_CODE["files"],
    }
    snapshot.update(snapshot_overrides)
    return profile, snapshot


# --------------------------------------------------------------------- loader
def test_load_strict_accepts_a_matching_profile(tmp_path: Path) -> None:
    profile, snapshot = _profile(tmp_path)
    settings = load_strict(profile, snapshot, check_code=False)
    assert settings.mode == "paper"
    assert config_hash(profile, snapshot) == snapshot["config_file_sha256"]


def test_load_strict_reports_schema_json_and_config_problems(tmp_path: Path) -> None:
    profile, snapshot = _profile(tmp_path, schema="otro")
    with pytest.raises(ForwardIntegrityError, match="snapshot schema inválido"):
        load_strict(profile, snapshot, check_code=False)

    profile, snapshot = _profile(tmp_path, {"mode": "paper", "risk": {"initial_capital": -5}})
    with pytest.raises(ForwardIntegrityError, match="config inválida"):
        load_strict(profile, snapshot, check_code=False)

    profile, snapshot = _profile(tmp_path, {"mode": "live"})
    with pytest.raises(ForwardIntegrityError, match="mode debe ser paper"):
        load_strict(profile, snapshot, check_code=False)

    profile, snapshot = _profile(tmp_path, {"mode": "paper", "live": {"live_enabled": True}})
    with pytest.raises(ForwardIntegrityError, match="live.live_enabled debe ser false"):
        load_strict(profile, snapshot, check_code=False)

    profile, snapshot = _profile(tmp_path)
    snapshot["config_sha256"] = "0" * 64
    with pytest.raises(ForwardIntegrityError, match="config_sha256 distinto"):
        load_strict(profile, snapshot, check_code=False)


def test_load_strict_rejects_broken_json_missing_config_and_path_escape(tmp_path: Path) -> None:
    profile = tmp_path / "broken"
    profile.mkdir()
    raw = b"{no es json"
    (profile / "config.json").write_bytes(raw)
    snapshot = {
        "schema": SNAPSHOT_SCHEMA,
        "config_path": "config.json",
        "config_file_sha256": hashlib.sha256(raw).hexdigest(),
    }
    with pytest.raises(ForwardIntegrityError, match="JSON inválido"):
        load_strict(profile, snapshot, check_code=False)

    profile, snapshot = _profile(tmp_path / "missing")
    (profile / "config.json").unlink()
    with pytest.raises(ForwardIntegrityError) as excinfo:
        load_strict(profile, snapshot, check_code=False)
    assert any("config ausente" in problem for problem in excinfo.value.problems)

    profile, snapshot = _profile(tmp_path / "escape")
    snapshot["config_path"] = "../fuera.json"
    with pytest.raises(ForwardIntegrityError, match="config_path fuera del perfil"):
        load_strict(profile, snapshot, check_code=False)
    assert config_hash(profile, snapshot) == ""


# ------------------------------------------------------------------- identity
def test_init_arm_writes_profile_and_refuses_to_overwrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    monkeypatch.setattr(identity, "code_identity", lambda: dict(FIXED_CODE))
    base = tmp_path / "base.json"
    base.write_text(json.dumps({"mode": "paper", "risk": {"max_contracts": 5}}), encoding="utf-8")

    snapshot = init_arm(
        window_id=WINDOW,
        arm=ARM,
        base_config_path=base,
        overrides={"risk": {"max_contracts": 3}},
        port=8775,
        kind="harness",
        note="prueba",
    )
    profile = paths.profile_dir(WINDOW, ARM)
    config = json.loads((profile / "config.json").read_text(encoding="utf-8"))
    assert config["risk"]["max_contracts"] == 3
    assert snapshot["schema"] == SNAPSHOT_SCHEMA
    assert snapshot["port"] == 8775
    assert snapshot["code_sha256"] == FIXED_CODE["sha256"]
    assert snapshot["config_file_sha256"] == file_sha256(profile / "config.json")
    assert snapshot["config_sha256"] == config_sha256(Settings.model_validate(config))
    assert read_snapshot(profile) == snapshot

    with pytest.raises(FileExistsError, match="ya existe"):
        init_arm(
            window_id=WINDOW,
            arm=ARM,
            base_config_path=base,
            overrides={},
            port=8775,
            kind="harness",
        )


def test_identity_helpers_validate_snapshots_and_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(identity, "PROJECT_ROOT", tmp_path)
    assert resolve_config_path("base.json") == (tmp_path / "base.json").resolve()

    profile = tmp_path / "profile"
    profile.mkdir()
    with pytest.raises(FileNotFoundError, match="falta el snapshot T0"):
        read_snapshot(profile)
    (profile / "snapshot.json").write_text(json.dumps({"schema": "otro"}), encoding="utf-8")
    with pytest.raises(ValueError, match="snapshot inválido"):
        read_snapshot(profile)

    with pytest.raises(ValueError, match="fuera del perfil"):
        config_file_path(profile, {"config_path": "/abs/config.json"})
    with pytest.raises(ValueError, match="fuera del perfil"):
        config_file_path(profile, {"config_path": "../config.json"})
    assert config_file_path(profile, {"config_path": "sub/config.json"}) == (
        profile / "sub" / "config.json"
    ).resolve()

    _, snapshot = _profile(tmp_path / "verify")
    problems = verify_snapshot(tmp_path / "verify" / "profile", snapshot, check_code=False)
    assert problems == []
    (tmp_path / "verify" / "profile" / "config.json").unlink()
    problems = verify_snapshot(tmp_path / "verify" / "profile", snapshot, check_code=False)
    assert any("config ausente" in problem for problem in problems)

    monkeypatch.setattr(identity, "code_identity", lambda: {"sha256": "b" * 64, "files": 2})
    problems = verify_snapshot(tmp_path / "verify" / "profile", snapshot, check_code=True)
    assert any("code_sha256 distinto" in problem for problem in problems)
    assert any("code_files distinto" in problem for problem in problems)


# ----------------------------------------------------------------- init_window
def _fake_init_arm(calls: list[dict]):
    def fake(**kwargs):
        calls.append(kwargs)
        profile = paths.profile_dir(kwargs["window_id"], kwargs["arm"])
        profile.mkdir(parents=True, exist_ok=True)
        (profile / "config.json").write_text("{}", encoding="utf-8")
        return {
            "config_file_sha256": "c" * 64,
            "code_sha256": "d" * 64,
            "initial_capital": 25_000.0,
        }

    return fake


def test_create_window_builds_arms_with_overrides_and_fill_models(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    calls: list[dict] = []
    monkeypatch.setattr(init_window, "init_arm", _fake_init_arm(calls))

    window = init_window.create_window(
        window_id=WINDOW,
        kind="forward",
        arms=["control", "treatment"],
        base_config="base.json",
        note="nota",
        arm_fill_models={"control": "next_open"},
        arm_overrides={"treatment": {"strategy": {"tp_rr": 2.0}}},
    )
    assert window["schema"] == init_window.WINDOW_SCHEMA
    assert window["kind"] == "forward"
    assert window["fill_models"] == {"control": "next_open"}
    assert set(window["arms"]) == {"control", "treatment"}
    assert window["arms"]["control"]["fill_model"] == "next_open"
    assert window["arms"]["treatment"]["fill_model"] is None
    assert (tmp_path / WINDOW / "window.json").exists()
    assert (tmp_path / WINDOW / "arms" / "control" / "signals.jsonl").exists()

    by_arm = {call["arm"]: call for call in calls}
    assert by_arm["control"]["overrides"]["execution"] == {"fill_model": "next_open"}
    assert by_arm["control"]["overrides"]["feed"]["forward_window"] is True
    assert by_arm["treatment"]["overrides"]["strategy"] == {"tp_rr": 2.0}
    assert by_arm["treatment"]["overrides"]["feed"]["forward_window"] is True

    harness_calls: list[dict] = []
    monkeypatch.setattr(init_window, "init_arm", _fake_init_arm(harness_calls))
    init_window.create_window(
        window_id="TEST-HARNESS",
        kind="harness",
        arms=["control"],
        base_config="base.json",
    )
    assert harness_calls[0]["overrides"]["feed"]["forward_window"] is False


def test_create_window_validates_arms_fills_and_overrides(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    monkeypatch.setattr(init_window, "init_arm", _fake_init_arm([]))

    with pytest.raises(ValueError, match="brazos no soportados"):
        init_window.create_window(
            window_id="W1", kind="harness", arms=["nope"], base_config="base.json"
        )
    with pytest.raises(ValueError, match="brazos repetidos"):
        init_window.create_window(
            window_id="W2", kind="harness", arms=["control", "control"], base_config="base.json"
        )
    with pytest.raises(ValueError, match="fill para un brazo no incluido"):
        init_window.create_window(
            window_id="W3",
            kind="harness",
            arms=["control"],
            base_config="base.json",
            arm_fill_models={"treatment": "next_open"},
        )
    with pytest.raises(ValueError, match="fill_model inválido"):
        init_window.create_window(
            window_id="W4",
            kind="harness",
            arms=["control"],
            base_config="base.json",
            arm_fill_models={"control": "otro"},
        )
    with pytest.raises(ValueError, match="override para un brazo no incluido"):
        init_window.create_window(
            window_id="W5",
            kind="harness",
            arms=["control"],
            base_config="base.json",
            arm_overrides={"treatment": {"strategy": {}}},
        )

    (tmp_path / "EXISTE").mkdir()
    with pytest.raises(FileExistsError, match="ya existe"):
        init_window.create_window(
            window_id="EXISTE", kind="harness", arms=["control"], base_config="base.json"
        )


def test_init_window_parsers_and_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert init_window.parse_arm_overrides("") == {}
    assert init_window.parse_arm_overrides('{"Retr33": {"strategy": {"tp_rr": 2}}}') == {
        "retr33": {"strategy": {"tp_rr": 2}}
    }
    with pytest.raises(ValueError, match="no es JSON"):
        init_window.parse_arm_overrides("{bad")
    with pytest.raises(ValueError, match="objeto JSON"):
        init_window.parse_arm_overrides("[]")
    with pytest.raises(ValueError, match="mapear brazo"):
        init_window.parse_arm_overrides('{"retr33": 1}')

    assert init_window._parse_pairs("a=1, b=2", "--x") == {"a": "1", "b": "2"}
    with pytest.raises(ValueError, match="brazo=valor"):
        init_window._parse_pairs("sin-igual", "--x")
    with pytest.raises(ValueError, match="brazo=valor"):
        init_window._parse_pairs("=1", "--x")

    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    monkeypatch.setattr(init_window, "init_arm", _fake_init_arm([]))
    assert init_window.main(["--window-id", "CLI-OK", "--arms", "control"]) == 0
    assert "CLI-OK" in capsys.readouterr().out

    def _fail(**kwargs):
        raise ValueError("fallo de prueba")

    monkeypatch.setattr(init_window, "create_window", _fail)
    assert init_window.main(["--window-id", "CLI-FAIL", "--arms", "control"]) == 2
    assert "FORWARD_INIT_FAIL" in capsys.readouterr().err


# --------------------------------------------------------------------- runner
def test_runner_feed_paths_and_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    aggregate = tmp_path / WINDOW / "capture" / "bars_forward.csv"
    assert runner.default_feed_path(WINDOW, None) == aggregate
    assert runner.default_feed_path(WINDOW, "2026-12-01") == aggregate

    session_feed = tmp_path / WINDOW / "capture" / "sessions" / "2026-12-01" / "bars.csv"
    session_feed.parent.mkdir(parents=True)
    session_feed.write_text("", encoding="utf-8")
    assert runner.default_feed_path(WINDOW, "2026-12-01") == session_feed

    settings = Settings()
    prepared = runner.prepare_settings(settings, feed_path=session_feed, session_date="2026-12-01")
    assert prepared.feed.provider == "csv"
    assert prepared.feed.csv_path == str(session_feed)
    assert prepared.feed.forward_window is True
    assert prepared.feed.loop_sessions is False
    assert prepared.feed.start_date == "2026-12-01"


class _FakeEngine:
    def __init__(self, *, start_result=None, start_error=None, status="stopped", task_done=True):
        self.start_result = start_result
        self.start_error = start_error
        self.status = status
        self.feed_error = None
        self._task = SimpleNamespace(done=lambda: task_done) if task_done is not None else None
        self.stopped = 0
        self.stop_error = None

    async def start(self, compare_dataset=True):
        if self.start_error is not None:
            raise self.start_error
        return self.start_result

    async def stop(self):
        self.stopped += 1
        if self.stop_error is not None:
            raise self.stop_error


def test_run_engine_handles_start_errors_refusals_and_timeouts() -> None:
    engine = _FakeEngine(start_error=RuntimeError("boom"))
    result = asyncio.run(runner.run_engine(engine))
    assert result == {"ok": False, "status": "start_error", "message": "boom"}
    assert engine.stopped == 1

    engine = _FakeEngine(start_result=(False, "sin dataset"))
    result = asyncio.run(runner.run_engine(engine))
    assert result == {"ok": False, "status": "start_refused", "message": "sin dataset"}
    assert engine.stopped == 1

    engine = _FakeEngine(start_result=(True, "listo"), status="stopped")
    result = asyncio.run(runner.run_engine(engine))
    assert result == {"ok": True, "status": "stopped", "message": "listo"}
    assert engine.stopped == 1

    engine = _FakeEngine(start_result=(True, "listo"), status="running", task_done=None)
    result = asyncio.run(runner.run_engine(engine, timeout=0.01))
    assert result["ok"] is False
    assert result["status"] == "timeout"
    assert "0.01s" in result["message"]
    assert engine.stopped == 1

    engine = _FakeEngine(start_result=(True, "listo"), status="running", task_done=True)
    result = asyncio.run(runner.run_engine(engine))
    assert result["ok"] is True
    assert engine.stopped == 1


def test_run_one_shot_reports_integrity_and_feed_failures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    for key in ("YED_PROFILE_DIR", "YED_CONFIG_PATH", "YED_DB_PATH", "YED_OPEN"):
        monkeypatch.setenv(key, "")

    monkeypatch.setattr(runner, "read_snapshot", lambda profile: {})
    monkeypatch.setattr(
        runner,
        "load_strict",
        lambda profile, snapshot: (_ for _ in ()).throw(
            ForwardIntegrityError(["config_file_sha256 distinto"])
        ),
    )
    assert runner.run_one_shot(window_id=WINDOW, arm=ARM) == 3
    assert "FORWARD_INTEGRITY_FAIL" in capsys.readouterr().err
    events = [record["event"] for record in read_records(paths.ledger_path(WINDOW, ARM))]
    assert events == ["INTEGRITY_FAIL"]

    monkeypatch.setattr(
        runner,
        "read_snapshot",
        lambda profile: (_ for _ in ()).throw(FileNotFoundError("sin snapshot")),
    )
    assert runner.run_one_shot(window_id=WINDOW, arm=ARM) == 3
    assert "FORWARD_RUNNER_FAIL" in capsys.readouterr().err

    monkeypatch.setattr(runner, "read_snapshot", lambda profile: {})
    monkeypatch.setattr(runner, "load_strict", lambda profile, snapshot: Settings())
    assert runner.run_one_shot(window_id=WINDOW, arm=ARM) == 4
    assert "feed ausente" in capsys.readouterr().err


def test_run_one_shot_runs_the_engine_and_closes_the_store(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    for key in ("YED_PROFILE_DIR", "YED_CONFIG_PATH", "YED_DB_PATH", "YED_OPEN"):
        monkeypatch.setenv(key, "")
    feed = tmp_path / "feed.csv"
    feed.write_text("", encoding="utf-8")

    monkeypatch.setattr(runner, "read_snapshot", lambda profile: {})
    monkeypatch.setattr(runner, "load_strict", lambda profile, snapshot: Settings())

    stores: list = []

    class FakeStore:
        def __init__(self, path):
            self.path = Path(path)
            self.closed = False
            stores.append(self)

        def close(self):
            self.closed = True

    engines: list = []

    class FakeEngine:
        def __init__(self, store, settings):
            self.store = store
            self.settings = settings
            self.feed_error = None
            self.status = "stopped"
            engines.append(self)

        async def start(self, compare_dataset=True):
            return True, "ok"

        async def stop(self):
            return None

    import server.db
    import server.engine

    monkeypatch.setattr(server.db, "Store", FakeStore)
    monkeypatch.setattr(server.engine, "TradingEngine", FakeEngine)

    assert runner.run_one_shot(window_id=WINDOW, arm=ARM, feed_path=feed) == 0
    assert stores[0].closed is True
    assert "terminado" in capsys.readouterr().out
    events = [record["event"] for record in read_records(paths.ledger_path(WINDOW, ARM))]
    assert events == ["RUNNER_START", "RUNNER_FINISHED"]

    class BrokenFeedEngine(FakeEngine):
        def __init__(self, store, settings):
            super().__init__(store, settings)
            self.feed_error = "CSV inválido"

    monkeypatch.setattr(server.engine, "TradingEngine", BrokenFeedEngine)
    assert runner.run_one_shot(window_id=WINDOW, arm=ARM, feed_path=feed) == 4
    assert "CSV inválido" in capsys.readouterr().err


def test_runner_cli_parses_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict] = []

    def fake_run_one_shot(**kwargs):
        calls.append(kwargs)
        return 0

    monkeypatch.setattr(runner, "run_one_shot", fake_run_one_shot)
    assert runner.main(["--window-id", WINDOW, "--arm", ARM, "--timeout", "0"]) == 0
    assert calls[-1]["timeout"] is None
    assert runner.main(["--window-id", WINDOW, "--arm", ARM, "--timeout", "5"]) == 0
    assert calls[-1]["timeout"] == 5.0


# ------------------------------------------------------------------ supervisor
class _FakeProcess:
    def __init__(self, codes, on_poll=None):
        self.codes = list(codes)
        self.on_poll = on_poll
        self.pid = 4242
        self.returncode = None
        self.terminated = False
        self.killed = False

    def poll(self):
        if self.on_poll is not None:
            self.on_poll(self)
        if self.terminated:
            self.returncode = -15
            return self.returncode
        if self.codes:
            code = self.codes.pop(0)
            if code is not None:
                self.returncode = code
            return code
        return self.returncode

    def terminate(self):
        self.terminated = True

    def wait(self, timeout=None):
        return self.returncode

    def kill(self):
        self.killed = True


def _patch_supervisor(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    sequences: list[list[int | None]],
    on_poll=None,
) -> list[_FakeProcess]:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    monkeypatch.setattr(supervisor.signal, "signal", lambda *args: None)
    monkeypatch.setattr(supervisor.time, "sleep", lambda *args: None)
    processes: list[_FakeProcess] = []

    def fake_popen(*args, **kwargs):
        process = _FakeProcess(sequences[len(processes)], on_poll=on_poll)
        processes.append(process)
        return process

    monkeypatch.setattr(supervisor.subprocess, "Popen", fake_popen)
    return processes


def test_supervisor_stops_cleanly_without_restarting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    processes = _patch_supervisor(monkeypatch, tmp_path, [[None, 0]])
    assert supervisor.run_supervisor(window_id=WINDOW, arm=ARM, port=8775, restart_delay=0) == 0
    assert len(processes) == 1
    records = read_records(paths.supervisor_ledger_path(WINDOW, ARM))
    assert [record["event"] for record in records] == [
        "SUPERVISOR_START",
        "ARM_SPAWN",
        "ARM_EXIT",
        "SUPERVISOR_STOP",
    ]
    assert records[-1]["detail"]["reason"] == "clean_exit"
    heartbeat = json.loads(paths.heartbeat_path(WINDOW, ARM).read_text(encoding="utf-8"))
    assert heartbeat["status"] == "stopped"
    log = paths.arm_dir(WINDOW, ARM) / "logs" / f"arm-{ARM}.log"
    assert "supervisor spawn 8775" in log.read_text(encoding="utf-8")


def test_supervisor_restarts_after_crash_and_gives_up_at_the_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    processes = _patch_supervisor(monkeypatch, tmp_path, [[None, 1], [None, 0]])
    assert supervisor.run_supervisor(window_id=WINDOW, arm=ARM, port=8775, restart_delay=0) == 0
    assert len(processes) == 2
    events = [record["event"] for record in read_records(paths.supervisor_ledger_path(WINDOW, ARM))]
    assert events.count("ARM_SPAWN") == 2
    assert "ARM_RESTART" in events
    assert events[-1] == "SUPERVISOR_STOP"

    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "giveup")
    processes = _patch_supervisor(monkeypatch, tmp_path / "giveup", [[None, 1], [None, 1]])
    assert (
        supervisor.run_supervisor(
            window_id=WINDOW, arm=ARM, port=8775, max_restarts=1, restart_delay=0
        )
        == 4
    )
    assert len(processes) == 2
    events = [
        record["event"]
        for record in read_records(paths.supervisor_ledger_path(WINDOW, ARM))
    ]
    assert "SUPERVISOR_GAVE_UP" in events


def test_supervisor_terminates_the_arm_on_signal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    handlers: dict[int, object] = {}

    def capture_signal(signum, handler):
        handlers[signum] = handler

    monkeypatch.setattr(supervisor.signal, "signal", capture_signal)
    monkeypatch.setattr(supervisor.time, "sleep", lambda *args: None)
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    processes: list[_FakeProcess] = []

    def on_poll(process):
        handler = handlers.get(supervisor.signal.SIGTERM)
        if handler is not None:
            handler(supervisor.signal.SIGTERM, None)

    def fake_popen(*args, **kwargs):
        process = _FakeProcess([None], on_poll=on_poll)
        processes.append(process)
        return process

    monkeypatch.setattr(supervisor.subprocess, "Popen", fake_popen)
    assert supervisor.run_supervisor(window_id=WINDOW, arm=ARM, port=8775, restart_delay=0) == 0
    assert processes[0].terminated is True
    records = read_records(paths.supervisor_ledger_path(WINDOW, ARM))
    assert records[-1]["event"] == "SUPERVISOR_STOP"
    assert records[-1]["detail"]["reason"] == "signal"


def test_supervisor_heartbeat_is_atomic_and_cli_uses_arm_port(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    heartbeat = tmp_path / "heartbeat.json"
    supervisor._write_heartbeat(heartbeat, {"status": "running", "pid": 1})
    assert json.loads(heartbeat.read_text(encoding="utf-8")) == {"status": "running", "pid": 1}
    assert list(tmp_path.glob(".hb-*.tmp")) == []

    calls: list[dict] = []

    def fake_run(**kwargs):
        calls.append(kwargs)
        return 0

    monkeypatch.setattr(supervisor, "run_supervisor", fake_run)
    assert supervisor.main(["--window-id", WINDOW, "--arm", "control"]) == 0
    assert calls[-1]["port"] == paths.ARM_PORTS["control"]
    assert supervisor.main(["--window-id", WINDOW, "--arm", "control", "--port", "9999"]) == 0
    assert calls[-1]["port"] == 9999


# ------------------------------------------------------------------------- app
class _FakeStore:
    def __init__(self):
        self.path = Path("fake.db")
        self.closed = False

    def close(self):
        self.closed = True


class _FakeTradingEngine:
    def __init__(self, store, settings):
        self.store = store
        self.settings = settings
        self.status = "stopped"
        self.feed_error = None
        self.stopped = False

    async def stop(self):
        self.stopped = True


def _patch_app(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    profile = paths.profile_dir(WINDOW, ARM)
    profile.mkdir(parents=True, exist_ok=True)
    (profile / "config.json").write_text('{"mode": "paper"}', encoding="utf-8")
    monkeypatch.setattr(app_module, "load_strict", lambda profile, snapshot: Settings())
    import server.db
    import server.engine

    monkeypatch.setattr(server.db, "Store", _FakeStore)
    monkeypatch.setattr(server.engine, "TradingEngine", _FakeTradingEngine)


def test_forward_app_state_stop_and_mutation_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_app(monkeypatch, tmp_path)
    sessions = paths.arm_dir(WINDOW, ARM) / "sessions"
    sessions.mkdir(parents=True)
    (sessions / "2026-12-01.json").write_text(
        json.dumps({"session": "2026-12-01", "valid": True}), encoding="utf-8"
    )
    (sessions / "2026-12-02.json").write_text(
        json.dumps({"session": "2026-12-02", "valid": False}), encoding="utf-8"
    )
    (sessions / "2026-12-03.json").write_text("{bad", encoding="utf-8")

    ledger = Ledger(paths.ledger_path(WINDOW, ARM), WINDOW, ARM)
    app = app_module.build_app(
        window_id=WINDOW,
        arm=ARM,
        port=8775,
        settings=Settings(),
        snapshot={"code_sha256": "a" * 64},
        ledger=ledger,
    )
    app.state.uvicorn_server = SimpleNamespace(should_exit=False)

    with TestClient(app) as client:
        state = client.get("/api/forward/state")
        assert state.status_code == 200
        body = state.json()
        assert body["window_id"] == WINDOW
        assert body["arm"] == ARM
        assert body["status"] == "INICIADA"
        assert body["chain_ok"] is True
        assert body["events"] == 1
        assert body["sessions"] == {
            "sealed": 3,
            "valid": 1,
            "last_session": "2026-12-02",
            "last_valid": False,
        }

        stopped = client.post("/api/forward/stop")
        assert stopped.status_code == 200
        assert stopped.json() == {"ok": True, "stopped": True, "window_status": "DETENIDA"}
        assert app.state.uvicorn_server.should_exit is True

        blocked = client.post("/api/engine/start")
        assert blocked.status_code == 403
        assert blocked.json()["allowed"] == "/api/forward/stop"
        assert blocked.json()["logged"] is True
        assert blocked.json()["window_status"] == "NO_VALIDA"
        assert client.put("/api/forward/stop").status_code == 403
        assert client.get("/api/forward/state").json()["status"] == "NO_VALIDA"

    events = [record["event"] for record in read_records(ledger.path)]
    assert events == ["ARM_LISTENING", "STOPPED", "VIOLATION", "VIOLATION"]


def test_forward_app_watchdog_stops_when_the_supervisor_heartbeat_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_app(monkeypatch, tmp_path)
    monkeypatch.setenv("YED_FORWARD_SUPERVISED", "1")
    real_asyncio = asyncio
    fake_asyncio = SimpleNamespace(
        sleep=lambda _seconds: real_asyncio.sleep(0),
        create_task=real_asyncio.create_task,
    )
    monkeypatch.setattr(app_module, "asyncio", fake_asyncio)

    ledger = Ledger(paths.ledger_path(WINDOW, ARM), WINDOW, ARM)
    app = app_module.build_app(
        window_id=WINDOW,
        arm=ARM,
        port=8775,
        settings=Settings(),
        snapshot={"code_sha256": "a" * 64},
        ledger=ledger,
    )
    app.state.uvicorn_server = SimpleNamespace(should_exit=False)
    with TestClient(app) as client:
        deadline = time.time() + 2.0
        while time.time() < deadline:
            events = [record["event"] for record in read_records(ledger.path)]
            if "SUPERVISOR_LOST" in events:
                break
            time.sleep(0.02)
        assert client.get("/api/forward/state").status_code == 200
    events = [record["event"] for record in read_records(ledger.path)]
    assert "SUPERVISOR_LOST" in events
    assert app.state.uvicorn_server.should_exit is True


def test_forward_app_refuses_to_build_on_integrity_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    monkeypatch.setattr(
        app_module,
        "load_strict",
        lambda profile, snapshot: (_ for _ in ()).throw(
            ForwardIntegrityError(["config_file_sha256 distinto"])
        ),
    )
    ledger = Ledger(paths.ledger_path(WINDOW, ARM), WINDOW, ARM)
    with pytest.raises(ForwardIntegrityError):
        app_module.build_app(
            window_id=WINDOW,
            arm=ARM,
            port=8775,
            settings=Settings(),
            snapshot={},
            ledger=ledger,
        )


# --------------------------------------------------------------------- autorun
def test_autorun_parse_ports_and_clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    assert autorun.parse_ports("8775,8776") == {"control": 8775, "treatment": 8776}
    assert autorun.parse_ports("8781,8782,8777") == {
        "retr33": 8781,
        "retr34": 8782,
        "retr30": 8777,
    }
    with pytest.raises(ValueError, match="2 valores"):
        autorun.parse_ports("8775")
    with pytest.raises(ValueError, match="puerto de retr33 es fijo"):
        autorun.parse_ports("8775,8776,8777")
    with pytest.raises(ValueError, match="debe tener 1 valores"):
        autorun.parse_ports("8775,8776", arms=("control",))
    with pytest.raises(ValueError, match="brazo inválido"):
        autorun.parse_ports("8775", arms=("nope",))

    monkeypatch.setenv("YED_SECRET", "1")
    monkeypatch.setenv("KEEP_ME", "ok")
    env = autorun._clean_env()
    assert "YED_SECRET" not in env
    assert env["KEEP_ME"] == "ok"
    assert env["PYTHONUNBUFFERED"] == "1"


def test_autorun_pid_alive_detects_the_current_process() -> None:
    assert autorun._pid_alive(0) is False
    assert autorun._pid_alive(os.getpid()) is True


def test_autorun_stop_removes_the_stop_file_and_cli_dispatches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    root = paths.window_dir(WINDOW)
    root.mkdir(parents=True)
    autorun.state_path(WINDOW).write_text(
        json.dumps({"autorun_pid": 123, "status": "running"}), encoding="utf-8"
    )
    monkeypatch.setattr(autorun, "_pid_alive", lambda pid: False)
    assert autorun.stop(WINDOW, {}) == 0
    assert not (root / "autorun.stop").exists()

    autorun.state_path(WINDOW).write_text("{bad", encoding="utf-8")
    assert autorun.stop(WINDOW, {}) == 0

    calls: list[tuple] = []
    monkeypatch.setattr(autorun, "stop", lambda window_id, ports: calls.append(("stop", window_id, ports)) or 7)
    assert autorun.main(["--window-id", WINDOW, "--stop"]) == 7
    assert calls[-1][1] == WINDOW
    assert calls[-1][2] == {"control": 8775, "treatment": 8776}

    monkeypatch.setattr(
        autorun, "run", lambda window_id, ports, panel, max_restarts: calls.append(("run", window_id, panel, max_restarts)) or 0
    )
    assert autorun.main(["--window-id", WINDOW, "--panel", "--max-restarts", "2"]) == 0
    assert calls[-1] == ("run", WINDOW, True, 2)


# ----------------------------------------------------------------------- panel
def test_panel_survives_sessions_with_null_sections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    root = tmp_path / WINDOW
    (root / "arms" / ARM / "profile").mkdir(parents=True)
    config_raw = b'{"mode": "paper"}\n'
    (root / "arms" / ARM / "profile" / "config.json").write_bytes(config_raw)
    snapshot = {
        "schema": SNAPSHOT_SCHEMA,
        "window_id": WINDOW,
        "arm": ARM,
        "kind": "harness",
        "config_file_sha256": hashlib.sha256(config_raw).hexdigest(),
        "code_sha256": "a" * 64,
        "initial_capital": 25_000.0,
    }
    (root / "arms" / ARM / "profile" / "snapshot.json").write_text(
        json.dumps(snapshot), encoding="utf-8"
    )
    (root / "window.json").write_text(
        json.dumps(
            {
                "window_id": WINDOW,
                "kind": "harness",
                "start_date": "2026-12-01",
                "arms": {ARM: {"port": 8775}},
            }
        ),
        encoding="utf-8",
    )
    Ledger(paths.ledger_path(WINDOW, ARM), WINDOW, ARM).append("ARM_STARTED", {})

    sessions = root / "arms" / ARM / "sessions"
    sessions.mkdir(parents=True)
    record = {
        "schema": "forward-session-v1",
        "window_id": WINDOW,
        "arm": ARM,
        "session": "2026-12-01",
        "valid": True,
        "prev_session_sha256": GENESIS,
        "artifacts": None,
        "trades": None,
        "signals": None,
        "cumulative": None,
    }
    record["session_sha256"] = _session_hash(record)
    (sessions / "2026-12-01.json").write_text(json.dumps(record), encoding="utf-8")

    summary = summarize_window(root)
    arm = summary["arms"][ARM]
    assert summary["status"] == "NO_VALIDA"
    assert arm["hash_ok"] is False
    assert arm["trades_total"] == 0
    assert arm["signals_total"] == 0
    assert arm["equity"] == 25_000.0
    assert arm["max_drawdown"] == 0.0
    assert any("trades.jsonl: ausente" in problem for problem in arm["hash_problems"])
