"""Edge cases for forward autorun and arm startup."""

from __future__ import annotations

import hashlib
import json

import pytest

from server.config import Settings
from server.experiments import config_sha256
from server.forward import app as app_module, arm, autorun, identity, paths
from server.forward.identity import SNAPSHOT_SCHEMA
from server.forward.ledger import read_records

WINDOW = "TEST-AUTORUN"
ARM = "control"
FIXED_CODE = {
    "sha256": "a" * 64,
    "algorithm": "sha256-tree-v1",
    "roots": ["server", "tests"],
    "files": 1,
}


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


class _FakeResponse:
    def read(self) -> bytes:
        return b"{}"

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _patch_run(monkeypatch, tmp_path, sequences, *, on_poll=None):
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    monkeypatch.setattr(autorun.signal, "signal", lambda *args: None)
    processes: list[_FakeProcess] = []
    commands: list[list[str]] = []

    def fake_popen(command, **kwargs):
        commands.append(list(command))
        process = _FakeProcess(sequences[len(processes)], on_poll=on_poll)
        processes.append(process)
        return process

    monkeypatch.setattr(autorun.subprocess, "Popen", fake_popen)
    return processes, commands


def test_write_state_cleans_temp_file_on_replace_error(tmp_path, monkeypatch) -> None:
    def fail_replace(src, dst):
        raise OSError("replace failed")

    monkeypatch.setattr(autorun.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        autorun._write_state(tmp_path / "state.json", {"a": 1})
    assert list(tmp_path.glob(".autorun-*.tmp")) == []


def test_run_spawns_arms_and_panel_and_stops_with_stop_file(tmp_path, monkeypatch) -> None:
    processes, commands = _patch_run(monkeypatch, tmp_path, [[0], [0], [0]])
    root = paths.window_dir(WINDOW)
    stop_file = root / "autorun.stop"
    sleep_calls = {"count": 0}

    def fake_sleep(seconds):
        sleep_calls["count"] += 1
        if sleep_calls["count"] == 1:
            stop_file.write_text("stop\n", encoding="utf-8")

    monkeypatch.setattr(autorun.time, "sleep", fake_sleep)
    posted: list[str] = []

    def fake_urlopen(request, timeout=3):
        posted.append(request.full_url)
        return _FakeResponse()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    assert autorun.run(WINDOW, {"control": 8775, "treatment": 8776}, True, max_restarts=1) == 0

    assert len(commands) == 3
    assert any("server.forward.supervisor" in " ".join(command) for command in commands)
    assert any("server.forward.panel" in " ".join(command) for command in commands)
    assert len(processes) == 3
    events = [record["event"] for record in read_records(root / "autorun.jsonl")]
    assert events.count("PROCESS_SPAWN") == 3
    assert events.count("PROCESS_EXIT") == 3
    assert events[-1] == "AUTORUN_STOP"
    assert not stop_file.exists()
    state = json.loads(autorun.state_path(WINDOW).read_text(encoding="utf-8"))
    assert state["status"] == "stopped"
    assert state["processes"] == {}
    assert posted == [
        "http://127.0.0.1:8775/api/forward/stop",
        "http://127.0.0.1:8776/api/forward/stop",
    ]


def test_run_restarts_crashed_child_and_gives_up_at_limit(tmp_path, monkeypatch) -> None:
    clock = {"now": 1000.0}

    def fake_time():
        return clock["now"]

    def fake_sleep(seconds):
        clock["now"] += max(float(seconds), 1.0)

    monkeypatch.setattr(autorun.time, "time", fake_time)
    monkeypatch.setattr(autorun.time, "sleep", fake_sleep)
    monkeypatch.setattr("urllib.request.urlopen", lambda request, timeout=3: _FakeResponse())

    processes, commands = _patch_run(monkeypatch, tmp_path, [[1], [0]])
    root = paths.window_dir(WINDOW)
    stop_file = root / "autorun.stop"

    def on_poll(process):
        if len(processes) == 2 and process is processes[1]:
            stop_file.write_text("stop\n", encoding="utf-8")

    original_popen = autorun.subprocess.Popen

    def fake_popen(command, **kwargs):
        process = original_popen(command, **kwargs)
        if len(processes) == 2:
            process.on_poll = on_poll
        return process

    monkeypatch.setattr(autorun.subprocess, "Popen", fake_popen)

    assert autorun.run(WINDOW, {"control": 8775}, False, max_restarts=1) == 0
    assert len(commands) == 2
    events = [record["event"] for record in read_records(root / "autorun.jsonl")]
    assert "PROCESS_RESTART" in events
    assert "AUTORUN_GAVE_UP" not in events

    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "giveup")
    clock["now"] = 2000.0
    processes, commands = _patch_run(monkeypatch, tmp_path / "giveup", [[1], [1]])
    root = paths.window_dir(WINDOW)
    stop_file = root / "autorun.stop"

    def fake_sleep_giveup(seconds):
        clock["now"] += max(float(seconds), 1.0)
        stop_file.write_text("stop\n", encoding="utf-8")

    monkeypatch.setattr(autorun.time, "sleep", fake_sleep_giveup)
    monkeypatch.setattr("urllib.request.urlopen", lambda request, timeout=3: _FakeResponse())

    assert autorun.run(WINDOW, {"control": 8775}, False, max_restarts=0) == 0
    events = [record["event"] for record in read_records(root / "autorun.jsonl")]
    assert "AUTORUN_GAVE_UP" in events


def test_run_signal_handler_terminates_children(tmp_path, monkeypatch) -> None:
    handlers: dict[int, object] = {}

    def capture_signal(signum, handler):
        handlers[signum] = handler

    monkeypatch.setattr(autorun.signal, "signal", capture_signal)
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    monkeypatch.setattr(autorun.time, "sleep", lambda *args: None)
    monkeypatch.setattr("urllib.request.urlopen", lambda request, timeout=3: _FakeResponse())

    def on_poll(process):
        handler = handlers.get(autorun.signal.SIGTERM)
        if handler is not None:
            handler(autorun.signal.SIGTERM, None)

    processes: list[_FakeProcess] = []

    def fake_popen(command, **kwargs):
        process = _FakeProcess([None], on_poll=on_poll)
        processes.append(process)
        return process

    monkeypatch.setattr(autorun.subprocess, "Popen", fake_popen)

    assert autorun.run(WINDOW, {"control": 8775}, False, max_restarts=1) == 0
    assert processes[0].terminated is True
    events = [record["event"] for record in read_records(paths.window_dir(WINDOW) / "autorun.jsonl")]
    assert events[-1] == "AUTORUN_STOP"
    records = read_records(paths.window_dir(WINDOW) / "autorun.jsonl")
    assert records[-1]["detail"]["reason"] == "signal"


def test_pid_alive_posix_branches_and_tasklist_failure(monkeypatch) -> None:
    monkeypatch.setattr(autorun.os, "name", "posix")

    def missing(pid, sig):
        raise ProcessLookupError

    monkeypatch.setattr(autorun.os, "kill", missing)
    assert autorun._pid_alive(123) is False

    def denied(pid, sig):
        raise PermissionError

    monkeypatch.setattr(autorun.os, "kill", denied)
    assert autorun._pid_alive(123) is True

    monkeypatch.setattr(autorun.os, "kill", lambda pid, sig: None)
    assert autorun._pid_alive(123) is True

    monkeypatch.setattr(autorun.os, "name", "nt")

    def boom(*args, **kwargs):
        raise OSError("tasklist missing")

    monkeypatch.setattr(autorun.subprocess, "run", boom)
    assert autorun._pid_alive(123) is False


def test_stop_posts_to_ports_and_removes_stop_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    root = paths.window_dir(WINDOW)
    root.mkdir(parents=True)
    autorun.state_path(WINDOW).write_text(
        json.dumps({"autorun_pid": 0, "status": "stopped"}), encoding="utf-8"
    )
    posted: list[str] = []

    def fake_urlopen(request, timeout=3):
        posted.append(request.full_url)
        return _FakeResponse()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    assert autorun.stop(WINDOW, {"control": 8775, "treatment": 8776}) == 0
    assert posted == [
        "http://127.0.0.1:8775/api/forward/stop",
        "http://127.0.0.1:8776/api/forward/stop",
    ]
    assert not (root / "autorun.stop").exists()


def test_arm_main_success_path(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path)
    monkeypatch.setattr(identity, "code_identity", lambda: dict(FIXED_CODE))
    for key in ("YED_PROFILE_DIR", "YED_CONFIG_PATH", "YED_DB_PATH", "YED_OPEN"):
        monkeypatch.setenv(key, "")

    profile = paths.profile_dir(WINDOW, ARM)
    profile.mkdir(parents=True)
    payload = {"mode": "paper", "live": {"live_enabled": False}}
    raw = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
    (profile / "config.json").write_bytes(raw)
    snapshot = {
        "schema": SNAPSHOT_SCHEMA,
        "window_id": WINDOW,
        "arm": ARM,
        "kind": "harness",
        "config_path": "config.json",
        "config_file_sha256": hashlib.sha256(raw).hexdigest(),
        "config_sha256": config_sha256(Settings.model_validate(payload)),
        "code_sha256": FIXED_CODE["sha256"],
        "code_files": FIXED_CODE["files"],
    }
    (profile / "snapshot.json").write_text(json.dumps(snapshot), encoding="utf-8")

    calls: list[dict] = []

    def fake_serve(**kwargs):
        calls.append(kwargs)

    monkeypatch.setattr(app_module, "serve", fake_serve)

    assert arm.main(["--window-id", WINDOW, "--arm", ARM]) == 0
    assert len(calls) == 1
    assert calls[0]["window_id"] == WINDOW
    assert calls[0]["arm"] == ARM
    assert calls[0]["port"] == paths.ARM_PORTS[ARM]
    assert calls[0]["settings"].mode == "paper"
    assert "forward arm" in capsys.readouterr().out
    events = [record["event"] for record in read_records(paths.ledger_path(WINDOW, ARM))]
    assert events == ["ARM_STARTED", "ARM_EXITED"]
    import os

    assert os.environ["YED_OPEN"] == "0"
