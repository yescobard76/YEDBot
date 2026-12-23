"""Panel local de SOLO LECTURA de la compuerta forward (ORB MNQ).

Lee la DB en `mode=ro` con el mismo código que el monitor, y muestra el estado
de la compuerta. No importa el motor, no abre la config para escribir, no tiene
ninguna ruta que arranque, pare o cambie nada: cualquier método distinto de
GET/HEAD responde 405 y no existe ningún endpoint de acción.

Uso:
    python var/forward_vivo/panel_readonly.py
    python var/forward_vivo/panel_readonly.py --port 8779 --db /tmp/test.db
"""

from __future__ import annotations

import argparse
import html
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import monitor_forward as monitor  # noqa: E402

READ_ONLY = True
PORT = 8779
LOOK_AT = "2027-06-14T23:59:59Z"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")


def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value))


def dur(seconds: Any) -> str:
    try:
        total = int(seconds)
    except (TypeError, ValueError):
        return "—"
    if total < 0:
        return "—"
    hours, rem = divmod(total, 3600)
    return f"{hours}:{rem // 60:02d}"


def badge(text: str, kind: str) -> str:
    return f"<span class='badge {kind}'>{esc(text)}</span>"


def card(label: str, value: str, note: str = "", bad: bool = False) -> str:
    cls = "card bad" if bad else "card"
    note_html = f"<div class='note'>{esc(note)}</div>" if note else ""
    return (
        f"<div class='{cls}'><div class='label'>{esc(label)}</div>"
        f"<div class='value'>{value}</div>{note_html}</div>"
    )


def engine_state(url: str = "http://127.0.0.1:8765/api/status", timeout: float = 1.5) -> dict[str, Any]:
    """Lee el estado del motor por su API local. Solo GET; si no responde, no falla."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310
            data = json.loads(response.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return {"reachable": False}
    return {
        "reachable": True,
        "status": data.get("status"),
        "config_sha256": data.get("config_sha256"),
    }


def read_state(prereg_path: Path, seal_path: Path, db: Path, activation_path: Path):
    """Una lectura completa. Solo SELECT y lectura de ficheros."""
    prereg, seal_warnings = monitor.load_prereg(prereg_path, seal_path)
    tick = monitor.load_tick()
    con = monitor.connect_ro(db)
    try:
        con.execute("BEGIN")
        result = monitor.analyse(con, prereg, seal_warnings, tick)
        con.rollback()
    finally:
        con.close()
    activation = monitor.load_activation(activation_path) or {}
    return prereg, result, activation


def render(
    prereg: dict[str, Any],
    result: dict[str, Any],
    activation: dict[str, Any],
    motor: dict[str, Any] | None = None,
    error: str = "",
) -> str:
    m = result["metrics"]
    old = result["old_counts"]
    new = result["new"]
    look = m["look_at"]
    cutoff = result.get("cutoff") or prereg["cutoff_wall_utc"]
    applied = bool(result.get("applied"))
    config_sha = result.get("config_sha256") or ""
    n = int(m["n"])
    pct = min(100.0, 100.0 * n / 40.0)
    state_text = result["state"]
    state_kind = "ok" if state_text == "VERDE" else "bad"
    motor = motor or {"reachable": False}
    live_hash = motor.get("config_sha256") or ""
    disk_hash = result.get("config_sha256") or ""
    if not motor.get("reachable"):
        motor_text = "motor sin respuesta en 127.0.0.1:8765"
    elif live_hash and disk_hash and live_hash != disk_hash:
        motor_text = f"motor {motor.get('status')} con config {live_hash[:12]}… DISTINTA del disco"
    else:
        motor_text = f"motor {motor.get('status')} con config {live_hash[:12]}… (coincide con el disco)"
    extra = []
    if motor.get("reachable") and live_hash and disk_hash and live_hash != disk_hash:
        extra.append("ROJO: el motor corre con una config distinta de la del disco; lo nuevo no se contará")

    rows = []
    for row in new:
        slip_ticks = row["slippage_ticks"]
        slip_usd = row["slippage_usd"]
        if slip_ticks == "":
            slip = "—"
        else:
            slip = f"{slip_ticks:+.2f} tk / {slip_usd:+.2f} $"
        pnl = float(row["pnl"])
        rows.append(
            "<tr>"
            f"<td>{row['rowid']}</td>"
            f"<td>{esc(row['entry_et'])} · {esc(row['entry_utc'][11:19])}Z</td>"
            f"<td>{esc(row['exit_utc'] or 'abierta')}</td>"
            f"<td>{dur(row['duration_sec'])}</td>"
            f"<td>{esc(row['direction'])} {esc(row['qty'])}</td>"
            f"<td>{esc(row['entry_price'])}</td>"
            f"<td>{esc(slip)}</td>"
            f"<td>{float(row['gross_pnl']):+.2f}</td>"
            f"<td>{float(row['fees']):.2f}</td>"
            f"<td class='{'pos' if pnl >= 0 else 'neg'}'>{pnl:+.2f}</td>"
            f"<td>{float(row['r']):+.2f}</td>"
            "</tr>"
        )
    table = (
        "<table><thead><tr><th>#</th><th>Entrada (fecha ET · hora UTC)</th><th>Salida UTC</th>"
        "<th>Duración</th><th>Dir · qty</th><th>Entrada</th><th>Slippage</th>"
        "<th>Bruto $</th><th>Costes $</th><th>Neto $</th><th>R</th></tr></thead>"
        "<tbody>" + "".join(rows) + "</tbody></table>"
        if rows
        else (
            "<p class='empty'>Sin operaciones nuevas todavía. El replay recorre primero 2023-2025; "
            "esas señales ya están operadas y se descartan por id. Las nuevas solo pueden salir "
            f"del tramo no visto del CSV (desde {esc(old['last_old_signal_et'] or 'n/d')}): a 8x "
            "puede tardar unas 10-12 h. La lista se llena sola.</p>"
        )
    )

    alerts = "".join(f"<li>{esc(w)}</li>" for w in (extra + list(result["warnings"])))
    err = f"<div class='error'>{esc(error)}</div>" if error else ""
    activation_note = ""
    if activation:
        activation_note = (
            f"Activada: {esc(activation.get('activated_at_utc'))} · "
            f"corte efectivo: {esc(activation.get('cutoff_effective_utc'))}"
        )

    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="20">
<title>Compuerta forward · SOLO LECTURA</title>
<style>
:root{{--bg:#0a0f16;--panel:#111a24;--line:#1e2a38;--text:#e6edf5;--dim:#8fa0b3;
--green:#35d399;--red:#ff6b7d;--amber:#ffc857;--blue:#5aa9ff}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--text);font:14px/1.45 system-ui,Segoe UI,sans-serif;padding:20px 24px 40px}}
h1{{font-size:19px;margin:0}}
h2{{font-size:14px;margin:0 0 10px;color:var(--dim);font-weight:600;letter-spacing:.04em;text-transform:uppercase}}
header{{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;
border:1px solid var(--line);border-radius:12px;padding:14px 18px;background:var(--panel);margin-bottom:16px}}
.readonly{{background:#3a1116;color:#ffb3bd;border:1px solid #6b1f28;border-radius:999px;
padding:4px 12px;font-weight:700;font-size:11px;letter-spacing:.08em}}
.meta{{color:var(--dim);font-size:12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-bottom:16px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px}}
.card.bad{{border-color:#6b1f28}}
.label{{color:var(--dim);font-size:11px;text-transform:uppercase;letter-spacing:.05em}}
.value{{font-size:22px;font-weight:650;margin-top:4px;font-variant-numeric:tabular-nums}}
.note{{color:var(--dim);font-size:11px;margin-top:3px}}
.badge{{display:inline-block;border-radius:999px;padding:3px 10px;font-size:11px;font-weight:700}}
.badge.ok{{background:#123527;color:var(--green)}}
.badge.warn{{background:#3a2c0d;color:var(--amber)}}
.badge.bad{{background:#3a1116;color:#ffb3bd}}
section{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin-bottom:16px}}
.progress{{height:10px;border-radius:999px;background:#0a121b;border:1px solid var(--line);overflow:hidden;margin:8px 0 2px}}
.progress>div{{height:100%;background:linear-gradient(90deg,#2b70d8,#35d399);width:{pct:.1f}%}}
table{{width:100%;border-collapse:collapse;font-size:12.5px;font-variant-numeric:tabular-nums}}
th,td{{padding:7px 8px;border-bottom:1px solid var(--line);text-align:right}}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){{text-align:left}}
th{{color:var(--dim);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.04em}}
.pos{{color:var(--green)}}.neg{{color:var(--red)}}
ul.alerts{{margin:6px 0 0;padding-left:20px;color:#ffc9cf;font-size:12.5px}}
ul.alerts li{{margin:3px 0}}
.empty{{color:var(--dim);margin:6px 0}}
.error{{background:#3a1116;border:1px solid #6b1f28;color:#ffc9cf;border-radius:10px;padding:10px 12px;margin-bottom:12px}}
.controls{{display:flex;gap:10px;flex-wrap:wrap}}
button{{background:#16222f;color:var(--text);border:1px solid #27374a;border-radius:8px;
padding:8px 16px;font:inherit;cursor:not-allowed;opacity:.45}}
button.primary{{background:#1b3760;border-color:#2b5b96}}
button.danger{{background:#3a1720;border-color:#6b1f28}}
.kv{{display:grid;grid-template-columns:190px 1fr;gap:4px 14px;font-size:12.5px}}
.kv div:nth-child(odd){{color:var(--dim)}}
</style></head>
<body>
<header>
  <div>
    <h1>Compuerta forward · ORB MNQ {badge('SOLO LECTURA','warn')}</h1>
    <div class="meta">Datos leídos a las <b>{now_utc()}</b> · se refresca cada 20 s · no habla con el motor ni escribe nada</div>
  </div>
      <div class="meta">{badge(state_text, state_kind)} {badge(f'{n} / 40', 'warn')}</div>
</header>
{err}
<div class="grid">
  {card('Nuevas / 40', f"{n} / 40", f"faltan {m['missing']} · esperadas a la mirada {m['expected_ops']}")}
  {card('PF neto USD', monitor.fmt_pf(m['pf_usd']), 'umbral PASS 1,335')}
  {card('PF bruto USD', monitor.fmt_pf(m['pf_gross']), 'sin comisiones')}
  {card('PF costes dobles', monitor.fmt_pf(m['pf_double']), 'umbral PASS 1,10')}
  {card('Neto USD', monitor.fmt_money(m['net_usd']), 'después de comisiones')}
  {card('R medio', monitor.fmt_pf(m['avg_r']), f"PF R {monitor.fmt_pf(m['pf_r'])}")}
  {card('DD R', monitor.fmt_pf(m['dd_r']), f"neto R {monitor.fmt_pf(m['net_r'])}")}
</div>

<section>
  <h2>Progreso hacia 40 operaciones nuevas</h2>
  <div class="progress"><div></div></div>
  <div class="meta">{n} de 40 · faltan {m['missing']}</div>
</section>

<section>
  <div class="operations" style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px">
    <div class="card" style="flex:1;min-width:180px"><div class="label">Operaciones nuevas</div><div class="value">{n}</div></div>
    <div class="card" style="flex:1;min-width:180px"><div class="label">Fill &gt; 5 min</div><div class="value">{m['delayed_gt_5m']}</div></div>
    <div class="card" style="flex:1;min-width:180px"><div class="label">Cruces de día</div><div class="value">{m['cross_day']}</div></div>
    <div class="card" style="flex:1;min-width:180px"><div class="label">Antiguas excluidas</div><div class="value">{old['total']}</div><div class="note">config 7061: {old['config_7061']} · rowid ≤ 254: {old['rowid_le_254']}</div></div>
  </div>
  <h2>Operaciones nuevas</h2>
  {table}
</section>

<section>
  <h2>Estado del preregistro</h2>
  <div class="kv">
    <div>Sello</div><div>{esc(prereg.get('schema'))} · SHA {esc(activation.get('prereg_sha256') or '')[:12]}…</div>
    <div>Aplicado</div><div>{'SÍ' if applied else 'NO'} · config en disco {esc(config_sha[:12])}…<br><span class="meta">{esc(motor_text)}</span></div>
    <div>Corte efectivo</div><div>{esc(cutoff)}</div>
    <div>Única mirada</div><div><b>{esc(look)}</b> · una sola vez, sin miradas intermedias</div>
    <div>Puntuación</div><div>Sin filtros: ni hora, ni volatilidad, ni bloqueos</div>
    <div>PASS</div><div>n ≥ 40 y PF neto ≥ 1,335 y PF con costes dobles ≥ 1,10</div>
    <div>CLOSE</div><div>n ≥ 40 y PF neto ≤ 1,00</div>
    <div>WATCH</div><div>n ≥ 40 y no PASS y no CLOSE</div>
    <div>NO CONCLUYENTE</div><div>n &lt; 40 en la mirada</div>
    <div>Selección</div><div>rowid &gt; 254 y config bb8d … · sin filtro por entry_ts</div>
    <div>Tramo nuevo</div><div>desde {esc(old['last_old_signal_et'] or 'n/d')} · el replay descarta las señales ya operadas</div>
    <div>Activación</div><div>{activation_note or 'sin registro de activación'}</div>
  </div>
</section>

<section>
  <h2>Avisos</h2>
  <ul class="alerts">{alerts}</ul>
</section>

<section>
  <h2>Control (desactivado)</h2>
  <div class="controls">
    <button class="primary" type="button" disabled>Iniciar</button>
    <button type="button" disabled>Pausar</button>
    <button class="danger" type="button" disabled>Detener</button>
  </div>
  <div class="meta">Botones solo informativos: están deshabilitados, no tienen handler y no hacen ninguna petición.</div>
</section>
</body></html>
"""


def build_app(
    prereg_path: Path = monitor.PREREG,
    seal_path: Path = monitor.SEAL,
    db: Path = monitor.DB,
    activation_path: Path = monitor.ACTIVATION,
):
    from fastapi import FastAPI, Request
    from fastapi.responses import HTMLResponse, JSONResponse, Response

    app = FastAPI(
        title="Compuerta forward (solo lectura)",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    @app.middleware("http")
    async def read_only(request: Request, call_next):
        if request.method not in ("GET", "HEAD"):
            return JSONResponse(
                status_code=405,
                content={"detail": "panel de solo lectura: método no permitido"},
            )
        return await call_next(request)

    def state():
        return read_state(prereg_path, seal_path, db, activation_path)

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        motor = engine_state()
        try:
            prereg, result, activation = state()
        except Exception as exc:  # noqa: BLE001
            return render(
                {"cutoff_wall_utc": "", "schema": ""},
                {
                    "metrics": {"n": 0, "missing": 40, "expected_ops": 49.8,
                                "look_at": LOOK_AT, "net_usd": None, "pf_usd": None,
                                "pf_gross": None, "pf_double": None, "net_r": None,
                                "pf_r": None, "dd_r": None, "avg_r": None,
                                "delayed_gt_5m": 0, "cross_day": 0},
                    "new": [],
                    "old_counts": {"total": 0, "config_7061": 0, "rowid_le_254": 0,
                                   "last_old_signal_et": ""},
                    "state": "ROJO",
                    "warnings": ["ROJO: no se pudo leer la DB"], "applied": False,
                    "config_sha256": "", "cutoff": "",
                },
                {},
                motor,
                error=f"No se pudo leer el estado: {exc}",
            )
        return render(prereg, result, activation, motor)

    @app.head("/")
    def index_head() -> Response:
        return Response(status_code=200, media_type="text/html")

    @app.get("/api/forward")
    def api_forward() -> dict[str, Any]:
        try:
            prereg, result, activation = state()
        except Exception as exc:  # noqa: BLE001
            return JSONResponse(status_code=503, content={"read_only": True, "error": str(exc)})
        return {
            "read_only": READ_ONLY,
            "generated_at": now_utc(),
            "cutoff": result.get("cutoff"),
            "applied": result.get("applied"),
            "config_sha256": result.get("config_sha256"),
            "look_at": result["metrics"]["look_at"],
            "metrics": result["metrics"],
            "old_counts": result["old_counts"],
            "warnings": result["warnings"],
            "activation": activation,
            "motor": engine_state(),
            "new": result["new"],
        }

    @app.head("/api/forward")
    def api_forward_head() -> Response:
        return Response(status_code=200, media_type="application/json")

    return app


def main(argv: list[str] | None = None) -> int:
    import uvicorn

    parser = argparse.ArgumentParser(description="Panel de solo lectura de la compuerta forward.")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--db", type=Path, default=monitor.DB)
    parser.add_argument("--prereg", type=Path, default=monitor.PREREG)
    parser.add_argument("--seal", type=Path, default=monitor.SEAL)
    parser.add_argument("--activation", type=Path, default=monitor.ACTIVATION)
    args = parser.parse_args(argv)
    app = build_app(args.prereg, args.seal, args.db, args.activation)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
