"""Tests for the append-only attempt registry used by DSR."""

from __future__ import annotations

from pathlib import Path

import pytest

from server.experiments import (
    AttemptRegistry,
    AttemptRegistryError,
    resolve_attempts,
)


def test_attempt_registry_records_unique_keys_and_is_idempotent(tmp_path: Path):
    path = tmp_path / "attempts.jsonl"
    registry = AttemptRegistry(path)
    assert registry.count() == 0
    assert registry.keys() == []

    first = registry.record("H-1", title="First idea", description="Try ORB")
    second = registry.record("H-1", title="Duplicate")
    assert second == first
    assert registry.count() == 1
    assert registry.keys() == ["H-1"]
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1

    registry.record("H-2", title="Second idea")
    assert registry.count() == 2
    assert registry.keys() == ["H-1", "H-2"]
    assert len(path.read_text(encoding="utf-8").splitlines()) == 2


def test_attempt_registry_rejects_bad_keys_and_corrupt_files(tmp_path: Path):
    registry = AttemptRegistry(tmp_path / "attempts.jsonl")
    with pytest.raises(AttemptRegistryError, match="empty"):
        registry.record("   ")
    with pytest.raises(AttemptRegistryError, match="newlines"):
        registry.record("H-1\nH-2")

    bad = tmp_path / "bad.jsonl"
    bad.write_text("{not json}\n", encoding="utf-8")
    with pytest.raises(AttemptRegistryError, match="Corrupt"):
        AttemptRegistry(bad).records()


def test_attempt_registry_uses_environment_path(tmp_path: Path, monkeypatch):
    target = tmp_path / "env-attempts.jsonl"
    monkeypatch.setenv("YED_ATTEMPT_REGISTRY", str(target))
    registry = AttemptRegistry()
    assert registry.path == target
    registry.record("H-ENV")
    assert AttemptRegistry().count() == 1


def test_resolve_attempts_uses_registry_and_floor(tmp_path: Path):
    registry = AttemptRegistry(tmp_path / "attempts.jsonl")
    assert resolve_attempts(registry=registry) == 1
    for key in ("H-1", "H-2", "H-3"):
        registry.record(key)
    assert resolve_attempts(registry=registry) == 3
    assert resolve_attempts(2, registry=registry) == 2
    assert resolve_attempts(2, minimum=4, registry=registry) == 4
    assert resolve_attempts(registry=registry, minimum=5) == 5

    with pytest.raises(ValueError, match="at least 1"):
        resolve_attempts(0)
    with pytest.raises(TypeError, match="integer"):
        resolve_attempts(True)
    with pytest.raises(ValueError, match="minimum"):
        resolve_attempts(minimum=0)
