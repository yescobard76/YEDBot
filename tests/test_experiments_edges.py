"""Edge cases for experiment identity, parity checks and JSONL ledgers."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from server import experiments
from server.config import Settings
from server.experiments import (
    DEFAULT_ATTEMPT_REGISTRY_PATH,
    DEFAULT_LEDGER_PATH,
    AttemptRegistry,
    AttemptRegistryError,
    ExperimentError,
    ExperimentIdentity,
    ExperimentLedger,
    LedgerError,
    ParityError,
    assert_identity_matches,
    assert_parity,
    assert_result_identity,
    build_identity,
    dataset_sha256,
    dataset_source,
    identity_from_feed,
    reconcile_ledger_links,
    resolve_attempts,
)

HASH_A = "a" * 64
HASH_B = "b" * 64
HASH_C = "c" * 64


def synthetic_dataset(**extra) -> dict:
    return {"kind": "synthetic", "generator": "build_session", "generator_version": "1", **extra}


def make_identity(**overrides) -> ExperimentIdentity:
    base = {
        "config_sha256": HASH_A,
        "code_sha256": HASH_B,
        "dataset_sha256": HASH_C,
        "data_source": "synthetic",
        "dataset_id": "d1",
        "sessions": 1,
    }
    base.update(overrides)
    return ExperimentIdentity(**base)


def test_normalise_source_accepts_live_and_rejects_unknown() -> None:
    assert dataset_source({"kind": "live", "provider": "databento"}) == {
        "kind": "live",
        "provider": "databento",
    }
    assert dataset_source({"kind": "live"}) == {"kind": "live", "provider": "live"}
    with pytest.raises(ExperimentError, match="no reconocido"):
        dataset_source({"kind": "weird"})


def test_dataset_source_csv_requires_file_hash_and_reads_manifest() -> None:
    with pytest.raises(ExperimentError, match="file_hash"):
        dataset_source({"kind": "csv"})

    source = dataset_source(
        {
            "kind": "csv",
            "manifest": {
                "file_hash": "f" * 64,
                "series_mode": "raw",
                "schema_version": "csv-v1",
            },
        }
    )
    assert source == {
        "kind": "csv",
        "file_hash": "f" * 64,
        "series_mode": "raw",
        "schema_version": "csv-v1",
    }

    defaulted = dataset_source({"kind": "csv", "file_hash": "f" * 64})
    assert defaulted["series_mode"] == "adjusted"
    assert defaulted["schema_version"] is None


def test_session_count_handles_dict_list_and_unknown() -> None:
    assert build_identity(Settings(), synthetic_dataset(sessions={"count": 5}), code_sha256=HASH_A).sessions == 5
    assert build_identity(Settings(), synthetic_dataset(sessions=[1, 2, 3]), code_sha256=HASH_A).sessions == 3
    assert build_identity(Settings(), synthetic_dataset(sessions="raro"), code_sha256=HASH_A).sessions == 0
    assert build_identity(Settings(), synthetic_dataset(sessions={"count": -4}), code_sha256=HASH_A).sessions == 0


def test_identity_validate_and_from_dict_errors() -> None:
    with pytest.raises(ExperimentError, match="Schema"):
        make_identity(schema_version="otro").validate()
    with pytest.raises(ExperimentError, match="64 caracteres"):
        make_identity(config_sha256="short").validate()
    with pytest.raises(ExperimentError, match="64 caracteres"):
        make_identity(code_sha256="z" * 64).validate()
    with pytest.raises(ExperimentError, match="negativo"):
        make_identity(sessions=-1).validate()

    with pytest.raises(ExperimentError, match="no es un objeto"):
        ExperimentIdentity.from_dict(["no", "mapping"])  # type: ignore[arg-type]
    with pytest.raises(ExperimentError, match="faltan"):
        ExperimentIdentity.from_dict({"config_sha256": HASH_A})
    with pytest.raises(ExperimentError, match="64 caracteres"):
        ExperimentIdentity.from_dict(
            {
                "config_sha256": "bad",
                "code_sha256": HASH_B,
                "dataset_sha256": HASH_C,
                "data_source": "synthetic",
            }
        )


def test_build_identity_rejects_code_mismatch_with_provenance() -> None:
    dataset = synthetic_dataset(code={"sha256": HASH_A})
    with pytest.raises(ExperimentError, match="hash de código"):
        build_identity(Settings(), dataset, code_sha256=HASH_B)


def test_identity_from_feed_csv_live_simulated_and_unknown(monkeypatch) -> None:
    monkeypatch.setattr(experiments, "current_code_sha256", lambda: HASH_C)
    settings = Settings()

    csv_feed = SimpleNamespace(
        kind="csv",
        quality="historical",
        dataset=SimpleNamespace(
            file_hash="f" * 64,
            dataset_id="d1",
            series_id="s1",
            series_mode="raw",
        ),
        manifest={"schema_version": "csv-v1", "session_count": 3},
    )
    identity = identity_from_feed(settings, csv_feed)
    assert identity.data_source == "csv"
    assert identity.dataset_id == "d1"
    assert identity.series_id == "s1"
    assert identity.sessions == 3
    assert identity.code_sha256 == HASH_C

    missing_hash = SimpleNamespace(
        kind="csv",
        quality="historical",
        dataset=SimpleNamespace(file_hash=None),
        manifest={},
    )
    with pytest.raises(ExperimentError, match="file_hash"):
        identity_from_feed(settings, missing_hash)

    live = identity_from_feed(settings, SimpleNamespace(kind="live", quality="live"))
    assert live.data_source == "live"

    simulated = identity_from_feed(settings, SimpleNamespace(kind="simulated", quality="simulated"))
    assert simulated.data_source == "synthetic"

    with pytest.raises(ExperimentError, match="sin identidad"):
        identity_from_feed(settings, SimpleNamespace(kind="weird", quality="unknown"))


def test_assert_identity_matches_reports_each_mismatch() -> None:
    settings = Settings()
    dataset = synthetic_dataset(id="d1", sessions=1)
    identity = build_identity(settings, dataset, code_sha256=HASH_A)

    drifted = settings.model_copy(deep=True)
    drifted.risk.max_sl_ticks += 1
    with pytest.raises(ParityError, match="config"):
        assert_identity_matches(identity, settings=drifted)

    with pytest.raises(ParityError, match="dataset"):
        assert_identity_matches(identity, dataset=synthetic_dataset(generator_version="2"))

    with pytest.raises(ParityError, match="código"):
        assert_identity_matches(
            identity,
            dataset=synthetic_dataset(id="d1", code={"sha256": HASH_B}),
        )

    with pytest.raises(ParityError, match="dataset_id"):
        assert_identity_matches(identity, dataset=synthetic_dataset(id="d2"))


def test_assert_result_identity_reports_missing_and_mismatched_blocks() -> None:
    settings = Settings()
    dataset = synthetic_dataset(id="d1", sessions=1, code={"sha256": HASH_A})
    identity = build_identity(settings, dataset, code_sha256=HASH_A)

    with pytest.raises(ExperimentError, match="identidad"):
        assert_result_identity({})
    with pytest.raises(ExperimentError, match="procedencia"):
        assert_result_identity({"experiment": identity.as_dict()})

    result = {
        "experiment": identity.as_dict(),
        "dataset": dataset,
        "dataset_id": "d2",
    }
    with pytest.raises(ParityError, match="dataset_id"):
        assert_result_identity(result)

    ok = assert_result_identity(
        {"experiment": identity.as_dict(), "dataset": dataset, "dataset_id": "d1"}
    )
    assert ok.dataset_id == "d1"


def test_assert_parity_reports_config_code_and_dataset_differences() -> None:
    left = make_identity()
    right = make_identity(config_sha256=HASH_B, code_sha256=HASH_C, dataset_sha256=HASH_A)

    with pytest.raises(ParityError) as excinfo:
        assert_parity(left, right)
    message = str(excinfo.value)
    assert "Paridad de paper rota" in message
    assert "config" in message
    assert "código" in message
    assert "dataset" in message

    with pytest.raises(ParityError) as excinfo:
        assert_parity(left, right, compare_dataset=False, context="backtest")
    message = str(excinfo.value)
    assert "Paridad de backtest rota" in message
    assert "dataset" not in message

    assert_parity(left, make_identity())


def test_ledger_paths_from_environment(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(experiments, "BASE_DIR", tmp_path)
    monkeypatch.setenv("YED_EXPERIMENT_LEDGER", "rel/ledger.jsonl")
    assert ExperimentLedger().path == tmp_path / "rel" / "ledger.jsonl"

    absolute = tmp_path / "abs" / "ledger.jsonl"
    monkeypatch.setenv("YED_EXPERIMENT_LEDGER", str(absolute))
    assert ExperimentLedger().path == absolute

    monkeypatch.delenv("YED_EXPERIMENT_LEDGER")
    assert ExperimentLedger().path == DEFAULT_LEDGER_PATH

    monkeypatch.setenv("YED_ATTEMPT_REGISTRY", "rel/attempts.jsonl")
    assert AttemptRegistry().path == tmp_path / "rel" / "attempts.jsonl"
    monkeypatch.delenv("YED_ATTEMPT_REGISTRY")
    assert AttemptRegistry().path == DEFAULT_ATTEMPT_REGISTRY_PATH


def test_ledger_records_corrupt_and_non_object_lines(tmp_path) -> None:
    path = tmp_path / "ledger.jsonl"
    path.write_text("not json\n", encoding="utf-8")
    with pytest.raises(LedgerError, match="corrupto"):
        ExperimentLedger(path).records()

    path.write_text("[1, 2]\n", encoding="utf-8")
    with pytest.raises(LedgerError, match="no es un objeto"):
        ExperimentLedger(path).records()

    path.write_text('\n{"event": "x"}\n\n{"event": "y"}\n', encoding="utf-8")
    assert [record["event"] for record in ExperimentLedger(path).records()] == ["x", "y"]


def test_ledger_append_and_register_validation(tmp_path) -> None:
    ledger = ExperimentLedger(tmp_path / "ledger.jsonl")

    with pytest.raises(LedgerError, match="nombre"):
        ledger.append("")
    with pytest.raises(LedgerError, match="reservados"):
        ledger.append("x", event_id="forzado")
    with pytest.raises(LedgerError, match="reservados"):
        ledger.append("x", schema_version="otro")
    with pytest.raises(LedgerError, match="título"):
        ledger.register("H-1", "   ")
    with pytest.raises(LedgerError, match="vacío"):
        ledger.register("   ", "Título")
    with pytest.raises(LedgerError, match="saltos de línea"):
        ledger.register("H\n1", "Título")
    with pytest.raises(LedgerError, match="vacío"):
        ledger.runs("  ")


def test_record_backtest_requires_id_and_is_idempotent(tmp_path) -> None:
    ledger = ExperimentLedger(tmp_path / "ledger.jsonl")
    identity = make_identity()

    with pytest.raises(LedgerError, match="no tiene id"):
        ledger.record_backtest({"experiment": identity.as_dict()}, hypothesis_id="H-1")

    result = {
        "id": "r1",
        "experiment": identity.as_dict(),
        "metrics": {"trades": 2, "unknown_metric": 99},
        "created_ts": 123,
        "label": "prueba",
        "data_source": "synthetic",
        "dataset_id": "d1",
        "overrides": {},
    }
    first = ledger.record_backtest(result, hypothesis_id="H-1", run_id="run-1")
    assert first["run_id"] == "run-1"
    assert first["result_id"] == "r1"
    assert first["metrics"] == {"trades": 2}
    lines_after_first = ledger.path.read_text(encoding="utf-8").splitlines()

    again = ledger.record_backtest(result, hypothesis_id="H-1", run_id="run-1")
    assert again["event_id"] == first["event_id"]
    assert ledger.path.read_text(encoding="utf-8").splitlines() == lines_after_first

    by_result = ledger.record_backtest(result, hypothesis_id="H-1", run_id="run-2")
    assert by_result["event_id"] == first["event_id"]

    legacy = ledger.append(
        "experiment.completed",
        hypothesis_id="H-2",
        run_id="r2",
    )
    legacy_result = {**result, "id": "r2"}
    matched = ledger.record_backtest(legacy_result, hypothesis_id="H-2", run_id="run-3")
    assert matched["event_id"] == legacy["event_id"]


def test_hypotheses_includes_unregistered_runs_and_skips_non_string_ids(tmp_path) -> None:
    ledger = ExperimentLedger(tmp_path / "ledger.jsonl")
    ledger.append("experiment.completed", hypothesis_id="H-2", run_id="r2")
    ledger.append("hypothesis.registered", hypothesis_id=123, title="ignorada")
    ledger.append("experiment.completed", hypothesis_id=456, run_id="r3")

    hypotheses = ledger.hypotheses()

    assert set(hypotheses) == {"H-2"}
    assert hypotheses["H-2"]["registered"] is False
    assert hypotheses["H-2"]["run_count"] == 1
    assert hypotheses["H-2"]["title"] is None


def test_attempt_registry_validation_idempotency_and_corruption(tmp_path) -> None:
    registry = AttemptRegistry(tmp_path / "attempts.jsonl")

    with pytest.raises(AttemptRegistryError, match="cannot be empty"):
        registry.record("   ")
    with pytest.raises(AttemptRegistryError, match="newlines"):
        registry.record("a\nb")

    first = registry.record("k1", title="t", meta={"x": 1})
    second = registry.record("k1", title="otro")
    assert first["attempt_id"] == second["attempt_id"]
    assert registry.count() == 1
    assert registry.keys() == ["k1"]

    path = tmp_path / "bad.jsonl"
    path.write_text("not json\n", encoding="utf-8")
    with pytest.raises(AttemptRegistryError, match="Corrupt attempt registry"):
        AttemptRegistry(path).records()

    path.write_text("[1]\n", encoding="utf-8")
    with pytest.raises(AttemptRegistryError, match="is not an object"):
        AttemptRegistry(path).records()

    path.write_text('\n{"event": "attempt.recorded", "key": "k"}\n', encoding="utf-8")
    assert AttemptRegistry(path).keys() == ["k"]


def test_ledger_and_registry_write_failures(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(experiments.os, "write", lambda fd, data: 0)

    ledger = ExperimentLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(LedgerError, match="No se pudo escribir"):
        ledger.append("x")

    registry = AttemptRegistry(tmp_path / "attempts.jsonl")
    with pytest.raises(AttemptRegistryError, match="Could not write"):
        registry.record("k")


def test_resolve_attempts_validation_and_registry_floor(tmp_path) -> None:
    with pytest.raises(ValueError, match="minimum"):
        resolve_attempts(1, minimum=0)
    with pytest.raises(TypeError, match="integer"):
        resolve_attempts("3")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="integer"):
        resolve_attempts(True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="at least 1"):
        resolve_attempts(0)

    assert resolve_attempts(5, minimum=3) == 5
    assert resolve_attempts(2, minimum=3) == 3

    registry = AttemptRegistry(tmp_path / "attempts.jsonl")
    for key in ("a", "b", "c", "d"):
        registry.record(key)
    assert resolve_attempts(registry=registry) == 4
    assert resolve_attempts(minimum=6, registry=registry) == 6


def test_reconcile_ledger_links_reports_unresolved_reasons() -> None:
    records = [
        {"event": "experiment.completed", "run_id": "r1", "event_id": "e1"},
        {"event": "experiment.completed", "run_id": "r2", "event_id": "e2"},
        {"event": "experiment.completed", "run_id": "r2", "event_id": "e3"},
        {"event": "experiment.completed", "run_id": "r3"},
        {"event": "experiment.completed", "run_id": "r4", "event_id": "e4"},
    ]
    outbox = [
        {"backtest_run_id": "missing", "result_id": "x"},
        {"backtest_run_id": "r2", "result_id": "x"},
        {"backtest_run_id": "r3", "result_id": "x"},
        {"backtest_run_id": "r4", "result_id": "x"},
        {"backtest_run_id": "r1", "result_id": "x"},
    ]

    report = reconcile_ledger_links(outbox, records, claimed_event_ids={"e4"})

    reasons = [item["reason"] for item in report["unresolved"]]
    assert reasons == [
        "ledger_entry_missing",
        "ledger_entry_ambiguous",
        "ledger_entry_without_event_id",
        "ledger_event_already_linked",
    ]
    assert len(report["linked"]) == 1
    assert report["linked"][0]["ledger_event_id"] == "e1"
    assert report["linked"][0]["status"] == "sent"


def test_dataset_sha256_is_stable_for_same_source() -> None:
    assert dataset_sha256(synthetic_dataset()) == dataset_sha256(synthetic_dataset())
    assert dataset_sha256(synthetic_dataset()) != dataset_sha256(synthetic_dataset(generator_version="2"))
