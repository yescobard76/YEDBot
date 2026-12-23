"""Tests del frente de barras en vivo (2026-12-14).

Cubren validación, deduplicación, roll, corte de conexión del cliente y
paridad de la sombra contra el replay del mismo día. La DB se abre solo en
mode=ro; ninguna prueba escribe en ella.
"""

from __future__ import annotations

import http.client
import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from var.live_feed.bridge import build_server  # noqa: E402
from var.live_feed.feed_core import BarError, BarStore, normalize_bar  # noqa: E402

DB = ROOT / "profiles" / "live_8765" / "yedbot.db"
DATA_FILE = ROOT / "data" / "real" / "bars_mnq_nq_es_1m_2023_2026.csv"
needs_data = pytest.mark.skipif(
    not DATA_FILE.is_file(),
    reason="needs local real market data (data/real/bars_mnq_nq_es_1m_2023_2026.csv)",
)


def bar(**overrides):
    base = {
        "symbol": "MNQ",
        "contract": "MNQZ26",
        "ts_et": "2026-12-14 09:31:00",
        "open": 25000.0,
        "high": 25010.0,
        "low": 24995.0,
        "close": 25005.0,
        "volume": 123.0,
        "closed": True,
        "source": "test",
    }
    base.update(overrides)
    return base


def test_normalize_accepts_closed_bar_and_uses_new_york_time():
    record = normalize_bar(bar())
    assert record["session"] == "2026-12-14"
    assert record["ts_et"] == "2026-12-14 09:31:00"
    assert record["expiry"] == "2026-12-18"
    assert record["symbol"] == "MNQ"


@pytest.mark.parametrize(
    "payload, code",
    [
        (bar(ts_et="2026-12-14 09:31:30"), "not_minute"),
        (bar(ts_et="14/12/2026 09:31"), "bad_timestamp"),
        (bar(high=24990.0), "bad_ohlc"),
        (bar(symbol="CL"), "bad_symbol"),
        (bar(closed=False), "bar_not_closed"),
        (bar(contract="MNQZ26", ts_et="2026-12-21 10:00:00"), "expired_contract"),
    ],
)
def test_normalize_rejects_bad_bars(payload, code):
    with pytest.raises(BarError) as exc:
        normalize_bar(payload, now=time.time() + 30 * 86400)
    assert exc.value.code == code


def test_store_deduplicates_and_reports_conflicts(tmp_path):
    store = BarStore(tmp_path / "bars.jsonl", tmp_path / "state.json")
    assert store.add(bar())["status"] == "accepted"
    assert store.add(bar())["status"] == "duplicate"
    changed = store.add(bar(close=25006.0))
    assert changed["status"] == "rejected" and changed["code"] == "conflict"
    assert len((tmp_path / "bars.jsonl").read_text(encoding="utf-8").splitlines()) == 1
    snapshot = store.snapshot()
    assert snapshot["bars"]["MNQ"] == 1
    assert snapshot["conflicts"] == 1


def test_contract_roll_is_recorded(tmp_path):
    store = BarStore(tmp_path / "bars.jsonl", tmp_path / "state.json")
    later = time.time() + 5 * 86400
    store.add(bar(contract="MNQZ26", ts_et="2026-12-14 10:00:00"), now=later)
    store.add(bar(contract="MNQH27", ts_et="2026-12-15 10:00:00"), now=later)
    rolls = store.snapshot()["rolls"]
    assert len(rolls) == 1
    assert rolls[0]["from"] == "MNQZ26" and rolls[0]["to"] == "MNQH27"


def test_bridge_survives_client_disconnect_and_reconnect(tmp_path):
    store = BarStore(tmp_path / "bars.jsonl", tmp_path / "state.json")
    server = build_server("127.0.0.1", 0, store)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    port = server.server_address[1]
    try:
        # Corte a mitad de petición: el cliente se va sin terminar el cuerpo.
        sock = socket.create_connection(("127.0.0.1", port), timeout=3)
        sock.sendall(
            b"POST /v1/bars HTTP/1.1\r\nHost: localhost\r\nContent-Length: 500\r\n\r\n"
            b'{"symbol":"MN'
        )
        sock.close()
        time.sleep(0.2)

        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        conn.request("GET", "/health")
        health = conn.getresponse()
        assert health.status == 200 and json.loads(health.read())["ok"] is True
        conn.close()

        # Reconexión: la barra válida entra y se guarda.
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        body = json.dumps(bar())
        conn.request("POST", "/v1/bars", body=body, headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        payload = json.loads(response.read())
        conn.close()
        assert response.status == 200 and payload["accepted"] == 1
        assert store.snapshot()["bars"]["MNQ"] == 1
    finally:
        server.shutdown()
        server.server_close()


def test_store_reloads_journal_without_duplicating(tmp_path):
    """Reiniciar el puente no vuelve a aceptar la misma barra."""
    journal = tmp_path / "bars.jsonl"
    first = BarStore(journal, tmp_path / "state.json")
    assert first.add(bar())["status"] == "accepted"
    second = BarStore(journal, tmp_path / "state.json")
    assert second.snapshot()["bars"]["MNQ"] == 1
    assert second.add(bar())["status"] == "duplicate"
    assert len(journal.read_text(encoding="utf-8").splitlines()) == 1


@needs_data
def test_shadow_primes_last_session_and_does_not_repeat_signals(tmp_path):
    """Reiniciar la sombra recupera la sesión y no duplica la señal."""
    from var.live_feed.parity_check import load_day
    from var.live_feed.shadow import last_session_records
    from var.live_feed.shadow_core import ShadowCore, load_settings

    rows = load_day(ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv", "2026-06-17")
    for row in rows:
        row["session"] = "2026-06-17"
        row["contract"] = "MNQU26"
    older = dict(rows[0])
    older["ts"] = rows[0]["ts"] - 86400
    older["session"] = "2026-06-16"
    journal = tmp_path / "bars.jsonl"
    journal.write_text(
        "\n".join(json.dumps(r) for r in [older] + rows) + "\n", encoding="utf-8"
    )

    primed = last_session_records(journal)
    assert {r["session"] for r in primed} == {"2026-06-17"}

    settings = load_settings(ROOT / "profiles/live_8765/config.json")
    core = ShadowCore(settings, ROOT / "profiles/live_8765/config.json")
    for record in primed:
        core.feed(record)
    assert list(core.signals) == ["2026-06-17-short-1781719200"]

    restarted = ShadowCore(settings, ROOT / "profiles/live_8765/config.json")
    restarted.mark_seen(set(core.signals))
    for record in primed:
        restarted.feed(record)
    assert restarted.signals == {}


def test_last_session_records_stops_at_end_offset(tmp_path):
    from var.live_feed.shadow import last_session_records

    journal = tmp_path / "bars.jsonl"
    first = {"session": "2026-06-17", "ts": 100, "symbol": "NQ"}
    journal.write_text(json.dumps(first) + "\n", encoding="utf-8")
    offset = journal.stat().st_size
    with journal.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"session": "2026-06-17", "ts": 160, "symbol": "NQ"}) + "\n")
    records = last_session_records(journal, end_offset=offset)
    assert [r["ts"] for r in records] == [100]


def test_shadow_restart_tails_bars_appended_during_priming(tmp_path, monkeypatch):
    from var.live_feed import shadow

    journal = tmp_path / "bars.jsonl"
    first = {"session": "2026-06-17", "ts": 100, "symbol": "NQ"}
    journal.write_text(json.dumps(first) + "\n", encoding="utf-8")
    offset = journal.stat().st_size

    def fake_last_session_records(path, end_offset=None):
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"session": "2026-06-17", "ts": 160, "symbol": "NQ"}) + "\n")
        assert end_offset == offset
        return [first]

    class FakeCore:
        def __init__(self):
            self.day = "2026-06-17"
            self.seen_ids = set()

        def mark_seen(self, ids):
            self.seen_ids.update(ids)

        def feed(self, record):
            return []

        def status(self):
            return {"session": self.day}

    monkeypatch.setattr(shadow, "last_session_records", fake_last_session_records)
    core = FakeCore()
    got = shadow.prime_session(
        core, journal, tmp_path / "signals.jsonl", tmp_path / "state.json", lambda s: None
    )
    assert got == offset
    fh = shadow._open_source(journal, False, got)
    try:
        lines = fh.readlines()
    finally:
        fh.close()
    assert [json.loads(line)["ts"] for line in lines] == [160]


def test_bridge_does_not_retry_poison_bars(tmp_path):
    """Una barra inválida se rechaza con 200 y detalle: no se reintenta."""
    store = BarStore(tmp_path / "bars.jsonl", tmp_path / "state.json")
    server = build_server("127.0.0.1", 0, store)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    port = server.server_address[1]
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        body = json.dumps(bar(symbol="CL"))
        conn.request("POST", "/v1/bars", body=body, headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        payload = json.loads(response.read())
        conn.close()
        assert response.status == 200
        assert payload["ok"] is False and payload["rejected"][0]["code"] == "bad_symbol"
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.skipif(
    not (DATA_FILE.is_file() and DB.is_file()),
    reason="needs local real market data and live DB (data/real, profiles/live_8765/yedbot.db)",
)
def test_shadow_parity_matches_replay_without_writing_db(tmp_path):
    before = os.stat(DB).st_mtime_ns
    report_path = tmp_path / "parity.json"
    result = subprocess.run(
        [
            sys.executable,
            "var/live_feed/parity_check.py",
            "--date",
            "2026-06-17",
            "--report",
            str(report_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["ok"] is True
    assert "2026-06-17-short-1781719200" in report["matched"]
    assert os.stat(DB).st_mtime_ns == before
