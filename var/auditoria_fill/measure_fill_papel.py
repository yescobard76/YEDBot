"""Audita el fill del bot de papel 8765 contra las barras de 1 minuto.

Solo lectura sobre la DB y el 8765. No cambia config, motor, DB, OOS ni el
proceso. La captura se hace con la API de backup de SQLite en un archivo
temporal, de modo que el original no se abre para escritura.

Uso:
    python var/auditoria_fill/measure_fill_papel.py --refresh
    python var/auditoria_fill/measure_fill_papel.py
"""

from __future__ import annotations

import argparse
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

OUT = Path(__file__).resolve().parent
DB = ROOT / "profiles/live_8765/yedbot.db"
CONFIG = ROOT / "profiles/live_8765/config.json"
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
SNAPSHOT = OUT / "trades_papel_20261213.csv"
RESULT = OUT / "resultados.json"
REPORT = ROOT / "reports/auditoria/FILL_PAPEL_VS_BACKTEST_20261213.md"
PRIOR = ROOT / "var/entrada_viva/resultados.json"
SHA_FILE = OUT / "SHA256SUMS_FILL_PAPEL.txt"
CHECK = OUT / "check_results.txt"

EXPECTED_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
TICK = 0.25
POINT_VALUE = 2.0
SLIP_TICKS = 1
API = "http://127.0.0.1:8765"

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


def pct(value: float) -> str:
    return f"{value:.2f}%"


def pf(values: list[float]) -> float | None:
    gp = sum(v for v in values if v > 0)
    gl = -sum(v for v in values if v < 0)
    if not gl:
        return None
    return round(gp / gl, 4)


def api_probe() -> dict[str, Any]:
    out: dict[str, Any] = {"url": API, "reachable": False}
    try:
        with urllib.request.urlopen(f"{API}/api/config", timeout=3) as response:
            config = json.load(response)
        with urllib.request.urlopen(f"{API}/api/status", timeout=3) as response:
            status = json.load(response)
        settings = config.get("settings") or {}
        out.update(
            {
                "reachable": True,
                "status": status.get("status"),
                "mode": settings.get("mode") or status.get("mode"),
                "instrument": settings.get("instrument"),
                "fill_model": (settings.get("execution") or {}).get("fill_model"),
                "feed": (settings.get("feed") or {}).get("csv_path"),
                "config_sha256": status.get("config_sha256"),
                "session": (status.get("session") or {}).get("date"),
            }
        )
    except Exception as exc:  # noqa: BLE001
        out["error"] = str(exc)
    return out


def snapshot_db() -> tuple[Path, tempfile.TemporaryDirectory[str], int]:
    """Copia consistente y de solo lectura de la DB viva a un temporal."""
    temp = tempfile.TemporaryDirectory(prefix="yed_fill_")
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


def read_snapshot() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with SNAPSHOT.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            row: dict[str, Any] = dict(raw)
            for key in ("qty", "entry_ts", "exit_ts"):
                row[key] = int(float(row[key]))
            for key in ("entry_price", "exit_price", "stop", "target", "pnl", "gross_pnl", "fees", "risk_amount"):
                row[key] = float(row[key])
            row["meta_obj"] = json.loads(row.get("meta") or "{}")
            rows.append(row)
    return rows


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
    current = []
    for row in rows:
        meta = json.loads(row.get("meta") or "{}")
        if meta.get("config_sha256") == EXPECTED_CONFIG:
            current.append(row)
    if not current:
        raise RuntimeError("no hay operaciones del contrato 7061 en la DB")
    with SNAPSHOT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in current:
            writer.writerow({key: row.get(key, "") for key in FIELDS})
    print(f"Snapshot: {len(current)} de {total} operaciones paper con config 7061", flush=True)
    return read_snapshot()


def load_bars() -> dict[int, Any]:
    ds = CsvDataset.load(
        DATA,
        REQUIRED_SYMBOLS,
        series_mode="adjusted",
        exclude_roll_sessions=True,
        allow_holdout=False,
    )
    return {int(bar["MNQ"].ts): bar["MNQ"] for bar in ds.bars}


def analyse(rows: list[dict[str, Any]], bars: dict[int, Any]) -> dict[str, Any]:
    signal_only = next_only = both = neither = missing = 0
    trigger_ok = 0
    entry_adv: list[float] = []
    improvement_ticks: list[float] = []
    paper_pnl: list[float] = []
    next_pnl: list[float] = []
    paper_r: list[float] = []
    next_r: list[float] = []
    evidence: list[dict[str, Any]] = []

    for row in rows:
        meta = row["meta_obj"]
        ts = int(row["entry_ts"])
        bar = bars.get(ts)
        if bar is None:
            missing += 1
            continue
        sign = 1.0 if row["direction"] == "long" else -1.0
        qty = int(row["qty"])
        actual = float(row["entry_price"])
        signal_entry = float(meta.get("signal_entry") or 0.0)
        signal_fill = round((signal_entry + sign * SLIP_TICKS * TICK) / TICK) * TICK
        next_fill = round((float(bar.open) + sign * SLIP_TICKS * TICK) / TICK) * TICK
        sig_match = abs(actual - signal_fill) <= 1e-6
        next_match = abs(actual - next_fill) <= 1e-6
        if sig_match and next_match:
            both += 1
        elif sig_match:
            signal_only += 1
        elif next_match:
            next_only += 1
        else:
            neither += 1
        trigger_ts = int(meta.get("trigger_ts") or 0)
        if trigger_ts and ts > trigger_ts:
            trigger_ok += 1

        advantage = round(-sign * (actual - next_fill) * POINT_VALUE * qty, 2)
        entry_adv.append(advantage)
        improvement_ticks.append(round(-sign * (actual - next_fill) / TICK, 4))
        paper_pnl.append(float(row["pnl"]))
        next_pnl.append(round(float(row["pnl"]) - advantage, 2))
        risk = float(row["risk_amount"])
        paper_r.append(float(row["pnl"]) / risk if risk else 0.0)
        next_r.append((float(row["pnl"]) - advantage) / risk if risk else 0.0)
        if len(evidence) < 4:
            evidence.append({
                "signal_id": row["signal_id"],
                "direction": row["direction"],
                "qty": qty,
                "entry_ts": ts,
                "actual": actual,
                "signal_fill": signal_fill,
                "next_open_fill": next_fill,
                "raw_open": round(float(bar.open), 4),
                "signal_entry": signal_entry,
            })

    n = len(rows)
    delta = round(sum(paper_pnl) - sum(next_pnl), 2)
    return {
        "ops": n,
        "bars": len(bars),
        "missing_bars": missing,
        "signal_only": signal_only,
        "next_only": next_only,
        "both": both,
        "neither": neither,
        "signal_matches": signal_only + both,
        "next_matches": next_only + both,
        "trigger_before_entry": trigger_ok,
        "paper_net": round(sum(paper_pnl), 2),
        "next_net": round(sum(next_pnl), 2),
        "delta": delta,
        "per_op": round(delta / n, 2) if n else None,
        "paper_pf_usd": pf(paper_pnl),
        "next_pf_usd": pf(next_pnl),
        "paper_pf_r": pf(paper_r),
        "next_pf_r": pf(next_r),
        "entry_adv_mean": round(statistics.fmean(entry_adv), 2) if entry_adv else None,
        "entry_adv_median": round(statistics.median(entry_adv), 2) if entry_adv else None,
        "entry_adv_total": round(sum(entry_adv), 2),
        "entry_adv_better": sum(1 for v in entry_adv if v > 0),
        "entry_adv_worse": sum(1 for v in entry_adv if v < 0),
        "entry_adv_equal": sum(1 for v in entry_adv if v == 0),
        "ticks_mean": round(statistics.fmean(improvement_ticks), 2) if improvement_ticks else None,
        "ticks_median": round(statistics.median(improvement_ticks), 2) if improvement_ticks else None,
        "evidence": evidence,
    }


def prior_delta() -> dict[str, Any]:
    """Diferencia del estudio 298 con 1R, como corroboración independiente."""
    p = json.loads(PRIOR.read_text(encoding="utf-8"))
    live = p["live"]
    sp = p["signal_price"]
    return {
        "live_ops": live["ops"],
        "literal_ops": sp["ops"],
        "live_pf_r": live["pf_r"],
        "literal_pf_r": sp["pf_r"],
        "live_net": live["net"],
        "literal_net": sp["net"],
        "delta": round(sp["net"] - live["net"], 2),
        "delta_per_op": round((sp["net"] - live["net"]) / sp["ops"], 2),
    }


def render(payload: dict[str, Any]) -> str:
    p = payload
    r = p["result"]
    first = "**El 8765 en papel llena con `signal_price`, no con `next_open`.**"
    lines = [
        first,
        "",
        "# Fill del bot en papel 8765 vs backtest — MNQ",
        "",
        f"**Captura:** {p['capture']['generated_at']} · DB `profiles/live_8765/yedbot.db` · "
        f"snapshot SQLite consistente `{p['db_snapshot_sha']}` · {r['ops']} operaciones paper del contrato "
        f"`{EXPECTED_CONFIG}`.  ",
        f"**Config:** `profiles/live_8765/config.json` · `{EXPECTED_CONFIG}` · "
        "`fill_model=signal_price` en línea 70.  ",
        "**Nota de config:** `data/config.json` dice `next_open`, pero no es la config servida: la API y los "
        "`meta.config_sha256` de la DB confirman el perfil `live_8765` (`7061`).  ",
        f"**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` · `{EXPECTED_DATA}` · 1 minuto, serie ajustada.  ",
        "**Naturaleza:** solo lectura. No se paró el 8765, no se escribió en la DB, no se cambió la config.  ",
        "",
        "## 0. Respuesta única",
        "",
        f"**{r['signal_matches']}/{r['ops']} operaciones coinciden con `signal_price`** "
        f"(el cierre del toque más 1 tick). **{r['next_matches']}/{r['ops']} coinciden con `next_open`**; "
        f"las **{r['both']}** que coinciden con ambas son el mismo precio por casualidad, no una prueba de "
        f"`next_open`. Solo `next_open`: **{r['next_only']}**. Ninguna opción: **{r['neither']}**. "
        f"Barras ausentes: **{r['missing_bars']}**.  ",
        "",
        f"La diferencia económica es **{fmt(r['delta'])} USD** en {r['ops']} operaciones: "
        f"**{fmt(r['per_op'])} USD/op** de ventaja de la entrada de papel. El papel deja "
        f"**{fmt(r['paper_net'])} USD** y PF USD **{fmt(r['paper_pf_usd'], 4)}**; con la entrada "
        f"`next_open` y los mismos exits, deja **{fmt(r['next_net'])} USD** y PF USD "
        f"**{fmt(r['next_pf_usd'], 4)}**.  ",
        "",
        f"**Qué significa:** el test de papel está midiendo una operación que en real no se podría tomar. "
        f"Entra al cierre del toque, un precio que ya pasó cuando la recuperación autoriza la orden. "
        f"La ventaja media es **{fmt(r['ticks_mean'])} ticks** por operación; "
        f"mejor en **{r['entry_adv_better']}**, peor en **{r['entry_adv_worse']}** e igual en "
        f"**{r['entry_adv_equal']}**.  ",
        "",
        "## 1. Ruta exacta de la señal al fill",
        "",
        "| Paso | Código | Qué hace |",
        "|---|---|---|",
        "| Config | `profiles/live_8765/config.json:70` | `fill_model=signal_price` |",
        "| Señal | `server/strategy/strategy.py:392-395` | `entry_trigger=touch`: precio = cierre del toque; señal después de la recuperación |",
        "| Motor de papel | `server/engine.py:44-50` | `ExecutionEngine(settings, mode=\"paper\")`; usa la config viva |",
        "| Elección del fill | `server/execution.py:184` | `base = bar.open` solo si `next_open`; si no, `base = sig.entry_price` |",
        "| Precio final | `server/execution.py:185-186` | `base ± 1 tick`, redondeado al tick |",
        "| Persistencia | `server/execution.py:250-267` | `entry_price`, `entry_ts = bar.ts` (253) y `signal_entry` (266) |",
        "",
        "La señal no se genera en el fill: se genera en la estrategia. `signal_entry` es el cierre del toque. "
        "El motor sí espera a la barra de fill, pero cuando `signal_price` está activo no usa su open: usa ese "
        "precio viejo de la señal. La API del 8765 lo confirma: "
        f"`{p['api'].get('status')}`, `{p['api'].get('mode')}`, `fill_model={p['api'].get('fill_model')}`.  ",
        "",
        "## 2. Verificación empírica contra barras",
        "",
        "No se acepta la lectura del código como prueba. Se copió la DB con `sqlite3.backup` en modo solo "
        "lectura y se emparejó cada operación con su barra de 1 minuto ajustada, la misma que consume el 8765.  ",
        "",
        "| Comprobación | Conteo |",
        "|---|---:|",
        f"| Operaciones paper del contrato 7061 | {r['ops']} |",
        f"| Barras encontradas para `entry_ts` | {r['ops'] - r['missing_bars']} |",
        f"| Coinciden con `signal_price` (cierre del toque + 1 tick) | **{r['signal_matches']}** |",
        f"| Coinciden con `next_open` (open de `entry_ts` + 1 tick) | **{r['next_matches']}** |",
        f"| Coinciden con ambas (mismo precio) | {r['both']} |",
        f"| Solo `next_open` | **{r['next_only']}** |",
        f"| Ninguna de las dos | {r['neither']} |",
        f"| `entry_ts > trigger_ts` (el fill es posterior al toque) | {r['trigger_before_entry']}/{r['ops']} |",
        "",
        "Muestra de la comprobación:",
        "",
        "| Señal | Lado | Qty | `entry_ts` | Precio real | `signal_price` | `next_open` |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for item in r["evidence"]:
        lines.append(
            f"| `{item['signal_id']}` | {item['direction']} | {item['qty']} | {item['entry_ts']} | "
            f"{fmt(item['actual'])} | {fmt(item['signal_fill'])} | {fmt(item['next_open_fill'])} |"
        )
    lines += [
        "",
        f"**Las {r['both']} coincidencias dobles no cambian la conclusión:** si el cierre del toque y el open "
        "siguiente caen en el mismo tick, las dos reglas dan el mismo precio. Lo que decide es que "
        f"**{r['next_only']} operaciones** se explican solo por `next_open` y **{r['signal_matches']}** por "
        "`signal_price`.  ",
        "",
        "## 3. Cuánto infla la evidencia de papel",
        "",
        "| Lectura | Ops | Neto USD | PF USD | PF R |",
        "|---|---:|---:|---:|---:|",
        f"| Papel real registrado (`signal_price`) | {r['ops']} | {fmt(r['paper_net'])} | "
        f"{fmt(r['paper_pf_usd'], 4)} | {fmt(r['paper_pf_r'], 4)} |",
        f"| Mismos exits, entrada `next_open` | {r['ops']} | {fmt(r['next_net'])} | "
        f"{fmt(r['next_pf_usd'], 4)} | {fmt(r['next_pf_r'], 4)} |",
        f"| **Diferencia** | | **{fmt(r['delta'])}** | | |",
        "",
        f"- Ventaja de la entrada de papel: **{fmt(r['per_op'])} USD/op** y **{fmt(r['delta'])} USD** "
        f"en total. Es un reprecia de la entrada con los mismos exits, no una segunda simulación.",
        "- El PF R usa el `risk_amount` original de cada operación; aísla el efecto de la entrada y no recalcula el tamaño.",
        f"- En ticks, la entrada de papel es **{fmt(r['ticks_mean'])} ticks mejor** de media "
        f"(mediana {fmt(r['ticks_median'])}); mejor en {r['entry_adv_better']}, peor en "
        f"{r['entry_adv_worse']}, igual en {r['entry_adv_equal']}.",
        f"- La lectura `next_open` deja el PF USD en **{fmt(r['next_pf_usd'], 4)}**, por debajo de 1. "
        f"La lectura de papel, **{fmt(r['paper_pf_usd'], 4)}**, no es evidencia forward válida.",
        "",
        "**Corroboración con el motor completo de 1R del estudio anterior:**",
        "",
        "| Estudio anterior (1R) | Ops | PF R | Neto USD |",
        "|---|---:|---:|---:|",
        f"| Config literal `signal_price` | {p['prior']['literal_ops']} | "
        f"{fmt(p['prior']['literal_pf_r'], 4)} | {fmt(p['prior']['literal_net'])} |",
        f"| Ejecutable `next_open` | {p['prior']['live_ops']} | {fmt(p['prior']['live_pf_r'], 4)} | "
        f"{fmt(p['prior']['live_net'])} |",
        f"| **Diferencia** | | | **{fmt(p['prior']['delta'])}** |",
        "",
        f"La diferencia del motor completo es **{fmt(p['prior']['delta'])} USD** "
        f"(**{fmt(p['prior']['delta_per_op'])} USD/op**). La muestra de papel da **{fmt(r['delta'])} USD** "
        f"(**{fmt(r['per_op'])} USD/op**). Las dos van en la misma dirección y el mismo orden de magnitud.  ",
        "",
        "## 4. Backtest y papel: misma ruta, distinto modelo",
        "",
        "| Camino | Clase | `fill_model` | ¿Misma ruta? |",
        "|---|---|---|---|",
        "| Papel 8765 | `server/engine.py:44-50` → `ExecutionEngine` | el de la config: `signal_price` | **Sí** |",
        "| Backtest de la API | `server/backtest.py:560` → `ExecutionEngine` | el de la config | **Sí** |",
        "| Estudio 297 (baseline ejecutable) | `var/mes_micro/measure_mes_micro.py:167` | forzado a `next_open` | **No; harness de investigación** |",
        "| Estudio 298 (sensibilidad) | `var/entrada_viva/measure_entrada_viva.py:262-274` | parchea `signal_price` | **No; harness de investigación** |",
        "",
        "El backtest del motor y el papel usan **la misma clase y el mismo `_fill_entry`** "
        "(`server/execution.py:180-186`). No hay dos implementaciones. La discrepancia no nace de un camino "
        "distinto: la config viva declara `signal_price`; el baseline 297 fuerza `next_open` en su "
        "`build_settings` y la sensibilidad 298 parchea `signal_price` para medir la fidelidad a la config. "
        "El 298 coincide con la config en el modelo de fill, pero es un harness de 1R, no el 8765.  ",
        "",
        "## 5. Veredicto",
        "",
        "**No se puede usar la evidencia forward del 8765 mientras el fill sea `signal_price`.** El papel "
        "está comprando en un precio anterior a la señal de recuperación. La ventaja de "
        f"**{fmt(r['per_op'])} USD/op** y **{fmt(r['delta'])} USD** no es una ventaja de estrategia: es un "
        "precio que el mercado ya no ofrece.  ",
        "",
        "La corrección mínima es cambiar el modelo de fill de la config a `next_open` y repetir la medición; "
        "no se hizo en esta auditoría. También se puede rechazar `signal_price` en el motor, pero eso es una "
        "decisión de diseño posterior.  ",
        "",
        "## 6. Límites",
        "",
        "- Datos de 1 minuto, no tick: no se puede afirmar nada sobre la cola intrabar ni la latencia.",
        "- La DB sigue viva; la captura es un snapshot consistente. Las operaciones posteriores no están incluidas.",
        "- La comparación `next_open` mantiene los exits registrados; mide el efecto de la entrada, no una "
        "reejecución completa con stops distintos. El estudio 298 sí es una corrida completa y confirma el signo.",
        "- No se abrió el 8765 para escritura, no se paró el proceso y no se tocó el OOS.",
        "",
        "## 7. Reproducción e integridad",
        "",
        "```bash",
        "python var/auditoria_fill/measure_fill_papel.py --refresh",
        "python var/auditoria_fill/verify_fill_papel.py",
        "python -m pytest tests/test_fill_papel_20261213.py -q",
        "```",
        "",
        f"**Chequeo:** `{p['check']}`.  ",
        f"**Snapshot:** `{SNAPSHOT.relative_to(ROOT).as_posix()}` · `{sha256(SNAPSHOT)}`.  ",
        f"**SHA de integridad:** `{SHA_FILE.relative_to(ROOT).as_posix()}`.  ",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="vuelve a leer la DB viva y reescribe el snapshot")
    args = parser.parse_args()

    cfg_hash = sha256(CONFIG)
    data_hash = sha256(DATA)
    if cfg_hash != EXPECTED_CONFIG:
        raise RuntimeError(f"config {cfg_hash} != {EXPECTED_CONFIG}")
    if data_hash != EXPECTED_DATA:
        raise RuntimeError(f"data {data_hash} != {EXPECTED_DATA}")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    if (config.get("execution") or {}).get("fill_model") != "signal_price":
        raise RuntimeError("la config ya no declara signal_price; este informe no aplica")

    generated_at = datetime.now(timezone.utc).isoformat()
    api = api_probe()
    if args.refresh or not SNAPSHOT.exists():
        db_copy, temp, size = snapshot_db()
        db_sha = sha256(db_copy)
        rows = write_snapshot(db_copy)
        temp.cleanup()
        capture = {
            "generated_at": generated_at,
            "db_path": DB.relative_to(ROOT).as_posix(),
            "db_snapshot_sha": db_sha,
            "db_snapshot_bytes": size,
            "api": api,
            "config_sha256": cfg_hash,
            "data_sha256": data_hash,
        }
        (OUT / "capture.json").write_text(json.dumps(capture, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        capture = json.loads((OUT / "capture.json").read_text(encoding="utf-8"))
        db_sha = capture["db_snapshot_sha"]
        rows = read_snapshot()

    bars = load_bars()
    result = analyse(rows, bars)
    prior = prior_delta()
    payload = {
        "schema": "fill-papel-vs-backtest-20261213",
        "generated_at": generated_at,
        "capture": capture,
        "db_snapshot_sha": db_sha,
        "inputs": {
            "config": {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": cfg_hash},
            "data": {"path": DATA.relative_to(ROOT).as_posix(), "sha256": data_hash},
            "snapshot": {"path": SNAPSHOT.relative_to(ROOT).as_posix(), "sha256": sha256(SNAPSHOT)},
            "prior": {"path": PRIOR.relative_to(ROOT).as_posix(), "sha256": sha256(PRIOR)},
        },
        "api": api,
        "result": result,
        "prior": prior,
    }
    check = CHECK.read_text(encoding="utf-8").strip() if CHECK.exists() else "pendiente"
    payload["check"] = " · ".join(line.strip() for line in check.splitlines() if line.strip())
    RESULT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(render(payload), encoding="utf-8")
    print(json.dumps({
        "ops": result["ops"],
        "signal_matches": result["signal_matches"],
        "next_matches": result["next_matches"],
        "both": result["both"],
        "next_only": result["next_only"],
        "neither": result["neither"],
        "paper_net": result["paper_net"],
        "next_net": result["next_net"],
        "delta": result["delta"],
        "per_op": result["per_op"],
        "paper_pf_usd": result["paper_pf_usd"],
        "next_pf_usd": result["next_pf_usd"],
        "entry_adv_mean": result["entry_adv_mean"],
        "api": api,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
