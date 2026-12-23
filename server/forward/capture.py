"""Creación, captura y verificación de una ventana forward.

``init`` crea el contenedor vacío; ``capture`` descarga (o toma un fixture),
normaliza y valida una sesión, la publica de forma atómica en
``capture/sessions/<date>/``, calcula hashes, la sella y la encadena; ``verify``
comprueba manifiesto, streams y sesiones. Nada de esto arranca el motor ni
ejecuta backtests:

- ``bars_forward.csv``: agregado reconstruido desde las sesiones selladas;
- ``fills.jsonl``: agregado de minutos planos rellenados;
- ``signals.jsonl`` y ``trades.jsonl`` por brazo;
- ``equity.csv`` por brazo;
- ``manifest.json`` con el SHA-256 de cada stream y el estado de integridad.

El contenedor nace vacío (solo cabeceras) y con ``status``
``skeleton_awaiting_capture``. Una sesión solo autoriza análisis cuando tiene
su sello propio y la captura completa verifica. El guard de holdout se aplica
tanto a la ventana como a cualquier fecha de sesión que se pretenda capturar.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from server.market import databento_fetch
from server.market.csv_data import (
    HOLDOUT_END,
    HOLDOUT_START,
    REQUIRED_SYMBOLS,
    inspect_csv,
    parse_timestamp,
)
from server.market.sessions import early_close_time, is_trading_day
from server.market.windows import FORWARD_END, FORWARD_START
from server.timeutil import et_date, hm_to_minutes, local_dt

from .identity import GENESIS, now_utc
from .paths import FORWARD_ROOT, PROJECT_ROOT, validate_window_id

CAPTURE_SCHEMA = "forward-capture-v1"
CAPTURE_MANIFEST_SCHEMA = "forward-capture-manifest-v1"
CAPTURE_SESSION_SCHEMA = "forward-session-capture-v1"
STATUS_SKELETON = "skeleton_awaiting_capture"
STATUS_CAPTURED = "captured"
STATUS_SESSION_CAPTURED = "captured"
STATUS_SESSION_EXCLUDED_ROLL = "excluded_roll"
SESSION_STATUSES = frozenset({STATUS_SESSION_CAPTURED, STATUS_SESSION_EXCLUDED_ROLL})
ARMS = ("control", "treatment")

BAR_HEADER: tuple[str, ...] = (
    "timestamp",
    "symbol",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "contract",
    "expiry",
)
EQUITY_HEADER: tuple[str, ...] = ("seq", "ts", "equity", "peak", "drawdown")

# Ventanas que no pueden aparecer en un artefacto forward. El holdout H1 está
# incluido aquí para que el mensaje sea explícito aunque la ventana ya empiece
# después de él.
FORBIDDEN_WINDOWS: tuple[tuple[str, date, date], ...] = (
    ("W1-W6", date(2025, 1, 10), date(2026, 6, 30)),
    ("H1", HOLDOUT_START, HOLDOUT_END),
    ("EXTERNAL_2024", date(2024, 1, 2), date(2024, 12, 30)),
    ("BURN_IN", date(2026, 11, 23), date(2026, 11, 30)),
)


class CaptureError(ValueError):
    """La ventana, una fecha o un artefacto no cumplen el contrato."""


@dataclass(frozen=True)
class CapturePaths:
    """Rutas de captura dentro de una ventana forward."""

    root: Path
    bars: Path
    manifest: Path
    signals: dict[str, Path]
    trades: dict[str, Path]
    equity: dict[str, Path]
    sessions: Path


def _as_date(value: date | str) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise CaptureError(f"fecha inválida: {value!r} (usa YYYY-MM-DD)") from exc


def _as_int(value: Any, default: int = -1) -> int:
    """Convierte un campo numérico sin romper la verificación si está corrupto."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _overlaps(start: date, end: date, forbidden_start: date, forbidden_end: date) -> bool:
    return start <= forbidden_end and end >= forbidden_start


def _forbidden_for(day: date) -> tuple[str, date, date] | None:
    for item in FORBIDDEN_WINDOWS:
        if item[1] <= day <= item[2]:
            return item
    return None


def guard_session_date(day: date | str) -> date:
    """Valida una fecha de sesión antes de crear o capturar artefactos.

    Rechaza el holdout, las muestras in-sample/prohibidas y cualquier fecha
    fuera de la ventana forward. No descarga ni modifica datos.
    """
    value = _as_date(day)
    if HOLDOUT_START <= value <= HOLDOUT_END:
        raise CaptureError(
            "holdout sellado: "
            f"{value.isoformat()} pertenece a H1 "
            f"({HOLDOUT_START.isoformat()} → {HOLDOUT_END.isoformat()}); "
            "la captura forward no puede abrirlo"
        )
    forbidden = _forbidden_for(value)
    if forbidden is not None:
        name, start, end = forbidden
        raise CaptureError(
            f"muestra prohibida {name}: {value.isoformat()} está en "
            f"{start.isoformat()} → {end.isoformat()}"
        )
    if value < FORWARD_START or value > FORWARD_END:
        raise CaptureError(
            f"fecha fuera de la ventana forward: {value.isoformat()}; "
            f"la ventana permitida es {FORWARD_START.isoformat()} → {FORWARD_END.isoformat()}"
        )
    if not is_trading_day(value):
        raise CaptureError(f"{value.isoformat()} no es una sesión de trading")
    return value


def guard_window(start: date | str, end: date | str) -> tuple[date, date]:
    """Valida una ventana completa antes de crear el esqueleto."""
    first = _as_date(start)
    last = _as_date(end)
    if first > last:
        raise CaptureError("la fecha inicial no puede ser posterior a la final")
    for name, forbidden_start, forbidden_end in FORBIDDEN_WINDOWS:
        if _overlaps(first, last, forbidden_start, forbidden_end):
            if name == "H1":
                raise CaptureError(
                    "la ventana solapa el holdout sellado H1 "
                    f"({HOLDOUT_START.isoformat()} → {HOLDOUT_END.isoformat()})"
                )
            raise CaptureError(
                f"la ventana solapa la muestra prohibida {name} "
                f"({forbidden_start.isoformat()} → {forbidden_end.isoformat()})"
            )
    if first < FORWARD_START or last > FORWARD_END:
        raise CaptureError(
            "ventana fuera del forward pre-registrado: "
            f"{first.isoformat()} → {last.isoformat()}; "
            f"se permite {FORWARD_START.isoformat()} → {FORWARD_END.isoformat()}"
        )
    if not is_trading_day(first) or not is_trading_day(last):
        raise CaptureError("los extremos de la ventana deben ser sesiones de trading")
    return first, last


def capture_paths(root: Path | str | None = None, window_id: str = "") -> CapturePaths:
    """Devuelve las rutas de captura sin crear nada."""
    base = Path(root) if root is not None else FORWARD_ROOT
    base = base.expanduser()
    window = validate_window_id(window_id)
    capture = base / window / "capture"
    return CapturePaths(
        root=capture,
        bars=capture / "bars_forward.csv",
        manifest=capture / "manifest.json",
        signals={arm: capture / "arms" / arm / "signals.jsonl" for arm in ARMS},
        trades={arm: capture / "arms" / arm / "trades.jsonl" for arm in ARMS},
        equity={arm: capture / "arms" / arm / "equity.csv" for arm in ARMS},
        sessions=capture / "sessions",
    )


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _manifest_hash(manifest: dict[str, Any]) -> str:
    payload = {key: value for key, value in manifest.items() if key != "manifest_sha256"}
    return _sha256_bytes(_canonical(payload))


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        dir=str(path.parent), prefix=".forward-capture-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _header_bytes(header: Iterable[str]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(list(header))
    return buffer.getvalue().encode("utf-8")


def validate_bars_file(
    path: Path,
    *,
    start: date | str = FORWARD_START,
    end: date | str = FORWARD_END,
) -> list[str]:
    """Valida fechas, símbolos y OHLC de las barras ya escritas.

    No exige que todas las sesiones estén completas: el archivo puede estar a
    medio de una captura append-only. La validación de sesión completa se hace
    al sellar cada sesión, no aquí.
    """
    first, last = guard_window(start, end)
    errors: list[str] = []
    if not path.exists():
        return [f"faltan barras: {path}"]
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle)
            rows = list(reader)
    except (OSError, csv.Error) as exc:
        return [f"no se pueden leer las barras: {exc}"]
    if not rows:
        return ["el CSV de barras no tiene cabecera"]
    if tuple(rows[0]) != BAR_HEADER:
        return [f"cabecera de barras inesperada: {rows[0]!r}"]

    seen: set[tuple[str, int]] = set()
    for number, row in enumerate(rows[1:], 2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != len(BAR_HEADER):
            errors.append(f"fila {number}: {len(row)} columnas; se esperaban {len(BAR_HEADER)}")
            continue
        timestamp, symbol = row[0], row[1].upper()
        if symbol not in {"MNQ", "NQ", "ES"}:
            errors.append(f"fila {number}: símbolo no permitido {symbol!r}")
        try:
            ts = parse_timestamp(timestamp, number)
            session = et_date(ts)
        except ValueError as exc:
            errors.append(f"fila {number}: timestamp inválido: {exc}")
            continue
        if (symbol, ts) in seen:
            errors.append(f"fila {number}: timestamp duplicado para {symbol}")
        seen.add((symbol, ts))
        try:
            guard_session_date(session)
        except CaptureError as exc:
            errors.append(f"fila {number}: {exc}")
        if session < first or session > last:
            errors.append(
                f"fila {number}: sesión {session.isoformat()} fuera de la ventana "
                f"{first.isoformat()} → {last.isoformat()}"
            )
        prices: list[float] = []
        for offset, field in enumerate(("open", "high", "low", "close"), 2):
            try:
                value = float(row[offset])
            except (TypeError, ValueError):
                errors.append(f"fila {number}: {field} no numérico")
                prices.append(float("nan"))
                continue
            prices.append(value)
            if not math.isfinite(value) or value <= 0:
                errors.append(f"fila {number}: {field} inválido")
        if len(prices) == 4 and all(math.isfinite(value) for value in prices):
            open_price, high, low, close = prices
            if high < max(open_price, close) or low > min(open_price, close):
                errors.append(f"fila {number}: OHLC incoherente")
        try:
            volume = float(row[6])
        except (TypeError, ValueError):
            errors.append(f"fila {number}: volume no numérico")
        else:
            if not math.isfinite(volume) or volume < 0:
                errors.append(f"fila {number}: volume inválido")
    return errors


def _rows(path: Path, fmt: str) -> tuple[int, list[str], list[str]]:
    """Devuelve filas, cabecera y errores de un stream CSV/JSONL."""
    errors: list[str] = []
    if fmt == "jsonl":
        count = 0
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            count += 1
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"{path.name}: línea {number} no es JSON: {exc}")
                continue
            if not isinstance(value, dict):
                errors.append(f"{path.name}: línea {number} no es un objeto JSON")
        return count, [], errors

    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle)
            rows = list(reader)
    except (OSError, csv.Error) as exc:
        return 0, [], [f"{path.name}: no se puede leer CSV: {exc}"]
    if not rows:
        return 0, [], [f"{path.name}: CSV sin cabecera"]
    header = rows[0]
    data_rows = [row for row in rows[1:] if any(cell.strip() for cell in row)]
    for number, row in enumerate(data_rows, 2):
        if len(row) != len(header):
            errors.append(
                f"{path.name}: fila {number} tiene {len(row)} columnas; "
                f"se esperaban {len(header)}"
            )
    return len(data_rows), header, errors


def _stream(
    path: Path,
    *,
    kind: str,
    arm: str | None,
    fmt: str,
    header: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    if not path.exists():
        raise CaptureError(f"falta el stream {kind}: {path}")
    rows, actual_header, errors = _rows(path, fmt)
    if errors:
        raise CaptureError("; ".join(errors))
    if header is not None and actual_header != list(header):
        raise CaptureError(
            f"{path.name}: cabecera {actual_header!r}; se esperaba {list(header)!r}"
        )
    return {
        "kind": kind,
        "arm": arm,
        "path": path.name,
        "format": fmt,
        "sha256": _sha256_file(path),
        "rows": rows,
        **({"header": list(header)} if header is not None else {}),
    }


def _stream_paths(paths: CapturePaths) -> dict[str, Path]:
    """Mapa estable de streams para el manifiesto y la verificación."""
    return {
        "bars": paths.bars,
        **{
            f"{arm}.signals": paths.signals[arm]
            for arm in ARMS
        },
        **{
            f"{arm}.trades": paths.trades[arm]
            for arm in ARMS
        },
        **{
            f"{arm}.equity": paths.equity[arm]
            for arm in ARMS
        },
    }


def _stream_info(paths: CapturePaths) -> dict[str, dict[str, Any]]:
    """Construye la sección de hashes del manifiesto."""
    result: dict[str, dict[str, Any]] = {}
    for stream_id, path in _stream_paths(paths).items():
        if stream_id == "bars":
            info = _stream(path, kind="bars", arm=None, fmt="csv", header=BAR_HEADER)
        elif stream_id.endswith(".signals"):
            arm = stream_id.removesuffix(".signals")
            info = _stream(path, kind="signals", arm=arm, fmt="jsonl")
        elif stream_id.endswith(".trades"):
            arm = stream_id.removesuffix(".trades")
            info = _stream(path, kind="trades", arm=arm, fmt="jsonl")
        else:
            arm = stream_id.removesuffix(".equity")
            info = _stream(path, kind="equity", arm=arm, fmt="csv", header=EQUITY_HEADER)
        # La ruta se publica relativa a capture/, no solo el basename.
        info["path"] = path.relative_to(paths.root).as_posix()
        result[stream_id] = info
    return result


def _project_relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def _build_manifest(
    *,
    paths: CapturePaths,
    window_id: str,
    start: date,
    end: date,
) -> dict[str, Any]:
    streams = _stream_info(paths)
    manifest: dict[str, Any] = {
        "schema": CAPTURE_MANIFEST_SCHEMA,
        "capture_schema": CAPTURE_SCHEMA,
        "window_id": window_id,
        "status": STATUS_SKELETON,
        "created_at": now_utc(),
        "captured_at": None,
        "window": {
            "start": start.isoformat(),
            "end": end.isoformat(),
            "allowed_start": FORWARD_START.isoformat(),
            "allowed_end": FORWARD_END.isoformat(),
        },
        "holdout": {
            "id": "H1",
            "start": HOLDOUT_START.isoformat(),
            "end": HOLDOUT_END.isoformat(),
            "sealed": True,
            "accessed": False,
            "status": "sealed_not_executed",
            "guard": "reject_session_dates",
        },
        "policy": {
            "series_mode": "raw",
            "allow_backfill": False,
            "allow_synthetic": False,
            "append_only": True,
            "per_session_manifest": True,
        },
        # Ruta canónica del feed: capture/, no la raíz de la ventana. Los
        # perfiles forward apuntan exactamente aquí.
        "target_feed": _project_relative(paths.bars),
        "streams": streams,
        "sessions": {"dir": "sessions", "count": 0},
        "notes": [
            "Esqueleto únicamente: las cabeceras no son datos forward.",
            "No se arrancó el bot ni se ejecutó ningún backtest.",
            "La captura real debe validar cada sesión, sellarla y hashearla.",
        ],
    }
    manifest["manifest_sha256"] = _manifest_hash(manifest)
    return manifest


def _write_skeleton(paths: CapturePaths) -> None:
    # No se escribe el bars_forward.csv de la raíz de la ventana: ese archivo
    # activa el feed de los perfiles P1. El esqueleto vive aislado en capture/.
    _atomic_write(paths.bars, _header_bytes(BAR_HEADER))
    for arm in ARMS:
        _atomic_write(paths.signals[arm], b"")
        _atomic_write(paths.trades[arm], b"")
        _atomic_write(paths.equity[arm], _header_bytes(EQUITY_HEADER))
    paths.sessions.mkdir(parents=True, exist_ok=True)


def init_capture(
    *,
    window_id: str,
    root: Path | str | None = None,
    start: date | str = FORWARD_START,
    end: date | str = FORWARD_END,
) -> dict[str, Any]:
    """Crea (idempotentemente) el esqueleto forward y devuelve el manifiesto.

    No descarga barras, no abre la DB, no arranca el motor y no ejecuta
    backtests. Si ya existe un manifiesto, solo lo verifica; nunca lo
    sobrescribe.
    """
    window = validate_window_id(window_id)
    first, last = guard_window(start, end)
    paths = capture_paths(root, window)

    if paths.manifest.exists():
        report = verify_capture(window_id=window, root=root)
        if not report["ok"]:
            raise CaptureError(
                "el esqueleto ya existe pero no verifica: "
                + "; ".join(report["errors"])
            )
        manifest = report["manifest"]
        if not isinstance(manifest, dict):
            raise CaptureError("captura sin manifiesto válido")
        return manifest

    if paths.root.exists() and any(paths.root.iterdir()):
        raise CaptureError(
            f"directorio de captura no vacío sin manifiesto: {paths.root}; "
            "no se sobrescribe"
        )

    paths.root.mkdir(parents=True, exist_ok=True)
    try:
        _write_skeleton(paths)
        manifest = _build_manifest(
            paths=paths, window_id=window, start=first, end=last
        )
        _atomic_write(
            paths.manifest,
            (json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode(
                "utf-8"
            ),
        )
    except Exception:
        # Un fallo deja un directorio parcial; no se borra nada que el usuario
        # pudiera haber puesto allí. El siguiente init lo rechazará de forma
        # explícita.
        raise
    return manifest


def _resolve_stream(paths: CapturePaths, raw: str) -> Path:
    candidate = (paths.root / raw).resolve()
    root = paths.root.resolve()
    if root != candidate and root not in candidate.parents:
        raise CaptureError(f"ruta de stream fuera de capture/: {raw!r}")
    return candidate


def verify_capture(
    *, window_id: str, root: Path | str | None = None
) -> dict[str, Any]:
    """Verifica manifiesto, hashes, cabeceras y guard de holdout.

    Devuelve un informe serializable; no lanza por corrupción de artefactos.
    ``ok=False`` significa que la captura no debe usarse.
    """
    paths = capture_paths(root, window_id)
    errors: list[str] = []
    if not paths.manifest.exists():
        return {
            "ok": False,
            "window_id": window_id,
            "errors": [f"falta el manifiesto: {paths.manifest}"],
            "manifest": None,
        }
    try:
        manifest = json.loads(paths.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {
            "ok": False,
            "window_id": window_id,
            "errors": [f"manifiesto inválido: {exc}"],
            "manifest": None,
        }
    if not isinstance(manifest, dict):
        return {
            "ok": False,
            "window_id": window_id,
            "errors": ["el manifiesto debe ser un objeto JSON"],
            "manifest": None,
        }
    if manifest.get("schema") != CAPTURE_MANIFEST_SCHEMA:
        errors.append(
            f"schema inesperado: {manifest.get('schema')!r}; "
            f"se esperaba {CAPTURE_MANIFEST_SCHEMA!r}"
        )
    if manifest.get("window_id") != validate_window_id(window_id):
        errors.append("window_id del manifiesto no coincide")
    expected_manifest_hash = str(manifest.get("manifest_sha256") or "")
    if expected_manifest_hash != _manifest_hash(manifest):
        errors.append("manifest_sha256 no coincide: el manifiesto fue alterado")

    window = manifest.get("window")
    if not isinstance(window, dict):
        errors.append("manifest.window debe ser un objeto")
        window = {}
    try:
        start = _as_date(window["start"])
        end = _as_date(window["end"])
        guard_window(start, end)
    except (KeyError, TypeError, ValueError) as exc:
        errors.append(f"ventana del manifiesto inválida: {exc}")

    holdout = manifest.get("holdout")
    if not isinstance(holdout, dict):
        errors.append("manifest.holdout debe ser un objeto")
        holdout = {}
    if holdout.get("sealed") is not True:
        errors.append("holdout.sealed debe ser true")
    if holdout.get("accessed") is not False:
        errors.append("holdout.accessed debe ser false")
    if holdout.get("start") != HOLDOUT_START.isoformat() or holdout.get(
        "end"
    ) != HOLDOUT_END.isoformat():
        errors.append("los límites del holdout del manifiesto no coinciden")

    streams = manifest.get("streams")
    if not isinstance(streams, dict):
        errors.append("manifest.streams debe ser un objeto")
        streams = {}
    expected_ids = set(_stream_paths(paths))
    if set(streams) != expected_ids:
        missing = sorted(expected_ids - set(streams))
        extra = sorted(set(streams) - expected_ids)
        if missing:
            errors.append("faltan streams: " + ", ".join(missing))
        if extra:
            errors.append("streams no declarados: " + ", ".join(extra))

    for stream_id in sorted(expected_ids & set(streams)):
        info = streams.get(stream_id)
        if not isinstance(info, dict):
            errors.append(f"{stream_id}: entrada de stream inválida")
            continue
        raw_path = info.get("path")
        if not isinstance(raw_path, str) or not raw_path:
            errors.append(f"{stream_id}: falta path")
            continue
        try:
            path = _resolve_stream(paths, raw_path)
        except CaptureError as exc:
            errors.append(f"{stream_id}: {exc}")
            continue
        if not path.exists():
            errors.append(f"{stream_id}: falta {raw_path}")
            continue
        expected_hash = str(info.get("sha256") or "")
        actual_hash = _sha256_file(path)
        if expected_hash != actual_hash:
            errors.append(f"{stream_id}: sha256 no coincide")
        fmt = info.get("format")
        if fmt not in {"csv", "jsonl"}:
            errors.append(f"{stream_id}: formato no soportado {fmt!r}")
            continue
        expected_header = info.get("header")
        try:
            rows, actual_header, row_errors = _rows(path, str(fmt))
        except (OSError, ValueError) as exc:
            errors.append(f"{stream_id}: no se puede leer: {exc}")
            continue
        errors.extend(f"{stream_id}: {item}" for item in row_errors)
        if fmt == "csv" and expected_header is not None and actual_header != expected_header:
            errors.append(f"{stream_id}: cabecera distinta de la declarada")
        if _as_int(info.get("rows")) != rows:
            errors.append(f"{stream_id}: filas declaradas no coinciden")
        if stream_id == "bars":
            try:
                start = _as_date(manifest["window"]["start"])
                end = _as_date(manifest["window"]["end"])
                errors.extend(
                    f"{stream_id}: {item}"
                    for item in validate_bars_file(path, start=start, end=end)
                )
            except (KeyError, TypeError, ValueError) as exc:
                errors.append(f"{stream_id}: no se pudo validar la ventana: {exc}")

    fills = manifest.get("fills")
    if isinstance(fills, dict):
        raw_fills = fills.get("path")
        if not isinstance(raw_fills, str) or not raw_fills:
            errors.append("manifest.fills sin path")
        else:
            try:
                fills_path = _resolve_stream(paths, raw_fills)
            except CaptureError as exc:
                errors.append(f"manifest.fills: {exc}")
            else:
                if not fills_path.exists():
                    errors.append(f"manifest.fills: falta {raw_fills}")
                else:
                    if str(fills.get("sha256") or "") != _sha256_file(fills_path):
                        errors.append("manifest.fills: sha256 no coincide")
                    try:
                        rows_fills = sum(
                            1
                            for line in fills_path.read_text(encoding="utf-8").splitlines()
                            if line.strip()
                        )
                    except (OSError, ValueError) as exc:
                        errors.append(f"manifest.fills: no se puede leer: {exc}")
                    else:
                        if _as_int(fills.get("rows")) != rows_fills:
                            errors.append("manifest.fills: filas no coinciden")

    sessions_info = manifest.get("sessions")
    if isinstance(sessions_info, dict):
        sealed = _session_dirs(paths)
        if _as_int(sessions_info.get("count")) != len(sealed):
            errors.append("manifest.sessions.count no coincide con las sesiones selladas")
        listed = sessions_info.get("list")
        if isinstance(listed, list) and listed != [day.isoformat() for day, _ in sealed]:
            errors.append("manifest.sessions.list no coincide con las sesiones selladas")

    status = manifest.get("status")
    if status not in {STATUS_SKELETON, STATUS_CAPTURED}:
        errors.append(f"status de captura no reconocido: {status!r}")
    if status == STATUS_CAPTURED and _as_int(
        (streams.get("bars") or {}).get("rows")
    ) <= 0:
        errors.append("una captura sellada no puede tener barras vacías")
    if status == STATUS_SKELETON:
        nonempty = [
            stream_id
            for stream_id, info in streams.items()
            if isinstance(info, dict) and _as_int(info.get("rows"), 0) > 0
        ]
        if nonempty:
            errors.append(
                "el esqueleto tiene streams con datos; cambia el estado a capturado: "
                + ", ".join(sorted(nonempty))
            )

    return {
        "ok": not errors,
        "window_id": window_id,
        "errors": errors,
        "manifest": manifest,
    }


def load_manifest_strict(
    *, window_id: str, root: Path | str | None = None
) -> dict[str, Any]:
    """Carga el manifiesto solo si todos sus hashes y guardas verifican.

    Es la variante que deben usar los consumidores que no pueden continuar con
    un artefacto dudoso. ``verify_capture`` sigue existiendo para el panel, que
    necesita reportar el error en lugar de lanzarlo.
    """
    report = verify_capture(window_id=window_id, root=root)
    if not report.get("ok"):
        errors = report.get("errors") or ["manifiesto de captura no válido"]
        raise CaptureError("captura no verificada: " + "; ".join(str(item) for item in errors))
    manifest = report.get("manifest")
    if not isinstance(manifest, dict):
        raise CaptureError("captura sin manifiesto válido")
    return manifest


# ---------------------------------------------------------------------------
# Captura de una sesión: normalización, validación, sellado y cadena
# ---------------------------------------------------------------------------


def _parse_captured_at(value: datetime | str | None) -> datetime:
    """Normaliza el instante de captura; exige zona horaria explícita."""
    if value is None:
        moment = datetime.now(timezone.utc)
    elif isinstance(value, datetime):
        moment = value
    else:
        try:
            moment = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise CaptureError(f"captured_at inválido: {value!r}") from exc
    if moment.tzinfo is None:
        raise CaptureError("captured_at debe incluir zona horaria")
    return moment.astimezone(timezone.utc)


def _utc_text(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )


def _session_manifest_hash(manifest: Mapping[str, Any]) -> str:
    payload = {key: value for key, value in manifest.items() if key != "session_sha256"}
    return _sha256_bytes(_canonical(payload))


def _json_file(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CaptureError(f"manifiesto de sesión ilegible: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise CaptureError(f"manifiesto de sesión inválido: {path}")
    return value


def _session_dirs(paths: CapturePaths) -> list[tuple[date, Path]]:
    """Sesiones selladas ordenadas; ignora directorios temporales."""
    result: list[tuple[date, Path]] = []
    if not paths.sessions.exists():
        return result
    for entry in paths.sessions.iterdir():
        if not entry.is_dir():
            continue
        try:
            day = date.fromisoformat(entry.name)
        except ValueError:
            continue
        if (entry / "manifest.json").exists():
            result.append((day, entry))
    return sorted(result)


def _previous_session_manifest(
    paths: CapturePaths, day: date
) -> dict[str, Any] | None:
    previous: dict[str, Any] | None = None
    for prior, folder in _session_dirs(paths):
        if prior >= day:
            break
        previous = _json_file(folder / "manifest.json")
    return previous


def _window_identity(window_id: str, base: Path) -> tuple[str, str]:
    """Identidad T0 (código y config) si ``window.json`` está disponible."""
    path = Path(base) / window_id / "window.json"
    if not path.exists():
        return "", ""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "", ""
    arms = payload.get("arms") if isinstance(payload, dict) else None
    if not isinstance(arms, dict):
        return "", ""
    code_hashes = {
        str(meta.get("code_sha256"))
        for meta in arms.values()
        if isinstance(meta, dict) and meta.get("code_sha256")
    }
    code = next(iter(code_hashes)) if len(code_hashes) == 1 else ""
    config = ""
    for name in ("control", "treatment", "retr33", "retr34", "retr30"):
        meta = arms.get(name)
        if isinstance(meta, dict) and meta.get("config_file_sha256"):
            config = str(meta["config_file_sha256"])
            break
    if not config:
        for meta in arms.values():
            if isinstance(meta, dict) and meta.get("config_file_sha256"):
                config = str(meta["config_file_sha256"])
                break
    return code, config


def _fills_payload(session: str, fills: Iterable[Any]) -> bytes:
    """``fills.jsonl`` auditable: una línea por minuto plano rellenado."""
    lines: list[str] = [
        json.dumps(
            {
                "session": session,
                "timestamp": local_dt(fill.ts).isoformat(timespec="seconds"),
                "symbol": fill.symbol,
                "contract": fill.contract,
                "previous_close": fill.previous_close,
                "reason": "isolated_no_trade_minute",
                "gap_before": 1,
                "gap_after": 1,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        for fill in fills
    ]
    return ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")


def _manifest_integrity_errors(
    paths: CapturePaths,
    manifest: Mapping[str, Any],
    folder: Path,
    *,
    check_identity: bool,
    session_name: str | None = None,
) -> list[str]:
    """Comprueba el sello, los artefactos y (opcionalmente) la identidad."""
    errors: list[str] = []
    name = session_name or folder.name
    if manifest.get("schema") != CAPTURE_SESSION_SCHEMA:
        errors.append(
            f"schema inesperado: {manifest.get('schema')!r}; "
            f"se esperaba {CAPTURE_SESSION_SCHEMA!r}"
        )
    if manifest.get("window_id") != paths.root.parent.name:
        errors.append("window_id del manifiesto de sesión no coincide")
    if manifest.get("session") != name:
        errors.append("session del manifiesto no coincide con el directorio")
    if manifest.get("status") not in SESSION_STATUSES:
        errors.append(f"status de sesión no reconocido: {manifest.get('status')!r}")

    captured_raw = str(manifest.get("captured_at_et") or "")
    try:
        captured = datetime.fromisoformat(captured_raw)
        if captured.tzinfo is None:
            raise ValueError("sin zona horaria")
        if et_date(int(captured.timestamp())).isoformat() != name:
            errors.append("captured_at_et no pertenece a la sesión")
    except ValueError as exc:
        errors.append(f"captured_at_et inválido: {exc}")

    expected_hash = str(manifest.get("session_sha256") or "")
    if expected_hash != _session_manifest_hash(manifest):
        errors.append("session_sha256 no coincide: el manifiesto fue alterado")

    hashes = manifest.get("hashes")
    if not isinstance(hashes, dict):
        errors.append("manifest.hashes debe ser un objeto")
        hashes = {}
    bars_path = folder / "bars.csv"
    fills_path = folder / "fills.jsonl"
    if not bars_path.exists():
        errors.append("falta bars.csv de la sesión")
    elif str(hashes.get("bars_sha256") or "") != _sha256_file(bars_path):
        errors.append("bars_sha256 no coincide")
    if not fills_path.exists():
        errors.append("falta fills.jsonl de la sesión")
    elif str(hashes.get("fills_sha256") or "") != _sha256_file(fills_path):
        errors.append("fills_sha256 no coincide")

    if bars_path.exists():
        lines = [line for line in bars_path.read_text(encoding="utf-8").splitlines() if line]
        if not lines or lines[0] != ",".join(BAR_HEADER):
            errors.append("cabecera de bars.csv inesperada")
        elif _as_int(manifest.get("rows")) != len(lines) - 1:
            errors.append("el número de filas de bars.csv no coincide")
    if fills_path.exists():
        fills_rows = sum(
            1 for line in fills_path.read_text(encoding="utf-8").splitlines() if line.strip()
        )
        if _as_int(hashes.get("fills_rows")) != fills_rows:
            errors.append("el número de fills no coincide")

    try:
        day = date.fromisoformat(name)
    except ValueError:
        day = None
    if day is not None:
        previous = _previous_session_manifest(paths, day)
        expected_prev = str((previous or {}).get("session_sha256") or GENESIS)
        if str(hashes.get("prev_session_sha256") or "") != expected_prev:
            errors.append("prev_session_sha256 no coincide con la sesión anterior")

    validation = manifest.get("validation")
    if not isinstance(validation, dict) or validation.get("ok") is not True:
        errors.append("la validación de la sesión no es ok")

    holdout = manifest.get("holdout")
    if not isinstance(holdout, dict):
        errors.append("manifest.holdout debe ser un objeto")
    elif holdout.get("sealed") is not True or holdout.get("accessed") is not False:
        errors.append("holdout.sealed/accessed inválidos en la sesión")

    if check_identity and bars_path.exists():
        try:
            report = inspect_csv(
                bars_path,
                REQUIRED_SYMBOLS,
                series_mode="raw",
                exclude_roll_sessions=False,
                allow_forward=True,
            )
        except (OSError, ValueError) as exc:
            errors.append(f"no se puede revalidar la sesión: {exc}")
        else:
            if not report.get("ok"):
                errors.append(
                    "la sesión ya no valida: " + "; ".join(report.get("errors") or [])
                )
            if str(manifest.get("dataset_id") or "") != str(report.get("dataset_id") or ""):
                errors.append("dataset_id no coincide con las barras selladas")
            if str(manifest.get("series_id") or "") != str(report.get("series_id") or ""):
                errors.append("series_id no coincide con las barras selladas")
    return errors


def load_session_manifest_strict(
    *,
    window_id: str,
    session_date: date | str,
    root: Path | str | None = None,
) -> dict[str, Any]:
    """Carga el sello de una sesión de datos y verifica toda su cadena.

    Es la puerta que usa el cierre del brazo (B11): sin un sello de datos
    íntegro y ligado a la misma fecha, la sesión de trading no es válida.
    """
    window = validate_window_id(window_id)
    day = guard_session_date(session_date)
    paths = capture_paths(root, window)
    folder = paths.sessions / day.isoformat()
    manifest_path = folder / "manifest.json"
    if not manifest_path.exists():
        raise CaptureError(f"falta el sello de datos de {day.isoformat()}: {manifest_path}")
    manifest = _json_file(manifest_path)
    errors = _manifest_integrity_errors(
        paths, manifest, folder, check_identity=True
    )
    if errors:
        raise CaptureError(
            f"sello de datos no verificado para {day.isoformat()}: " + "; ".join(errors)
        )
    return manifest


def _replace_validated_bars(
    paths: CapturePaths, data: bytes, *, start: date, end: date
) -> None:
    """Escribe el agregado solo después de validarlo en un temporal."""
    fd, temporary = tempfile.mkstemp(
        dir=str(paths.root), prefix=".capture-bars-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        errors = validate_bars_file(Path(temporary), start=start, end=end)
        if errors:
            raise CaptureError(
                "agregado de barras inválido: " + "; ".join(errors[:5])
            )
        os.replace(temporary, paths.bars)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _rebuild_aggregates(
    paths: CapturePaths, *, start: date, end: date
) -> tuple[int, int]:
    """Reconstruye ``bars_forward.csv`` y ``fills.jsonl`` desde lo sellado."""
    sessions = _session_dirs(paths)
    if not sessions:
        raise CaptureError("no hay sesiones selladas para reconstruir el agregado")
    header = ",".join(BAR_HEADER)
    bar_lines: list[str] = [header]
    fill_lines: list[str] = []
    for _, folder in sessions:
        manifest = _json_file(folder / "manifest.json")
        errors = _manifest_integrity_errors(
            paths, manifest, folder, check_identity=False
        )
        if errors:
            raise CaptureError(
                f"sesión {folder.name} no verificada: " + "; ".join(errors)
            )
        lines = (folder / "bars.csv").read_text(encoding="utf-8").splitlines()
        if not lines or lines[0] != header:
            raise CaptureError(f"cabecera inesperada en {folder / 'bars.csv'}")
        bar_lines.extend(line for line in lines[1:] if line.strip())
        fill_lines.extend(
            line
            for line in (folder / "fills.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        )
    _replace_validated_bars(
        paths, ("\n".join(bar_lines) + "\n").encode("utf-8"), start=start, end=end
    )
    _atomic_write(
        paths.root / "fills.jsonl",
        ("\n".join(fill_lines) + ("\n" if fill_lines else "")).encode("utf-8"),
    )
    return len(bar_lines) - 1, len(fill_lines)


def _refresh_capture_manifest(
    paths: CapturePaths,
    *,
    session_manifest: Mapping[str, Any],
    fills_rows: int,
) -> None:
    """Actualiza el manifiesto de la captura completa tras sellar una sesión."""
    manifest = _json_file(paths.manifest)
    sessions = _session_dirs(paths)
    manifest["status"] = STATUS_CAPTURED
    manifest["captured_at"] = session_manifest.get("captured_at")
    manifest["streams"] = _stream_info(paths)
    fills_path = paths.root / "fills.jsonl"
    manifest["fills"] = {
        "path": "fills.jsonl",
        "sha256": _sha256_file(fills_path),
        "rows": fills_rows,
    }
    manifest["sessions"] = {
        "dir": "sessions",
        "count": len(sessions),
        "list": [day.isoformat() for day, _ in sessions],
        "last_session": sessions[-1][0].isoformat(),
        "last_session_sha256": session_manifest.get("session_sha256"),
    }
    manifest["notes"] = [
        "Captura por sesión: cada sesión está sellada en capture/sessions/<date>/.",
        "bars_forward.csv y fills.jsonl se reconstruyen desde las sesiones selladas.",
        "La captura no arranca el motor ni ejecuta backtests.",
    ]
    manifest["manifest_sha256"] = _manifest_hash(manifest)
    _atomic_write(
        paths.manifest,
        (
            json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        ).encode("utf-8"),
    )


def _restore_bytes(path: Path, data: bytes | None) -> None:
    if data is None:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        return
    _atomic_write(path, data)


def capture_session(
    *,
    window_id: str,
    session_date: date | str,
    definition_records: Iterable[dict[str, Any]],
    bar_records: Iterable[dict[str, Any]],
    source: Mapping[str, Any],
    root: Path | str | None = None,
    captured_at: datetime | str | None = None,
) -> dict[str, Any]:
    """Captura, valida y sella una sesión completa de forma atómica.

    - normaliza y valida con el conversor forward (39 contratos);
    - exige que ``captured_at`` sea del mismo día ET (sin backfill);
    - escribe la sesión en un directorio temporal y la publica con ``os.replace``;
    - reconstruye el agregado y actualiza el manifiesto solo después;
    - si algo falla después de publicar, retira la sesión y restaura el agregado.
    """
    window = validate_window_id(window_id)
    day = guard_session_date(session_date)
    base = Path(root).expanduser() if root is not None else FORWARD_ROOT
    paths = capture_paths(base, window)
    if not paths.manifest.exists():
        raise CaptureError(
            f"falta el manifiesto de captura: {paths.manifest}; ejecuta init primero"
        )
    current = verify_capture(window_id=window, root=base)
    if not current["ok"]:
        raise CaptureError(
            "la captura existente no verifica: "
            + "; ".join(str(item) for item in current["errors"])
        )
    existing_manifest = current.get("manifest") or {}

    moment = _parse_captured_at(captured_at)
    captured_et = local_dt(int(moment.timestamp()))
    if captured_et.date() != day:
        raise CaptureError(
            "captura no prospective: "
            f"captured_at {captured_et.isoformat()} no es la sesión {day.isoformat()}"
        )
    scheduled = early_close_time(day)
    close_minute = hm_to_minutes(scheduled or "16:00")
    if captured_et.hour * 60 + captured_et.minute < close_minute:
        raise CaptureError(
            "captura antes del cierre: "
            f"{captured_et.isoformat()} < {scheduled or '16:00'} ET"
        )
    if not isinstance(source, Mapping) or not source.get("provider"):
        raise CaptureError("source debe ser un objeto con provider")

    folder = paths.sessions / day.isoformat()
    if folder.exists():
        raise CaptureError(f"la sesión {day.isoformat()} ya está capturada: {folder}")

    result = databento_fetch.convert(
        definition_records,
        bar_records,
        day,
        day,
        dates=[day],
        expected_codes=databento_fetch.FORWARD_EXPECTED_CODES,
        forward=True,
    )
    rolls = databento_fetch.roll_dates_for_window(result.definitions, day, day)
    status = (
        STATUS_SESSION_EXCLUDED_ROLL
        if any(day in days for days in rolls.values())
        else STATUS_SESSION_CAPTURED
    )

    end_minute = hm_to_minutes(scheduled or "16:00")
    expected_bars = end_minute - hm_to_minutes("09:00")
    last = end_minute - 1
    rth_end = f"{last // 60:02d}:{last % 60:02d}"

    contracts: dict[str, str] = {}
    expiries: dict[str, str] = {}
    for root_symbol in databento_fetch.ROOTS:
        active = databento_fetch.active_definition(
            result.definitions, root_symbol, day
        )
        contracts[root_symbol] = active.code
        expiries[active.code] = active.expiry.isoformat()

    paths.sessions.mkdir(parents=True, exist_ok=True)
    stage = Path(
        tempfile.mkdtemp(dir=str(paths.sessions), prefix=f".{day.isoformat()}-")
    )
    try:
        bars_path = stage / "bars.csv"
        fills_path = stage / "fills.jsonl"
        databento_fetch.write_csv(bars_path, result.rows)
        fills_path.write_bytes(_fills_payload(day.isoformat(), result.fills))

        validation = inspect_csv(
            bars_path,
            REQUIRED_SYMBOLS,
            series_mode="raw",
            exclude_roll_sessions=False,
            allow_forward=True,
        )
        if not validation.get("ok"):
            raise CaptureError(
                f"la sesión {day.isoformat()} no valida: "
                + "; ".join(validation.get("errors") or ["validación fallida"])
            )
        if validation.get("session_count") != 1 or validation.get("all_sessions") != [
            day.isoformat()
        ]:
            raise CaptureError(
                "la captura debe contener exactamente la sesión solicitada"
            )
        if int(validation.get("common_bars") or 0) != expected_bars:
            raise CaptureError(
                f"barras comunes {validation.get('common_bars')} != {expected_bars}"
            )
        session_validation = validation.get("session_validation") or {}
        detail = (session_validation.get("sessions") or [{}])[0]
        if not session_validation.get("ok") or not detail.get("or_complete"):
            raise CaptureError(
                f"la sesión {day.isoformat()} está incompleta: "
                + "; ".join(session_validation.get("errors") or ["OR incompleto"])
            )
        counts = validation.get("counts") or {}
        if any(int(counts.get(symbol) or 0) != expected_bars for symbol in REQUIRED_SYMBOLS):
            raise CaptureError("los tres símbolos deben tener la sesión completa")

        previous = _previous_session_manifest(paths, day)
        previous_hash = (
            str(previous.get("session_sha256") or "") if previous else GENESIS
        )
        if previous and not previous_hash:
            raise CaptureError("la sesión anterior no tiene session_sha256")
        code_hash, config_hash = _window_identity(window, base)

        manifest: dict[str, Any] = {
            "schema": CAPTURE_SESSION_SCHEMA,
            "capture_schema": CAPTURE_SCHEMA,
            "window_id": window,
            "session": day.isoformat(),
            "status": status,
            "captured_at": _utc_text(moment),
            "captured_at_et": captured_et.isoformat(timespec="seconds"),
            "source": dict(source),
            "rth": {
                "start": "09:00",
                "end": rth_end,
                "bars_expected": expected_bars,
                "early_close": scheduled,
            },
            "contracts": contracts,
            "expiries": expiries,
            "rows": len(result.rows),
            "symbols": list(REQUIRED_SYMBOLS),
            "validation": {
                "ok": True,
                "errors": [],
                "warnings": list(validation.get("warnings") or []),
                "bars_by_symbol": {
                    symbol: int(counts.get(symbol) or 0)
                    for symbol in REQUIRED_SYMBOLS
                },
                "aligned": bool(validation.get("aligned")),
                "duplicates": 0,
                "gaps": int(validation.get("gap_count") or 0),
                "flat_fills": len(result.fills),
                "common_bars": int(validation.get("common_bars") or 0),
                "expected_bars": expected_bars,
            },
            "hashes": {
                "bars_sha256": _sha256_file(bars_path),
                "fills_sha256": _sha256_file(fills_path),
                "fills_rows": len(result.fills),
                "prev_session_sha256": previous_hash,
            },
            "dataset_id": str(validation.get("dataset_id") or ""),
            "series_id": str(validation.get("series_id") or ""),
            "holdout": {
                "id": "H1",
                "start": HOLDOUT_START.isoformat(),
                "end": HOLDOUT_END.isoformat(),
                "sealed": True,
                "accessed": False,
            },
            "code_sha256": code_hash,
            "config_file_sha256": config_hash,
        }
        manifest["session_sha256"] = _session_manifest_hash(manifest)
        errors = _manifest_integrity_errors(
            paths,
            manifest,
            stage,
            check_identity=True,
            session_name=day.isoformat(),
        )
        if errors:
            raise CaptureError(
                "el sello de la sesión no verifica antes de publicar: "
                + "; ".join(errors)
            )
        (stage / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        window_range = existing_manifest.get("window") or {}
        aggregate_start = _as_date(window_range.get("start", FORWARD_START))
        aggregate_end = _as_date(window_range.get("end", FORWARD_END))
        old_bars = paths.bars.read_bytes() if paths.bars.exists() else None
        old_fills = (
            (paths.root / "fills.jsonl").read_bytes()
            if (paths.root / "fills.jsonl").exists()
            else None
        )
        old_manifest = paths.manifest.read_bytes()
        os.replace(stage, folder)
        stage = None  # type: ignore[assignment]
        try:
            _, fills_rows = _rebuild_aggregates(
                paths, start=aggregate_start, end=aggregate_end
            )
            _refresh_capture_manifest(
                paths, session_manifest=manifest, fills_rows=fills_rows
            )
            report = verify_capture(window_id=window, root=base)
            if not report["ok"]:
                raise CaptureError(
                    "la captura no verifica tras sellar: "
                    + "; ".join(str(item) for item in report["errors"])
                )
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            _restore_bytes(paths.bars, old_bars)
            _restore_bytes(paths.root / "fills.jsonl", old_fills)
            _restore_bytes(paths.manifest, old_manifest)
            raise
        return manifest
    finally:
        if stage is not None:
            shutil.rmtree(stage, ignore_errors=True)


def capture_session_from_fixture(
    *,
    window_id: str,
    session_date: date | str,
    fixture: Path | str,
    root: Path | str | None = None,
    captured_at: datetime | str | None = None,
) -> dict[str, Any]:
    """Captura una sesión desde un fixture local, sin red ni credenciales."""
    path = Path(fixture)
    payload = databento_fetch.load_fixture(path)
    return capture_session(
        window_id=window_id,
        session_date=session_date,
        definition_records=payload["definitions"],
        bar_records=payload["bars"],
        source={
            "provider": "fixture",
            "dataset": "local",
            "schema": "ohlcv-1m",
            "stype_in": "raw_symbol",
            "stype_out": "raw_symbol",
            "path": str(path),
        },
        root=root,
        captured_at=captured_at,
    )


def capture_session_from_databento(
    *,
    window_id: str,
    session_date: date | str,
    client: Any,
    dataset: str = databento_fetch.DATASET,
    root: Path | str | None = None,
    captured_at: datetime | str | None = None,
) -> dict[str, Any]:
    """Descarga la sesión con Databento y la sella (sin ``--activate``)."""
    day = guard_session_date(session_date)
    definitions_records = databento_fetch.download_definitions(
        client, dataset, day, day, allow_future=True
    )
    definitions = databento_fetch.parse_definitions(
        definitions_records, databento_fetch.FORWARD_EXPECTED_CODES
    )
    bars = databento_fetch.download_bars(client, dataset, definitions, day, day)
    return capture_session(
        window_id=window_id,
        session_date=day,
        definition_records=definitions_records,
        bar_records=bars,
        source={
            "provider": "databento",
            "dataset": dataset,
            "schema": "ohlcv-1m",
            "stype_in": "raw_symbol",
            "stype_out": "raw_symbol",
        },
        root=root,
        captured_at=captured_at,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Crea, captura o verifica una ventana forward. "
            "No arranca el motor ni ejecuta backtests."
        )
    )
    parser.add_argument("command", choices=("init", "capture", "verify"))
    parser.add_argument("--window-id", required=True)
    parser.add_argument(
        "--root",
        type=Path,
        default=FORWARD_ROOT,
        help=f"Raíz de ventanas forward (por defecto {FORWARD_ROOT}).",
    )
    parser.add_argument("--start", default=FORWARD_START.isoformat())
    parser.add_argument("--end", default=FORWARD_END.isoformat())
    parser.add_argument(
        "--date",
        default=None,
        help="Sesión a capturar (YYYY-MM-DD); obligatoria con capture.",
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        default=None,
        help="JSON local con definitions y bars; captura sin red ni credenciales.",
    )
    parser.add_argument(
        "--captured-at",
        default=None,
        help="Instante ISO-8601 con zona; por defecto ahora. Debe ser del día ET.",
    )
    parser.add_argument("--dataset", default=databento_fetch.DATASET)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            result = init_capture(
                window_id=args.window_id,
                root=args.root,
                start=args.start,
                end=args.end,
            )
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        if args.command == "capture":
            if not args.date:
                parser.error("capture exige --date YYYY-MM-DD")
            if args.fixture is not None:
                result = capture_session_from_fixture(
                    window_id=args.window_id,
                    session_date=args.date,
                    fixture=args.fixture,
                    root=args.root,
                    captured_at=args.captured_at,
                )
            else:
                api_key = os.environ.get("DATABENTO_API_KEY", "").strip()
                if not api_key:
                    raise SystemExit(
                        "Falta DATABENTO_API_KEY. Exporta la clave o usa --fixture."
                    )
                db = databento_fetch._import_databento()
                result = capture_session_from_databento(
                    window_id=args.window_id,
                    session_date=args.date,
                    client=db.Historical(api_key),
                    dataset=args.dataset,
                    root=args.root,
                    captured_at=args.captured_at,
                )
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        report = verify_capture(window_id=args.window_id, root=args.root)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ok"] else 1
    except (CaptureError, ValueError) as exc:
        print(f"FORWARD_CAPTURE_FAIL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
