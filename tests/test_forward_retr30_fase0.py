"""Tests de la fase 0 de retr30: perfiles L/R, next_open y no-fills.

Los tests de perfiles y snapshot leen los artefactos materializados por
``scripts/prepare_retr30_fase0.py``. Los de ejecución son sintéticos y no
arrancan el forward, no escriben DB y no consultan el 8765.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

import scripts.prepare_retr30_fase0 as phase0
from server.config import Settings
from server.execution import ExecutionEngine
from server.experiments import config_sha256
from server.forward.identity import code_identity
from server.forward.lsrrs import (
    COST_REGIMES,
    SessionResult,
    SignalRecord,
    TradeRecord,
    account_no_fills,
    align_sessions,
    diff_configs,
    load_arm_profile,
    net_from_gross,
    power_stats,
)
from server.models import Bar, Signal

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "reports" / "fase0_retr30_20261130"
MANIFEST = ARTIFACTS / "FASE0_RETR30.json"
SNAPSHOT = ARTIFACTS / "FASE0_RETR30_SNAPSHOT.json"
ARMS = ("L", "R")
DIFF_PATH = "strategy.or_retracement_pct"
FEED_PATH = "data/forward/RETR30-2029-12-03-A/capture/bars_forward.csv"
ARTIFACTS_READY = (
    MANIFEST.exists()
    and SNAPSHOT.exists()
    and all((ARTIFACTS / "profiles" / arm / "config.json").exists() for arm in ARMS)
)
NEEDS_ARTIFACTS = pytest.mark.skipif(
    not ARTIFACTS_READY,
    reason="phase 0 artifacts are local only; run scripts/prepare_retr30_fase0.py",
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _manifest() -> dict:
    assert MANIFEST.exists(), "falta FASE0_RETR30.json; ejecuta prepare_retr30_fase0.py"
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _snapshot() -> dict:
    assert SNAPSHOT.exists(), "falta FASE0_RETR30_SNAPSHOT.json; ejecuta prepare_retr30_fase0.py"
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def _profile_payload(arm: str) -> dict:
    path = ARTIFACTS / "profiles" / arm / "config.json"
    assert path.exists(), f"falta el perfil {arm}"
    return json.loads(path.read_text(encoding="utf-8"))


def _copy_phase0_for_verifier(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[dict, dict, Callable[[], None]]:
    """Copia los artefactos y deja el verificador apuntando a la copia."""
    out = tmp_path / "fase0"
    shutil.copytree(ARTIFACTS, out)
    manifest_path = out / MANIFEST.name
    snapshot_path = out / SNAPSHOT.name
    md_path = out / "FASE0_RETR30.md"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))

    def write() -> None:
        snapshot_path.write_bytes(phase0.json_bytes(snapshot))
        manifest["snapshot"]["path"] = phase0.rel(snapshot_path)
        manifest["snapshot"]["sha256"] = _sha(snapshot_path)
        manifest_path.write_bytes(phase0.json_bytes(manifest))

    write()
    monkeypatch.setattr(phase0, "OUT_DIR", out)
    monkeypatch.setattr(phase0, "MANIFEST_PATH", manifest_path)
    monkeypatch.setattr(phase0, "SNAPSHOT_PATH", snapshot_path)
    monkeypatch.setattr(phase0, "MD_PATH", md_path)
    return manifest, snapshot, write


def _guard_missing(snapshot: dict) -> None:
    snapshot["guards"].pop("data_written")


def _guard_extra(snapshot: dict) -> None:
    snapshot["guards"]["unexpected_guard"] = False


def _guard_true(snapshot: dict) -> None:
    snapshot["guards"]["data_written"] = True


def _profile_hash_altered(snapshot: dict) -> None:
    snapshot["configs"]["L"]["config_file_sha256"] = "0" * 64


def _frozen_extra(snapshot: dict) -> None:
    snapshot["frozen_source_files"]["server/not_frozen.py"] = "0" * 64


def _frozen_missing(snapshot: dict) -> None:
    del snapshot["frozen_source_files"]["server/config.py"]


def _metadata_diverges(snapshot: dict) -> None:
    snapshot["configs"]["L"]["mode"] = "live"


def _snapshot_truncated(snapshot: dict) -> None:
    snapshot.pop("created_at")


SNAPSHOT_TAMPER_CASES = [
    pytest.param(_guard_missing, "guardas del snapshot", id="guard-missing"),
    pytest.param(_guard_extra, "guardas del snapshot", id="guard-extra"),
    pytest.param(_guard_true, "guardas del snapshot", id="guard-true"),
    pytest.param(
        _profile_hash_altered,
        "L: metadatos en snapshot",
        id="profile-hash-altered",
    ),
    pytest.param(_frozen_extra, "frozen source keys", id="frozen-extra"),
    pytest.param(_frozen_missing, "frozen source keys", id="frozen-missing"),
    pytest.param(
        _metadata_diverges,
        "L: metadatos en snapshot",
        id="metadata-diverges",
    ),
    pytest.param(
        _snapshot_truncated,
        "snapshot top-level keys",
        id="snapshot-truncated",
    ),
]


def _signal(*, ts: int = 1_000) -> Signal:
    return Signal(
        id="next-open-1",
        ts=ts,
        direction="long",
        entry_price=20_000.0,
        stop=19_990.0,
        target=20_030.0,
        qty=1,
        risk_amount=10.0,
        signal_type="ORB",
        entry_reason="test-next-open",
        reference_level=20_000.0,
        breakout_level=20_010.0,
    )


@NEEDS_ARTIFACTS
def test_profiles_match_manifest_and_differ_in_one_key() -> None:
    manifest = _manifest()
    payloads = {arm: _profile_payload(arm) for arm in ARMS}

    expected_diff = [{"path": DIFF_PATH, "left": 0.382, "right": 0.3}]
    assert diff_configs(payloads["L"], payloads["R"]) == expected_diff
    assert manifest["differences"]["L_to_R"]["actual"] == expected_diff
    assert manifest["arms"]["L"]["or_retracement_pct"] == 0.382
    assert manifest["arms"]["R"]["or_retracement_pct"] == 0.3

    for arm in ARMS:
        path = ARTIFACTS / "profiles" / arm / "config.json"
        meta = manifest["arms"][arm]
        assert _sha(path) == meta["config_file_sha256"]
        loaded = load_arm_profile(path, arm)
        assert config_sha256(loaded.settings) == meta["config_sha256"]
        assert meta["fill_model"] == "next_open"
        assert meta["mode"] == "paper"
        assert meta["live_enabled"] is False

        settings = loaded.settings
        assert settings.feed.csv_path == FEED_PATH
        assert settings.feed.series_mode == "raw"
        assert settings.feed.loop_sessions is False
        assert settings.risk.max_contracts == 8
        assert settings.risk.max_sl_ticks == 300
        assert settings.strategy.setup_validity_minutes == 210
        assert settings.strategy.retest_tolerance_ticks == 24
        assert settings.strategy.tp_rr == 2.0


@NEEDS_ARTIFACTS
def test_snapshot_freezes_code_configs_and_guards() -> None:
    manifest = _manifest()
    snapshot = _snapshot()
    assert set(manifest) == set(phase0.MANIFEST_KEYS)
    assert set(snapshot) == set(phase0.SNAPSHOT_KEYS)
    assert snapshot["schema"] == "retr30-phase0-snapshot-v1"
    assert snapshot["kind"] == "static_code_config_snapshot"
    assert snapshot["status"] == manifest["status"] == "phase0_prepared_not_executed"
    assert snapshot["is_t0_capture"] is False
    assert snapshot["can_execute"] is False
    assert manifest["can_execute"] is False
    assert manifest["execution_authorized"] is False
    assert manifest["snapshot"]["sha256"] == _sha(SNAPSHOT)

    code = code_identity()
    assert snapshot["code"] == code
    assert set(snapshot["frozen_source_files"]) == set(phase0.FROZEN_SOURCE_FILES)
    for path in phase0.FROZEN_SOURCE_FILES:
        assert _sha(ROOT / path) == snapshot["frozen_source_files"][path], path

    assert snapshot["configs"] == manifest["arms"]
    for arm in ARMS:
        meta = snapshot["configs"][arm]
        assert _sha(ARTIFACTS / "profiles" / arm / "config.json") == meta[
            "config_file_sha256"
        ]
        assert config_sha256(Settings.model_validate(_profile_payload(arm))) == meta[
            "config_sha256"
        ]

    assert snapshot["sample_plan"] == phase0.sample_plan()
    assert manifest["sample_plan"] == phase0.manifest_sample_plan()
    assert set(snapshot["guards"]) == set(phase0.GUARD_KEYS)
    assert snapshot["guards"] == manifest["guards"] == phase0.guards()
    assert set(manifest["invariants"]) == set(phase0.INVARIANT_KEYS)
    assert manifest["invariants"] == {
        key: True for key in phase0.INVARIANT_KEYS
    }
    assert not (ROOT / "data" / "forward" / "RETR30-2029-12-03-A").exists()
    assert not (ROOT / FEED_PATH).exists()


@NEEDS_ARTIFACTS
def test_next_open_fills_only_on_a_later_bar_open() -> None:
    settings = Settings.model_validate(_profile_payload("L"))
    assert settings.execution.fill_model == "next_open"
    assert settings.execution.slippage_ticks == 1

    engine = ExecutionEngine(settings)
    engine.arm(_signal(ts=1_060))
    # Una vela anterior a la señal no puede llenar la entrada.
    engine.on_bar(Bar(1_000, 20_005.0, 20_005.5, 20_004.75, 20_005.0))
    assert engine.position is None
    assert engine.pending_entry is not None

    # La vela siguiente abre en 20.005, no en el precio de señal 20.000.
    engine.on_bar(Bar(1_120, 20_005.0, 20_005.5, 20_004.75, 20_005.0))
    assert engine.position is not None
    assert engine.position.entry_price == pytest.approx(20_005.25)
    assert engine.position.entry_price != pytest.approx(20_000.0)
    assert engine.position.meta["signal_entry"] == pytest.approx(20_000.0)


def _signals_and_trades() -> tuple[dict, dict]:
    signals = {
        "L": [
            SignalRecord("L-1", "2029-12-17", True),
            SignalRecord("L-2", "2029-12-18", False),
            SignalRecord("L-3", "2029-12-19", True),
        ],
        "R": [
            SignalRecord("R-1", "2029-12-17", True),
            SignalRecord("R-2", "2029-12-18", False),
            SignalRecord("R-3", "2029-12-19", False),
        ],
    }
    trades = {
        "L": [
            TradeRecord("L-1", "2029-12-17", 10.0, 1),
            TradeRecord("L-3", "2029-12-19", -5.0, 1),
        ],
        "R": [
            TradeRecord("R-1", "2029-12-17", 12.0, 1),
        ],
    }
    return signals, trades


def test_no_fills_keep_ids_fill_rate_and_reject_imputation() -> None:
    signals, trades = _signals_and_trades()
    report = account_no_fills(signals, trades)

    assert report["complete"] is True
    assert report["trades_checked"] is True
    assert report["problems"] == []

    assert report["arms"]["L"]["signals"] == 3
    assert report["arms"]["L"]["fills"] == 2
    assert report["arms"]["L"]["no_fills"] == 1
    assert report["arms"]["L"]["no_fill_ids"] == ["L-2"]
    assert report["arms"]["L"]["fill_rate"] == pytest.approx(2 / 3)

    assert report["arms"]["R"]["signals"] == 3
    assert report["arms"]["R"]["fills"] == 1
    assert report["arms"]["R"]["no_fills"] == 2
    assert report["arms"]["R"]["no_fill_ids"] == ["R-2", "R-3"]
    assert report["arms"]["R"]["fill_rate"] == pytest.approx(1 / 3)

    for arm in ARMS:
        item = report["arms"][arm]
        assert item["imputed"] == []
        assert item["unreconciled_fills"] == []
        assert item["unexpected_trades"] == []
        assert item["duplicate_trades"] == []
        assert item["session_mismatches"] == []

    imputed_trades = dict(trades)
    imputed_trades["L"] = [
        *trades["L"],
        TradeRecord("L-2", "2029-12-18", 1.0, 1),
    ]
    imputed = account_no_fills(signals, imputed_trades)
    assert imputed["complete"] is False
    assert imputed["arms"]["L"]["imputed"] == ["L-2"]
    assert imputed["arms"]["L"]["complete"] is False
    assert any("imputados" in problem for problem in imputed["problems"])


def test_no_fill_session_has_zero_net_and_keeps_its_signal_id() -> None:
    _, trades = _signals_and_trades()
    session_l = {
        date: net_from_gross(
            sum(row.gross_usd for row in trades["L"] if row.session == date), 1, "1x"
        )
        for date in ("2029-12-17", "2029-12-19")
    }
    aligned = align_sessions(
        {
            "L": [
                SessionResult("2029-12-17", session_l["2029-12-17"]),
                SessionResult("2029-12-18", 0.0),
                SessionResult("2029-12-19", session_l["2029-12-19"]),
            ]
        }
    )
    assert aligned.complete is True
    assert aligned.series("L")[1] == 0.0
    assert "L-2" not in {row.signal_id for row in trades["L"]}


@NEEDS_ARTIFACTS
@pytest.mark.parametrize("mutate, expected", SNAPSHOT_TAMPER_CASES)
def test_verifier_rejects_tampered_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutate: Callable[[dict], None],
    expected: str,
) -> None:
    _, snapshot, write = _copy_phase0_for_verifier(tmp_path, monkeypatch)
    mutate(snapshot)
    write()

    report = phase0._verify_artifacts()
    assert report["ok"] is False
    assert any(expected in error for error in report["errors"]), report["errors"]


@NEEDS_ARTIFACTS
def test_verifier_rejects_missing_or_extra_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = _manifest()
    tampered_path = tmp_path / "FASE0_RETR30.json"

    def verify(mutated: dict) -> dict:
        tampered_path.write_text(
            json.dumps(mutated, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        monkeypatch.setattr(phase0, "MANIFEST_PATH", tampered_path)
        return phase0._verify_artifacts()

    missing = json.loads(json.dumps(base))
    missing["guards"].pop("data_written")
    report = verify(missing)
    assert report["ok"] is False
    assert any("guardas de no ejecución" in error for error in report["errors"])

    extra = json.loads(json.dumps(base))
    extra["guards"]["unexpected_guard"] = False
    report = verify(extra)
    assert report["ok"] is False
    assert any("guardas de no ejecución" in error for error in report["errors"])

    authorized = json.loads(json.dumps(base))
    authorized["execution_authorized"] = True
    report = verify(authorized)
    assert report["ok"] is False
    assert any("execution_authorized" in error for error in report["errors"])


def test_costs_and_bootstrap_contract_are_frozen() -> None:
    assert COST_REGIMES["1x"].round_trip_per_contract == pytest.approx(2.24)
    assert COST_REGIMES["2x"].round_trip_per_contract == pytest.approx(4.48)
    delta = [0.0] * 20 + [6.0, -2.0, 4.0, -1.0] * 10
    first = power_stats(delta, block=10, resamples=500, seed=7)
    second = power_stats(delta, block=10, resamples=500, seed=7)
    assert first == second
    assert first["expected_total_usd_at_target"] == pytest.approx(
        first["mean_session_usd"] * 1287
    )
