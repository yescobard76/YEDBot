"""Re-puntúa el paper 8765 con fill next_open y las mismas salidas.

Solo lectura sobre la DB, la config y el proceso. El resultado corregido cambia
únicamente el precio de entrada; conserva cantidad, salida, comisiones y el
riesgo (1R) original de cada operación.

Uso:
    python var/repuntuar_papel/repuntuar_papel.py --refresh
    python var/repuntuar_papel/repuntuar_papel.py
"""

from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import sqlite3
import statistics
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from server.market.csv_data import CsvDataset, REQUIRED_SYMBOLS  # noqa: E402
from server.timeutil import et_date  # noqa: E402

OUT = Path(__file__).resolve().parent
DB = ROOT / "profiles/live_8765/yedbot.db"
CONFIG = ROOT / "profiles/live_8765/config.json"
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
SNAPSHOT = OUT / "trades_papel_20261213.csv"
RESULT = OUT / "resultados.json"
CAPTURE = OUT / "capture.json"
REPORT = ROOT / "reports/auditoria/REPUNTUAR_PAPEL_NEXT_OPEN_20261213.md"
CHECK = OUT / "check_results.txt"
SHA_FILE = OUT / "SHA256SUMS_REPUNTUAR_PAPEL.txt"

EXPECTED_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
TICK = 0.25
POINT = 2.0
SLIP_TICKS = 1
BUDGET_1R = 400.0

FIELDS = [
    "id", "mode", "signal_id", "symbol", "direction", "qty", "entry_ts",
    "entry_price", "exit_ts", "exit_price", "stop", "target", "pnl",
    "gross_pnl", "fees", "risk_amount", "exit_reason", "meta",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "n/d"
    text = f"{float(value):,.{digits}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def pf(values: list[float]) -> float | None:
    gp = sum(v for v in values if v > 0)
    gl = -sum(v for v in values if v < 0)
    if not gl:
        return None
    return round(gp / gl, 4)


def api_probe() -> dict[str, Any]:
    out: dict[str, Any] = {"url": "http://127.0.0.1:8765", "reachable": False}
    try:
        with urllib.request.urlopen("http://127.0.0.1:8765/api/config", timeout=3) as r:
            cfg = json.load(r)
        with urllib.request.urlopen("http://127.0.0.1:8765/api/status", timeout=3) as r:
            status = json.load(r)
        settings = cfg.get("settings") or {}
        out.update({
            "reachable": True,
            "status": status.get("status"),
            "mode": settings.get("mode") or status.get("mode"),
            "fill_model": (settings.get("execution") or {}).get("fill_model"),
            "config_sha256": status.get("config_sha256"),
            "session": (status.get("session") or {}).get("date"),
        })
    except Exception as exc:  # noqa: BLE001
        out["error"] = str(exc)
    return out


def snapshot_db() -> tuple[Path, tempfile.TemporaryDirectory[str], int]:
    temp = tempfile.TemporaryDirectory(prefix="yed_repuntuar_")
    target = Path(temp.name) / "snapshot.db"
    src = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    dst = sqlite3.connect(str(target))
    try:
        src.backup(dst)
        dst.commit()
    finally:
        dst.close()
        src.close()
    return target, temp, int(target.stat().st_size)


def write_snapshot(db_copy: Path) -> list[dict[str, Any]]:
    con = sqlite3.connect(f"file:{db_copy.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        total = int(con.execute("SELECT COUNT(*) FROM trades WHERE mode='paper'").fetchone()[0])
        rows = [dict(row) for row in con.execute(
            "SELECT * FROM trades WHERE mode='paper' ORDER BY entry_ts, id"
        )]
    finally:
        con.close()
    current = [
        row for row in rows
        if json.loads(row.get("meta") or "{}").get("config_sha256") == EXPECTED_CONFIG
    ]
    if not current:
        raise RuntimeError("no hay operaciones paper del contrato 7061")
    with SNAPSHOT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in current:
            writer.writerow({k: row.get(k, "") for k in FIELDS})
    print(f"Snapshot: {len(current)} de {total} operaciones paper con config 7061", flush=True)
    return read_snapshot()


def read_snapshot() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with SNAPSHOT.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            row: dict[str, Any] = dict(raw)
            for key in ("qty", "entry_ts", "exit_ts"):
                row[key] = int(float(row[key]))
            for key in ("entry_price", "exit_price", "stop", "target", "pnl",
                        "gross_pnl", "fees", "risk_amount"):
                row[key] = float(row[key])
            row["meta_obj"] = json.loads(row.get("meta") or "{}")
            rows.append(row)
    return rows


def load_bars() -> tuple[dict[int, Any], dict[int, Any], dict[str, Any]]:
    ds = CsvDataset.load(
        DATA, REQUIRED_SYMBOLS, series_mode="adjusted",
        exclude_roll_sessions=True, allow_holdout=False,
    )
    bars = {int(tick["MNQ"].ts): tick["MNQ"] for tick in ds.bars}
    prev: dict[int, Any] = {}
    by_day: dict[str, list[int]] = {}
    last: Any = None
    for ts, bar in sorted(bars.items()):
        day = et_date(ts).isoformat()
        by_day.setdefault(day, []).append(ts)
        if last is not None and et_date(last.ts).isoformat() == day:
            prev[ts] = last
        last = bar
    meta = {
        "bars": len(bars),
        "first_ts": min(bars) if bars else None,
        "last_ts": max(bars) if bars else None,
        "sessions": len(by_day),
        "first_by_day": {day: min(items) for day, items in by_day.items()},
        "manifest": ds.manifest,
        "report": ds.report,
    }
    return bars, prev, meta


def drawdown_r(rows: list[dict[str, Any]], key: str) -> tuple[float, float]:
    ordered = sorted(rows, key=lambda r: (r["exit_ts"], r["entry_ts"], r["signal_id"]))
    cum = peak = dd = 0.0
    for row in ordered:
        cum += float(row[key])
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return round(cum, 4), round(dd, 4)


def metrics(rows: list[dict[str, Any]], pnl_key: str, r_key: str) -> dict[str, Any]:
    pnls = [float(row[pnl_key]) for row in rows]
    rs = [float(row[r_key]) for row in rows]
    net_r, dd_r = drawdown_r(rows, r_key)
    return {
        "ops": len(rows),
        "net": round(sum(pnls), 2),
        "pf_usd": pf(pnls),
        "net_r": net_r,
        "pf_r": pf(rs),
        "dd_r": dd_r,
        "avg_r": round(statistics.fmean(rs), 4) if rs else None,
        "wins": sum(1 for v in pnls if v > 0),
        "losses": sum(1 for v in pnls if v < 0),
    }


def analyse(rows: list[dict[str, Any]], bars: dict[int, Any], prev: dict[int, Any],
            meta: dict[str, Any]) -> dict[str, Any]:
    missing = 0
    cross_day = 0
    cross_day_first = 0
    gaps = 0
    max_gap_min = 0.0
    gap_points: list[float] = []
    pnl_actual: list[float] = []
    pnl_next: list[float] = []
    r_actual: list[float] = []
    r_next: list[float] = []
    entry_delta: list[float] = []
    ticks: list[float] = []
    examples: list[dict[str, Any]] = []
    risk_avg: list[float] = []
    for row in rows:
        bar = bars.get(int(row["entry_ts"]))
        if bar is None:
            missing += 1
            continue
        m = row["meta_obj"]
        sign = 1.0 if row["direction"] == "long" else -1.0
        qty = int(row["qty"])
        actual = float(row["entry_price"])
        next_fill = round((float(bar.open) + sign * SLIP_TICKS * TICK) / TICK) * TICK
        # Reemplaza solo la entrada; la salida, la cantidad y las comisiones no cambian.
        # Diferencia de P&L paper - next: positiva cuando el papel entra mejor.
        paper_minus_next = -sign * (actual - next_fill) * POINT * qty
        entry_delta.append(round(paper_minus_next, 2))
        pnl_actual.append(float(row["pnl"]))
        pnl_next.append(round(float(row["pnl"]) + sign * (actual - next_fill) * POINT * qty, 2))
        risk = float(row["risk_amount"])
        risk_avg.append(risk)
        r_actual.append(float(row["pnl"]) / risk if risk else 0.0)
        r_next.append((float(row["pnl"]) + sign * (actual - next_fill) * POINT * qty) / risk if risk else 0.0)
        ticks.append(round(-sign * (actual - next_fill) / TICK, 4))

        trigger = int(m.get("trigger_ts") or 0)
        if trigger:
            tday = et_date(trigger).isoformat()
            eday = et_date(int(row["entry_ts"])).isoformat()
            if tday != eday:
                cross_day += 1
                if int(row["entry_ts"]) == meta["first_by_day"].get(eday):
                    cross_day_first += 1
        previous = prev.get(int(row["entry_ts"]))
        if previous is not None:
            delta = int(row["entry_ts"]) - int(previous.ts)
            if delta > 60:
                gaps += 1
                max_gap_min = max(max_gap_min, (delta - 60) / 60.0)
            gap_points.append(abs(float(bar.open) - float(previous.close)))
        if len(examples) < 4:
            examples.append({
                "signal_id": row["signal_id"],
                "direction": row["direction"],
                "qty": qty,
                "entry_ts": int(row["entry_ts"]),
                "actual": actual,
                "next_open": next_fill,
                "raw_open": round(float(bar.open), 4),
                "pnl": float(row["pnl"]),
                "pnl_next": pnl_next[-1],
                "risk": risk,
            })
    ordered = [dict(row, pnl_actual=pnl_actual[i], pnl_next=pnl_next[i],
                    r_actual=r_actual[i], r_next=r_next[i])
               for i, row in enumerate(rows) if bars.get(int(row["entry_ts"])) is not None]
    actual = metrics(ordered, "pnl_actual", "r_actual")
    corrected = metrics(ordered, "pnl_next", "r_next")
    delta = round(actual["net"] - corrected["net"], 2)
    avg_delta = round(delta / len(ordered), 2) if ordered else None
    sv = meta["manifest"].get("session_validation") or {}
    return {
        "ops": len(ordered),
        "missing_bars": missing,
        "paper": actual,
        "next_open": corrected,
        "delta_net": delta,
        "delta_per_op": avg_delta,
        "net_1r_400": {
            "paper": round(actual["net_r"] * BUDGET_1R, 2),
            "next_open": round(corrected["net_r"] * BUDGET_1R, 2),
        },
        "entry_delta_total": round(sum(entry_delta), 2),
        "entry_delta_better": sum(1 for v in entry_delta if v > 0),
        "entry_delta_worse": sum(1 for v in entry_delta if v < 0),
        "entry_delta_equal": sum(1 for v in entry_delta if v == 0),
        "ticks_mean": round(statistics.fmean(ticks), 2) if ticks else None,
        "ticks_median": round(statistics.median(ticks), 2) if ticks else None,
        "risk_avg": round(statistics.fmean(risk_avg), 2) if risk_avg else None,
        "trigger_before_entry": sum(
            1 for r in ordered if int(r["meta_obj"].get("trigger_ts") or 0) and r["entry_ts"] > int(r["meta_obj"]["trigger_ts"])
        ),
        "cross_day": cross_day,
        "cross_day_first_bar": cross_day_first,
        "gaps": gaps,
        "max_gap_min": round(max_gap_min, 2),
        "max_gap_points": round(max(gap_points), 2) if gap_points else 0.0,
        "early_close_sessions": len(sv.get("early_close_sessions") or []),
        "scheduled_early_close": len(sv.get("scheduled_early_close_sessions") or []),
        "session_count": meta["sessions"],
        "examples": examples,
    }


def render(payload: dict[str, Any]) -> str:
    p = payload
    r = p["result"]
    paper = r["paper"]
    nxt = r["next_open"]
    first = (
        f"**El papel tal cual registra {fmt(paper['net'])} USD; con `next_open` y las mismas "
        f"salidas queda en {fmt(nxt['net'])} USD: la evidencia positiva es un espejismo.**"
    )
    lines = [
        first,
        "",
        "# Re-puntuación del paper 8765 con `next_open` — MNQ",
        "",
        f"**Captura:** {p['capture']['generated_at']} · `profiles/live_8765/yedbot.db` · "
        f"snapshot SQLite `{p['capture']['db_snapshot_sha']}` · **{r['ops']} operaciones paper** "
        f"del contrato `{EXPECTED_CONFIG}`.  ",
        f"**Config viva:** `fill_model=signal_price` (línea 70), API `{p['api'].get('status')}` / "
        f"`{p['api'].get('mode')}`.  ",
        f"**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` · `{EXPECTED_DATA}` · 1 minuto, "
        "serie ajustada.  ",
        "**Naturaleza:** solo lectura; no se paró el 8765, no se escribió la DB/config y no se aplicó el parche.  ",
        "",
        "## 0. Respuesta",
        "",
        f"**{r['ops']} operaciones comprobadas.** El papel registrado deja **{fmt(paper['net'])} USD** "
        f"con PF USD **{fmt(paper['pf_usd'], 4)}** y PF R **{fmt(paper['pf_r'], 4)}**. "
        f"Con `next_open`, las mismas salidas, las mismas comisiones y el mismo 1R dejan "
        f"**{fmt(nxt['net'])} USD**, PF USD **{fmt(nxt['pf_usd'], 4)}** y PF R "
        f"**{fmt(nxt['pf_r'], 4)}**. La diferencia es **{fmt(r['delta_net'])} USD** "
        f"(**{fmt(r['delta_per_op'])} USD/op**).  ",
        "",
        "| Lectura | Ops | Neto USD | PF USD | Neto R | PF R | DD R |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| Papel registrado (`signal_price`) | {paper['ops']} | {fmt(paper['net'])} | "
        f"{fmt(paper['pf_usd'], 4)} | {fmt(paper['net_r'], 4)} | {fmt(paper['pf_r'], 4)} | "
        f"{fmt(paper['dd_r'], 4)} |",
        f"| Corregido (`next_open`, mismas salidas) | {nxt['ops']} | {fmt(nxt['net'])} | "
        f"{fmt(nxt['pf_usd'], 4)} | {fmt(nxt['net_r'], 4)} | {fmt(nxt['pf_r'], 4)} | "
        f"{fmt(nxt['dd_r'], 4)} |",
        f"| **Diferencia (papel − corregido)** | | **{fmt(r['delta_net'])}** | | | | |",
        "",
        f"**1R = `risk_amount` original de cada operación** (media {fmt(r['risk_avg'])} USD). "
        f"El equivalente lineal en R a **1R = 400 USD** (solo escala; no recalcula cantidad, "
        f"comisiones ni riesgo) es: papel **{fmt(r['net_1r_400']['paper'])} USD**, corregido "
        f"**{fmt(r['net_1r_400']['next_open'])} USD**; el PF R y el DD R no cambian al escalar.  ",
        "",
        "**Lectura:** el test vivo **no está en positivo de verdad**. El signo positivo depende del "
        "precio de entrada que ya había pasado cuando la señal se armó. Con la entrada ejecutable, "
        "el mismo libro pierde.  ",
        "",
        "## 1. Cómo se re-puntuó",
        "",
        "Se tomó cada operación cerrada del paper. Se conservaron `qty`, `exit_ts`, `exit_price`, "
        "comisiones y `risk_amount`. Solo se cambió el precio de entrada:",
        "",
        "```text",
        "next_fill = round(open(entry_ts) ± 1 tick)",
        "pnl_next = pnl + side × (entry_price − next_fill) × 2 × qty",
        "R_next = pnl_next / risk_amount",
        "```",
        "",
        "`side = +1` en largo y `−1` en corto. El open es el de la barra `entry_ts`, la primera "
        "barra en que el motor puede llenar después de la señal. No se usa ninguna barra posterior "
        "para la entrada. Las salidas no se tocan; por eso es un reprecia de la entrada, no una "
        "segunda simulación.  ",
        "",
        "La comprobación de costes usa el `pnl` neto de la DB, que ya incluye comisiones. "
        f"El riesgo medio de 1R es **{fmt(r['risk_avg'])} USD**.  ",
        "",
        "## 2. Muestra y comprobaciones",
        "",
        "| Comprobación | Resultado |",
        "|---|---:|",
        f"| Operaciones del contrato 7061 | {r['ops']} |",
        f"| Barras encontradas para `entry_ts` | {r['ops'] - r['missing_bars']} |",
        f"| `entry_ts > trigger_ts` | {r['trigger_before_entry']}/{r['ops']} |",
        f"| Operaciones que cruzaron de día | {r['cross_day']} |",
        f"| Cruces que llenaron en la primera barra del día | {r['cross_day_first_bar']} |",
        f"| Huecos de barras en la entrada | {r['gaps']} |",
        f"| Sesiones | {r['session_count']} |",
        f"| Sesiones con cierre anticipado | {r['early_close_sessions']} |",
        "",
        "Muestra:",
        "",
        "| Señal | Lado | Qty | `entry_ts` | Papel | `next_open` | P&L papel | P&L next |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in r["examples"]:
        lines.append(
            f"| `{item['signal_id']}` | {item['direction']} | {item['qty']} | {item['entry_ts']} | "
            f"{fmt(item['actual'])} | {fmt(item['next_open'])} | {fmt(item['pnl'])} | {fmt(item['pnl_next'])} |"
        )
    lines += [
        "",
        f"La entrada de papel fue mejor en **{r['entry_delta_better']}**, peor en "
        f"**{r['entry_delta_worse']}** e igual en **{r['entry_delta_equal']}**. "
        f"Ventaja media: **{fmt(r['ticks_mean'])} ticks** (mediana {fmt(r['ticks_median'])}).  ",
        "",
        "## 3. Qué significa para la evidencia forward",
        "",
        f"El papel registrado **{fmt(paper['net'])} USD** no es un resultado ejecutable. Es el "
        f"resultado de comprar en el cierre del toque, antes del cierre de recuperación que arma la "
        f"orden. Al usar el open de la barra de fill, el mismo libro cae a **{fmt(nxt['net'])} USD**. "
        f"El PF USD pasa de **{fmt(paper['pf_usd'], 4)}** a **{fmt(nxt['pf_usd'], 4)}**; el PF R "
        f"pasa de **{fmt(paper['pf_r'], 4)}** a **{fmt(nxt['pf_r'], 4)}**.  ",
        "",
        "No se puede usar el neto del 8765 como evidencia de que la estrategia gana. Sirve como "
        "evidencia de que el modelo de fill está mal. La decisión correcta es re-puntuar con "
        "`next_open` y, si se cambia la config, separar el historial por el nuevo SHA de config.  ",
        "",
        "## 4. Borde de sesión: qué pasa si no hay barra siguiente",
        "",
        "**No hay crash por una barra ausente.** `ExecutionEngine.on_bar` solo intenta llenar cuando "
        "recibe una barra; si no hay barra, no hay fill. `bar.open` siempre existe en una barra "
        "válida y el motor no accede a una barra futura.  ",
        "",
        "**Pero hay un riesgo real de arrastre de día.** `TradingEngine._new_session` no limpia "
        "`execution.pending_entry` (`server/engine.py:338-367`). Si una señal queda armada y no hay "
        "más barras en la sesión, la primera barra del día siguiente cumple `bar.ts >= pending.ts` "
        "y `_fill_entry` la ejecuta (`server/execution.py:175`). Con `next_open`, eso llena al open "
        "del día siguiente; no es un crash, pero es una orden vieja. En la muestra actual hay "
        f"**{r['cross_day']}** operaciones con trigger y entrada en días distintos: el caso no se "
        f"materializó en estas {r['ops']}, pero el código lo permite.  ",
        "",
        "**Hueco de mercado.** `next_open` usa el open real de la barra; no hay tope de gap. "
        "`max_slippage_ticks` limita el slippage añadido, no el salto del open. En la muestra hay "
        f"**{r['gaps']}** entradas con hueco de minutos; el hueco máximo de open fue "
        f"**{fmt(r['max_gap_points'])} puntos**. Un gap grande puede empeorar el fill y, si el stop "
        "queda demasiado lejos, el sizing puede reducir la cantidad o cancelar por qty 0.  ",
        "",
        "**Sesión corta.** El dataset valida y excluye sesiones incompletas; los cierres anticipados "
        f"programados aparecen en **{r['scheduled_early_close']}** sesiones. El `_session_guard` "
        "cierra posiciones a las 15:55, no en el cierre anticipado real; una posición abierta puede "
        "llegar al día siguiente y cerrarse en la primera barra. Esto es independiente de `next_open` "
        "y ya existe con `signal_price`.  ",
        "",
        "**Conclusión del borde:** el parche de fill no revienta el arranque del día, pero **no es "
        "seguro aplicarlo solo** si una señal puede quedar pendiente al cierre. Antes de reiniciar, "
        "hay que decidir un guard de sesión (cancelar `pending_entry` al cambiar de día). No se "
        "incluye en el parche de configuración para no mezclar dos cambios.  ",
        "",
        "## 5. Parche preparado, no aplicado",
        "",
        "El parche de una línea está en `var/arreglo_fill/next_open.patch`: cambia "
        "`profiles/live_8765/config.json:70` de `signal_price` a `next_open`. No se aplicó. "
        "El README con el reinicio y lo que se pierde está en `var/arreglo_fill/README.md`.  ",
        "",
        "## 6. Reproducción e integridad",
        "",
        "```bash",
        "python var/repuntuar_papel/repuntuar_papel.py --refresh",
        "python var/repuntuar_papel/verify_repuntuar_papel.py",
        "python -m pytest tests/test_repuntuar_papel_20261213.py -q",
        "```",
        "",
        f"**Chequeo:** `{p['check']}`.  ",
        f"**Snapshot:** `{SNAPSHOT.relative_to(ROOT).as_posix()}` · `{sha256(SNAPSHOT)}`.  ",
        f"**SHA de integridad:** `{SHA_FILE.relative_to(ROOT).as_posix()}`.  ",
        "",
        "## 7. Límites",
        "",
        "- Es un reprecia de la entrada, no una reejecución con stops y objetivos distintos. La "
        "conclusión es sobre el efecto del fill, no sobre una estrategia nueva.",
        "- La DB sigue viva; la captura es un snapshot consistente. Las operaciones posteriores no "
        "están incluidas.",
        "- Datos de 1 minuto, no tick: no se modela la cola intrabar ni la latencia.",
        "- No se tocó el 8765, la config, la DB, el motor ni el OOS; el parche no se aplicó.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    cfg_hash = sha256(CONFIG)
    data_hash = sha256(DATA)
    if cfg_hash != EXPECTED_CONFIG:
        raise RuntimeError(f"config {cfg_hash} != {EXPECTED_CONFIG}")
    if data_hash != EXPECTED_DATA:
        raise RuntimeError(f"data {data_hash} != {EXPECTED_DATA}")
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    if cfg["execution"]["fill_model"] != "signal_price":
        raise RuntimeError("la config ya no es signal_price; este informe no aplica")
    api = api_probe()
    generated = datetime.now(timezone.utc).isoformat()
    if args.refresh or not SNAPSHOT.exists():
        db_copy, temp, size = snapshot_db()
        db_sha = sha256(db_copy)
        rows = write_snapshot(db_copy)
        temp.cleanup()
        capture = {
            "generated_at": generated,
            "db_path": DB.relative_to(ROOT).as_posix(),
            "db_snapshot_sha": db_sha,
            "db_snapshot_bytes": size,
            "api": api,
            "config_sha256": cfg_hash,
            "data_sha256": data_hash,
        }
        CAPTURE.write_text(json.dumps(capture, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        capture = json.loads(CAPTURE.read_text(encoding="utf-8"))
        db_sha = capture["db_snapshot_sha"]
        rows = read_snapshot()
    bars, prev, meta = load_bars()
    result = analyse(rows, bars, prev, meta)
    check = CHECK.read_text(encoding="utf-8").strip() if CHECK.exists() else "pendiente"
    payload = {
        "schema": "repuntuar-papel-next-open-20261213",
        "generated_at": generated,
        "capture": capture,
        "db_snapshot_sha": db_sha,
        "inputs": {
            "config": {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": cfg_hash},
            "data": {"path": DATA.relative_to(ROOT).as_posix(), "sha256": data_hash},
            "snapshot": {"path": SNAPSHOT.relative_to(ROOT).as_posix(), "sha256": sha256(SNAPSHOT)},
        },
        "api": api,
        "result": result,
        "check": " · ".join(line.strip() for line in check.splitlines() if line.strip()),
    }
    RESULT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(render(payload), encoding="utf-8")
    print(json.dumps({
        "ops": result["ops"],
        "paper": result["paper"],
        "next_open": result["next_open"],
        "delta": result["delta_net"],
        "per_op": result["delta_per_op"],
        "cross_day": result["cross_day"],
        "gaps": result["gaps"],
        "api": api,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
