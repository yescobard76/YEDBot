"""Cierre de B6 (señales), B8 (captura atómica) y B11 (sello de datos).

Todo corre en una raíz temporal: no se abre el 8765, no se usan sus puertos y
no se escribe en ``data/forward`` ni en ``profiles/live_8765``.

- B6: el cierre exporta a ``arms/<arm>/signals.jsonl`` las señales ejecutadas
  que existen en ``trades``, sin duplicarlas.
- B8: ``capture_session`` normaliza, valida, publica la sesión con
  ``os.replace``, reconstruye el agregado y sella manifiesto y cadena.
- B11: el cierre del brazo exige el sello de datos de la misma fecha y copia
  ``data_session_sha256``, ``dataset_id`` y ``series_id``.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from datetime import date
from pathlib import Path

import pytest

from server.config import Settings
from server.forward import capture as capture_module
from server.forward import identity, init_window, paths
from server.forward.capture import (
    CAPTURE_SESSION_SCHEMA,
    STATUS_SESSION_CAPTURED,
    STATUS_SESSION_EXCLUDED_ROLL,
    CaptureError,
    capture_session,
    capture_session_from_fixture,
    init_capture,
    load_session_manifest_strict,
    verify_capture,
)
from server.forward.identity import GENESIS
from server.forward.ledger import read_records
from server.forward.session import close_session, export_signals
from server.market import databento_fetch
from server.market.contracts import parse_contract
from server.market.synthetic import build_session
from server.timeutil import local_dt, timestamp_for

WINDOW = "IT-FORWARD-B6-B8-B11"
ARM = "control"
FIXED_CODE = {
    "sha256": "a" * 64,
    "algorithm": "sha256-tree-v1",
    "roots": ["server", "tests"],
    "files": 1,
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _base_config(path: Path) -> Path:
    payload = Settings().model_dump(mode="json")
    payload["risk"]["max_contracts"] = 8
    payload["risk"]["max_sl_ticks"] = 300
    payload["risk"]["min_stop_or_ratio"] = 0.0
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def _make_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Path:
    root = tmp_path / "forward"
    monkeypatch.setattr(paths, "FORWARD_ROOT", root)
    monkeypatch.setattr(identity, "code_identity", lambda: dict(FIXED_CODE))
    init_window.create_window(
        window_id=WINDOW,
        kind="forward",
        arms=["control", "treatment"],
        base_config=str(_base_config(tmp_path / "base.json")),
    )
    return root


def _make_trade_db(profile: Path, day: date) -> None:
    conn = sqlite3.connect(profile / "yedbot.db")
    try:
        conn.execute(
            "CREATE TABLE trades ("
            "id TEXT, mode TEXT, signal_id TEXT, symbol TEXT, direction TEXT, "
            "qty INTEGER, entry_ts INTEGER, entry_price REAL, exit_ts INTEGER, "
            "exit_price REAL, stop REAL, target REAL, pnl REAL, gross_pnl REAL, "
            "fees REAL, r_multiple REAL, risk_amount REAL, signal_type TEXT, "
            "entry_reason TEXT, exit_reason TEXT, contract TEXT, expiry TEXT, meta TEXT)"
        )
        entry = timestamp_for(day, "10:00")
        conn.execute(
            "INSERT INTO trades VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                "t-1", "paper", "s-1", "MNQ", "long", 1,
                entry, 20000.0, entry + 900, 20010.0, 19990.0, 20020.0,
                10.0, 10.0, 0.0, 1.0, 200.0, "orb", "retest", "tp",
                "MNQZ26", "2026-12-18", "{}",
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _fixture_payload(day: date, *, drop: str | None = None) -> dict:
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
    bars: list[dict] = []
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
    return {
        "start": day.isoformat(),
        "end": day.isoformat(),
        "definitions": definitions,
        "bars": bars,
    }


def _write_fixture(tmp_path: Path, day: date, *, drop: str | None = None) -> Path:
    path = tmp_path / f"fixture_{day.isoformat()}.json"
    path.write_text(json.dumps(_fixture_payload(day, drop=drop)), encoding="utf-8")
    return path


def _write_early_close_fixture(tmp_path: Path, day: date) -> Path:
    """Sesión con cierre anticipado 13:15 (2026-12-24): 255 barras por símbolo."""
    payload = _fixture_payload(day)
    limit = 13 * 60 + 15

    def before_cutoff(bar: dict) -> bool:
        moment = local_dt(int(bar["ts_event"]))
        return moment.hour * 60 + moment.minute < limit

    payload["bars"] = [bar for bar in payload["bars"] if before_cutoff(bar)]
    path = tmp_path / f"fixture_early_{day.isoformat()}.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _capture(
    root: Path,
    tmp_path: Path,
    day: date,
    *,
    captured_at: str | None = None,
) -> dict:
    return capture_session_from_fixture(
        window_id=WINDOW,
        session_date=day.isoformat(),
        fixture=_write_fixture(tmp_path, day),
        root=root,
        captured_at=captured_at or f"{day.isoformat()}T16:05:00-05:00",
    )


def _reseal(manifest: dict) -> dict:
    payload = {key: value for key, value in manifest.items() if key != "session_sha256"}
    manifest["session_sha256"] = hashlib.sha256(
        json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()
    return manifest


# --------------------------------------------------------------------------- B6


def test_close_exports_executed_signals_from_trades(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B6: un trade con signal_id produce una señal filled y verificable."""
    root = _make_window(tmp_path, monkeypatch)
    profile = root / WINDOW / "arms" / ARM / "profile"
    _make_trade_db(profile, date(2026, 12, 3))

    result = close_session(
        window_id=WINDOW, arm=ARM, session_date="2026-12-03"
    )
    assert result["ok"] is True
    assert result["valid"] is True, result.get("problems")
    record = result["record"]
    assert record["signals"]["count"] == 1

    stream = root / WINDOW / "arms" / ARM / "signals.jsonl"
    rows = [json.loads(line) for line in stream.read_text(encoding="utf-8").splitlines() if line]
    assert len(rows) == 1
    signal = rows[0]
    assert signal["schema"] == "forward-signal-v1"
    assert signal["signal_id"] == "s-1"
    assert signal["trade_id"] == "t-1"
    assert signal["session"] == "2026-12-03"
    assert signal["status"] == "filled"
    assert signal["direction"] == "long"
    assert signal["qty"] == 1
    assert signal["entry_price"] == 20000.0
    assert signal["stop"] == 19990.0
    assert signal["target"] == 20020.0

    artifact = root / WINDOW / "arms" / ARM / "sessions" / "2026-12-03" / "signals.jsonl"
    assert [json.loads(line) for line in artifact.read_text(encoding="utf-8").splitlines() if line] == rows
    assert record["artifacts"]["signals_sha256"] == _sha256(artifact)

    # Reexportar no duplica y volver a cerrar no reescribe el sello.
    exported = export_signals(window_id=WINDOW, arm=ARM, session_date="2026-12-03")
    assert exported["exported"] == 1
    assert exported["total"] == 1
    assert len(stream.read_text(encoding="utf-8").splitlines()) == 1
    again = close_session(window_id=WINDOW, arm=ARM, session_date="2026-12-03")
    assert again["ok"] is False
    assert "ya está sellada" in again["reason"]


# --------------------------------------------------------------------------- B8


def test_capture_session_is_atomic_validated_and_chained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B8: sesión publicada, validada, sellada y encadenada con el agregado."""
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "forward")
    root = tmp_path / "forward"
    init_capture(window_id=WINDOW, root=root, start="2026-12-01", end="2026-12-31")

    first = _capture(root, tmp_path, date(2026, 12, 3))
    assert first["schema"] == CAPTURE_SESSION_SCHEMA
    assert first["status"] == STATUS_SESSION_CAPTURED
    assert first["session"] == "2026-12-03"
    assert first["rows"] == 1260
    assert first["symbols"] == ["MNQ", "NQ", "ES"]
    assert first["validation"]["ok"] is True
    assert first["validation"]["aligned"] is True
    assert first["validation"]["bars_by_symbol"] == {"MNQ": 420, "NQ": 420, "ES": 420}
    assert first["validation"]["common_bars"] == 420
    assert first["rth"]["bars_expected"] == 420
    assert first["rth"]["early_close"] is None
    assert first["contracts"] == {"MNQ": "MNQZ26", "NQ": "NQZ26", "ES": "ESZ26"}
    assert first["holdout"]["accessed"] is False
    assert first["hashes"]["prev_session_sha256"] == GENESIS
    assert len(first["dataset_id"]) == 64
    assert len(first["series_id"]) == 64
    assert len(first["session_sha256"]) == 64
    assert first["captured_at_et"].startswith("2026-12-03T16:05:00")

    capture_root = root / WINDOW / "capture"
    session_dir = capture_root / "sessions" / "2026-12-03"
    assert (session_dir / "bars.csv").exists()
    assert (session_dir / "fills.jsonl").exists()
    assert (session_dir / "manifest.json").exists()
    assert (capture_root / "fills.jsonl").exists()

    aggregate = capture_root / "bars_forward.csv"
    lines = aggregate.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "timestamp,symbol,open,high,low,close,volume,contract,expiry"
    assert len(lines) == 1 + 1260
    assert not list(capture_root.glob("*.tmp"))

    report = verify_capture(window_id=WINDOW, root=root)
    assert report["ok"] is True, report["errors"]
    manifest = json.loads((capture_root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "captured"
    assert manifest["streams"]["bars"]["rows"] == 1260
    assert manifest["streams"]["bars"]["sha256"] == _sha256(aggregate)
    assert manifest["fills"]["rows"] == 0
    assert manifest["sessions"]["count"] == 1
    assert manifest["sessions"]["list"] == ["2026-12-03"]
    assert load_session_manifest_strict(
        window_id=WINDOW, session_date="2026-12-03", root=root
    )["session_sha256"] == first["session_sha256"]

    second = _capture(root, tmp_path, date(2026, 12, 4))
    assert second["hashes"]["prev_session_sha256"] == first["session_sha256"]
    assert len(aggregate.read_text(encoding="utf-8").splitlines()) == 1 + 2520
    manifest = json.loads((capture_root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["sessions"]["count"] == 2
    assert manifest["sessions"]["list"] == ["2026-12-03", "2026-12-04"]
    assert verify_capture(window_id=WINDOW, root=root)["ok"] is True

    with pytest.raises(CaptureError, match="ya está capturada"):
        _capture(root, tmp_path, date(2026, 12, 3))


def test_capture_session_marks_roll_sessions_as_excluded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B8: la sesión de roll se sella como ``excluded_roll``."""
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "forward")
    root = tmp_path / "forward"
    init_capture(window_id=WINDOW, root=root, start="2026-12-01", end="2026-12-31")

    # Z26 vence el 2026-12-18; su roll (vencimiento − 8 días) es el 12-10.
    manifest = _capture(root, tmp_path, date(2026, 12, 10))
    assert manifest["status"] == STATUS_SESSION_EXCLUDED_ROLL
    assert manifest["contracts"]["MNQ"] == "MNQZ26"
    assert verify_capture(window_id=WINDOW, root=root)["ok"] is True
    assert load_session_manifest_strict(
        window_id=WINDOW, session_date="2026-12-10", root=root
    )["status"] == STATUS_SESSION_EXCLUDED_ROLL


def test_capture_session_supports_early_close(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B8: el cierre anticipado ajusta la sesión a 255 barras por símbolo."""
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "forward")
    root = tmp_path / "forward"
    init_capture(window_id=WINDOW, root=root, start="2026-12-01", end="2026-12-31")
    day = date(2026, 12, 24)
    manifest = capture_session_from_fixture(
        window_id=WINDOW,
        session_date=day.isoformat(),
        fixture=_write_early_close_fixture(tmp_path, day),
        root=root,
        captured_at="2026-12-24T13:20:00-05:00",
    )
    assert manifest["status"] == STATUS_SESSION_CAPTURED
    assert manifest["rows"] == 765
    assert manifest["rth"] == {
        "start": "09:00",
        "end": "13:14",
        "bars_expected": 255,
        "early_close": "13:15",
    }
    assert manifest["validation"]["bars_by_symbol"] == {
        "MNQ": 255,
        "NQ": 255,
        "ES": 255,
    }
    assert verify_capture(window_id=WINDOW, root=root)["ok"] is True
    assert load_session_manifest_strict(
        window_id=WINDOW, session_date=day.isoformat(), root=root
    )["rows"] == 765


def test_capture_session_failure_leaves_no_partial_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B8: ni una validación fallida ni un fallo posterior dejan restos."""
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "forward")
    root = tmp_path / "forward"
    init_capture(window_id=WINDOW, root=root, start="2026-12-01", end="2026-12-31")
    _capture(root, tmp_path, date(2026, 12, 3))

    capture_root = root / WINDOW / "capture"
    aggregate = capture_root / "bars_forward.csv"
    before_bars = aggregate.read_bytes()
    before_manifest = (capture_root / "manifest.json").read_bytes()
    before_fills = (capture_root / "fills.jsonl").read_bytes()

    broken = _write_fixture(tmp_path, date(2026, 12, 4), drop="ESZ29")
    with pytest.raises(ValueError, match="Faltan definiciones"):
        capture_session(
            window_id=WINDOW,
            session_date="2026-12-04",
            definition_records=json.loads(broken.read_text(encoding="utf-8"))["definitions"],
            bar_records=json.loads(broken.read_text(encoding="utf-8"))["bars"],
            source={"provider": "fixture", "path": str(broken)},
            root=root,
            captured_at="2026-12-04T16:05:00-05:00",
        )
    assert not (capture_root / "sessions" / "2026-12-04").exists()
    assert aggregate.read_bytes() == before_bars
    assert (capture_root / "manifest.json").read_bytes() == before_manifest
    assert (capture_root / "fills.jsonl").read_bytes() == before_fills

    def _explode(*args, **kwargs):
        raise RuntimeError("fallo simulado al refrescar el manifiesto")

    monkeypatch.setattr(capture_module, "_refresh_capture_manifest", _explode)
    with pytest.raises(RuntimeError, match="fallo simulado"):
        _capture(root, tmp_path, date(2026, 12, 4))
    assert not (capture_root / "sessions" / "2026-12-04").exists()
    assert aggregate.read_bytes() == before_bars
    assert (capture_root / "manifest.json").read_bytes() == before_manifest
    assert (capture_root / "fills.jsonl").read_bytes() == before_fills


def test_capture_session_rejects_backfill(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B8/I4: la captura debe ocurrir el mismo día ET de la sesión."""
    monkeypatch.setattr(paths, "FORWARD_ROOT", tmp_path / "forward")
    root = tmp_path / "forward"
    init_capture(window_id=WINDOW, root=root, start="2026-12-01", end="2026-12-31")

    with pytest.raises(CaptureError, match="no prospective"):
        _capture(
            root,
            tmp_path,
            date(2026, 12, 3),
            captured_at="2026-12-04T16:05:00-05:00",
        )
    with pytest.raises(CaptureError, match="antes del cierre"):
        _capture(
            root,
            tmp_path,
            date(2026, 12, 3),
            captured_at="2026-12-03T15:00:00-05:00",
        )
    assert not (root / WINDOW / "capture" / "sessions" / "2026-12-03").exists()


# -------------------------------------------------------------------------- B11


def test_close_session_binds_data_session_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B11: el sello del brazo copia y valida el sello de datos."""
    root = _make_window(tmp_path, monkeypatch)
    profile = root / WINDOW / "arms" / ARM / "profile"
    _make_trade_db(profile, date(2026, 12, 3))
    init_capture(window_id=WINDOW, root=root, start="2026-12-01", end="2026-12-31")
    data = _capture(root, tmp_path, date(2026, 12, 3))

    result = close_session(window_id=WINDOW, arm=ARM, session_date="2026-12-03")
    assert result["valid"] is True, result.get("problems")
    record = result["record"]
    assert record["data_session_sha256"] == data["session_sha256"]
    assert record["dataset_id"] == data["dataset_id"]
    assert record["series_id"] == data["series_id"]
    assert len(record["data_session_sha256"]) == 64
    assert record["signals"]["count"] == 1

    closed = [
        item
        for item in read_records(root / WINDOW / "arms" / ARM / "ledger.jsonl")
        if item["event"] == "SESSION_CLOSED"
    ]
    assert closed
    assert closed[-1]["detail"]["data_session_sha256"] == data["session_sha256"]


def test_close_session_is_invalid_when_data_seal_is_tampered(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B11: un dataset_id que no casa con las barras invalida el cierre."""
    root = _make_window(tmp_path, monkeypatch)
    profile = root / WINDOW / "arms" / ARM / "profile"
    _make_trade_db(profile, date(2026, 12, 3))
    init_capture(window_id=WINDOW, root=root, start="2026-12-01", end="2026-12-31")
    _capture(root, tmp_path, date(2026, 12, 3))

    session_manifest = (
        root / WINDOW / "capture" / "sessions" / "2026-12-03" / "manifest.json"
    )
    payload = json.loads(session_manifest.read_text(encoding="utf-8"))
    payload["dataset_id"] = "0" * 64
    session_manifest.write_text(
        json.dumps(_reseal(payload), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    result = close_session(window_id=WINDOW, arm=ARM, session_date="2026-12-03")
    assert result["valid"] is False
    assert any("dataset_id" in problem for problem in result["problems"])
    sealed = json.loads(
        (root / WINDOW / "arms" / ARM / "sessions" / "2026-12-03.json").read_text(
            encoding="utf-8"
        )
    )
    assert sealed["reason"] == "sello de datos"
    assert sealed["data_session_sha256"] is None
    assert sealed["session_sha256"]


def test_close_session_is_invalid_without_data_seal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B11: con captura inicializada, una sesión de datos ausente invalida."""
    root = _make_window(tmp_path, monkeypatch)
    profile = root / WINDOW / "arms" / ARM / "profile"
    _make_trade_db(profile, date(2026, 12, 3))
    init_capture(window_id=WINDOW, root=root, start="2026-12-01", end="2026-12-31")
    _capture(root, tmp_path, date(2026, 12, 3))
    shutil.rmtree(root / WINDOW / "capture" / "sessions" / "2026-12-03")

    result = close_session(window_id=WINDOW, arm=ARM, session_date="2026-12-03")
    assert result["valid"] is False
    assert any("falta el sello de datos" in problem for problem in result["problems"])
    sealed = json.loads(
        (root / WINDOW / "arms" / ARM / "sessions" / "2026-12-03.json").read_text(
            encoding="utf-8"
        )
    )
    assert sealed["reason"] == "sello de datos"
    assert sealed["data_session_sha256"] is None
