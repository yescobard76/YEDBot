"""Cierre de sesión forward: verificación de integridad y export sellado.

El cierre es idempotente por fecha: una sesión ya sellada no se reescribe. Si
la identidad T0 no coincide, la sesión se escribe como inválida y el ledger
registra `INTEGRITY_FAIL`; la ventana queda NO_VÁLIDA.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import sqlite3
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

from .capture import (
    CaptureError,
    capture_paths,
    guard_session_date,
    load_session_manifest_strict,
)
from .identity import GENESIS, now_utc, read_snapshot, verify_snapshot
from .ledger import Ledger, canonical_bytes, derive_status, read_records, verify_chain
from .loader import ForwardIntegrityError, load_strict
from .paths import (
    arm_dir,
    ledger_path,
    profile_dir,
    sessions_dir,
    validate_arm,
    validate_window_id,
    window_dir,
)
from server.timeutil import et_date_str

SESSION_SCHEMA = "forward-session-v1"
SIGNAL_SCHEMA = "forward-signal-v1"
TRACE_FIELDS = (
    "id",
    "mode",
    "signal_id",
    "direction",
    "qty",
    "entry_ts",
    "exit_ts",
    "pnl",
    "r_multiple",
    "exit_reason",
)
# Campos del export de señales ejecutadas (plan §6.6). Se leen solo los que
# existan en la DB del brazo para no romper bases antiguas o de harness.
SIGNAL_FIELDS = (
    "id",
    "mode",
    "signal_id",
    "symbol",
    "direction",
    "qty",
    "entry_ts",
    "entry_price",
    "exit_ts",
    "exit_price",
    "stop",
    "target",
    "pnl",
    "r_multiple",
    "exit_reason",
    "contract",
    "expiry",
    "meta",
)


class SessionError(RuntimeError):
    """La sesión no se puede cerrar de forma íntegra."""


def _guard_session_date(value: str) -> str:
    """Rechaza holdout, muestras prohibidas y fechas fuera del forward."""
    try:
        day = date.fromisoformat(str(value))
    except (TypeError, ValueError) as exc:
        raise SessionError(f"fecha de sesión inválida: {value!r} (usa YYYY-MM-DD)") from exc
    try:
        guard_session_date(day)
    except Exception as exc:  # CaptureError es un ValueError; se conserva el mensaje.
        raise SessionError(str(exc)) from exc
    return day.isoformat()


def _read_rows(db_path: Path, fields: tuple[str, ...]) -> list[dict[str, Any]]:
    """Lee columnas disponibles de ``trades`` en modo read-only.

    La proyección se adapta al esquema real: una DB antigua o de harness puede
    no tener todas las columnas del export de señales.
    """
    if not db_path.exists():
        raise SessionError(f"DB del brazo ausente: {db_path}")
    uri = f"file:{db_path.as_posix()}?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        try:
            available = {
                str(row["name"])
                for row in conn.execute("PRAGMA table_info(trades)").fetchall()
            }
            selected = [field for field in fields if field in available]
            if "signal_id" in fields and "signal_id" not in selected:
                raise SessionError("la tabla trades no tiene signal_id")
            if not selected:
                raise SessionError("la tabla trades no tiene columnas legibles")
            rows = conn.execute(
                f"SELECT {', '.join(selected)} FROM trades "
                "WHERE mode = 'paper' ORDER BY exit_ts"
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        raise SessionError(f"no se puede leer la DB del brazo: {exc}") from exc
    return [dict(row) for row in rows]


def _read_trades(db_path: Path) -> list[dict[str, Any]]:
    """Lee la DB del brazo en modo read-only; un fallo no es una sesión vacía."""
    return _read_rows(db_path, TRACE_FIELDS)


def _read_signal_trades(db_path: Path) -> list[dict[str, Any]]:
    return _read_rows(db_path, SIGNAL_FIELDS)


def _trade_day(trade: dict[str, Any]) -> str:
    try:
        return et_date_str(int(trade.get("exit_ts") or 0))
    except Exception:  # noqa: BLE001
        return ""


def _curve(trades: list[dict[str, Any]], initial: float) -> tuple[list[dict[str, Any]], float]:
    equity = float(initial)
    peak = equity
    max_dd = 0.0
    rows = [{"seq": 0, "ts": "", "equity": equity, "peak": peak, "drawdown": 0.0}]
    for index, trade in enumerate(trades, start=1):
        equity += float(trade.get("pnl") or 0.0)
        peak = max(peak, equity)
        drawdown = peak - equity
        max_dd = max(max_dd, drawdown)
        rows.append(
            {
                "seq": index,
                "ts": int(trade.get("exit_ts") or 0),
                "equity": equity,
                "peak": peak,
                "drawdown": drawdown,
            }
        )
    return rows, max_dd


def _profit_factor(pnls: list[float]) -> float | None:
    gross_win = sum(value for value in pnls if value > 0)
    gross_loss = abs(sum(value for value in pnls if value < 0))
    if gross_loss == 0:
        return None
    return round(gross_win / gross_loss, 4)


def _atomic_write(path: Path, data: bytes) -> None:
    """Escribe un artefacto sellado sin dejar una versión parcial visible."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        dir=str(path.parent), prefix=".forward-session-", suffix=".tmp"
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


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    _atomic_write(
        path,
        (json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode(
            "utf-8"
        ),
    )


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    buffer = io.StringIO()
    for row in rows:
        buffer.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    _atomic_write(path, buffer.getvalue().encode("utf-8"))


def _write_curve(path: Path, rows: list[dict[str, Any]]) -> None:
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer, fieldnames=["seq", "ts", "equity", "peak", "drawdown"], lineterminator="\n"
    )
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    _atomic_write(path, buffer.getvalue().encode("utf-8"))


def _file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def _session_hash(record: dict[str, Any]) -> str:
    payload = {key: value for key, value in record.items() if key != "session_sha256"}
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()


def _previous_session_hash(folder: Path, current: str) -> str:
    entries = sorted(path for path in folder.glob("*.json") if path.stem < current)
    if not entries:
        return GENESIS
    path = entries[-1]
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise SessionError(f"sesión previa ilegible: {path}: {exc}") from exc
    previous = str(value.get("session_sha256") or "")
    if not previous:
        raise SessionError(f"sesión previa sin session_sha256: {path}")
    return previous


def _signal_record(trade: dict[str, Any], session_date: str) -> dict[str, Any] | None:
    """Señal ejecutada derivada de un trade; sin ``signal_id`` no hay señal."""
    signal_id = str(trade.get("signal_id") or "").strip()
    if not signal_id:
        return None
    return {
        "schema": SIGNAL_SCHEMA,
        "signal_id": signal_id,
        "session": session_date,
        "direction": trade.get("direction"),
        "qty": trade.get("qty"),
        "entry_ts": trade.get("entry_ts"),
        "entry_price": trade.get("entry_price"),
        "stop": trade.get("stop"),
        "target": trade.get("target"),
        "status": "filled",
        "trade_id": trade.get("id"),
        "symbol": trade.get("symbol"),
        "contract": trade.get("contract"),
        "expiry": trade.get("expiry"),
        "exit_ts": trade.get("exit_ts"),
        "exit_price": trade.get("exit_price"),
        "pnl": trade.get("pnl"),
        "r_multiple": trade.get("r_multiple"),
        "exit_reason": trade.get("exit_reason"),
    }


def _read_stream(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            rows.append(value)
    return rows


def _export_signals(
    arm_path: Path,
    session_date: str,
    trades: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Exporta ejecutadas al stream del brazo y devuelve (stream, sesión).

    El stream es append-only por ``signal_id``: reexportar no duplica. Las
    señales rechazadas o no filladas no existen en ``trades`` y no se incluyen.
    """
    path = arm_path / "signals.jsonl"
    merged: dict[str, dict[str, Any]] = {}
    for row in _read_stream(path):
        signal_id = str(row.get("signal_id") or "").strip()
        if signal_id:
            merged[signal_id] = row
    session_rows: list[dict[str, Any]] = []
    for trade in trades:
        if _trade_day(trade) != session_date:
            continue
        record = _signal_record(trade, session_date)
        if record is None:
            continue
        merged[record["signal_id"]] = record
        session_rows.append(record)
    rows = sorted(
        merged.values(),
        key=lambda item: (int(item.get("entry_ts") or 0), str(item.get("signal_id") or "")),
    )
    _write_jsonl(path, rows)
    return rows, session_rows


def export_signals(
    *, window_id: str, arm: str, session_date: str
) -> dict[str, Any]:
    """Exporta las señales ejecutadas desde ``trades`` antes del cierre."""
    window_id = validate_window_id(window_id)
    arm = validate_arm(arm)
    session_date = _guard_session_date(session_date)
    profile = profile_dir(window_id, arm)
    trades = _read_signal_trades(profile / "yedbot.db")
    rows, session_rows = _export_signals(
        arm_dir(window_id, arm), session_date, trades
    )
    return {
        "ok": True,
        "window_id": window_id,
        "arm": arm,
        "session": session_date,
        "exported": len(session_rows),
        "total": len(rows),
        "path": str(arm_dir(window_id, arm) / "signals.jsonl"),
    }


def close_session(
    *,
    window_id: str,
    arm: str,
    session_date: str,
    note: str = "",
) -> dict[str, Any]:
    window_id = validate_window_id(window_id)
    arm = validate_arm(arm)
    session_date = _guard_session_date(session_date)
    profile = profile_dir(window_id, arm)
    arm_path = arm_dir(window_id, arm)
    snapshot = read_snapshot(profile)
    ledger = Ledger(ledger_path(window_id, arm), window_id, arm)

    folder = sessions_dir(window_id, arm)
    folder.mkdir(parents=True, exist_ok=True)
    session_file = folder / f"{session_date}.json"
    if session_file.exists():
        return {
            "ok": False,
            "reason": f"la sesión {session_date} ya está sellada",
            "session_file": str(session_file),
        }

    problems = verify_snapshot(profile, snapshot)
    if not problems:
        try:
            load_strict(profile, snapshot)
        except ForwardIntegrityError as exc:
            problems = list(exc.problems)

    # B11: si la ventana tiene captura, el sello de datos de la misma fecha es
    # obligatorio y debe verificar. Una ventana sin captura (harness/legacy)
    # conserva el comportamiento anterior.
    data_manifest: dict[str, Any] | None = None
    data_problems: list[str] = []
    forward_root = window_dir(window_id).parent
    if capture_paths(forward_root, window_id).manifest.exists():
        try:
            data_manifest = load_session_manifest_strict(
                window_id=window_id,
                session_date=session_date,
                root=forward_root,
            )
        except (CaptureError, ValueError) as exc:
            data_problems = [f"sello de datos: {exc}"]
    problems = [*problems, *data_problems]

    initial = float(snapshot.get("initial_capital") or 25000.0)
    trades: list[dict[str, Any]] = []
    all_signals: list[dict[str, Any]] = []
    db_error = False
    if not problems:
        try:
            trades = _read_trades(profile / "yedbot.db")
            all_signals, _ = _export_signals(
                arm_path,
                session_date,
                _read_signal_trades(profile / "yedbot.db"),
            )
        except SessionError as exc:
            problems = [str(exc)]
            db_error = True

    previous = _previous_session_hash(folder, session_date)
    if problems:
        record: dict[str, Any] = {
            "schema": SESSION_SCHEMA,
            "window_id": window_id,
            "arm": arm,
            "session": session_date,
            "closed_at": now_utc(),
            "valid": False,
            "reason": (
                "DB del brazo no legible"
                if db_error
                else ("sello de datos" if data_problems else "integridad T0")
            ),
            "integrity_problems": problems,
            "note": note,
            "artifacts": {},
            "data_session_sha256": (data_manifest or {}).get("session_sha256"),
            "dataset_id": (data_manifest or {}).get("dataset_id"),
            "series_id": (data_manifest or {}).get("series_id"),
            "config_file_sha256": str(snapshot.get("config_file_sha256") or ""),
            "code_sha256": str(snapshot.get("code_sha256") or ""),
            "prev_session_sha256": previous,
        }
        record["session_sha256"] = _session_hash(record)
        _write_json(session_file, record)
        ledger.append(
            "INTEGRITY_FAIL",
            {
                "stage": "session_close",
                "reason": record["reason"],
                "session": session_date,
                "problems": problems,
                "session_file": str(session_file),
                "data_session_sha256": record["data_session_sha256"],
            },
        )
        ledger.append(
            "SESSION_CLOSED",
            {
                "session": session_date,
                "valid": False,
                "session_sha256": record["session_sha256"],
                "data_session_sha256": record["data_session_sha256"],
            },
        )
        status = derive_status(read_records(ledger.path))
        return {
            "ok": True,
            "valid": False,
            "window_status": status,
            "session_file": str(session_file),
            "problems": problems,
        }

    day_trades = [trade for trade in trades if _trade_day(trade) == session_date]
    up_to = [trade for trade in trades if _trade_day(trade) <= session_date]
    curve, max_dd = _curve(up_to, initial)
    day_pnls = [float(trade.get("pnl") or 0.0) for trade in day_trades]
    up_to_pnls = [float(trade.get("pnl") or 0.0) for trade in up_to]
    signals = [
        row
        for row in all_signals
        if str(row.get("session") or "") == session_date
    ]

    artifact_dir = folder / session_date
    artifact_dir.mkdir(parents=True, exist_ok=True)
    trades_path = artifact_dir / "trades.jsonl"
    equity_path = artifact_dir / "equity.csv"
    signals_path = artifact_dir / "signals.jsonl"
    _write_jsonl(trades_path, day_trades)
    _write_curve(equity_path, curve)
    _write_jsonl(signals_path, signals)

    record = {
        "schema": SESSION_SCHEMA,
        "window_id": window_id,
        "arm": arm,
        "session": session_date,
        "closed_at": now_utc(),
        "valid": True,
        "reason": "",
        "note": note,
        "trades": {
            "count": len(day_trades),
            "net_pnl": round(sum(day_pnls), 2),
            "wins": sum(1 for value in day_pnls if value > 0),
            "losses": sum(1 for value in day_pnls if value < 0),
            "profit_factor": _profit_factor(day_pnls),
        },
        "cumulative": {
            "trades": len(up_to),
            "net_pnl": round(sum(up_to_pnls), 2),
            "expected_equity": round(initial + sum(up_to_pnls), 2),
            "equity": round(float(curve[-1]["equity"]), 2),
            "peak": round(float(curve[-1]["peak"]), 2),
            "max_drawdown": round(max_dd, 2),
        },
        "signals": {"count": len(signals)},
        "artifacts": {
            "trades_sha256": _file_hash(trades_path),
            "equity_sha256": _file_hash(equity_path),
            "signals_sha256": _file_hash(signals_path),
        },
        "data_session_sha256": (data_manifest or {}).get("session_sha256"),
        "dataset_id": (data_manifest or {}).get("dataset_id"),
        "series_id": (data_manifest or {}).get("series_id"),
        "config_file_sha256": str(snapshot.get("config_file_sha256") or ""),
        "code_sha256": str(snapshot.get("code_sha256") or ""),
        "prev_session_sha256": previous,
    }
    record["session_sha256"] = _session_hash(record)
    _write_json(session_file, record)
    ledger.append(
        "SESSION_CLOSED",
        {
            "session": session_date,
            "valid": True,
            "session_sha256": record["session_sha256"],
            "trades": record["trades"]["count"],
            "net_pnl": record["trades"]["net_pnl"],
            "equity": record["cumulative"]["equity"],
            "max_drawdown": record["cumulative"]["max_drawdown"],
            "data_session_sha256": record["data_session_sha256"],
        },
    )
    status = derive_status(read_records(ledger.path))
    return {
        "ok": True,
        "valid": True,
        "window_status": status,
        "session_file": str(session_file),
        "record": record,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sella una sesión forward.")
    parser.add_argument("--window-id", required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument(
        "--date",
        default=et_date_str(int(__import__("time").time())),
        help="Fecha de sesión en ET (YYYY-MM-DD).",
    )
    parser.add_argument("--note", default="")
    args = parser.parse_args(argv)
    try:
        result = close_session(
            window_id=args.window_id,
            arm=args.arm,
            session_date=args.date,
            note=args.note,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"FORWARD_SESSION_FAIL: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
