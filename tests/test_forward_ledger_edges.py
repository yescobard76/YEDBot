"""Edge cases for the chained forward ledger."""

from __future__ import annotations

import pytest

from server.forward import ledger as ledger_module
from server.forward.ledger import (
    Ledger,
    LedgerError,
    _FileLock,
    canonical_bytes,
    derive_status,
    has_incomplete_tail,
    lock_path,
    read_records,
    record_sha256,
    verify_chain,
)

WINDOW = "TEST-LEDGER"
ARM = "control"


def test_read_records_handles_missing_empty_and_incomplete_tail(tmp_path) -> None:
    path = tmp_path / "ledger.jsonl"
    assert read_records(path) == []
    assert has_incomplete_tail(path) is False

    path.write_text("", encoding="utf-8")
    assert read_records(path) == []
    assert has_incomplete_tail(path) is False

    path.write_text('{"event": "A"}\n{"event": "B"}\n', encoding="utf-8")
    assert [record["event"] for record in read_records(path)] == ["A", "B"]
    assert has_incomplete_tail(path) is False

    path.write_text('{"event": "A"}\n{"event": "B"', encoding="utf-8")
    assert [record["event"] for record in read_records(path)] == ["A"]
    assert has_incomplete_tail(path) is True


def test_read_records_rejects_invalid_json_and_non_objects(tmp_path) -> None:
    path = tmp_path / "ledger.jsonl"
    path.write_text("not json\n", encoding="utf-8")
    with pytest.raises(LedgerError, match="no es JSON"):
        read_records(path)

    path.write_text("[1, 2]\n", encoding="utf-8")
    with pytest.raises(LedgerError, match="no es un objeto JSON"):
        read_records(path)

    path.write_text('\n{"event": "A"}\n\n', encoding="utf-8")
    assert [record["event"] for record in read_records(path)] == ["A"]


def test_verify_chain_reports_seq_prev_and_sha_problems() -> None:
    record = {
        "schema": "forward-ledger-v1",
        "seq": 1,
        "ts": "2026-12-01T00:00:00Z",
        "window_id": WINDOW,
        "arm": ARM,
        "event": "ARM_STARTED",
        "detail": {},
        "prev_sha256": "0" * 64,
    }
    record["sha256"] = record_sha256(record)
    assert verify_chain([record]) == []

    bad_seq = {**record, "seq": 2}
    bad_seq["sha256"] = record_sha256(bad_seq)
    assert any("seq 2" in problem for problem in verify_chain([bad_seq]))

    bad_prev = {**record, "prev_sha256": "f" * 64}
    bad_prev["sha256"] = record_sha256(bad_prev)
    assert any("prev_sha256 roto" in problem for problem in verify_chain([bad_prev]))

    bad_sha = {**record, "sha256": "0" * 64}
    assert any("sha256 distinto" in problem for problem in verify_chain([bad_sha]))


def test_derive_status_precedence() -> None:
    assert derive_status([]) == "INICIADA"
    assert derive_status([{"event": "ARM_LISTENING"}]) == "INICIADA"
    assert derive_status([{"event": "SESSION_CLOSED"}]) == "ACTIVA"
    assert derive_status([{"event": "SESSION_CLOSED"}, {"event": "STOPPED"}]) == "DETENIDA"
    assert derive_status([{"event": "STOPPED"}, {"event": "VIOLATION"}]) == "NO_VALIDA"
    assert derive_status([{"event": "INTEGRITY_FAIL"}]) == "NO_VALIDA"


def test_ledger_init_rejects_corrupt_chain(tmp_path) -> None:
    path = tmp_path / "ledger.jsonl"
    path.write_text('{"event": "A", "seq": 1, "prev_sha256": "0", "sha256": "bad"}\n', encoding="utf-8")
    with pytest.raises(LedgerError, match="ledger corrupto"):
        Ledger(path, WINDOW, ARM)


def test_ledger_append_rejects_incomplete_tail_and_corrupt_chain(tmp_path) -> None:
    path = tmp_path / "ledger.jsonl"
    ledger = Ledger(path, WINDOW, ARM)
    ledger.append("ARM_LISTENING", {"port": 8775})
    with path.open("ab") as handle:
        handle.write(b'{"event": "half"')
    with pytest.raises(LedgerError, match="cola incompleta"):
        ledger.append("STOPPED")

    corrupt = tmp_path / "corrupt.jsonl"
    corrupt.write_text('{"event": "A", "seq": 1, "prev_sha256": "0", "sha256": "bad"}\n', encoding="utf-8")
    with pytest.raises(LedgerError, match="ledger corrupto"):
        Ledger(corrupt, WINDOW, ARM).append("STOPPED")


def test_ledger_append_chains_records_and_uses_custom_timestamp(tmp_path) -> None:
    path = tmp_path / "ledger.jsonl"
    ledger = Ledger(path, WINDOW, ARM)
    first = ledger.append("ARM_LISTENING", ts="2026-12-01T09:00:00Z")
    second = ledger.append("STOPPED", {"reason": "test"})

    assert first["seq"] == 1
    assert first["ts"] == "2026-12-01T09:00:00Z"
    assert second["seq"] == 2
    assert second["prev_sha256"] == first["sha256"]
    assert verify_chain(read_records(path)) == []
    assert lock_path(path) == path.with_suffix(".jsonl.lock")


def test_file_lock_creates_lock_file_and_times_out(tmp_path, monkeypatch) -> None:
    path = tmp_path / "nested" / "ledger.jsonl.lock"
    monkeypatch.setattr(ledger_module, "LOCK_TIMEOUT_SECONDS", 0.05)

    with _FileLock(path):
        assert path.exists()
        with pytest.raises(LedgerError, match="timeout esperando el lock"), _FileLock(path):
            pass

    assert path.read_bytes() == b"\0"
    with _FileLock(path):
        pass


def test_canonical_bytes_is_sorted_and_compact() -> None:
    assert canonical_bytes({"b": 1, "a": 2}) == b'{"a":2,"b":1}'
