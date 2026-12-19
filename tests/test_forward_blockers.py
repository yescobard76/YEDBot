"""Cierre de B1/B3/B5/B7/B10 y capacidad de tres brazos.

Los tests no arrancan el 8765, no abren su DB y no escriben en
``profiles/live_8765``. El forward se prueba con sesiones sintéticas y perfiles
en un directorio temporal.
"""

from __future__ import annotations

import asyncio
import json
from datetime import date
from pathlib import Path

import pytest

import server.engine as engine_module
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.forward import identity, init_window, paths
from server.forward.runner import prepare_settings, run_engine
from server.market import databento_fetch
from server.market.contracts import parse_contract
from server.market.csv_data import REQUIRED_SYMBOLS, CsvDataset
from server.market.feed import CSVFeed
from server.market.synthetic import build_session
from server.market.windows import (
    FORWARD_END,
    FORWARD_START,
    ForwardWindowError,
    guard_forward_day,
    guard_forward_window,
)

FIXED_CODE = {
    "sha256": "a" * 64,
    "algorithm": "sha256-tree-v1",
    "roots": ["server", "tests"],
    "files": 1,
}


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


def _base_config(path: Path) -> Path:
    payload = Settings().model_dump(mode="json")
    payload["risk"]["max_contracts"] = 8
    payload["risk"]["max_sl_ticks"] = 300
    payload["risk"]["min_stop_or_ratio"] = 0.0
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def test_windows_guard_accepts_only_the_forward_sample() -> None:
    assert guard_forward_day(FORWARD_START) == FORWARD_START
    assert guard_forward_day(FORWARD_END) == FORWARD_END
    assert guard_forward_window("2026-12-01", "2026-12-02")[0] == FORWARD_START

    cases = (
        (date(2026, 6, 30), "W1-W6"),
        (date(2026, 7, 1), "holdout sellado"),
        (date(2026, 10, 30), "holdout sellado"),
        (date(2026, 11, 30), "BURN_IN"),
        (date(2024, 1, 2), "EXTERNAL_2024"),
        (date(2026, 11, 2), "fuera de la ventana forward"),
    )
    for day, expected in cases:
        with pytest.raises(ForwardWindowError, match=expected):
            guard_forward_day(day)


def test_forward_loader_accepts_forward_and_rejects_forbidden_samples(
    tmp_path: Path,
) -> None:
    path = tmp_path / "bars_forward.csv"
    _write_session(path, FORWARD_START)
    dataset = CsvDataset.load(path, series_mode="raw", allow_forward=True)
    assert len(dataset) > 0
    assert dataset.manifest["all_sessions"] == [FORWARD_START.isoformat()]

    for day, expected in (
        (date(2026, 6, 30), "W1-W6"),
        (date(2026, 7, 1), "holdout sellado"),
        (date(2026, 11, 30), "BURN_IN"),
        (date(2024, 1, 2), "EXTERNAL_2024"),
    ):
        _write_session(path, day)
        with pytest.raises(ValueError, match=expected):
            CsvDataset.load(
                path,
                series_mode="raw",
                allow_forward=True,
                allow_holdout=True,
            )


def test_csv_feed_passes_the_forward_flag(tmp_path: Path) -> None:
    path = tmp_path / "bars_forward.csv"
    _write_session(path, FORWARD_START)
    settings = Settings()
    settings.feed.provider = "csv"
    settings.feed.csv_path = str(path)
    settings.feed.series_mode = "raw"
    settings.feed.loop_sessions = False
    settings.feed.forward_window = True

    feed = CSVFeed(settings)
    assert feed.kind == "csv"
    assert feed.manifest["all_sessions"] == [FORWARD_START.isoformat()]


def test_init_window_preserves_risk_and_configures_three_arms(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _base_config(tmp_path / "base.json")
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "forward")
    monkeypatch.setattr(identity, "code_identity", lambda: dict(FIXED_CODE))

    window = init_window.create_window(
        window_id="AB-RETR-TEST",
        kind="forward",
        arms=["retr33", "retr34", "retr30"],
        base_config=str(base),
        preserve_risk=True,
        arm_fill_models={
            "retr33": "next_open",
            "retr34": "next_open",
            "retr30": "next_open",
        },
        arm_overrides={
            "retr33": {"strategy": {"or_retracement_pct": 0.33}},
            "retr34": {"strategy": {"or_retracement_pct": 0.34}},
            "retr30": {"strategy": {"or_retracement_pct": 0.30}},
        },
    )

    assert set(window["arms"]) == {"retr33", "retr34", "retr30"}
    assert window["preserve_risk"] is True
    assert window["feed"] == "data/forward/AB-RETR-TEST/capture/bars_forward.csv"

    expected = {"retr33": 0.33, "retr34": 0.34, "retr30": 0.30}
    for arm in expected:
        config_path = tmp_path / "forward" / "AB-RETR-TEST" / "arms" / arm / "profile" / "config.json"
        payload = json.loads(config_path.read_text(encoding="utf-8"))
        assert payload["risk"]["max_contracts"] == 8
        assert payload["risk"]["max_sl_ticks"] == 300
        assert payload["risk"]["min_stop_or_ratio"] == 0.0
        assert payload["execution"]["fill_model"] == "next_open"
        assert payload["strategy"]["or_retracement_pct"] == pytest.approx(expected[arm])
        assert payload["feed"]["csv_path"] == window["feed"]
        assert payload["feed"]["forward_window"] is True


def test_init_window_harness_forces_forward_window_off(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _base_config(tmp_path / "base.json")
    base_payload = json.loads(base.read_text(encoding="utf-8"))
    # La config base puede traer el guard activado; harness no debe heredarlo.
    base_payload["feed"]["forward_window"] = True
    base.write_text(
        json.dumps(base_payload, indent=2) + "\n", encoding="utf-8"
    )
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "forward")
    monkeypatch.setattr(identity, "code_identity", lambda: dict(FIXED_CODE))

    window = init_window.create_window(
        window_id="TEST-HARNESS-FLAG",
        kind="harness",
        arms=["control"],
        base_config=str(base),
        preserve_risk=True,
    )

    assert window["kind"] == "harness"
    config_path = (
        tmp_path / "forward" / "TEST-HARNESS-FLAG" / "arms" / "control"
        / "profile" / "config.json"
    )
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    assert payload["feed"]["forward_window"] is False


def test_engine_forwards_compare_dataset_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("YED_ALLOW_SIMULATED", "1")
    seen: list[bool] = []

    def fake_parity(identity_value, anchor, *, compare_dataset=True, context="paper"):
        seen.append(bool(compare_dataset))

    monkeypatch.setattr(engine_module, "assert_parity", fake_parity)
    store = Store(tmp_path / "engine.db")
    try:
        settings = Settings()
        store.set_kv("experiment.parity", {"test": "anchor"})
        engine = TradingEngine(store, settings)

        async def start_stop(compare: bool) -> None:
            ok, _ = await engine.start(compare_dataset=compare)
            assert ok is True
            await engine.stop()

        asyncio.run(start_stop(False))
        asyncio.run(start_stop(True))
    finally:
        store.close()

    assert seen == [False, True]


def test_runner_calls_start_without_dataset_parity_and_closes() -> None:
    class FakeEngine:
        status = "stopped"

        def __init__(self) -> None:
            self.compare: list[bool] = []
            self.stops = 0

        async def start(self, compare_dataset: bool = True):
            self.compare.append(compare_dataset)
            self.status = "stopped"
            return True, "Motor iniciado"

        async def stop(self):
            self.stops += 1
            self.status = "stopped"
            return True, "Motor detenido"

    engine = FakeEngine()
    result = asyncio.run(run_engine(engine))
    assert result["ok"] is True
    assert engine.compare == [False]
    assert engine.stops == 1


def test_runner_feed_preparation_uses_forward_guard(tmp_path: Path) -> None:
    path = tmp_path / "bars_forward.csv"
    _write_session(path, FORWARD_START)
    settings = Settings()
    settings.feed.forward_window = False
    settings.feed.start_date = "2026-06-30"
    settings.feed.loop_sessions = True

    prepare_settings(settings, feed_path=path, session_date=FORWARD_START.isoformat())

    assert settings.feed.provider == "csv"
    assert settings.feed.csv_path == str(path)
    assert settings.feed.forward_window is True
    assert settings.feed.loop_sessions is False
    assert settings.feed.start_date == FORWARD_START.isoformat()


def test_databento_forward_calendar_has_39_contracts_and_36_rolls() -> None:
    assert databento_fetch.FORWARD_CONTRACTS == 39
    assert databento_fetch.FORWARD_ROLLS == 36
    assert len(databento_fetch.FORWARD_EXPECTED_CODES) == 39
    assert len(set(databento_fetch.FORWARD_EXPECTED_CODES)) == 39
    assert databento_fetch.FORWARD_EXPECTED_CODES[0] == "MNQZ26"
    assert databento_fetch.FORWARD_EXPECTED_CODES[-1] == "ESZ29"

    definitions = {}
    for code in databento_fetch.FORWARD_EXPECTED_CODES:
        spec = parse_contract(code)
        definitions[code] = databento_fetch.Definition(
            root=spec.root,
            raw_symbol=code,
            code=code,
            expiry=spec.expiry,
        )
    rolls = databento_fetch.roll_dates_for_window(
        definitions, FORWARD_START, FORWARD_END
    )
    assert {root: len(days) for root, days in rolls.items()} == {
        "MNQ": 12,
        "NQ": 12,
        "ES": 12,
    }
    assert sum(len(days) for days in rolls.values()) == 36


def test_databento_parses_the_forward_contract_set() -> None:
    records = []
    for index, code in enumerate(databento_fetch.FORWARD_EXPECTED_CODES):
        spec = parse_contract(code)
        records.append(
            {
                "raw_symbol": code,
                "expiration": spec.expiry.isoformat(),
                "instrument_id": index,
            }
        )
    definitions = databento_fetch.parse_definitions(
        records, databento_fetch.FORWARD_EXPECTED_CODES
    )
    assert len(definitions) == 39
    assert definitions["MNQZ26"].expiry == parse_contract("MNQZ26").expiry


def test_databento_forward_rejects_holdout_and_activate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DATABENTO_API_KEY", raising=False)
    with pytest.raises(SystemExit):
        databento_fetch.main(
            ["--forward", "--start", "2026-06-30", "--end", "2026-07-01"]
        )
    with pytest.raises(SystemExit):
        databento_fetch.main(["--forward", "--activate"])
