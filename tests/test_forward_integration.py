"""Integración de la ventana forward de tres brazos y del fetch forward.

Todo se ejecuta sobre una raíz temporal y con dobles locales:

- el runner se prueba por sus tres brazos con ``Store``/``TradingEngine``
  falsos, así que no abre HTTP ni escribe en ninguna DB real;
- el autorun se prueba con ``Popen`` falso y sin red, de modo que solo se
  comprueban los comandos y los puertos del A/B;
- ``databento_fetch --forward`` usa un fixture local con las 39 definiciones
  Z26..Z29, sin credenciales ni peticiones.

Ningún test arranca ni escribe en el 8765, ``profiles/live_8765`` o
``data/config.json``.
"""

from __future__ import annotations

import csv
import hashlib
import itertools
import json
import re
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

import server.db as db_module
import server.engine as engine_module
from server.config import Settings
from server.forward import autorun, identity, init_window, paths
from server.forward.ledger import read_records, verify_chain
from server.forward.runner import run_one_shot
from server.market import databento_fetch
from server.market.contracts import parse_contract
from server.market.csv_data import REQUIRED_SYMBOLS, inspect_csv
from server.market.synthetic import build_session
from server.market.windows import FORWARD_START

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LIVE_8765_CONFIG = PROJECT_ROOT / "profiles" / "live_8765" / "config.json"

FIXED_CODE = {
    "sha256": "a" * 64,
    "algorithm": "sha256-tree-v1",
    "roots": ["server", "tests"],
    "files": 1,
}

RETRACEMENTS = {"retr33": 0.33, "retr34": 0.34, "retr30": 0.30}
HASH_FIELDS = {"sha256", "prev_sha256"}
RESERVED_PORTS = {8765, 8775, 8776}


def _sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mentions_port(value: object, port: int, *, in_port_field: bool = False) -> bool:
    """True if a ledger value names ``port`` outside the hash chain."""
    if isinstance(value, dict):
        return any(
            name not in HASH_FIELDS
            and _mentions_port(
                item,
                port,
                in_port_field=in_port_field or name in {"port", "ports"},
            )
            for name, item in value.items()
        )
    if isinstance(value, list):
        return any(
            _mentions_port(item, port, in_port_field=in_port_field) for item in value
        )
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return in_port_field and value == port
    if isinstance(value, str):
        return re.search(rf"(?<!\d){port}(?!\d)", value) is not None
    return False


def _base_config(path: Path) -> Path:
    payload = Settings().model_dump(mode="json")
    payload["risk"]["max_contracts"] = 8
    payload["risk"]["max_sl_ticks"] = 300
    payload["risk"]["min_stop_or_ratio"] = 0.0
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def _write_session(path: Path, day: date) -> Path:
    data = build_session(day, Settings())
    rows = ["timestamp,symbol,open,high,low,close,volume"]
    for symbol in REQUIRED_SYMBOLS:
        for bar in data[symbol]:
            rows.append(
                f"{bar.ts},{symbol},{bar.open:.4f},{bar.high:.4f},"
                f"{bar.low:.4f},{bar.close:.4f},{bar.volume:.2f}"
            )
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


def _install_fake_engine_stack(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Sustituye DB y motor para que el runner no toque disco ni puertos."""
    stores: list[object] = []
    engines: list[object] = []

    class FakeStore:
        def __init__(self, path: Path) -> None:
            self.path = Path(path)
            self.closed = False
            stores.append(self)

        def close(self) -> None:
            self.closed = True

    class FakeEngine:
        def __init__(self, store: object, settings: object) -> None:
            self.store = store
            self.settings = settings
            self.feed_error = None
            self.status = "stopped"
            self.starts: list[bool] = []
            self.stops = 0
            engines.append(self)

        async def start(self, compare_dataset: bool = True):
            self.starts.append(compare_dataset)
            # El feed sintético termina de inmediato: el runner no debe esperar.
            self.status = "stopped"
            return True, "motor de prueba iniciado"

        async def stop(self):
            self.stops += 1
            self.status = "stopped"
            return True, "motor de prueba detenido"

    monkeypatch.setattr(db_module, "Store", FakeStore)
    monkeypatch.setattr(engine_module, "TradingEngine", FakeEngine)
    return SimpleNamespace(stores=stores, engines=engines)


def test_init_window_three_arms_runs_each_arm_through_runner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """La ventana de tres brazos se ejecuta brazo a brazo, sin HTTP ni 8765."""
    base = _base_config(tmp_path / "base.json")
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "forward")
    monkeypatch.setattr(identity, "code_identity", lambda: dict(FIXED_CODE))
    live_hash = _sha256(LIVE_8765_CONFIG)

    window = init_window.create_window(
        window_id="IT-THREE-ARMS",
        kind="forward",
        arms=list(paths.AB_ARMS),
        base_config=str(base),
        preserve_risk=True,
        arm_fill_models={arm: "next_open" for arm in paths.AB_ARMS},
        arm_overrides={
            arm: {"strategy": {"or_retracement_pct": RETRACEMENTS[arm]}}
            for arm in paths.AB_ARMS
        },
    )
    assert set(window["arms"]) == set(paths.AB_ARMS)
    assert {arm: window["arms"][arm]["port"] for arm in paths.AB_ARMS} == {
        arm: paths.ARM_PORTS[arm] for arm in paths.AB_ARMS
    }
    assert 8765 not in {window["arms"][arm]["port"] for arm in paths.AB_ARMS}

    feed = _write_session(tmp_path / "bars_forward.csv", FORWARD_START)
    # run_one_shot fija estas variables; monkeypatch restaura las originales.
    for name in ("YED_PROFILE_DIR", "YED_CONFIG_PATH", "YED_DB_PATH", "YED_OPEN"):
        monkeypatch.setenv(name, "restaurar")

    stack = _install_fake_engine_stack(monkeypatch)

    for arm in paths.AB_ARMS:
        assert (
            run_one_shot(
                window_id="IT-THREE-ARMS",
                arm=arm,
                session_date=FORWARD_START.isoformat(),
                feed_path=feed,
                timeout=5,
            )
            == 0
        )

    root = tmp_path / "forward" / "IT-THREE-ARMS"
    for arm in paths.AB_ARMS:
        profile = root / "arms" / arm / "profile"
        payload = json.loads((profile / "config.json").read_text(encoding="utf-8"))
        assert payload["strategy"]["or_retracement_pct"] == pytest.approx(
            RETRACEMENTS[arm]
        )
        assert payload["execution"]["fill_model"] == "next_open"
        assert payload["feed"]["forward_window"] is True
        assert payload["feed"]["csv_path"] == window["feed"]
        assert (profile / "snapshot.json").exists()

    assert len(stack.stores) == 3
    assert [store.path for store in stack.stores] == [
        root / "arms" / arm / "profile" / "yedbot.db" for arm in paths.AB_ARMS
    ]
    assert all(store.closed for store in stack.stores)

    assert len(stack.engines) == 3
    for engine in stack.engines:
        assert engine.settings.feed.csv_path == str(feed)
        assert engine.settings.feed.forward_window is True
        assert engine.settings.feed.loop_sessions is False
        assert engine.settings.feed.start_date == FORWARD_START.isoformat()
        assert engine.settings.mode == "paper"
        assert engine.settings.live.live_enabled is False
        assert engine.starts == [False]
        assert engine.stops == 1

    for arm in paths.AB_ARMS:
        records = read_records(root / "arms" / arm / "ledger.jsonl")
        assert verify_chain(records) == []
        assert [record["event"] for record in records] == [
            "RUNNER_START",
            "RUNNER_FINISHED",
        ]
        assert records[0]["detail"]["http"] is False
        assert records[1]["detail"]["http"] is False
        assert not _mentions_port(records, 8765)

    # La raíz real del proyecto no recibe nada: todo vivió en tmp_path.
    assert not (paths.PROJECT_ROOT / "data" / "forward" / "IT-THREE-ARMS").exists()
    assert _sha256(LIVE_8765_CONFIG) == live_hash


def test_autorun_three_arms_spawns_only_ab_ports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El autorun lanza tres supervisores con los puertos fijos del A/B."""
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "forward")

    assert autorun.parse_ports("8781,8782,8777") == {
        "retr33": 8781,
        "retr34": 8782,
        "retr30": 8777,
    }
    with pytest.raises(ValueError):
        autorun.parse_ports("8765,8782,8777")
    with pytest.raises(ValueError):
        autorun.parse_ports("8781,8782")

    commands: list[list[str]] = []
    environments: list[dict[str, str]] = []
    pids = itertools.count(2000)

    class FakeProcess:
        def __init__(self) -> None:
            self.pid = next(pids)
            self.returncode = None

        def poll(self):
            return None

        def terminate(self) -> None:
            self.returncode = 0

        def wait(self, timeout=None) -> int:
            return 0

    def fake_popen(command, **kwargs):
        commands.append(list(command))
        environments.append(dict(kwargs.get("env") or {}))
        return FakeProcess()

    monkeypatch.setattr(autorun.subprocess, "Popen", fake_popen)
    # No cambiar los handlers del proceso de pytest.
    monkeypatch.setattr(autorun.signal, "signal", lambda *args: None)
    monkeypatch.setenv("YED_LEAK", "no-debe-llegar-al-hijo")

    urls: list[str] = []

    def fake_urlopen(request, timeout=None):
        urls.append(request.full_url)
        return SimpleNamespace(read=lambda: b"")

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    window_id = "IT-AUTORUN-3"
    root = paths.window_dir(window_id)

    def fake_sleep(seconds: float) -> None:
        stop = root / "autorun.stop"
        if not stop.exists():
            stop.write_text("stop\n", encoding="utf-8")

    monkeypatch.setattr(autorun.time, "sleep", fake_sleep)

    ports = autorun.parse_ports("8781,8782,8777")
    assert autorun.run(window_id, ports, panel=False, max_restarts=0) == 0

    assert len(commands) == 3
    spawned: dict[str, int] = {}
    for command in commands:
        assert command[:3] == [sys.executable, "-m", "server.forward.supervisor"]
        arm = command[command.index("--arm") + 1]
        spawned[arm] = int(command[command.index("--port") + 1])
    assert spawned == ports
    assert all(
        not any(arg.isdigit() and int(arg) in RESERVED_PORTS for arg in command)
        for command in commands
    )

    for env in environments:
        assert not any(name.startswith("YED_") for name in env)

    assert set(urls) == {
        f"http://127.0.0.1:{port}/api/forward/stop" for port in ports.values()
    }

    state = json.loads((root / "autorun_state.json").read_text(encoding="utf-8"))
    assert state["status"] == "stopped"
    assert state["processes"] == {}
    assert state["ports"] == ports

    records = read_records(root / "autorun.jsonl")
    assert verify_chain(records) == []
    assert [record["event"] for record in records].count("PROCESS_SPAWN") == 3
    assert not _mentions_port(records, 8765)

    assert not (paths.PROJECT_ROOT / "data" / "forward" / window_id).exists()


def _write_forward_fixture(
    path: Path,
    *,
    day: date = FORWARD_START,
    drop: str | None = None,
) -> Path:
    """Fixture local con las 39 definiciones forward y una sesión completa."""
    codes = [code for code in databento_fetch.FORWARD_EXPECTED_CODES if code != drop]
    definitions = []
    for index, code in enumerate(codes):
        spec = parse_contract(code)
        definitions.append(
            {
                "raw_symbol": code,
                "symbol": code,
                "instrument_id": 5000 + index,
                "expiration": spec.expiry.isoformat(),
            }
        )

    bars: list[dict[str, object]] = []
    if drop is None:
        parsed = databento_fetch.parse_definitions(
            definitions, databento_fetch.FORWARD_EXPECTED_CODES
        )
        session = build_session(day, Settings())
        for root in databento_fetch.ROOTS:
            active = databento_fetch.active_definition(parsed, root, day)
            for bar in session[root]:
                bars.append(
                    {
                        "ts_event": bar.ts,
                        "symbol": active.code,
                        "open": bar.open,
                        "high": bar.high,
                        "low": bar.low,
                        "close": bar.close,
                        "volume": bar.volume,
                    }
                )

    payload = {
        "start": day.isoformat(),
        "end": day.isoformat(),
        "definitions": definitions,
        "bars": bars,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_databento_forward_fixture_converts_39_contracts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El CLI --forward exige y convierte las 39 definiciones sin activar nada."""
    monkeypatch.delenv("DATABENTO_API_KEY", raising=False)
    fixture = _write_forward_fixture(tmp_path / "forward_fixture.json")
    out = tmp_path / "bars_forward.csv"
    fills = tmp_path / "bars_forward_fills.csv"
    summary_path = tmp_path / "bars_forward_summary.json"
    config_hash = _sha256(databento_fetch.CONFIG_PATH)

    assert databento_fetch.FORWARD_CONTRACTS == 39
    assert databento_fetch.FORWARD_ROLLS == 36

    assert (
        databento_fetch.main(
            [
                "--forward",
                "--fixture",
                str(fixture),
                "--out",
                str(out),
                "--fills-out",
                str(fills),
                "--summary",
                str(summary_path),
            ]
        )
        == 0
    )

    assert _sha256(databento_fetch.CONFIG_PATH) == config_hash
    assert out.exists()
    assert not out.with_name(out.name + ".tmp").exists()

    report = inspect_csv(
        out,
        REQUIRED_SYMBOLS,
        series_mode="raw",
        exclude_roll_sessions=True,
        allow_forward=True,
    )
    assert report["ok"], report["errors"]
    assert report["session_count"] == 1
    assert report["all_sessions"] == [FORWARD_START.isoformat()]
    assert report["common_bars"] == 420
    assert report["all_common_bars"] == 420

    with out.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 3 * 420
    assert {row["symbol"] for row in rows} == {"MNQ", "NQ", "ES"}
    assert {row["contract"] for row in rows} == {"MNQZ26", "NQZ26", "ESZ26"}
    assert rows[0]["timestamp"] == "2026-12-01T09:00:00-05:00"
    assert rows[-1]["timestamp"] == "2026-12-01T15:59:00-05:00"

    with fills.open(newline="", encoding="utf-8") as handle:
        assert list(csv.DictReader(handle)) == []

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["mode"] == "forward"
    assert summary["expected_contracts"] == 39
    assert summary["expected_sessions"] == 1
    assert summary["session_count"] == 1
    assert summary["first_session"] == FORWARD_START.isoformat()
    assert summary["last_session"] == FORWARD_START.isoformat()
    assert summary["rows"] == 3 * 420
    assert summary["fills"] == 0
    assert summary["fill_share"] == 0.0
    assert len(summary["contracts"]) == 39
    assert {item["code"] for item in summary["contracts"]} == set(
        databento_fetch.FORWARD_EXPECTED_CODES
    )
    assert summary["rolls"] == {"MNQ": [], "NQ": [], "ES": []}
    assert summary["source"] == f"fixture:{fixture}"
    assert summary["out"] == str(out)
    assert summary["fills_out"] == str(fills)

    definitions = databento_fetch.parse_definitions(
        json.loads(fixture.read_text(encoding="utf-8"))["definitions"],
        databento_fetch.FORWARD_EXPECTED_CODES,
    )
    rolls = databento_fetch.roll_dates_for_window(
        definitions,
        databento_fetch.FORWARD_START,
        databento_fetch.FORWARD_END,
    )
    assert {root: len(days) for root, days in rolls.items()} == {
        "MNQ": 12,
        "NQ": 12,
        "ES": 12,
    }
    assert sum(len(days) for days in rolls.values()) == 36


def test_databento_forward_fixture_requires_all_39_definitions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Con 38 definiciones el CLI aborta antes de escribir el CSV."""
    monkeypatch.delenv("DATABENTO_API_KEY", raising=False)
    fixture = _write_forward_fixture(tmp_path / "forward_38.json", drop="ESZ29")
    out = tmp_path / "bars_forward.csv"
    fills = tmp_path / "bars_forward_fills.csv"
    summary_path = tmp_path / "bars_forward_summary.json"

    with pytest.raises(ValueError, match="Faltan definiciones"):
        databento_fetch.main(
            [
                "--forward",
                "--fixture",
                str(fixture),
                "--out",
                str(out),
                "--fills-out",
                str(fills),
                "--summary",
                str(summary_path),
            ]
        )

    assert not out.exists()
    assert not out.with_name(out.name + ".tmp").exists()
    assert not fills.exists()
    assert not summary_path.exists()


def test_port_check_ignores_hashes_and_finds_real_ports() -> None:
    """Un hash con 8765 no es un puerto; un campo de puerto sí."""
    records = [
        {
            "sha256": "a" * 60 + "8765",
            "prev_sha256": "8765" + "b" * 60,
            "ts": "2026-12-23T03:22:26.876543Z",
            "detail": {"http": False, "pid": 8765},
        }
    ]
    assert not _mentions_port(records, 8765)
    assert _mentions_port([{"detail": {"port": 8765}}], 8765)
    assert _mentions_port([{"detail": {"ports": {"retr33": 8765}}}], 8765)
    assert _mentions_port([{"detail": {"url": "http://127.0.0.1:8765/x"}}], 8765)
