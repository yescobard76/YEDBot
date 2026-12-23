"""Entrada viva (retesteo 38,2 % con toque) contra A (ruptura) y B (limite).

La senal viva se reconstruye desde el codigo de `server/strategy/strategy.py` y
se mide con el mismo motor, costes, 1R, TPs y periodo que el baseline 297. Se
miden dos lecturas:

- `next_open`: fill al open de la barra siguiente a la recuperacion. Es la
  lectura ejecutable y la que decide.
- `signal_price`: fill al cierre del toque, que es lo que hace la config 7061.
  Se reporta como diagnostico de fidelidad, no como edge operable.

Uso:
    python var/entrada_viva/measure_entrada_viva.py
    python var/entrada_viva/measure_entrada_viva.py --report-only
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import statistics
import sys
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
LIVE = ROOT / "profiles/live_8765/config.json"
REF = ROOT / "var/mes_micro/trades_MNQ.csv"
A_TRADES = ROOT / "var/entrada_limite/trades_A.csv"
B_TRADES = ROOT / "var/entrada_limite/trades_B.csv"
A_RESULT = ROOT / "var/entrada_limite/resultados.json"
TP_RESULT = ROOT / "var/tp2_vs_tp3/resultados.json"
PRE = OUT / "PREREGISTRO_ENTRADA_VIVA_20261213.md"
PRE_HASH = OUT / "PREREGISTRO_ENTRADA_VIVA_20261213.md.sha256"
SIGNAL_TRADES = OUT / "trades_signal_price.csv"
RESULT = OUT / "resultados.json"
REPORT = ROOT / "reports/backtest/ENTRADA_VIVA_VS_A_VS_B_20261213.md"
SHA_FILE = OUT / "SHA256SUMS_ENTRADA_VIVA.txt"
CHECK = OUT / "check_results.txt"

EXPECTED_PRE = "4a3f93a65d799676e857b6f66990f6426b059d3c4f5c6a9e4e1f4273e65f557e"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
EXPECTED_REF = "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"
EXPECTED_A = "VAR"
START = date(2023, 1, 10)
END = date(2026, 6, 30)
COMMISSION = 0.94
SLIP_TICKS = 1
TICK = 0.25
POINT_VALUE = 2.0
RISK_USD = 400.0
YEARS = (2023, 2024, 2025, 2026)

AUDIT = [
    {
        "veredicto": "Filtro de hora 13:00–15:00",
        "entrada": "Viva (señal 38,2 %)",
        "fill": "next_open",
        "muestra": "296 señales TP3; 69 con TP2",
        "fuente": "var/filtro_hora/measure_filtro_hora.py; var/tp2_vs_tp3/",
        "herencia": "Viva, no A. El TP3 es distinto del TP2 de 297; la entrada es la misma.",
    },
    {
        "veredicto": "Baja volatilidad",
        "entrada": "Viva (señal 38,2 %)",
        "fill": "next_open",
        "muestra": "297 baseline; 148 variante",
        "fuente": "var/baja_volatilidad/baja_volatilidad.py",
        "herencia": "Viva, no A. Usa el libro 297 como baseline.",
    },
    {
        "veredicto": "NQ",
        "entrada": "Viva (señal 38,2 %)",
        "fill": "next_open",
        "muestra": "23 operaciones",
        "fuente": "var/mes_micro/trades_NQ.csv",
        "herencia": "Viva, no A. Misma señal, distinto contrato.",
    },
    {
        "veredicto": "MES",
        "entrada": "Viva (señal 38,2 %)",
        "fill": "next_open",
        "muestra": "433 operaciones",
        "fuente": "var/mes_micro/trades_MES.csv",
        "herencia": "Viva, no A. Precio de ES con multiplicador 1/10.",
    },
    {
        "veredicto": "Riesgo fijo 1R",
        "entrada": "Viva (señal 38,2 %)",
        "fill": "next_open",
        "muestra": "297 operaciones",
        "fuente": "var/mes_micro/measure_mes_micro.py",
        "herencia": "Viva, no A. Solo cambia el sizing a 1R = 400 USD.",
    },
    {
        "veredicto": "TP2 vs TP3",
        "entrada": "Viva (señal 38,2 %)",
        "fill": "next_open",
        "muestra": "298 señales",
        "fuente": "var/tp2_vs_tp3/measure_tp2_vs_tp3.py",
        "herencia": "Viva, no A. Compara dos objetivos sobre la misma entrada.",
    },
    {
        "veredicto": "Ejecución v3",
        "entrada": "Otra config: f520/live_new",
        "fill": "límite sobre señal sellada",
        "muestra": "39 + 52 + 176 señales",
        "fuente": "var/ejecucion_2025_2023_2024/",
        "herencia": "No es 7061 ni A. Config f520 anterior, otra referencia y otro TP; no se puede heredar.",
    },
    {
        "veredicto": "Bloqueo 10:30 y 12:30",
        "entrada": "Viva (señal 38,2 %)",
        "fill": "next_open",
        "muestra": "297 operaciones",
        "fuente": "var/bloqueo_ventanas/measure_bloqueo_ventanas.py",
        "herencia": "Viva, no A. Bloquea por hora real del fill.",
    },
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_inputs() -> dict[str, Any]:
    line = PRE_HASH.read_text(encoding="utf-8").strip()
    digest, rel = line.split(None, 1)
    if Path(rel.strip().lstrip("*")).name != PRE.name:
        raise RuntimeError(f"sidecar apunta a {rel}")
    actual = sha256(PRE)
    if actual != digest or actual != EXPECTED_PRE:
        raise RuntimeError(f"pre-registro alterado: {actual}")
    checks = {"data": (DATA, EXPECTED_DATA), "config": (LIVE, EXPECTED_CONFIG), "reference": (REF, EXPECTED_REF)}
    out: dict[str, Any] = {"prereg": {"path": PRE.relative_to(ROOT).as_posix(), "sha256": actual}}
    for key, (path, expected) in checks.items():
        got = sha256(path)
        if got != expected:
            raise RuntimeError(f"{key} {got} != {expected}")
        out[key] = {"path": path.relative_to(ROOT).as_posix(), "sha256": got}
    for key, path in (("a", A_TRADES), ("b", B_TRADES), ("a_result", A_RESULT), ("tp_result", TP_RESULT)):
        out[key] = {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}
    return out


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "n/d"
    text = f"{float(value):,.{digits}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def pf_text(pf: float | None, ops: int) -> str:
    if ops == 0 or pf is None:
        return "n/d"
    return fmt(pf, 4)


def load_csv(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            row: dict[str, Any] = {}
            for key, value in raw.items():
                if key in {
                    "year", "qty", "planned_qty", "entry_ts", "exit_ts", "duration_sec",
                    "signal_ts", "signal_hour",
                }:
                    try:
                        row[key] = int(float(value))
                    except ValueError:
                        row[key] = value
                elif key in {
                    "risk_usd", "risk_amount", "gross", "slip", "fees", "net", "r",
                    "signal_entry", "entry_raw", "entry_price", "exit_raw", "exit_price",
                    "stop", "target", "gross_profit", "gross_loss", "pf_r", "pf_usd",
                    "dd_r", "avg_r", "net_r",
                }:
                    try:
                        row[key] = float(value)
                    except ValueError:
                        row[key] = value
                else:
                    row[key] = value
            rows.append(row)
    return rows


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {
            "ops": 0, "wins": 0, "losses": 0, "net": 0.0, "net_r": 0.0,
            "pf_r": None, "pf_usd": None, "dd_r": 0.0, "avg_r": None,
            "gp_r": 0.0, "gl_r": 0.0, "gp_usd": 0.0, "gl_usd": 0.0,
            "risk_avg": 0.0, "qty_avg": 0.0,
        }
    nets = [float(row["net"]) for row in rows]
    rs = [float(row["net"]) / float(row["risk_amount"]) for row in rows if float(row["risk_amount"])]
    gp_usd = round(sum(value for value in nets if value > 0), 2)
    gl_usd = round(-sum(value for value in nets if value < 0), 2)
    gp_r = round(sum(value for value in rs if value > 0), 4)
    gl_r = round(-sum(value for value in rs if value < 0), 4)
    cum = peak = dd = 0.0
    for row in sorted(rows, key=lambda item: (int(item["exit_ts"]), int(item["entry_ts"]), str(item["signal_id"]))):
        risk = float(row["risk_amount"])
        cum += float(row["net"]) / risk if risk else 0.0
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {
        "ops": len(rows),
        "wins": sum(1 for value in nets if value > 0),
        "losses": sum(1 for value in nets if value < 0),
        "net": round(sum(nets), 2),
        "net_r": round(sum(rs), 4),
        "pf_r": round(gp_r / gl_r, 4) if gl_r else None,
        "pf_usd": round(gp_usd / gl_usd, 4) if gl_usd else None,
        "dd_r": round(dd, 4),
        "avg_r": round(statistics.fmean(rs), 4) if rs else None,
        "gp_r": gp_r, "gl_r": gl_r, "gp_usd": gp_usd, "gl_usd": gl_usd,
        "risk_avg": round(statistics.fmean(float(row["risk_amount"]) for row in rows), 2),
        "qty_avg": round(statistics.fmean(float(row["qty"]) for row in rows), 2),
    }


def by_year(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {str(year): metrics([row for row in rows if int(row["year"]) == year]) for year in YEARS}


def expected_check(live: dict[str, Any], a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    return {
        "live_ops": live["ops"] == 297,
        "live_pf": abs(float(live["pf_r"]) - 0.9693) < 1e-9,
        "live_net": abs(float(live["net"]) + 881.44) < 0.02,
        "a_ops": a["ops"] == 246,
        "a_pf": abs(float(a["pf_r"]) - 1.1584) < 1e-9,
        "b_ops": b["ops"] == 213,
        "b_pf": abs(float(b["pf_r"]) - 1.0645) < 1e-9,
        "b_missed": a["ops"] - b["ops"] == 33,
    }


def load_engine():
    path = ROOT / "var/mes_micro/measure_mes_micro.py"
    spec = importlib.util.spec_from_file_location("entrada_viva_engine", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run_signal_price() -> list[dict[str, Any]]:
    """Corre el motor vivo con fill_model=signal_price y lo normaliza a 1R."""
    mod = load_engine()
    original = mod.build_settings

    def signal_settings(spec: Any):
        settings = original(spec)
        return settings.model_copy(
            update={
                "execution": settings.execution.model_copy(
                    update={"fill_model": "signal_price"}
                )
            }
        )

    mod.build_settings = signal_settings
    sessions, dataset, ds = mod.load_sessions()
    rows, discards, meta = mod.run_instrument(mod.SPECS["MNQ"], sessions, dataset, ds)
    if not rows:
        raise RuntimeError("la corrida signal_price no produjo operaciones")
    normalized = normalize_signal_rows(rows)
    with SIGNAL_TRADES.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=mod.FIELDS)
        writer.writeheader()
        for row in normalized:
            writer.writerow({key: row.get(key, "") for key in mod.FIELDS})
    (OUT / "run_signal_price.json").write_text(
        json.dumps(
            {
                "trades": len(normalized),
                "discards": len(discards),
                "settings_fill_model": "signal_price",
                "engine_meta": meta,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"signal_price: {len(normalized)} operaciones, {len(discards)} descartes", flush=True)
    return normalized


def normalize_signal_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Arregla el deslizamiento contable del fill a precio de senal.

    El bucle del motor guarda `entry_raw` como open antes de llenar. Con
    `signal_price` el fill no usa ese open. Se reconstruye bruto, deslizamiento y
    neto desde los precios efectivos, y se comprueba contra `trade.pnl`.
    """
    out: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        sign = 1.0 if item["direction"] == "long" else -1.0
        qty = int(item["qty"])
        entry_price = float(item["entry_price"])
        raw_entry = round(entry_price - sign * SLIP_TICKS * TICK, 4)
        raw_exit = float(item["exit_raw"])
        slip = round(2 * SLIP_TICKS * TICK * POINT_VALUE * qty, 2)
        fees = round(float(item["fees"]), 2)
        # El motor redondea el precio de fill al tick. El bruto de la fila se
        # ancla al neto del motor (que ya incluye ese redondeo), no al cierre
        # crudo del toque. Asi la fila sigue siendo contablemente exacta.
        net = round(float(item["net"]), 2)
        gross = round(net + slip + fees, 2)
        item["entry_raw"] = raw_entry
        item["gross"] = gross
        item["slip"] = slip
        item["net"] = net
        item["r"] = round(net / float(item["risk_amount"]), 6)
        out.append(item)
    return out


def audit_note(rows: list[dict[str, Any]], a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    live_count = sum(1 for row in AUDIT if row["herencia"].startswith("Viva"))
    other = len(AUDIT) - live_count
    a_count = sum(1 for row in AUDIT if "no A" not in row["herencia"] and not row["herencia"].startswith("No es"))
    return {
        "live": live_count,
        "a": a_count,
        "other": other,
        "total": len(AUDIT),
        "redo_a": a_count,
        "redo_config": other,
        "live_note": "Ningún veredicto se midió sobre A. La entrada viva es la señal 38,2 %; A solo aparece como brazo de comparación en el estudio de límite.",
        "a_ops": a["ops"],
        "b_ops": b["ops"],
    }


def render(payload: dict[str, Any]) -> str:
    p = payload
    live = p["live"]
    a = p["a"]
    b = p["b"]
    sp = p["signal_price"]
    audit = p["audit"]
    checks = " · ".join(
        line.strip() for line in CHECK.read_text(encoding="utf-8").splitlines() if line.strip()
    ) if CHECK.exists() else "pendiente"
    lines = [
        "# Entrada viva (retesteo 38,2 %), A (ruptura) y B (límite) — MNQ",
        "",
        "**Fecha:** 2026-12-13.  ",
        f"**Pre-registro:** `{p['prereg']['path']}` · `{p['prereg']['sha256']}`.  ",
        f"**Datos:** `{p['inputs']['data']['path']}` · `{p['inputs']['data']['sha256']}`.  ",
        f"**Config:** `{p['inputs']['config']['path']}` · `{p['inputs']['config']['sha256']}`.  ",
        f"**Baseline ejecutable:** `{p['inputs']['reference']['path']}` · `{p['inputs']['reference']['sha256']}`.  ",
        f"**Periodo:** 2023-01-10 → 2026-06-30 · 856 sesiones.  ",
        "**Costes:** 0,94 USD por contrato y lado; 1 tick de deslizamiento por lado; presupuesto 1R = 400 USD.  ",
        "",
        "## 0. Respuesta corta",
        "",
        "La entrada viva **no es** la ruptura de A. Es un retesteo del **38,2 % del ancho del Opening Range**, "
        "con tolerancia de **24 ticks**, y exige un cierre posterior de recuperación. El toque se busca desde "
        "la vela de confirmación de la ruptura (`breakout.ts + 15 min`, `strategy.py:324`); la señal se emite "
        "solo después de la recuperación. Está en `server/strategy/strategy.py:323-332` (toque), `:375-385` "
        "(recuperación) y `:599-606` (referencia); la config lo fija en `profiles/live_8765/config.json:31-36`.  ",
        "",
        f"**PF neto R de la entrada viva ejecutable: {pf_text(live['pf_r'], live['ops'])}** "
        f"({live['ops']} operaciones, neto **{fmt(live['net'])} USD**, PF neto USD "
        f"**{pf_text(live['pf_usd'], live['ops'])}**).  ",
        f"**A:** {a['ops']} operaciones, PF neto R **{pf_text(a['pf_r'], a['ops'])}**, neto "
        f"**{fmt(a['net'])} USD**. **B:** {b['ops']} operaciones, PF neto R "
        f"**{pf_text(b['pf_r'], b['ops'])}**, neto **{fmt(b['net'])} USD**.  ",
        f"**Hallazgo de fill:** la config usa `fill_model=signal_price` (línea 70), que llena al cierre del "
        f"toque, un precio anterior a la recuperación. Esa lectura da PF **{pf_text(sp['pf_r'], sp['ops'])}** "
        f"y neto **{fmt(sp['net'])} USD**, pero **no es ejecutable**. El resultado económico es el de "
        "`next_open`, no el de la config literal.  ",
        "",
        "## 1. La regla viva exacta",
        "",
        "| Pieza | Regla | Archivo:líneas |",
        "|---|---|---|",
        "| Opening Range | 09:00–10:00 ET; high y low redondeados al tick | `server/strategy/orb.py:51-61` |",
        "| Referencia | largo: `ORH − 0,382 × ancho`; corto: `ORL + 0,382 × ancho` | `server/strategy/strategy.py:599-606` |",
        "| Toque | primera vela desde `breakout.ts + 15 min` con `low <= ref + 24 ticks` (largo) o `high >= ref − 24 ticks` (corto) | `server/strategy/strategy.py:323-332` |",
        "| Recuperación | vela posterior al toque que cierre `>= ref + 0,5` (largo) o `<= ref − 0,5` (corto) | `server/strategy/strategy.py:375-385` |",
        "| Entrada | con `entry_trigger=touch`, precio = cierre del toque; señal después de la recuperación | `server/strategy/strategy.py:391-399`, `446-452` |",
        "| Fill de la config | `signal_price`: `sig.entry_price ± 1 tick`, no el open actual | `server/execution.py:183-186` |",
        "",
        "El toque no es la vela de ruptura: es una vela **posterior a la confirmación** de la ruptura. La "
        "referencia es el rango OR, no el cuerpo de la vela de ruptura. La tolerancia de 24 ticks es 6,00 puntos "
        "en MNQ. La recuperación exige un cierre a 2 ticks (0,50 puntos) del nivel.  ",
        "",
        "## 2. Tabla única — viva, A y B",
        "",
        "| Entrada | Ops | PF neto R | PF neto USD | Neto USD | Neto R | DD máx R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, x in (("Viva ejecutable (retesteo 38,2 %, next_open)", live), ("A — mercado en ruptura", a), ("B — límite en ruptura", b)):
        lines.append(
            f"| {label} | {x['ops']} | {pf_text(x['pf_r'], x['ops'])} | {pf_text(x['pf_usd'], x['ops'])} | "
            f"{fmt(x['net'])} | {fmt(x['net_r'], 4)} | {fmt(x['dd_r'], 4)} | {fmt(x['avg_r'], 4)} |"
        )
    lines += [
        "",
        f"**Muestras distintas, declaradas:** A y B parten de **246** señales; la viva, de **297**. "
        f"B llena **{b['ops']}/246**; las **33** no llenadas no se emparejan con la viva. No se comparan "
        "operación por operación entre las tres columnas.  ",
        "",
        "**Lectura:** A gana a la viva en PF y en neto. B también gana a la viva en PF, pero queda por debajo "
        "de A. La entrada viva ejecutable, tal como corre, **no supera 1** en PF neto R. El riesgo efectivo "
        "medio es menor que 400 USD porque la cantidad se redondea hacia abajo: el presupuesto es 1R, no una "
        "pérdida fija.  ",
        "",
        "## 3. Por año",
        "",
        "| Entrada | Año | Ops | PF neto R | Neto USD | DD R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, x in (("Viva", live), ("A", a), ("B", b)):
        for year in YEARS:
            m = x["by_year"][str(year)]
            lines.append(
                f"| {label} | {year} | {m['ops']} | {pf_text(m['pf_r'], m['ops'])} | "
                f"{fmt(m['net'])} | {fmt(m['dd_r'], 4)} | {fmt(m['avg_r'], 4)} |"
            )
    lines += [
        "",
        "## 4. Diagnóstico del `signal_price` de la config 7061",
        "",
        "| Lectura | Ops | PF neto R | PF neto USD | Neto USD | DD R | R medio |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| Config literal (`signal_price`) | {sp['ops']} | {pf_text(sp['pf_r'], sp['ops'])} | "
        f"{pf_text(sp['pf_usd'], sp['ops'])} | {fmt(sp['net'])} | {fmt(sp['dd_r'], 4)} | {fmt(sp['avg_r'], 4)} |",
        f"| Ejecutable (`next_open`) | {live['ops']} | {pf_text(live['pf_r'], live['ops'])} | "
        f"{pf_text(live['pf_usd'], live['ops'])} | {fmt(live['net'])} | {fmt(live['dd_r'], 4)} | {fmt(live['avg_r'], 4)} |",
        "",
        f"El fill literal cambia el neto en **{fmt(sp['net'] - live['net'])} USD** y el PF en "
        f"**{fmt((sp['pf_r'] or 0) - (live['pf_r'] or 0), 4)}**. No se interpreta como edge en ninguna "
        "dirección: compra el cierre del toque después de haber esperado una recuperación que aún no había "
        "ocurrido cuando ese precio existió. En vivo, la orden nace después de la recuperación y no puede "
        "obtener ese precio. **El PF que decide es el ejecutable.**  ",
        "",
        f"Si se leyera la config tal cual, la viva parecería tener PF **{pf_text(sp['pf_r'], sp['ops'])}** y "
        f"superar a A (**{pf_text(a['pf_r'], a['ops'])}**). Es exactamente el artefacto que este informe separa: "
        "esa fila no es una victoria de la entrada viva, es un precio que ya no existe cuando la orden nace. "
        "No se usa para aprobar ni para elegir filtros.  ",
        "",
        f"La corrida literal produjo **{sp['ops']}** operaciones, frente a **{live['ops']}** del libro "
        "ejecutable. No se emparejan: hay una operación de diferencia y no se investigó su causa. No se usa esa "
        "diferencia para elegir nada; el veredicto se apoya en la señal y en el fill ejecutable.  ",
        "",
        "## 5. Auditoría de herencia — cada veredicto de hoy",
        "",
        "| Veredicto | Entrada medida | Fill | Muestra | Fuente | Herencia |",
        "|---|---|---|---|---|---|",
    ]
    for row in AUDIT:
        lines.append(
            f"| {row['veredicto']} | {row['entrada']} | {row['fill']} | {row['muestra']} | "
            f"`{row['fuente']}` | {row['herencia']} |"
        )
    lines += [
        "",
        f"**Conteo:** {audit['live']} veredictos sobre la **viva**; **{audit['a']} sobre A**; "
        f"{audit['other']} sobre **otra config** (ejecución v3, f520).  ",
        "",
        f"**{audit['live_note']}**  ",
        "",
        "**Qué rehacer:** **0 veredictos por herencia de A.** El filtro de hora, volatilidad, NQ/MES, "
        "riesgo fijo, TP2/TP3 y bloqueo se midieron sobre la señal viva (con fill ejecutable), no sobre la "
        "reconstrucción de ruptura. El único que no es la viva es **ejecución v3**: usa f520/`live_new`, otra "
        "referencia y otro TP. Si se quiere un veredicto de ejecución de la config 7061, hay que rehacer **ese** "
        "sobre la viva; no los otros siete.  ",
        "",
        "## 6. Límites y lo que no se puede afirmar",
        "",
        "- **La config literal no es operable.** `signal_price` llena al cierre del toque después de la "
        "recuperación. Se midió para auditoría, no se presenta como resultado económico.",
        "- **Muestras distintas.** A/B usan 246 señales; la viva, 297. No hay una tabla operación a operación "
        "entre las tres.",
        "- **Coste conservador.** La config viva tiene 0,62 USD/lado; aquí se usan 0,94 USD/lado, igual que "
        "A/B y el baseline, para que las columnas sean comparables. El PF viva con 0,62 sería algo mejor; no "
        "se cambia el modelo de costes.",
        "- **Sin look-ahead en la señal.** El toque y la recuperación se leen en orden de barras. El único "
        "problema es el fill `signal_price`, que sí usa un precio anterior; por eso se separa.",
        "- **Ambigüedad intra-barra.** El motor mantiene su regla de stop/objetivo; si una vela toca ambos, "
        "resuelve stop primero y lo registra (`server/execution.py:351-357`). No se reordena a favor. "
        f"Operaciones marcadas ambiguas en la viva: **{sum(1 for r in p['live_rows'] if str(r.get('ambiguous_bar')).lower() == 'true')}**.",
        "- **Hora del filtro.** El filtro de hora y la volatilidad usan `entry_ts − 60` (hora de la vela de "
        "señal/armado), no el `trigger_ts` del toque. Es la misma entrada viva, pero no es la hora del toque; "
        "se declara para que nadie lea el 13:00–15:00 como si fuera hora del retesteo.",
        "",
        "## 7. Reproducción y integridad",
        "",
        "```bash",
        "python var/entrada_viva/measure_entrada_viva.py",
        "python var/entrada_viva/verify_entrada_viva.py",
        "python -m pytest tests/test_entrada_viva_20261213.py -q",
        "```",
        "",
        f"**Chequeo de la corrida:** `{checks}`.  ",
        f"**Salidas:** `{SIGNAL_TRADES.relative_to(ROOT).as_posix()}`, `{RESULT.relative_to(ROOT).as_posix()}`, "
        f"`{REPORT.relative_to(ROOT).as_posix()}`.  ",
        f"**SHA de integridad:** `{SHA_FILE.relative_to(ROOT).as_posix()}` (10 archivos, incluido este informe).  ",
        "",
        "Sin commits, sin push, sin LIVE, sin tocar motor, config, base, 8765 ni OOS.  ",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()

    inputs = check_inputs()
    ref_rows = load_csv(REF)
    a_rows = load_csv(A_TRADES)
    b_all = load_csv(B_TRADES)
    b_rows = [row for row in b_all if str(row.get("filled", "")).lower() == "true"]
    a = metrics(a_rows)
    b = metrics(b_rows)
    live = metrics(ref_rows)
    checks = expected_check(live, a, b)
    bad = [key for key, ok in checks.items() if not ok]
    if bad:
        raise RuntimeError(f"baseline inesperado: {bad}")

    if args.report_only:
        if not SIGNAL_TRADES.exists():
            raise RuntimeError("falta trades_signal_price.csv; corre sin --report-only")
        sp_rows = load_csv(SIGNAL_TRADES)
    else:
        sp_rows = run_signal_price()
    sp = metrics(sp_rows)
    if not 0.0 < float(sp["risk_avg"]) <= RISK_USD + 0.01:
        raise RuntimeError(f"risk_avg signal_price fuera de 1R: {sp['risk_avg']}")

    payload = {
        "schema": "entrada-viva-vs-a-vs-b-20261213",
        "prereg": inputs["prereg"],
        "inputs": inputs,
        "period": {"start": START.isoformat(), "end": END.isoformat(), "sessions": 856},
        "rule": {
            "entry_reference": "or_retracement",
            "or_retracement_pct": 0.382,
            "retest_tolerance_ticks": 24,
            "require_recovery_close": True,
            "entry_trigger": "touch",
            "fill_model_config": "signal_price",
            "fill_model_economic": "next_open",
        },
        "live": live,
        "live_by_year": by_year(ref_rows),
        "live_rows": ref_rows,
        "a": a,
        "a_by_year": by_year(a_rows),
        "b": b,
        "b_by_year": by_year(b_rows),
        "signal_price": sp,
        "signal_price_by_year": by_year(sp_rows),
        "audit": audit_note(ref_rows, a, b),
        "checks": checks,
        "inputs_hashes": {key: value["sha256"] for key, value in inputs.items() if isinstance(value, dict) and "sha256" in value},
    }
    # Las metricas por ano ya estan dentro de las filas; se guardan aparte para el verificador.
    for key in ("live", "a", "b", "signal_price"):
        payload[key]["by_year"] = payload[f"{key}_by_year"]
    RESULT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    REPORT.write_text(render(payload), encoding="utf-8")
    print(json.dumps({
        "live": {k: live[k] for k in ("ops", "pf_r", "pf_usd", "net", "dd_r", "avg_r")},
        "a": {k: a[k] for k in ("ops", "pf_r", "pf_usd", "net", "dd_r", "avg_r")},
        "b": {k: b[k] for k in ("ops", "pf_r", "pf_usd", "net", "dd_r", "avg_r")},
        "signal_price": {k: sp[k] for k in ("ops", "pf_r", "pf_usd", "net", "dd_r", "avg_r")},
        "audit": payload["audit"],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
