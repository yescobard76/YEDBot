"""Panel de observación de solo lectura del forward.

Lee exclusivamente artefactos (`window.json`, ledgers, sesiones selladas y
exports). No importa el motor, no abre la SQLite de ningún brazo y no tiene
rutas de escritura: cualquier método distinto de GET/HEAD responde 405.
"""

from __future__ import annotations

import argparse
import html
import json
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

import uvicorn

from .capture import verify_capture
from .identity import GENESIS, SNAPSHOT_SCHEMA, now_utc
from .ledger import (
    LedgerError,
    canonical_bytes,
    derive_status,
    has_incomplete_tail,
    read_records,
    verify_chain,
)
from .paths import FORWARD_ROOT, PANEL_PORT, validate_arm, validate_window_id

if TYPE_CHECKING:
    from fastapi import FastAPI, Request
    from fastapi.responses import Response

READ_ONLY = True


def _hash(value: Any) -> str:
    import hashlib

    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _file_sha256(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def _session_hash(record: dict[str, Any]) -> str:
    payload = {key: value for key, value in record.items() if key != "session_sha256"}
    return _hash(payload)


def _safe_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return value if isinstance(value, dict) else None


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _window_path(root: Path, window_id: str) -> Path:
    return Path(root) / validate_window_id(window_id)


def _arm_path(root: Path, window_id: str, arm: str) -> Path:
    return _window_path(root, window_id) / "arms" / validate_arm(arm)


def _capture_summary(root: Path) -> dict[str, Any]:
    """Resume el manifiesto de captura sin abrir la DB ni escribir nada."""
    manifest_path = root / "capture" / "manifest.json"
    if not manifest_path.exists():
        return {"present": False, "ok": None, "status": None, "errors": []}
    try:
        report = verify_capture(window_id=root.name, root=root.parent)
        manifest = report.get("manifest") or {}
        streams = manifest.get("streams") or {}
        return {
            "present": True,
            "ok": bool(report.get("ok")),
            "status": manifest.get("status"),
            "errors": list(report.get("errors") or []),
            "manifest_sha256": manifest.get("manifest_sha256"),
            "sessions": manifest.get("sessions") or {},
            "streams": {
                key: {
                    "rows": value.get("rows"),
                    "sha256": value.get("sha256"),
                }
                for key, value in streams.items()
                if isinstance(value, dict)
            },
        }
    except Exception as exc:
        return {
            "present": True,
            "ok": False,
            "status": None,
            "errors": [str(exc)],
        }


def _arm_summary(
    root: Path,
    window_id: str,
    arm: str,
    initial: float,
    snapshot: dict[str, Any],
) -> dict[str, Any]:
    base = _arm_path(root, window_id, arm)
    snapshot_ok = (
        snapshot.get("schema") == SNAPSHOT_SCHEMA
        and snapshot.get("window_id") == window_id
        and snapshot.get("arm") == arm
        and bool(snapshot.get("config_file_sha256"))
        and bool(snapshot.get("code_sha256"))
    )
    chain_problems: list[str] = []
    ledger_file = base / "ledger.jsonl"
    try:
        records = read_records(ledger_file)
        chain_problems = verify_chain(records)
        if has_incomplete_tail(ledger_file):
            chain_problems.append("ledger.jsonl: cola incompleta no sellada")
    except LedgerError as exc:
        records = []
        chain_problems = [str(exc)]

    sessions: list[dict[str, Any]] = []
    hash_problems: list[str] = []
    session_chain_problems: list[str] = []
    folder = base / "sessions"
    previous_session = GENESIS
    for path in sorted(folder.glob("*.json")) if folder.exists() else []:
        record = _safe_json(path)
        if record is None:
            hash_problems.append(f"{path.name}: JSON inválido")
            session_chain_problems.append(
                f"{path.name}: JSON inválido; cadena de sesiones no verificable"
            )
            previous_session = ""
            continue
        session_mismatch = record.get("session") != path.stem
        if session_mismatch:
            hash_problems.append(f"{path.name}: fecha de sesión no coincide")
            session_chain_problems.append(
                f"{path.name}: sesión ausente o no coincide; cadena de sesiones no verificable"
            )
        if record.get("session_sha256") != _session_hash(record):
            hash_problems.append(f"{path.name}: session_sha256 no coincide")
        if record.get("prev_session_sha256") != previous_session:
            session_chain_problems.append(
                f"{path.name}: prev_session_sha256 no enlaza con la sesión anterior"
            )
        previous_session = (
            "" if session_mismatch else str(record.get("session_sha256") or "")
        )
        if record.get("valid"):
            for key, name in (
                ("trades_sha256", "trades.jsonl"),
                ("equity_sha256", "equity.csv"),
                ("signals_sha256", "signals.jsonl"),
            ):
                artifact = folder / path.stem / name
                if not artifact.exists():
                    hash_problems.append(f"{path.stem}/{name}: ausente")
                elif _mapping(record.get("artifacts")).get(key) != _file_sha256(artifact):
                    hash_problems.append(f"{path.stem}/{name}: sha256 no coincide")
        sessions.append(record)
    valid_sessions = [item for item in sessions if item.get("valid")]
    last = valid_sessions[-1] if valid_sessions else None
    trades_total = sum(int(_mapping(item.get("trades")).get("count") or 0) for item in valid_sessions)
    net_total = round(
        sum(float(_mapping(item.get("trades")).get("net_pnl") or 0.0) for item in valid_sessions), 2
    )
    signals_total = sum(int(_mapping(item.get("signals")).get("count") or 0) for item in valid_sessions)
    equity = float(_mapping((last or {}).get("cumulative")).get("equity") or initial)
    max_dd = max(
        [float(_mapping(item.get("cumulative")).get("max_drawdown") or 0.0) for item in valid_sessions]
        or [0.0]
    )

    super_records: list[dict[str, Any]] = []
    super_problems: list[str] = []
    supervisor_file = base / "supervisor.jsonl"
    try:
        super_records = read_records(supervisor_file)
        super_problems = verify_chain(super_records)
        if has_incomplete_tail(supervisor_file):
            super_problems.append("supervisor.jsonl: cola incompleta no sellada")
    except LedgerError as exc:
        super_problems = [str(exc)]

    violations = [
        {"seq": item.get("seq"), "ts": item.get("ts"), "detail": item.get("detail")}
        for item in records
        if item.get("event") == "VIOLATION"
    ]
    integrity_failures = [
        {"seq": item.get("seq"), "ts": item.get("ts"), "detail": item.get("detail")}
        for item in records
        if item.get("event") == "INTEGRITY_FAIL"
    ]
    restarts = [
        item for item in super_records if item.get("event") == "ARM_RESTART"
    ]
    config_path = base / "profile" / "config.json"
    current_config = _file_sha256(config_path) if config_path.exists() else None
    config_ok = bool(snapshot_ok) and current_config == snapshot.get("config_file_sha256")

    status = derive_status(records)
    if (
        chain_problems
        or super_problems
        or hash_problems
        or session_chain_problems
        or not snapshot_ok
        or not config_ok
    ):
        status = "NO_VALIDA"

    return {
        "arm": arm,
        "status": status,
        "chain_ok": not chain_problems and not super_problems,
        "chain_problems": chain_problems + super_problems,
        "session_chain_ok": not session_chain_problems,
        "session_chain_problems": session_chain_problems,
        "hash_ok": (
            not hash_problems
            and not session_chain_problems
            and not chain_problems
            and config_ok
            and snapshot_ok
        ),
        "hash_problems": hash_problems,
        "snapshot_ok": snapshot_ok,
        "config_ok": config_ok,
        "config_file_sha256_current": current_config,
        "sessions_sealed": len(sessions),
        "sessions_valid": len(valid_sessions),
        "last_session": (last or {}).get("session"),
        "signals_total": signals_total,
        "trades_total": trades_total,
        "net_pnl": net_total,
        "equity": round(equity, 2),
        "max_drawdown": round(max_dd, 2),
        "config_file_sha256": snapshot.get("config_file_sha256"),
        "code_sha256": snapshot.get("code_sha256"),
        "events": len(records),
        "last_event": (
            {"event": records[-1].get("event"), "seq": records[-1].get("seq"),
             "ts": records[-1].get("ts")}
            if records
            else None
        ),
        "violations": violations,
        "integrity_failures": integrity_failures,
        "supervisor": {
            "events": len(super_records),
            "restarts": len(restarts),
            "last_event": (super_records[-1].get("event") if super_records else None),
        },
    }


def summarize_window(root: Path) -> dict[str, Any]:
    root = Path(root)
    window = _safe_json(root / "window.json")
    if not isinstance(window, dict):
        return {
            "window_id": root.name,
            "status": "NO_VALIDA",
            "error": "window.json inválido",
            "window_problems": ["window.json inválido"],
            "arms": {},
            "capture": _capture_summary(root),
        }
    window_problems: list[str] = []
    declared_window_id = window.get("window_id")
    if declared_window_id != root.name:
        window_problems.append(
            "window.json: window_id "
            f"{declared_window_id!r} no coincide con el directorio {root.name!r}"
        )
    capture = _capture_summary(root)
    arms: dict[str, Any] = {}
    raw_arms = window.get("arms")
    if not isinstance(raw_arms, dict):
        window_problems.append("window.json: 'arms' ausente o inválido")
        raw_arms = {}
    for raw_arm in raw_arms:
        try:
            arm = validate_arm(raw_arm)
        except ValueError as exc:
            window_problems.append(f"brazo inválido {raw_arm!r}: {exc}")
            continue
        snapshot = _safe_json(
            _arm_path(root.parent, root.name, arm) / "profile" / "snapshot.json"
        ) or {}
        initial = 25000.0
        if snapshot.get("initial_capital"):
            initial = float(snapshot["initial_capital"])
        arms[arm] = _arm_summary(root.parent, root.name, arm, initial, snapshot)
    statuses = [item["status"] for item in arms.values()]
    if window_problems or (capture.get("present") and not capture.get("ok")) or "NO_VALIDA" in statuses:
        status = "NO_VALIDA"
    elif "DETENIDA" in statuses:
        status = "DETENIDA"
    elif "ACTIVA" in statuses:
        status = "ACTIVA"
    else:
        status = "INICIADA"
    return {
        "window": {**window, "window_id": root.name},
        "window_id": root.name,
        "window_problems": window_problems,
        "status": status,
        "arms": arms,
        "capture": capture,
        "generated_at": now_utc(),
        "read_only": READ_ONLY,
    }


def summarize_all(root: Path = FORWARD_ROOT) -> list[dict[str, Any]]:
    if not root.exists():
        return []
    return [
        summarize_window(path)
        for path in sorted(root.iterdir())
        if path.is_dir() and (path / "window.json").exists()
    ]


def _html(summaries: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for summary in summaries:
        window = summary.get("window") or {}
        rows = []
        for arm, info in (summary.get("arms") or {}).items():
            bad = " class='bad'" if info["status"] == "NO_VALIDA" else ""
            rows.append(
                "<tr>"
                f"<td>{html.escape(arm)}</td>"
                f"<td{bad}>{html.escape(info['status'])}</td>"
                f"<td>{info['sessions_valid']}/{info['sessions_sealed']}</td>"
                f"<td>{info['signals_total']}</td>"
                f"<td>{info['trades_total']}</td>"
                f"<td>{info['net_pnl']:.2f}</td>"
                f"<td>{info['equity']:.2f}</td>"
                f"<td>{info['max_drawdown']:.2f}</td>"
                f"<td>{'OK' if info['chain_ok'] else 'ROTO'}</td>"
                f"<td>{'OK' if info['hash_ok'] else 'ROTO'}</td>"
                f"<td>{len(info['violations'])}</td>"
                f"<td>{len(info['integrity_failures'])}</td>"
                "</tr>"
            )
        events = [
            f"<li><b>window</b> {html.escape(str(problem))}</li>"
            for problem in summary.get("window_problems") or []
        ]
        for arm, info in (summary.get("arms") or {}).items():
            events.extend(
                f"<li><b>{html.escape(arm)}</b> VIOLATION seq {violation['seq']} "
                f"· {html.escape(json.dumps(violation['detail'], ensure_ascii=False))}</li>"
                for violation in info["violations"]
            )
            events.extend(
                f"<li><b>{html.escape(arm)}</b> INTEGRITY_FAIL seq {failure['seq']} "
                f"· {html.escape(json.dumps(failure['detail'], ensure_ascii=False))}</li>"
                for failure in info["integrity_failures"]
            )
        capture = summary.get("capture") or {}
        if not capture.get("present"):
            capture_label = "AUSENTE"
        elif capture.get("ok"):
            capture_label = f"OK ({capture.get('status')})"
        else:
            capture_label = "ROTA"
        capture_errors = capture.get("errors") or []
        blocks.append(
            f"<section><h2>{html.escape(str(summary.get('window_id')))} "
            f"<span class='bad'>{html.escape(summary['status'])}</span></h2>"
            f"<p class='meta'>kind={html.escape(str(window.get('kind')))} · "
            f"inicio={html.escape(str(window.get('start_date')))} · "
            f"captura={html.escape(capture_label)} · "
            f"{html.escape(str(window.get('note') or ''))}</p>"
            + (
                "<p class='events'>"
                + html.escape("; ".join(str(item) for item in capture_errors[:5]))
                + "</p>"
                if capture_errors
                else ""
            )
            + "<table><thead><tr><th>Brazo</th><th>Estado</th><th>Sesiones</th>"
            "<th>Señales</th><th>Trades</th><th>Neto</th><th>Equity</th><th>DD</th>"
            "<th>Cadena</th><th>Hashes</th><th>Violaciones</th><th>Integridad</th>"
            "</tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table><ul class='events'>"
            + ("".join(events) or "<li>Sin incidentes registrados</li>")
            + "</ul></section>"
        )
    return (
        "<!doctype html><html lang='es'><head><meta charset='utf-8'>"
        "<title>Forward · solo lectura</title><style>"
        "body{background:#0b0e13;color:#e6ebf2;font-family:system-ui;padding:24px}"
        "h1{font-size:20px}section{border:1px solid #1e2735;border-radius:10px;"
        "padding:16px;margin:16px 0;background:#111722}"
        "table{width:100%;border-collapse:collapse;font-size:13px}"
        "th,td{padding:6px 8px;border-bottom:1px solid #1e2735;text-align:right}"
        "th:first-child,td:first-child{text-align:left}"
        ".bad{color:#ff6b6b}.meta{color:#8a97a8;font-size:12px}"
        ".events{font-size:12px;color:#ffb3b3;line-height:1.7}"
        ".readonly{display:inline-block;padding:2px 8px;border-radius:999px;"
        "background:#17301f;color:#3ddc97;font-size:11px}"
        "</style></head><body><h1>Forward · panel de solo lectura "
        "<span class='readonly'>sin escritura</span></h1>"
        "<p class='meta'>Lee artefactos sellados. No habla con el motor.</p>"
        + ("".join(blocks) or "<p>No hay ventanas forward.</p>")
        + "</body></html>"
    )


def build_app(root: Path = FORWARD_ROOT) -> FastAPI:
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse, JSONResponse, Response

    app = FastAPI(
        title="YED forward panel (read-only)",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    @app.middleware("http")
    async def read_only(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method not in ("GET", "HEAD"):
            return JSONResponse(
                status_code=405,
                content={"detail": "panel de solo lectura: método no permitido"},
            )
        return await call_next(request)

    @app.get("/api/forward/summary")
    def summary() -> dict[str, Any]:
        return {"read_only": READ_ONLY, "windows": summarize_all(root)}

    @app.head("/api/forward/summary")
    def summary_head() -> Response:
        return Response(status_code=200, media_type="application/json")

    @app.get("/api/forward/windows/{window_id}")
    def one(window_id: str) -> Any:
        try:
            path = _window_path(root, window_id)
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"detail": str(exc)})
        if not (path / "window.json").exists():
            return JSONResponse(status_code=404, content={"detail": "ventana no encontrada"})
        return summarize_window(path)

    @app.head("/api/forward/windows/{window_id}")
    def one_head(window_id: str) -> Response:
        try:
            path = _window_path(root, window_id)
        except ValueError:
            return Response(status_code=400, media_type="application/json")
        if not (path / "window.json").exists():
            return Response(status_code=404, media_type="application/json")
        return Response(status_code=200, media_type="application/json")

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return _html(summarize_all(root))

    @app.head("/")
    def index_head() -> Response:
        return Response(status_code=200, media_type="text/html")

    return app


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Panel forward de solo lectura.")
    parser.add_argument("--port", type=int, default=PANEL_PORT)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--root", type=Path, default=FORWARD_ROOT)
    args = parser.parse_args(argv)
    uvicorn.run(build_app(args.root), host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
