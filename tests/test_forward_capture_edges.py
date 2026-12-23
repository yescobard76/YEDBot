"""Edge cases for forward capture: validation, verification and sealing."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from server.config import Settings
from server.forward import capture as capture_module
from server.forward.capture import (
    BAR_HEADER,
    CAPTURE_SESSION_SCHEMA,
    CaptureError,
    _as_date,
    _as_int,
    _atomic_write,
    _json_file,
    _manifest_hash,
    _parse_captured_at,
    _rebuild_aggregates,
    _replace_validated_bars,
    _resolve_stream,
    _restore_bytes,
    _rows,
    _session_dirs,
    _stream,
    _window_identity,
    capture_paths,
    capture_session,
    capture_session_from_databento,
    guard_session_date,
    init_capture,
    load_manifest_strict,
    load_session_manifest_strict,
    main,
    validate_bars_file,
    verify_capture,
)
from server.market import databento_fetch
from server.market.contracts import parse_contract
from server.market.synthetic import build_session

WINDOW = "TEST-CAPTURE-EDGES"
VALID_ROW = "2026-12-01T09:00:00-05:00,MNQ,20000,20001,19999,20000,1,MNQZ26,2026-12-18"


def _write_bars(path: Path, rows: list[str]) -> Path:
    path.write_text(",".join(BAR_HEADER) + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return path


def _init(tmp_path: Path) -> dict:
    return init_capture(window_id=WINDOW, root=tmp_path, start="2026-12-01", end="2026-12-31")


def _reseal(manifest: dict) -> dict:
    manifest["manifest_sha256"] = _manifest_hash(manifest)
    return manifest


def _write_manifest(root: Path, payload: dict) -> None:
    capture_paths(root, WINDOW).manifest.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _fixture_payload(day: date) -> dict:
    definitions = []
    for index, code in enumerate(databento_fetch.FORWARD_EXPECTED_CODES):
        spec = parse_contract(code)
        definitions.append(
            {
                "raw_symbol": code,
                "symbol": code,
                "instrument_id": 5000 + index,
                "expiration": spec.expiry.isoformat(),
            }
        )
    parsed = databento_fetch.parse_definitions(
        definitions, databento_fetch.FORWARD_EXPECTED_CODES
    )
    session = build_session(day, Settings())
    bars = []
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
    return {"start": day.isoformat(), "end": day.isoformat(), "definitions": definitions, "bars": bars}


def _capture(root: Path, tmp_path: Path, day: date) -> dict:
    fixture = tmp_path / f"fixture_{day.isoformat()}.json"
    fixture.write_text(json.dumps(_fixture_payload(day)), encoding="utf-8")
    return capture_session(
        window_id=WINDOW,
        session_date=day.isoformat(),
        definition_records=json.loads(fixture.read_text(encoding="utf-8"))["definitions"],
        bar_records=json.loads(fixture.read_text(encoding="utf-8"))["bars"],
        source={"provider": "fixture"},
        root=root,
        captured_at=f"{day.isoformat()}T16:05:00-05:00",
    )


def test_as_date_as_int_and_guard_session_date_edges() -> None:
    assert _as_date(date(2026, 12, 1)) == date(2026, 12, 1)
    assert _as_date("2026-12-01") == date(2026, 12, 1)
    with pytest.raises(CaptureError, match="fecha inválida"):
        _as_date("bad")
    assert _as_int("3") == 3
    assert _as_int("bad", default=7) == 7
    assert _as_int(None, default=7) == 7

    with pytest.raises(CaptureError, match="muestra prohibida W1-W6"):
        guard_session_date("2025-06-01")
    with pytest.raises(CaptureError, match="fuera de la ventana forward"):
        guard_session_date("2026-11-20")
    with pytest.raises(CaptureError, match="no es una sesión de trading"):
        guard_session_date("2026-12-05")


def test_atomic_write_cleans_temp_file_on_replace_error(tmp_path, monkeypatch) -> None:
    def fail_replace(src, dst):
        raise OSError("replace failed")

    monkeypatch.setattr(capture_module.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        _atomic_write(tmp_path / "x.bin", b"data")
    assert list(tmp_path.glob(".forward-capture-*.tmp")) == []


def test_validate_bars_file_error_paths(tmp_path) -> None:
    missing = tmp_path / "missing.csv"
    assert any("faltan barras" in error for error in validate_bars_file(missing))

    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    assert any("no tiene cabecera" in error for error in validate_bars_file(empty))

    wrong_header = tmp_path / "header.csv"
    wrong_header.write_text("a,b\n1,2\n", encoding="utf-8")
    assert any("cabecera de barras inesperada" in error for error in validate_bars_file(wrong_header))

    cases = [
        (["2026-12-01T09:00:00-05:00,MNQ,1"], "columnas"),
        (["2026-12-01T09:00:00-05:00,CL,20000,20001,19999,20000,1,MNQZ26,2026-12-18"], "símbolo no permitido"),
        (["bad,MNQ,20000,20001,19999,20000,1,MNQZ26,2026-12-18"], "timestamp inválido"),
        ([VALID_ROW, VALID_ROW], "timestamp duplicado"),
        (["2026-12-01T09:00:00-05:00,MNQ,abc,20001,19999,20000,1,MNQZ26,2026-12-18"], "open no numérico"),
        (["2026-12-01T09:00:00-05:00,MNQ,0,20001,19999,20000,1,MNQZ26,2026-12-18"], "open inválido"),
        (["2026-12-01T09:00:00-05:00,MNQ,20000,20001,19999,20000,abc,MNQZ26,2026-12-18"], "volume no numérico"),
        (["2026-12-01T09:00:00-05:00,MNQ,20000,20001,19999,20000,-1,MNQZ26,2026-12-18"], "volume inválido"),
        (["2026-11-20T09:00:00-05:00,MNQ,20000,20001,19999,20000,1,MNQZ26,2026-12-18"], "fuera de la ventana"),
    ]
    for index, (rows, message) in enumerate(cases):
        path = _write_bars(tmp_path / f"case{index}.csv", rows)
        errors = validate_bars_file(path)
        assert any(message in error for error in errors), (message, errors)

    blank = _write_bars(tmp_path / "blank.csv", [VALID_ROW, " , , "])
    assert validate_bars_file(blank) == []


def test_rows_and_stream_errors(tmp_path) -> None:
    jsonl = tmp_path / "stream.jsonl"
    jsonl.write_text('{"a": 1}\nnot json\n[1]\n\n', encoding="utf-8")
    count, header, errors = _rows(jsonl, "jsonl")
    assert count == 3
    assert header == []
    assert len(errors) == 2

    directory = tmp_path / "dir.csv"
    directory.mkdir()
    count, header, errors = _rows(directory, "csv")
    assert count == 0
    assert any("no se puede leer CSV" in error for error in errors)

    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    assert any("CSV sin cabecera" in error for error in _rows(empty, "csv")[2])

    bad_cols = tmp_path / "cols.csv"
    bad_cols.write_text("a,b\n1\n", encoding="utf-8")
    assert any("columnas" in error for error in _rows(bad_cols, "csv")[2])

    paths_obj = capture_paths(tmp_path, WINDOW)
    with pytest.raises(CaptureError, match="falta el stream"):
        _stream(tmp_path / "missing.jsonl", kind="signals", arm="control", fmt="jsonl")
    with pytest.raises(CaptureError, match="no es JSON"):
        _stream(jsonl, kind="signals", arm="control", fmt="jsonl")
    with pytest.raises(CaptureError, match="cabecera"):
        _stream(empty, kind="bars", arm=None, fmt="csv", header=BAR_HEADER)
    with pytest.raises(CaptureError, match="fuera de capture"):
        _resolve_stream(paths_obj, "../escape.csv")


def test_verify_capture_manifest_error_paths(tmp_path) -> None:
    _init(tmp_path)
    manifest_path = capture_paths(tmp_path, WINDOW).manifest

    manifest_path.write_text("{bad", encoding="utf-8")
    report = verify_capture(window_id=WINDOW, root=tmp_path)
    assert report["ok"] is False
    assert any("manifiesto inválido" in error for error in report["errors"])

    manifest_path.write_text("[]", encoding="utf-8")
    report = verify_capture(window_id=WINDOW, root=tmp_path)
    assert any("objeto JSON" in error for error in report["errors"])

    manifest_path.write_text("{}", encoding="utf-8")
    report = verify_capture(window_id=WINDOW, root=tmp_path)
    joined = "; ".join(report["errors"])
    assert "schema inesperado" in joined
    assert "window_id del manifiesto no coincide" in joined
    assert "manifest_sha256 no coincide" in joined
    assert "manifest.window debe ser un objeto" in joined
    assert "manifest.holdout debe ser un objeto" in joined
    assert "manifest.streams debe ser un objeto" in joined
    assert "status de captura no reconocido" in joined

    _init(tmp_path / "second")
    base = json.loads(capture_paths(tmp_path / "second", WINDOW).manifest.read_text(encoding="utf-8"))
    tampered = json.loads(json.dumps(base))
    tampered["schema"] = "otro"
    tampered["window_id"] = "OTRA"
    tampered["window"] = "bad"
    tampered["holdout"] = {"sealed": False, "accessed": True, "start": "x", "end": "y"}
    tampered["streams"] = "bad"
    tampered["status"] = "weird"
    _write_manifest(tmp_path / "second", _reseal(tampered))
    report = verify_capture(window_id=WINDOW, root=tmp_path / "second")
    joined = "; ".join(report["errors"])
    assert "schema inesperado" in joined
    assert "window_id del manifiesto no coincide" in joined
    assert "ventana del manifiesto inválida" in joined
    assert "holdout.sealed debe ser true" in joined
    assert "holdout.accessed debe ser false" in joined
    assert "los límites del holdout del manifiesto no coinciden" in joined
    assert "manifest.streams debe ser un objeto" in joined
    assert "faltan streams" in joined
    assert "status de captura no reconocido" in joined


def test_verify_capture_stream_and_fills_errors(tmp_path) -> None:
    root = tmp_path / "streams"
    _init(root)
    paths_obj = capture_paths(root, WINDOW)
    base = json.loads(paths_obj.manifest.read_text(encoding="utf-8"))

    def check(mutate, expected: str) -> None:
        payload = json.loads(json.dumps(base))
        mutate(payload)
        _write_manifest(root, _reseal(payload))
        report = verify_capture(window_id=WINDOW, root=root)
        assert any(expected in error for error in report["errors"]), (expected, report["errors"])

    check(lambda p: p["streams"].update({"extra": {}}), "streams no declarados")
    check(lambda p: p["streams"].update({"bars": "bad"}), "entrada de stream inválida")
    check(lambda p: p["streams"]["bars"].update({"path": ""}), "falta path")
    check(lambda p: p["streams"]["bars"].update({"path": "../escape.csv"}), "fuera de capture")
    check(lambda p: p["streams"]["bars"].update({"path": "missing.csv"}), "falta missing.csv")
    check(lambda p: p["streams"]["bars"].update({"sha256": "bad"}), "sha256 no coincide")
    check(lambda p: p["streams"]["bars"].update({"format": "xml"}), "formato no soportado")
    check(lambda p: p["streams"]["bars"].update({"header": ["x"]}), "cabecera distinta de la declarada")
    check(lambda p: p["streams"]["bars"].update({"rows": 99}), "filas declaradas no coinciden")
    check(lambda p: p.update({"fills": {"path": ""}}), "manifest.fills sin path")
    check(lambda p: p.update({"fills": {"path": "../x.jsonl"}}), "manifest.fills: ruta de stream fuera")
    check(lambda p: p.update({"fills": {"path": "missing.jsonl"}}), "manifest.fills: falta")
    check(lambda p: p.update({"sessions": {"count": 5, "list": ["x"]}}), "manifest.sessions.count no coincide")
    check(lambda p: p.update({"sessions": {"count": 0, "list": ["x"]}}), "manifest.sessions.list no coincide")
    check(lambda p: p.update({"status": "captured"}), "una captura sellada no puede tener barras vacías")

    def add_bars_row(payload: dict) -> None:
        paths_obj.bars.write_text(
            ",".join(BAR_HEADER) + "\n" + VALID_ROW + "\n", encoding="utf-8"
        )
        payload["streams"]["bars"]["rows"] = 1
        payload["streams"]["bars"]["sha256"] = hashlib.sha256(paths_obj.bars.read_bytes()).hexdigest()
        payload["status"] = "skeleton_awaiting_capture"

    check(add_bars_row, "el esqueleto tiene streams con datos")

    fills = paths_obj.root / "fills.jsonl"
    fills.write_text('{"session": "2026-12-01"}\n', encoding="utf-8")

    def bad_fills_sha(payload: dict) -> None:
        payload["fills"] = {"path": "fills.jsonl", "sha256": "bad", "rows": 1}

    check(bad_fills_sha, "manifest.fills: sha256 no coincide")

    def bad_fills_rows(payload: dict) -> None:
        payload["fills"] = {
            "path": "fills.jsonl",
            "sha256": hashlib.sha256(fills.read_bytes()).hexdigest(),
            "rows": 9,
        }

    check(bad_fills_rows, "manifest.fills: filas no coinciden")

    def bad_bars_content(payload: dict) -> None:
        paths_obj.bars.write_text(",".join(BAR_HEADER) + "\nbad\n", encoding="utf-8")
        payload["streams"]["bars"]["rows"] = 1
        payload["streams"]["bars"]["sha256"] = hashlib.sha256(paths_obj.bars.read_bytes()).hexdigest()

    check(bad_bars_content, "columnas")


def test_load_manifest_strict_errors(tmp_path, monkeypatch) -> None:
    with pytest.raises(CaptureError, match="captura no verificada"):
        load_manifest_strict(window_id=WINDOW, root=tmp_path)

    monkeypatch.setattr(
        capture_module,
        "verify_capture",
        lambda **kwargs: {"ok": True, "manifest": None},
    )
    with pytest.raises(CaptureError, match="sin manifiesto válido"):
        load_manifest_strict(window_id=WINDOW, root=tmp_path)


def test_parse_captured_at_and_json_file_edges(tmp_path) -> None:
    now = _parse_captured_at(None)
    assert now.tzinfo is timezone.utc
    parsed = _parse_captured_at("2026-12-03T16:05:00-05:00")
    assert parsed == datetime(2026, 12, 3, 21, 5, tzinfo=timezone.utc)
    assert _parse_captured_at("2026-12-03T21:05:00Z") == parsed
    with pytest.raises(CaptureError, match="captured_at inválido"):
        _parse_captured_at("bad")
    with pytest.raises(CaptureError, match="zona horaria"):
        _parse_captured_at(datetime(2026, 12, 3, 16, 5))

    with pytest.raises(CaptureError, match="ilegible"):
        _json_file(tmp_path / "missing.json")
    bad = tmp_path / "bad.json"
    bad.write_text("[]", encoding="utf-8")
    with pytest.raises(CaptureError, match="inválido"):
        _json_file(bad)


def test_session_dirs_and_window_identity_edges(tmp_path) -> None:
    paths_obj = capture_paths(tmp_path, WINDOW)
    assert _session_dirs(paths_obj) == []

    paths_obj.sessions.mkdir(parents=True)
    (paths_obj.sessions / "file.txt").write_text("x", encoding="utf-8")
    (paths_obj.sessions / "not-a-date").mkdir()
    (paths_obj.sessions / "2026-12-02").mkdir()
    (paths_obj.sessions / "2026-12-01").mkdir()
    (paths_obj.sessions / "2026-12-01" / "manifest.json").write_text("{}", encoding="utf-8")
    assert [day for day, _ in _session_dirs(paths_obj)] == [date(2026, 12, 1)]

    base = tmp_path / "base"
    assert _window_identity(WINDOW, base) == ("", "")
    window_dir = base / WINDOW
    window_dir.mkdir(parents=True)
    (window_dir / "window.json").write_text("{bad", encoding="utf-8")
    assert _window_identity(WINDOW, base) == ("", "")
    (window_dir / "window.json").write_text(json.dumps({"arms": "bad"}), encoding="utf-8")
    assert _window_identity(WINDOW, base) == ("", "")
    (window_dir / "window.json").write_text(
        json.dumps(
            {
                "arms": {
                    "control": {"code_sha256": "a" * 64, "config_file_sha256": "c1"},
                    "treatment": {"code_sha256": "b" * 64, "config_file_sha256": "c2"},
                }
            }
        ),
        encoding="utf-8",
    )
    code, config = _window_identity(WINDOW, base)
    assert code == ""
    assert config == "c1"

    (window_dir / "window.json").write_text(
        json.dumps(
            {
                "arms": {
                    "control": {"code_sha256": "a" * 64},
                    "retr33": {"code_sha256": "a" * 64, "config_file_sha256": "c3"},
                }
            }
        ),
        encoding="utf-8",
    )
    assert _window_identity(WINDOW, base) == ("a" * 64, "c3")


def test_manifest_integrity_errors_via_load_session_manifest_strict(tmp_path) -> None:
    root = tmp_path / "integrity"
    _init(root)
    day = date(2026, 12, 3)
    manifest = _capture(root, tmp_path, day)
    session_dir = capture_paths(root, WINDOW).sessions / day.isoformat()
    manifest_path = session_dir / "manifest.json"

    def check(mutate, expected: str, reseal: bool = True) -> None:
        payload = json.loads(json.dumps(manifest))
        mutate(payload)
        if reseal:
            unsigned = {key: value for key, value in payload.items() if key != "session_sha256"}
            payload["session_sha256"] = hashlib.sha256(
                json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            ).hexdigest()
        manifest_path.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(CaptureError, match=expected):
            load_session_manifest_strict(window_id=WINDOW, session_date=day.isoformat(), root=root)

    check(lambda p: p.update({"schema": "otro"}), "schema inesperado")
    check(lambda p: p.update({"window_id": "OTRA"}), "window_id del manifiesto de sesión no coincide")
    check(lambda p: p.update({"session": "2026-12-04"}), "session del manifiesto no coincide")
    check(lambda p: p.update({"status": "otro"}), "status de sesión no reconocido")
    check(lambda p: p.update({"captured_at_et": "bad"}), "captured_at_et inválido")
    check(lambda p: p.update({"captured_at_et": "2026-12-03T16:05:00"}), "sin zona horaria")
    check(lambda p: p.update({"captured_at_et": "2026-12-04T16:05:00-05:00"}), "no pertenece a la sesión")
    check(lambda p: p.update({"session_sha256": "bad"}), "session_sha256 no coincide", reseal=False)
    check(lambda p: p.update({"hashes": "bad"}), "manifest.hashes debe ser un objeto")
    check(lambda p: p["hashes"].update({"bars_sha256": "bad"}), "bars_sha256 no coincide")
    check(lambda p: p["hashes"].update({"fills_sha256": "bad"}), "fills_sha256 no coincide")
    check(lambda p: p.update({"rows": 1}), "el número de filas de bars.csv no coincide")
    check(lambda p: p["hashes"].update({"fills_rows": 99}), "el número de fills no coincide")
    check(lambda p: p["hashes"].update({"prev_session_sha256": "bad"}), "prev_session_sha256 no coincide")
    check(lambda p: p.update({"validation": {"ok": False}}), "la validación de la sesión no es ok")
    check(lambda p: p.update({"holdout": "bad"}), "manifest.holdout debe ser un objeto")
    check(lambda p: p["holdout"].update({"accessed": True}), "holdout.sealed/accessed inválidos")
    check(lambda p: p.update({"dataset_id": "0" * 64}), "dataset_id no coincide con las barras selladas")
    check(lambda p: p.update({"series_id": "0" * 64}), "series_id no coincide con las barras selladas")

    bars_path = session_dir / "bars.csv"
    original_bars = bars_path.read_bytes()
    bars_path.write_text(",".join(BAR_HEADER) + "\nbad\n", encoding="utf-8")
    payload = json.loads(json.dumps(manifest))
    payload["hashes"]["bars_sha256"] = hashlib.sha256(bars_path.read_bytes()).hexdigest()
    payload["rows"] = 1
    unsigned = {key: value for key, value in payload.items() if key != "session_sha256"}
    payload["session_sha256"] = hashlib.sha256(
        json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    manifest_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(CaptureError, match="la sesión ya no valida"):
        load_session_manifest_strict(window_id=WINDOW, session_date=day.isoformat(), root=root)
    bars_path.write_bytes(original_bars)

    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    bars_path.unlink()
    with pytest.raises(CaptureError, match="falta bars.csv"):
        load_session_manifest_strict(window_id=WINDOW, session_date=day.isoformat(), root=root)
    bars_path.write_bytes(original_bars)

    fills_path = session_dir / "fills.jsonl"
    original_fills = fills_path.read_bytes()
    fills_path.unlink()
    with pytest.raises(CaptureError, match="falta fills.jsonl"):
        load_session_manifest_strict(window_id=WINDOW, session_date=day.isoformat(), root=root)
    fills_path.write_bytes(original_fills)

    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(
        capture_module,
        "inspect_csv",
        lambda *args, **kwargs: (_ for _ in ()).throw(ValueError("boom")),
    )
    try:
        with pytest.raises(CaptureError, match="no se puede revalidar la sesión"):
            load_session_manifest_strict(window_id=WINDOW, session_date=day.isoformat(), root=root)
    finally:
        monkeypatch.undo()


def test_replace_validated_bars_and_rebuild_aggregates_errors(tmp_path) -> None:
    root = tmp_path / "rebuild"
    _init(root)
    paths_obj = capture_paths(root, WINDOW)

    with pytest.raises(CaptureError, match="agregado de barras inválido"):
        _replace_validated_bars(paths_obj, b"bad", start=date(2026, 12, 1), end=date(2026, 12, 31))
    assert list(paths_obj.root.glob(".capture-bars-*.tmp")) == []

    with pytest.raises(CaptureError, match="no hay sesiones selladas"):
        _rebuild_aggregates(paths_obj, start=date(2026, 12, 1), end=date(2026, 12, 31))

    day = date(2026, 12, 3)
    _capture(root, tmp_path, day)
    session_manifest = paths_obj.sessions / day.isoformat() / "manifest.json"
    payload = json.loads(session_manifest.read_text(encoding="utf-8"))
    payload["rows"] = 1
    session_manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(CaptureError, match="no verificada"):
        _rebuild_aggregates(paths_obj, start=date(2026, 12, 1), end=date(2026, 12, 31))


def test_restore_bytes_edges(tmp_path) -> None:
    missing = tmp_path / "missing.bin"
    _restore_bytes(missing, None)
    assert not missing.exists()

    existing = tmp_path / "existing.bin"
    existing.write_bytes(b"old")
    _restore_bytes(existing, None)
    assert not existing.exists()

    _restore_bytes(existing, b"new")
    assert existing.read_bytes() == b"new"


def test_capture_session_validation_errors(tmp_path, monkeypatch) -> None:
    root = tmp_path / "capture"
    day = date(2026, 12, 3)
    payload = _fixture_payload(day)

    with pytest.raises(CaptureError, match="falta el manifiesto"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )

    _init(root)
    paths_obj = capture_paths(root, WINDOW)
    paths_obj.manifest.write_text("{}", encoding="utf-8")
    with pytest.raises(CaptureError, match="la captura existente no verifica"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )

    root2 = tmp_path / "capture2"
    _init(root2)
    with pytest.raises(CaptureError, match="source debe ser un objeto con provider"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={},
            root=root2,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )

    def fake_inspect(result):
        monkeypatch.setattr(capture_module, "inspect_csv", lambda *args, **kwargs: result)

    fake_inspect({"ok": False, "errors": ["roto"]})
    with pytest.raises(CaptureError, match="no valida"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root2,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )

    fake_inspect({"ok": True, "session_count": 2, "all_sessions": ["2026-12-03", "2026-12-04"]})
    with pytest.raises(CaptureError, match="exactamente la sesión solicitada"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root2,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )

    fake_inspect({"ok": True, "session_count": 1, "all_sessions": [day.isoformat()], "common_bars": 1})
    with pytest.raises(CaptureError, match="barras comunes 1 != 420"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root2,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )

    fake_inspect(
        {
            "ok": True,
            "session_count": 1,
            "all_sessions": [day.isoformat()],
            "common_bars": 420,
            "session_validation": {"ok": False, "errors": ["incompleta"]},
        }
    )
    with pytest.raises(CaptureError, match="está incompleta"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root2,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )

    fake_inspect(
        {
            "ok": True,
            "session_count": 1,
            "all_sessions": [day.isoformat()],
            "common_bars": 420,
            "session_validation": {"ok": True, "sessions": [{"or_complete": True}]},
            "counts": {"MNQ": 420, "NQ": 420, "ES": 1},
        }
    )
    with pytest.raises(CaptureError, match="los tres símbolos"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root2,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )

    monkeypatch.undo()
    root3 = tmp_path / "capture3"
    _init(root3)
    _capture(root3, tmp_path, date(2026, 12, 2))
    earlier = capture_paths(root3, WINDOW).sessions / "2026-12-02"
    (earlier / "manifest.json").write_text(json.dumps({"session": "2026-12-02"}), encoding="utf-8")
    with pytest.raises(CaptureError, match="la sesión anterior no tiene session_sha256"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root3,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )


def test_capture_session_seal_and_post_publish_failures(tmp_path, monkeypatch) -> None:
    root = tmp_path / "seal"
    _init(root)
    day = date(2026, 12, 3)
    payload = _fixture_payload(day)

    monkeypatch.setattr(capture_module, "_manifest_integrity_errors", lambda *a, **k: ["sello roto"])
    with pytest.raises(CaptureError, match="no verifica antes de publicar"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )
    assert not (capture_paths(root, WINDOW).sessions / day.isoformat()).exists()
    assert list(capture_paths(root, WINDOW).sessions.glob(".*")) == []
    monkeypatch.undo()

    root2 = tmp_path / "rollback"
    _init(root2)
    paths_obj = capture_paths(root2, WINDOW)
    before_bars = paths_obj.bars.read_bytes()
    before_manifest = paths_obj.manifest.read_bytes()
    real_verify = capture_module.verify_capture
    calls = {"count": 0}

    def flaky_verify(**kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            return real_verify(**kwargs)
        return {"ok": False, "errors": ["roto tras sellar"]}

    monkeypatch.setattr(capture_module, "verify_capture", flaky_verify)
    with pytest.raises(CaptureError, match="no verifica tras sellar"):
        capture_session(
            window_id=WINDOW,
            session_date=day.isoformat(),
            definition_records=payload["definitions"],
            bar_records=payload["bars"],
            source={"provider": "fixture"},
            root=root2,
            captured_at=f"{day.isoformat()}T16:05:00-05:00",
        )
    assert not (paths_obj.sessions / day.isoformat()).exists()
    assert paths_obj.bars.read_bytes() == before_bars
    assert paths_obj.manifest.read_bytes() == before_manifest


def test_capture_session_from_databento_calls_helpers(tmp_path, monkeypatch) -> None:
    calls: dict = {}
    monkeypatch.setattr(
        databento_fetch,
        "download_definitions",
        lambda client, dataset, start, end, allow_future=False: [{"raw_symbol": "MNQZ26"}],
    )
    monkeypatch.setattr(
        databento_fetch,
        "parse_definitions",
        lambda records, codes: {"MNQZ26": SimpleNamespace(code="MNQZ26")},
    )
    monkeypatch.setattr(
        databento_fetch,
        "download_bars",
        lambda client, dataset, definitions, start, end: [{"bar": 1}],
    )

    def fake_capture(**kwargs):
        calls.update(kwargs)
        return {"ok": True}

    monkeypatch.setattr(capture_module, "capture_session", fake_capture)

    result = capture_session_from_databento(
        window_id=WINDOW,
        session_date="2026-12-03",
        client=object(),
        root=tmp_path,
        captured_at="2026-12-03T16:05:00-05:00",
    )

    assert result == {"ok": True}
    assert calls["session_date"] == date(2026, 12, 3)
    assert calls["definition_records"] == [{"raw_symbol": "MNQZ26"}]
    assert calls["bar_records"] == [{"bar": 1}]
    assert calls["source"]["provider"] == "databento"
    assert calls["root"] == tmp_path


def test_capture_main_cli_paths(tmp_path, monkeypatch, capsys) -> None:
    with pytest.raises(SystemExit):
        main(["capture", "--window-id", WINDOW, "--root", str(tmp_path)])

    monkeypatch.delenv("DATABENTO_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="Falta DATABENTO_API_KEY"):
        main(["capture", "--window-id", WINDOW, "--date", "2026-12-03", "--root", str(tmp_path)])

    assert main(["init", "--window-id", WINDOW, "--root", str(tmp_path), "--start", "2026-12-01", "--end", "2026-12-31"]) == 0
    capsys.readouterr()

    day = date(2026, 12, 3)
    fixture = tmp_path / "fixture.json"
    fixture.write_text(json.dumps(_fixture_payload(day)), encoding="utf-8")
    assert main(
        [
            "capture",
            "--window-id",
            WINDOW,
            "--date",
            day.isoformat(),
            "--fixture",
            str(fixture),
            "--root",
            str(tmp_path),
            "--captured-at",
            f"{day.isoformat()}T16:05:00-05:00",
        ]
    ) == 0
    assert CAPTURE_SESSION_SCHEMA in capsys.readouterr().out

    assert main(["verify", "--window-id", WINDOW, "--root", str(tmp_path)]) == 0
    assert '"ok": true' in capsys.readouterr().out

    assert main(["verify", "--window-id", "MISSING", "--root", str(tmp_path)]) == 1
    capsys.readouterr()

    assert main(["init", "--window-id", "bad id", "--root", str(tmp_path)]) == 2
    assert "FORWARD_CAPTURE_FAIL" in capsys.readouterr().err

    monkeypatch.setenv("DATABENTO_API_KEY", "test-key")
    monkeypatch.setattr(
        databento_fetch,
        "_import_databento",
        lambda: SimpleNamespace(Historical=lambda key: SimpleNamespace(key=key)),
    )
    monkeypatch.setattr(
        capture_module,
        "capture_session_from_databento",
        lambda **kwargs: {"ok": True, "provider": "databento"},
    )
    assert main(
        [
            "capture",
            "--window-id",
            WINDOW,
            "--date",
            "2026-12-04",
            "--root",
            str(tmp_path),
        ]
    ) == 0
    assert '"provider": "databento"' in capsys.readouterr().out
