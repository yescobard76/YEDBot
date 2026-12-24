"""Tests del flag experimental retr33 (H-RETR33-2026-12-24)."""

from __future__ import annotations

import asyncio
import copy
import hashlib
import json
from datetime import date
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from server.api import router
from server.backtest import run_backtest, run_presets, run_variants
from server.config import Settings, apply_settings, effective_settings
from server.confirmatory import settings_sha256
from server.db import Store
from server.engine import TradingEngine
from server.experiments import canonical_config, config_sha256

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads(
    (ROOT / "docs" / "protocolo_backtest.lock.json").read_text(encoding="utf-8")
)
GOLDEN = json.loads(
    (ROOT / "tests" / "fixtures" / "backtest_golden_3sessions.json").read_text(
        encoding="utf-8"
    )
)
CSV_FIXTURE = ROOT / "tests" / "fixtures" / "bars_mnq_nq_es_1m_3sessions.csv"
START = date.fromisoformat(GOLDEN["window"]["start_date"])
DAYS = int(GOLDEN["window"]["days"])


def _golden_settings(**strategy: object) -> Settings:
    data = copy.deepcopy(LOCK["settings"])
    data["feed"]["csv_path"] = str(CSV_FIXTURE)
    data["strategy"].update(strategy)
    return Settings.model_validate(data)


def test_retr33_defaults_off_and_keeps_effective_config_unchanged() -> None:
    settings = Settings()
    assert settings.strategy.retr33_enabled is False
    assert settings.strategy.entry_reference == "or_mid"
    assert settings.strategy.or_retracement_pct == 0.382
    assert effective_settings(settings) is settings


def test_retr33_flag_on_sets_only_reference_and_pct() -> None:
    settings = Settings(
        strategy={
            "retr33_enabled": True,
            "entry_reference": "breakout_level",
            "or_retracement_pct": 0.4,
            "tp_rr": 2.0,
            "entry_trigger": "touch",
        }
    )
    effective = effective_settings(settings)
    assert effective.strategy.entry_reference == "or_retracement"
    assert effective.strategy.or_retracement_pct == 0.33
    assert effective.strategy.retr33_enabled is True
    assert effective.strategy.tp_rr == 2.0
    assert effective.strategy.entry_trigger == "touch"
    assert settings.strategy.entry_reference == "breakout_level"
    assert settings.strategy.or_retracement_pct == 0.4


def test_retr33_flag_validation() -> None:
    with pytest.raises(ValidationError):
        Settings(strategy={"retr33_enabled": "no-es-bool"})
    with pytest.raises(ValidationError):
        Settings(strategy={"retr33_enabled": True, "or_retracement_pct": 0.9})


def test_retr33_toggle_preserves_stored_values_and_explicit_reference_wins() -> None:
    base = Settings(
        strategy={"entry_reference": "breakout_level", "or_retracement_pct": 0.4}
    )
    on = apply_settings(base, {"strategy": {"retr33_enabled": True}})
    assert on.strategy.retr33_enabled is True
    assert effective_settings(on).strategy.entry_reference == "or_retracement"
    assert effective_settings(on).strategy.or_retracement_pct == 0.33

    off = apply_settings(on, {"strategy": {"retr33_enabled": False}})
    assert off.strategy.retr33_enabled is False
    assert off.strategy.entry_reference == "breakout_level"
    assert off.strategy.or_retracement_pct == 0.4

    explicit = apply_settings(on, {"strategy": {"entry_reference": "or_mid"}})
    assert explicit.strategy.retr33_enabled is False
    assert explicit.strategy.entry_reference == "or_mid"
    assert effective_settings(explicit).strategy.entry_reference == "or_mid"


def test_retr33_off_keeps_canonical_config_and_hash_unchanged() -> None:
    canonical = canonical_config(Settings())
    assert "retr33_enabled" not in canonical["strategy"]
    expected = Settings().model_dump(mode="json")
    for key in ("feed", "live", "mode"):
        expected.pop(key)
    expected["strategy"].pop("retr33_enabled")
    expected["risk"].pop("size_at_fill")
    assert canonical == expected
    assert config_sha256(Settings()) == settings_sha256(expected)


def test_retr33_on_hashes_like_explicit_reference() -> None:
    flag_on = Settings(strategy={"retr33_enabled": True})
    explicit = Settings(
        strategy={"entry_reference": "or_retracement", "or_retracement_pct": 0.33}
    )
    assert config_sha256(flag_on) == config_sha256(explicit)
    assert canonical_config(flag_on) == canonical_config(explicit)


def test_retr33_engine_uses_effective_strategy_and_snapshot_shows_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_path = tmp_path / "config.json"
    config_path.write_text(Settings().model_dump_json(indent=2), encoding="utf-8")
    monkeypatch.setattr("server.config.CONFIG_PATH", config_path)
    store = Store(tmp_path / "engine.db")
    try:
        engine = TradingEngine(store, Settings())
        assert engine.strategy.cfg.entry_reference == "or_mid"

        ok, _ = asyncio.run(
            engine.update_settings({"strategy": {"retr33_enabled": True}})
        )
        assert ok is True
        assert engine.strategy.cfg.entry_reference == "or_retracement"
        assert engine.strategy.cfg.or_retracement_pct == 0.33
        snap = engine.snapshot()
        assert snap["config"]["retr33_enabled"] is True
        assert snap["config"]["entry_reference"] == "or_retracement"
        assert snap["config"]["or_retracement_pct"] == 0.33
        assert snap["settings"]["strategy"]["retr33_enabled"] is True

        ok, _ = asyncio.run(
            engine.update_settings({"strategy": {"retr33_enabled": False}})
        )
        assert ok is True
        assert engine.strategy.cfg.entry_reference == "or_mid"
        assert engine.snapshot()["config"]["retr33_enabled"] is False
    finally:
        store.close()


def test_retr33_config_api_exposes_flag_and_applies_effective_strategy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_path = tmp_path / "config.json"
    config_path.write_text(Settings().model_dump_json(indent=2), encoding="utf-8")
    monkeypatch.setattr("server.config.CONFIG_PATH", config_path)
    store = Store(tmp_path / "api.db")
    engine = TradingEngine(store, Settings())
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    try:
        with TestClient(app) as client:
            res = client.get("/api/config")
            assert res.status_code == 200
            assert res.json()["settings"]["strategy"]["retr33_enabled"] is False

            res = client.put(
                "/api/config",
                json={"patch": {"strategy": {"retr33_enabled": True}}},
            )
            assert res.status_code == 200, res.text
            assert res.json()["settings"]["strategy"]["retr33_enabled"] is True
            assert engine.strategy.cfg.entry_reference == "or_retracement"
            assert engine.strategy.cfg.or_retracement_pct == 0.33

            snap = client.get("/api/status").json()
            assert snap["config"]["retr33_enabled"] is True
            assert snap["config"]["entry_reference"] == "or_retracement"
            assert snap["config"]["or_retracement_pct"] == 0.33
            assert snap["settings"]["strategy"]["retr33_enabled"] is True

            bad = client.put(
                "/api/config",
                json={"patch": {"strategy": {"retr33_enabled": "quizás"}}},
            )
            assert bad.status_code == 400
            assert engine.settings.strategy.retr33_enabled is True
    finally:
        store.close()


def test_retr33_off_matches_golden_and_on_matches_explicit_033() -> None:
    off = run_backtest(
        _golden_settings(retr33_enabled=False), DAYS, None, "retr33-off", START
    )
    assert off["config"]["strategy"]["retr33_enabled"] is False
    assert off["config"]["strategy"]["entry_reference"] == "or_mid"
    assert off["metrics"]["trades"] == GOLDEN["metrics"]["trades"]
    assert off["metrics"]["net_profit"] == pytest.approx(GOLDEN["metrics"]["net_profit"])
    assert [t["meta"]["signal_id"] for t in off["trades"]] == [
        t["signal_id"] for t in GOLDEN["trades"]
    ]

    on = run_backtest(
        _golden_settings(retr33_enabled=True), DAYS, None, "retr33-on", START
    )
    explicit = run_backtest(
        _golden_settings(entry_reference="or_retracement", or_retracement_pct=0.33),
        DAYS,
        None,
        "retr33-explicit",
        START,
    )
    assert on["config"]["strategy"]["retr33_enabled"] is True
    assert on["config"]["strategy"]["entry_reference"] == "or_retracement"
    assert on["config"]["strategy"]["or_retracement_pct"] == 0.33
    assert on["metrics"]["trades"] == explicit["metrics"]["trades"]
    assert on["metrics"]["net_profit"] == pytest.approx(
        explicit["metrics"]["net_profit"]
    )
    assert [t["meta"]["signal_id"] for t in on["trades"]] == [
        t["meta"]["signal_id"] for t in explicit["trades"]
    ]
    assert on["experiment"]["config_sha256"] == explicit["experiment"]["config_sha256"]


def test_retr33_does_not_override_explicit_variant_or_preset_references() -> None:
    settings = Settings(strategy={"retr33_enabled": True})
    variants = run_variants(settings, days=3)
    refs = {r["variant"]: r["config"]["strategy"]["entry_reference"] for r in variants}
    assert refs == {
        "orb": "none",
        "orb_smt": "none",
        "orb_retest": "or_mid",
        "full": "or_mid",
    }

    presets = run_presets(
        settings, days=3, presets=["baseline", "entry_retrace_382"]
    )
    baseline = presets["results"][0]["config"]["strategy"]
    assert baseline["retr33_enabled"] is True
    assert baseline["entry_reference"] == "or_retracement"
    assert baseline["or_retracement_pct"] == 0.33
    other = presets["results"][1]["config"]["strategy"]
    assert other["retr33_enabled"] is False
    assert other["entry_reference"] == "or_retracement"
    assert other["or_retracement_pct"] == 0.382


def test_pre_registro_h_retr33_lock_matches_v1_1_document_and_base_config() -> None:
    lock = json.loads(
        (ROOT / "docs" / "pre_registro_h_retr33_20261224.lock.json").read_text(
            encoding="utf-8"
        )
    )
    doc = ROOT / "docs" / "PRE_REGISTRO_H_RETR33_2026-12-24.md"
    assert lock["status"] == "pre_registered_not_executed"
    assert lock["can_execute"] is False
    assert lock["hypothesis_id"] == "H-RETR33-2026-12-24"
    assert lock["version"] == "1.1"
    assert lock["created"] == "2026-12-24"
    assert lock["protocol"] == "docs/PRE_REGISTRO_H_RETR33_2026-12-24.md"
    assert lock["protocol_sha256"] == hashlib.sha256(doc.read_bytes()).hexdigest()
    assert lock["base_config"] == {
        "path": "profiles/live_8765/config.json",
        "sha256": "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c",
    }
    for gate in ("G6", "H4"):
        assert lock["gates"][gate]["max_usd"] == 8750.0
        assert lock["gates"][gate]["pct_initial_capital"] == 35.0
        assert lock["gates"][gate]["modes"] == ["1x", "2x"]
    payload = {key: value for key, value in lock.items() if key != "payload_sha256"}
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    assert lock["payload_sha256"] == hashlib.sha256(encoded).hexdigest()
