#!/usr/bin/env python
"""Construye el indice machine-readable del decision record NO-GO y del ranking
de follow-ups, verificando las cifras clave citadas contra los artefactos
sellados. Solo lectura sobre los insumos; escribe un unico JSON nuevo.

No ejecuta OOS, no abre la DB, no llama a la API y no toca el 8765.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports" / "carry_decision_20261205"
OUT_PATH = OUT_DIR / "DECISION_AND_FOLLOWUPS_20261205.json"

ECON = ROOT / "reports/carry_step2_20261205/STEP2_ECONOMIC_VALIDITY_20261205.json"
REDTEAM = ROOT / "reports/carry_step2_20261205/REDTEAM_CAUSAL_20261205.json"
RESULTS = ROOT / "reports/carry_full_pnl_20261205/RESULTADOS_CARRY_FULL_PNL_20261205.json"
SCOPE = ROOT / "reports/carry_scope_20261205/SCOPE_OFICIAL_CARRY_20261205.json"
PREREG = ROOT / "reports/carry_step2_20261205/PRE_REGISTRO_CARRY_EXECUTION_V1_DRAFT.json"
MANIFEST = ROOT / "reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json"
REPORT = ROOT / "reports/carry_step2_20261205/INFORME_STEP2_20261205.md"
DECISION_DOC = ROOT / "docs/DECISION_RECORD_CARRY_DN_NO_GO_2026-12-05.md"
FOLLOWUPS_DOC = ROOT / "docs/FOLLOWUPS_CARRY_DN_POST_NOGO_2026-12-05.md"

EXPECTED = {
    "scope_sha256": "516aa0022fd50700181e04d77be794f399c671e268694772bccd939dde73b5d5",
    "spot_sha256": "b03b9a687f13468be8eaea5c57109887f14b98d4cad5f69550c3c696b587c796",
    "perp_sha256": "f68330a3aeda75fb98af2b2fe2e311b5a18f9d75b867978dcbbb1d5347fbb8e7",
    "funding_sha256": "11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3",
    "manifest_sha256": "3e9e49695fd98db4474d993417de9ccc98a26078cb4bb48acfd1d6a921490cf8",
    "freeze_sha256": "c0b29ddf6bc7cda6926bfb9c163427a67c3e282c81f0d9c465db385c8d4824db",
    "economic_sha256": "5d16db78a05400c8ed9e3dc788b0b9f45b651cee64e4ca59a6aaacdf2d8f3b78",
    "redteam_sha256": "9401f5ed8827315207433df99af18fa4bea90b2bd3f1b3ce290efadbb44af357",
    "results_sha256": "f5a8ba5924b4821063c17cc0edf051a9325d47235bab8f55023225421a2abc76",
    "prereg_sha256": "2862eef27f96542fa33811ce20f53a7a54d5179b648dfe2dde9eb20ee342c25a",
}

# Rúbrica declarada en docs/FOLLOWUPS_CARRY_DN_POST_NOGO_2026-12-05.md §2.
WEIGHTS = {
    "D1_decisividad": 0.30,
    "D2_informacion_nueva": 0.20,
    "D3_coste_plazo": 0.15,
    "D4_riesgo_sobreajuste": 0.15,
    "D5_desbloqueo": 0.10,
    "D6_ejecutable_sin_oos": 0.10,
}

FUNDING_CSV = ROOT / "data/carry/funding_btcusdt_8h_2022_2026.csv"

FOLLOWUPS = [
    {
        "id": "F01",
        "title": "Hurdle y economics del carry-only",
        "class": "NUEVO",
        "wave": "A",
        "question": "¿El carry, sin plusvalía del spot, paga el capital y el riesgo que consume?",
        "scores": {"D1_decisividad": 5, "D2_informacion_nueva": 2, "D3_coste_plazo": 5,
                   "D4_riesgo_sobreajuste": 5, "D5_desbloqueo": 5, "D6_ejecutable_sin_oos": 5},
        "depends_on": [],
        "kills_if": "Ninguna estructura de capital deja neto >= 6%/año con 0 liquidaciones (K1).",
    },
    {
        "id": "F02",
        "title": "Política de margen isolated y capital mínimo",
        "class": "CONOCIDO_REFORMULADO",
        "wave": "B",
        "question": "¿Cuánto capital, con qué regla ex-ante, sobrevive las 5.385 marcas?",
        "scores": {"D1_decisividad": 5, "D2_informacion_nueva": 3, "D3_coste_plazo": 4,
                   "D4_riesgo_sobreajuste": 2, "D5_desbloqueo": 5, "D6_ejecutable_sin_oos": 5},
        "depends_on": ["F01"],
        "kills_if": "Capital > 2x inicial y neto < 8%/año sobre capital nuevo (K2).",
    },
    {
        "id": "F03",
        "title": "Portfolio margin con spot como colateral",
        "class": "SENSIBILIDAD_A_DISENO",
        "wave": "C",
        "question": "¿La estructura que recorre 5.385 marcas sin liquidar es implementable en una venue real?",
        "scores": {"D1_decisividad": 5, "D2_informacion_nueva": 3, "D3_coste_plazo": 3,
                   "D4_riesgo_sobreajuste": 3, "D5_desbloqueo": 5, "D6_ejecutable_sin_oos": 4},
        "depends_on": ["F01"],
        "kills_if": "Ninguna venue admite spot como colateral a 50k, o el re-modelo liquida (K3).",
    },
    {
        "id": "F04",
        "title": "Sizing condicionado a volatilidad",
        "class": "NUEVO",
        "wave": "B",
        "question": "¿Un shock en unidades de volatilidad evita la liquidación sin destruir el retorno?",
        "scores": {"D1_decisividad": 4, "D2_informacion_nueva": 3, "D3_coste_plazo": 4,
                   "D4_riesgo_sobreajuste": 3, "D5_desbloqueo": 4, "D6_ejecutable_sin_oos": 5},
        "depends_on": ["F02"],
        "kills_if": "La reducción de nocional deja el funding bajo el hurdle de F01.",
    },
    {
        "id": "F05",
        "title": "Validez externa en otra venue",
        "class": "NUEVO",
        "wave": "C",
        "question": "¿La liquidación de 2024-12 es de Binance o del diseño?",
        "scores": {"D1_decisividad": 4, "D2_informacion_nueva": 5, "D3_coste_plazo": 2,
                   "D4_riesgo_sobreajuste": 4, "D5_desbloqueo": 3, "D6_ejecutable_sin_oos": 3},
        "depends_on": ["F02|F03"],
        "kills_if": "Liquidación en la pasada única de esa venue (K5).",
    },
    {
        "id": "F06",
        "title": "Rebalanceo de delta",
        "class": "NUEVO",
        "wave": "B",
        "question": "¿El 'delta-neutral' lo es, o el delta deriva con el basis?",
        "scores": {"D1_decisividad": 4, "D2_informacion_nueva": 3, "D3_coste_plazo": 4,
                   "D4_riesgo_sobreajuste": 3, "D5_desbloqueo": 3, "D6_ejecutable_sin_oos": 5},
        "depends_on": ["F02"],
        "kills_if": "El turnover se come > 25% del funding.",
    },
    {
        "id": "F07",
        "title": "Cesta multi-activo (BTC/ETH/SOL)",
        "class": "NUEVO",
        "wave": "C",
        "question": "¿El funding de BTC es un régimen o un activo? ¿La cesta diversifica el margen?",
        "scores": {"D1_decisividad": 4, "D2_informacion_nueva": 5, "D3_coste_plazo": 1,
                   "D4_riesgo_sobreajuste": 3, "D5_desbloqueo": 4, "D6_ejecutable_sin_oos": 3},
        "depends_on": ["F05"],
        "kills_if": "Correlación en estrés > 0,8 y el margen agregado no mejora.",
    },
    {
        "id": "F08",
        "title": "Filtro de régimen de funding",
        "class": "NUEVO",
        "wave": "B",
        "question": "¿Entrar solo cuando el funding paga mejora el carry por unidad de margen?",
        "scores": {"D1_decisividad": 4, "D2_informacion_nueva": 3, "D3_coste_plazo": 3,
                   "D4_riesgo_sobreajuste": 2, "D5_desbloqueo": 4, "D6_ejecutable_sin_oos": 5},
        "depends_on": ["F01"],
        "kills_if": "Reduce el funding capturado o dispara el turnover.",
    },
    {
        "id": "F09",
        "title": "Captura de funding por timing de entrada/salida",
        "class": "NUEVO",
        "wave": "B",
        "question": "¿Cuánto del funding programado se captura realmente?",
        "scores": {"D1_decisividad": 3, "D2_informacion_nueva": 3, "D3_coste_plazo": 4,
                   "D4_riesgo_sobreajuste": 4, "D5_desbloqueo": 2, "D6_ejecutable_sin_oos": 5},
        "depends_on": ["F08"],
        "kills_if": "La captura ya es ~100% y el timing no aporta; se cierra como no-issue.",
    },
    {
        "id": "F10",
        "title": "Financiación de la pata spot",
        "class": "NUEVO",
        "wave": "C",
        "question": "¿El carry paga si el spot se compra con préstamo?",
        "scores": {"D1_decisividad": 3, "D2_informacion_nueva": 2, "D3_coste_plazo": 4,
                   "D4_riesgo_sobreajuste": 4, "D5_desbloqueo": 2, "D6_ejecutable_sin_oos": 5},
        "depends_on": ["F01"],
        "kills_if": "Coste de préstamo >= funding neto.",
    },
    {
        "id": "F11",
        "title": "Paquete de replicación, sello append-only y auditoría externa",
        "class": "DEUDA_CONOCIDA",
        "wave": "D",
        "question": "¿Puede un tercero reproducir el NO-GO sin confiar en este equipo?",
        "scores": {"D1_decisividad": 2, "D2_informacion_nueva": 3, "D3_coste_plazo": 3,
                   "D4_riesgo_sobreajuste": 5, "D5_desbloqueo": 4, "D6_ejecutable_sin_oos": 4},
        "depends_on": ["F01", "F02", "F03", "F05"],
        "kills_if": "No aplica; una discrepancia externa activa R4 del decision record.",
    },
    {
        "id": "F12",
        "title": "Modularización del motor y tests dorados",
        "class": "DEUDA_CONOCIDA",
        "wave": "D",
        "question": "¿Se puede cambiar una regla sin romper otra?",
        "scores": {"D1_decisividad": 1, "D2_informacion_nueva": 1, "D3_coste_plazo": 4,
                   "D4_riesgo_sobreajuste": 5, "D5_desbloqueo": 2, "D6_ejecutable_sin_oos": 5},
        "depends_on": ["F02", "F04", "F06", "F08"],
        "kills_if": "No aplica; los tests dorados deben pasar sin cambiar ningún número.",
    },
    {
        "id": "F13",
        "title": "Cobertura de cola del rally del perp",
        "class": "NUEVO",
        "wave": "C",
        "question": "¿Se puede capar la pérdida del perp en un rally con una prima que salga del carry?",
        "scores": {"D1_decisividad": 5, "D2_informacion_nueva": 4, "D3_coste_plazo": 3,
                   "D4_riesgo_sobreajuste": 3, "D5_desbloqueo": 4, "D6_ejecutable_sin_oos": 4},
        "depends_on": ["F01"],
        "kills_if": "La prima se come > 50% del funding o no evita la liquidación.",
    },
    {
        "id": "F14",
        "title": "Cash-and-carry con futuros datados",
        "class": "NUEVO",
        "wave": "C",
        "question": "¿Un futuro trimestral elimina el path de funding y fija el basis?",
        "scores": {"D1_decisividad": 4, "D2_informacion_nueva": 4, "D3_coste_plazo": 2,
                   "D4_riesgo_sobreajuste": 4, "D5_desbloqueo": 4, "D6_ejecutable_sin_oos": 3},
        "depends_on": ["F03"],
        "kills_if": "El basis anualizado < 6% o el margen liquida sin cross-colateral.",
    },
    {
        "id": "F15",
        "title": "Custodia, stablecoin y riesgo de contraparte",
        "class": "NUEVO",
        "wave": "C",
        "question": "¿Dónde se pueden dejar 50.000 USD sin riesgo de contraparte total?",
        "scores": {"D1_decisividad": 3, "D2_informacion_nueva": 2, "D3_coste_plazo": 4,
                   "D4_riesgo_sobreajuste": 5, "D5_desbloqueo": 4, "D6_ejecutable_sin_oos": 5},
        "depends_on": ["F02|F03"],
        "kills_if": "Ninguna combinación de custodia/stablecoin aceptable a 50k: no desplegar (K6).",
    },
]

DOC_CLASS = {
    "NUEVO": "NUEVO",
    "CONOCIDO_REFORMULADO": "conocido, reformulado",
    "SENSIBILIDAD_A_DISENO": "sensibilidad → diseño",
    "DEUDA_CONOCIDA": "deuda conocida",
}

EXPECTED_ORDER = ["F01", "F13", "F02", "F03", "F04", "F05", "F06", "F14", "F15",
                  "F07", "F08", "F09", "F10", "F11", "F12"]

# Scores publicados en la tabla del documento; si divergen, el documento miente.
EXPECTED_SCORES = {
    "F01": 4.40, "F13": 4.00, "F02": 4.00, "F03": 3.90, "F04": 3.75, "F05": 3.70,
    "F06": 3.65, "F14": 3.60, "F15": 3.55, "F07": 3.50, "F08": 3.45, "F09": 3.40,
    "F10": 3.20, "F11": 3.20, "F12": 2.55,
}

WAVES = {
    "A": "listón: solo cifras selladas; decide si el carry merece más gasto",
    "B": "rediseño sobre la muestra sellada; solo puede falsar, no confirmar",
    "C": "información nueva (venue/activo/reglas); requiere autorización del operador",
    "D": "infraestructura de confianza; después de A-C",
}

KILL_CRITERIA = [
    {"id": "K1", "condition": "F01: ninguna estructura de capital deja neto >= 6%/año con 0 liquidaciones",
     "effect": "cerrar carry 1x y archivar; conservar D"},
    {"id": "K2", "condition": "F02: capital necesario > 2x inicial y neto < 8%/año sobre capital nuevo",
     "effect": "cerrar la rama isolated"},
    {"id": "K3", "condition": "F03: ninguna venue admite spot como colateral a este tamaño, o el re-modelo liquida",
     "effect": "cerrar la rama portfolio margin"},
    {"id": "K4", "condition": "F05/F07: funding neto < 6%/año sobre nocional en ventanas nuevas",
     "effect": "cerrar la tesis de carry, no solo el diseño"},
    {"id": "K5", "condition": "liquidación en una pasada OOS pre-registrada",
     "effect": "cerrar ese diseño sin re-tuning; no se repite la pasada"},
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class Checks:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def eq(self, cid: str, expected, actual, tolerance: float | None = None) -> None:
        if tolerance is None:
            ok = expected == actual
        else:
            ok = (
                isinstance(actual, (int, float))
                and math.isfinite(float(actual))
                and abs(float(expected) - float(actual)) <= tolerance
            )
        self.items.append({"id": cid, "ok": bool(ok), "expected": expected, "actual": actual})

    def not_none(self, cid: str, actual) -> None:
        self.items.append({"id": cid, "ok": actual is not None, "actual": actual})

    def failed(self) -> list[dict]:
        return [c for c in self.items if not c["ok"]]


def score(f: dict) -> float:
    return round(sum(WEIGHTS[k] * f["scores"][k] for k in WEIGHTS), 2)


def rank_key(f: dict):
    return (-score(f), -f["scores"]["D1_decisividad"], -f["scores"]["D2_informacion_nueva"], f["id"])


def parse_ranking_table(text: str) -> list[dict]:
    """Lee la tabla Markdown de §3 para compararla con el ranking calculado."""
    rows = []
    for line in text.splitlines():
        if not line.startswith("| ") or "**F" not in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 12:
            continue
        match = re.fullmatch(r"\*\*(F\d{2})\*\*", cells[1])
        if not match:
            continue
        rows.append(
            {
                "rank": int(cells[0]),
                "id": match.group(1),
                "title": cells[2],
                "class": cells[3],
                "wave": cells[4],
                "scores": [int(c) for c in cells[5:11]],
                "score": float(cells[11].strip("*").replace(",", ".")),
            }
        )
    return rows


def build_derived(econ: dict, results: dict) -> dict:
    eq = econ["step_2a_capital"]["definition"]["initial_equity_usd"]
    yrs = econ["step_2a_capital"]["definition"]["elapsed_years_as_executed"]
    yrs_full = econ["step_2a_capital"]["definition"]["elapsed_years_full_window"]
    base = next(s for s in econ["step_2a_capital"]["scenarios"] if s["spread_pct"] == 1.0)
    net_base = base["net_as_executed_usd"]
    net_nocost = econ["step_2a_capital"]["scenarios"][0]["net_as_executed_usd"]
    net_full = base["net_full_window_survival_usd"]
    funding_net = results["funding_net_usd"]
    do_nothing = (25_000.0 * 0.04 + 25_000.0 * 0.03) * yrs
    excess = net_base - do_nothing
    tbill = eq * 0.04 * yrs
    items_sum = results["funding_gross_usd"] + results["spot_pnl_usd"] + results["perp_pnl_usd"] - results["costs_1x_usd"]
    net = results["net_1x_usd"]
    deficit = net - items_sum
    ceiling_equity = funding_net / (0.08 * yrs)
    return {
        "initial_equity_usd": eq,
        "years_as_executed": yrs,
        "years_full_window": yrs_full,
        "net_base_usd": net_base,
        "net_base_per_year_usd": net_base / yrs,
        "net_base_pct_per_year": net_base / eq / yrs * 100.0,
        "net_nocost_per_year_usd": net_nocost / yrs,
        "net_nocost_pct_per_year": net_nocost / eq / yrs * 100.0,
        "net_full_window_pct_per_year": net_full / eq / yrs_full * 100.0,
        "funding_net_on_equity_pct_per_year": funding_net / eq / yrs * 100.0,
        "funding_net_on_notional_pct_per_year": funding_net / 25_000.0 / yrs * 100.0,
        "do_nothing_blended_usd": do_nothing,
        "excess_over_do_nothing_usd": excess,
        "excess_over_do_nothing_per_year_usd": excess / yrs,
        "excess_over_do_nothing_pct_of_50k": excess / yrs / 50_000.0 * 100.0,
        "tbill_4pct_on_equity_usd": tbill,
        "net_vs_tbill_per_year_usd": (net_base - tbill) / yrs,
        "breakeven_spread_pct": econ["step_2a_capital"]["breakeven_spread_as_executed_pct"],
        "breakeven_spread_full_window_pct": econ["step_2a_capital"]["breakeven_spread_full_window_pct"],
        "capital_cost_base_pct_of_gross_carry": base["capital_cost_as_executed_usd"] / funding_net * 100.0,
        "items_sum_usd": items_sum,
        "deficit_forgiven_usd": deficit,
        "deficit_pct_of_net": deficit / net * 100.0,
        "net_if_deficit_charged_usd": items_sum,
        "isolated_ceiling_equity_usd_for_8pct": ceiling_equity,
        "isolated_ceiling_wallet_usd_for_8pct": ceiling_equity - 25_000.0,
        "funding_net_on_49925_pct_per_year": funding_net / eq / yrs * 100.0,
        "funding_net_on_50000_pct_per_year": funding_net / 50_000.0 / yrs * 100.0,
    }


def main() -> int:
    for path in (ECON, REDTEAM, RESULTS, SCOPE, PREREG, MANIFEST, REPORT, DECISION_DOC, FOLLOWUPS_DOC):
        if not path.exists():
            print(f"FALTA: {path}", file=sys.stderr)
            return 2

    econ = load(ECON)
    redteam = load(REDTEAM)
    results = load(RESULTS)
    scope = load(SCOPE)
    prereg = load(PREREG)
    manifest = load(MANIFEST)

    checks = Checks()

    # Hashes de los insumos: cualquier deriva activa R1.
    for key, path in (
        ("scope_sha256", SCOPE),
        ("economic_sha256", ECON),
        ("redteam_sha256", REDTEAM),
        ("results_sha256", RESULTS),
        ("prereg_sha256", PREREG),
        ("manifest_sha256", MANIFEST),
    ):
        checks.eq(key, EXPECTED[key], sha256(path))

    # Perímetro.
    universe = scope["official_universe"]
    checks.eq("scope.months", 59, universe["months"])
    checks.eq("scope.events", 5385, universe["events"])
    checks.eq("scope.historical", 5295, universe["historical_events_2022_01_2026_10"])
    checks.eq("scope.nov2026", 90, universe["events_2026_11"])
    checks.eq("scope.boundary_00", 1795, universe["boundary_counts"]["00"])
    checks.eq("scope.boundary_08", 1795, universe["boundary_counts"]["08"])
    checks.eq("scope.boundary_16", 1795, universe["boundary_counts"]["16"])
    checks.eq("manifest.negative_slots", 821, manifest["funding_stats"]["negative_slots"])
    checks.eq("manifest.max_abs_offset_ms", 31, manifest["funding_stats"]["max_abs_offset_ms"])

    # Replay y OOS.
    replay = econ["replay_check"]
    checks.eq("replay.net", 6469.925958409614, replay["net_usd"], 1e-9)
    checks.eq("replay.funding", 6224.826889034486, replay["funding_usd"], 1e-9)
    checks.eq("replay.pass", True, replay["pass"])
    checks.eq("results.marks", 3241, results["window"]["marks"])
    checks.eq("results.expected_marks", 5385, results["window"]["expected_marks"])
    checks.eq("results.truncated", True, results["window"]["truncated"])
    checks.eq("results.net", 6469.925958409614, results["net_1x_usd"], 1e-9)
    checks.eq("results.funding_net", 6149.826889034486, results["funding_net_usd"], 1e-9)

    # Decisión y gates.
    checks.eq("decision.verdict", "NO-GO", econ["decision"]["verdict"])
    checks.eq("decision.gates_failed", ["E3_drawdown", "E4_liquidation_distance", "E5_shock_5pct"],
              econ["decision"]["gates_failed"])
    gates = econ["step_2b_gates_E"]
    checks.eq("E1.value", 2559.3839925450366, gates["E1_net_positive"]["value_usd"], 1e-6)
    checks.eq("E2.value", 2484.3839925450366, gates["E2_cost_stress"]["value_usd"], 1e-6)
    checks.eq("E3.dd", 55.63461525785533, gates["E3_drawdown"]["dd_usd"], 1e-6)
    checks.eq("E3.pass", False, gates["E3_drawdown"]["pass"])
    checks.eq("E3.limit_usd", 5000.0, gates["E3_drawdown"]["limit_usd"], 1e-9)
    checks.eq("E4.min_marks", 0.5987802687509092, gates["E4_liquidation_distance"]["min_pct_marks"], 1e-9)
    checks.eq("E4.min_intrabar", -2.2064300935413055,
              gates["E4_liquidation_distance"]["min_pct_intrabar"], 1e-9)
    checks.eq("E4.min_intrabar_no_fee", -1.7198949198773275,
              gates["E4_liquidation_distance"]["min_pct_intrabar_no_fee"], 1e-9)
    checks.eq("E4.min_mark_utc", "2024-12-05T08:00:00Z", gates["E4_liquidation_distance"]["min_mark_utc"])
    checks.eq("E5.liquidations", 37, gates["E5_shock_5pct"]["shock_marks_liquidations"])
    checks.eq("E5.first_mark_utc", "2024-11-22T00:00:00Z", gates["E5_shock_5pct"]["first_mark_utc"])
    checks.eq("E6.status", "PASS_SOLO_CONTRAFACTUAL", gates["E6_yearly"]["status"])
    checks.eq("E7.value", 5872.339134791788, gates["E7_funding_positive"]["value_usd"], 1e-6)
    checks.eq("E8.value", 5396.8154806142975, gates["E8_funding_go_sensitivity"]["net_go_usd"], 1e-6)

    # Coste de capital.
    cap = econ["step_2a_capital"]
    base = next(s for s in cap["scenarios"] if s["spread_pct"] == 1.0)
    stress = next(s for s in cap["scenarios"] if s["spread_pct"] == 5.0)
    checks.eq("capital.base_cost", 739.22, base["capital_cost_as_executed_usd"], 0.005)
    checks.eq("capital.base_net", 5730.71, base["net_as_executed_usd"], 0.005)
    checks.eq("capital.stress_cost", 3696.10, stress["capital_cost_as_executed_usd"], 0.005)
    checks.eq("capital.stress_net", 2773.83, stress["net_as_executed_usd"], 0.005)
    checks.eq("capital.breakeven", 8.319349152666097, cap["breakeven_spread_as_executed_pct"], 1e-9)
    checks.eq("capital.breakeven_full", 8.570450706537603, cap["breakeven_spread_full_window_pct"], 1e-9)

    # Margen.
    intrabar = econ["step_2b_intrabar"]
    mark = intrabar["mark_based"]
    fee = intrabar["intrabar_with_fee"]
    checks.eq("margin.mark_liq_utc", "2024-12-16T00:00:00Z", mark["liquidation"]["mark_utc"])
    checks.eq("margin.mark_net", 6469.925958409614, mark["net_usd"], 1e-9)
    checks.eq("margin.mark_wallet", -325.9881382417425, mark["liquidation"]["wallet_at_liquidation"], 1e-6)
    checks.eq("margin.intrabar_utc", "2024-12-05T00:00:00Z", fee["liquidation"]["mark_utc"])
    checks.eq("margin.intrabar_pstar", 102321.80336740735,
              fee["liquidation"]["perp_liquidation_price"], 1e-6)
    checks.eq("margin.intrabar_high", 104630.4, fee["liquidation"]["perp_high"], 1e-9)
    checks.eq("margin.intrabar_wallet", 2529.3030366653165,
              fee["liquidation"]["wallet_at_liquidation"], 1e-6)
    checks.eq("margin.intrabar_net", 3291.0746154060907, fee["net_usd"], 1e-9)
    checks.eq("margin.intrabar_beta1", 5264.891670619509, fee["net_if_spot_beta1_usd"], 1e-6)

    # Cross y red team.
    cross = intrabar["cross_margin_sensitivity"]
    checks.eq("cross.min_safety", 85.9615632045143, cross["min_safety_pct"], 1e-9)
    checks.eq("cross.marks", 5385, cross["marks_evaluated"])
    checks.eq("cross.breaches", 0, cross["breaches"])
    checks.eq("redteam.status", "PASS", redteam["status"])
    checks.eq("redteam.test_count", 9, len(redteam["tests"]))
    checks.eq("redteam.mutation_cases", 30, len(redteam["mutation_cases"]))
    checks.eq("redteam.mismatches", 0,
              sum(int(c["mismatches"]) for c in redteam["mutation_cases"]))

    # Pre-registro.
    checks.eq("prereg.status", "DRAFT_UNSIGNED", prereg["status"])
    checks.eq("prereg.execution_authorized", False, prereg["execution_authorized"])
    checks.eq("prereg.oos_authorized_now", False, prereg["oos_authorized_now"])

    # Economía derivada (aritmética sobre cifras selladas, no una corrida).
    derived = build_derived(econ, results)
    checks.eq("derived.net_per_year", 1938.09, derived["net_base_per_year_usd"], 0.01)
    checks.eq("derived.pct_per_year", 3.882, derived["net_base_pct_per_year"], 0.001)
    checks.eq("derived.excess", 556.17, derived["excess_over_do_nothing_usd"], 0.01)
    checks.eq("derived.excess_per_year", 188.09, derived["excess_over_do_nothing_per_year_usd"], 0.01)
    checks.eq("derived.excess_pct", 0.376, derived["excess_over_do_nothing_pct_of_50k"], 0.001)
    checks.eq("derived.vs_tbill", -58.91, derived["net_vs_tbill_per_year_usd"], 0.01)
    checks.eq("derived.funding_on_notional_equals_breakeven", derived["breakeven_spread_pct"],
              derived["funding_net_on_notional_pct_per_year"], 1e-6)
    checks.eq("derived.items_sum", 6143.937820, derived["items_sum_usd"], 1e-6)
    checks.eq("derived.deficit", 325.988138, derived["deficit_forgiven_usd"], 1e-6)
    checks.eq("derived.ceiling_equity", 25997.97, derived["isolated_ceiling_equity_usd_for_8pct"], 0.01)
    checks.eq("derived.ceiling_wallet", 997.97, derived["isolated_ceiling_wallet_usd_for_8pct"], 0.01)
    checks.eq("derived.funding_on_49925", 4.166, derived["funding_net_on_49925_pct_per_year"], 0.001)
    checks.eq("derived.funding_on_50000", 4.160, derived["funding_net_on_50000_pct_per_year"], 0.001)

    # Funding negativo: 821 en las 5.385 marcas, 444 en las 3.241 ejecutadas.
    import csv as _csv
    with FUNDING_CSV.open(newline="", encoding="utf-8") as fh:
        rows = list(_csv.DictReader(fh))
    executed_end = results["window"]["end"]
    executed = [r for r in rows if r["funding_time_utc"] <= executed_end]
    negative_all = sum(1 for r in rows if float(r["funding_rate"]) < 0)
    negative_executed = sum(1 for r in executed if float(r["funding_rate"]) < 0)
    checks.eq("funding.rows", 5385, len(rows))
    checks.eq("funding.negative_all", 821, negative_all)
    checks.eq("funding.executed_rows", 3241, len(executed))
    checks.eq("funding.negative_executed", 444, negative_executed)

    # Coherencia del relato con los artefactos.
    report_text = REPORT.read_text(encoding="utf-8")
    checks.eq("report.contains_no_go", True, "NO-GO" in report_text)
    decision_text = DECISION_DOC.read_text(encoding="utf-8")
    followups_text = FOLLOWUPS_DOC.read_text(encoding="utf-8")
    checks.eq("decision.doc_id", True, "DR-CARRY-DN-2026-12-05-01" in decision_text)
    checks.eq("followups.doc_id", True, "FU-CARRY-DN-2026-12-05-01" in followups_text)
    for needle in ("6.143,94", "325,99", "5,0 % del neto", "3,88 %", "188,09",
                   "10.527,79", "4,17 %", "25.998", "R9, R11 y R12", "Custodia y stablecoin"):
        checks.eq(f"decision.figure:{needle}", True, needle in decision_text)
    for needle in ("444 (13,7 %)", "821 de las 5.385", "F13", "F14", "F15", "6.143,94",
                   "4,2 %/año", "K6"):
        checks.eq(f"followups.figure:{needle}", True, needle in followups_text)
    checks.eq("followups.rubric_weights_sum", 1.0, round(sum(WEIGHTS.values()), 10))
    checks.eq("followups.rubric_labels", True, all(
        label in followups_text
        for label in ("D1 Decisividad", "D2 Información nueva", "D3 Coste/plazo",
                      "D4 Riesgo de sobreajuste", "D5 Desbloqueo", "D6 Ejecutable sin OOS")
    ))

    # Ranking determinista.
    ranked = sorted(FOLLOWUPS, key=rank_key)
    for f in ranked:
        f["score"] = score(f)
    order = [f["id"] for f in ranked]
    checks.eq("ranking.order", EXPECTED_ORDER, order)
    for f in ranked:
        checks.eq(f"ranking.score_{f['id']}", EXPECTED_SCORES[f["id"]], f["score"], 1e-9)

    table = parse_ranking_table(followups_text)
    checks.eq("ranking.table_rows", len(ranked), len(table))
    checks.eq("ranking.table_ids", order, [r["id"] for r in table])
    checks.eq("ranking.table_ranks", list(range(1, len(ranked) + 1)), [r["rank"] for r in table])
    for row, f in zip(table, ranked):
        checks.eq(f"ranking.table_scores_{f['id']}",
                  [f["scores"][k] for k in WEIGHTS], row["scores"])
        checks.eq(f"ranking.table_score_{f['id']}", f["score"], row["score"], 1e-9)
        checks.eq(f"ranking.table_title_{f['id']}", f["title"], row["title"])
        checks.eq(f"ranking.table_class_{f['id']}", DOC_CLASS[f["class"]], row["class"])
        checks.eq(f"ranking.table_wave_{f['id']}", f["wave"], row["wave"])
    checks.eq("ranking.deterministic_ties", True, all(
        ranked[i]["score"] > ranked[i + 1]["score"]
        or (ranked[i]["score"] == ranked[i + 1]["score"]
            and (ranked[i]["scores"]["D1_decisividad"], ranked[i]["scores"]["D2_informacion_nueva"])
            >= (ranked[i + 1]["scores"]["D1_decisividad"], ranked[i + 1]["scores"]["D2_informacion_nueva"]))
        for i in range(len(ranked) - 1)
    ))

    # Cada ficha: id, titulo, clase y score deben coincidir con el JSON.
    for f in ranked:
        checks.eq(f"doc.has_{f['id']}", True, f["id"] in followups_text)
        heading_match = re.search(rf"^### {f['id']} — (.+)$", followups_text, re.MULTILINE)
        checks.eq(f"doc.card_{f['id']}", True, heading_match is not None)
        if heading_match:
            heading = heading_match.group(1).strip()
            checks.eq(f"doc.card_title_{f['id']}", True, heading.startswith(f["title"]))
            checks.eq(f"doc.card_class_{f['id']}", True, DOC_CLASS[f["class"]] in heading)
            checks.eq(f"doc.card_score_{f['id']}", True,
                      heading.endswith(f"{f['score']:.2f}".replace(".", ",")))

    failed = checks.failed()
    payload = {
        "schema": "carry-decision-followups-20261205-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "nature": "indice machine-readable del NO-GO y del ranking; no ejecuta OOS ni toca el 8765",
        "decision_record": {
            "id": "DR-CARRY-DN-2026-12-05-01",
            "path": str(DECISION_DOC.relative_to(ROOT)).replace("\\", "/"),
            "sha256": sha256(DECISION_DOC),
        },
        "followups_doc": {
            "id": "FU-CARRY-DN-2026-12-05-01",
            "path": str(FOLLOWUPS_DOC.relative_to(ROOT)).replace("\\", "/"),
            "sha256": sha256(FOLLOWUPS_DOC),
        },
        "decision": {
            "verdict": econ["decision"]["verdict"],
            "gates_failed": econ["decision"]["gates_failed"],
            "binding_failure": econ["decision"]["binding_failure"],
            "capital_cost_effect": econ["decision"]["capital_cost_effect"],
            "prereg_status": prereg["status"],
            "execution_authorized": prereg["execution_authorized"],
            "oos_authorized_now": prereg["oos_authorized_now"],
            "oos_new_pass_executed": False,
        },
        "accounting_convention": {
            "net_reported_usd": results["net_1x_usd"],
            "deficit_not_charged_usd": derived["deficit_forgiven_usd"],
            "net_if_deficit_charged_usd": derived["net_if_deficit_charged_usd"],
            "note": "el deficit del wallet se escribe a cero y no se carga; favorece el neto reportado",
        },
        "perimeter": {
            "months": universe["months"],
            "events": universe["events"],
            "historical_events": universe["historical_events_2022_01_2026_10"],
            "events_2026_11": universe["events_2026_11"],
            "window": [universe["window_start"], universe["window_end"]],
            "oos_marks_executed": results["window"]["marks"],
            "oos_marks_expected": results["window"]["expected_marks"],
            "oos_truncated": results["window"]["truncated"],
            "third_party_audit": "NOT_PERFORMED",
        },
        "gates": {k: v for k, v in gates.items()},
        "margin": {
            "mark_net_usd": mark["net_usd"],
            "mark_liquidation_utc": mark["liquidation"]["mark_utc"],
            "mark_distance_min_pct": mark["min_x_pct"],
            "intrabar_liquidation_utc": fee["liquidation"]["mark_utc"],
            "intrabar_pstar": fee["liquidation"]["perp_liquidation_price"],
            "intrabar_high": fee["liquidation"]["perp_high"],
            "intrabar_wallet_usd": fee["liquidation"]["wallet_at_liquidation"],
            "intrabar_net_usd": fee["net_usd"],
            "intrabar_min_pct": fee["min_x_intrabar_pct"],
            "cross_min_safety_pct": cross["min_safety_pct"],
            "cross_breaches": cross["breaches"],
        },
        "derived_economics": derived,
        "rubric": {"weights": WEIGHTS, "tie_break": ["D1", "D2", "id"]},
        "ranking": [
            {
                "rank": i + 1,
                "id": f["id"],
                "title": f["title"],
                "class": f["class"],
                "wave": f["wave"],
                "question": f["question"],
                "scores": f["scores"],
                "score": f["score"],
                "depends_on": f["depends_on"],
                "kills_if": f["kills_if"],
            }
            for i, f in enumerate(ranked)
        ],
        "waves": WAVES,
        "kill_criteria": KILL_CRITERIA,
        "checks": checks.items,
        "checks_total": len(checks.items),
        "checks_passed": len(checks.items) - len(failed),
        "status": "PASS" if not failed else "FAIL",
        "inputs": [
            {"path": str(p.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(p)}
            for p in (SCOPE, ECON, REDTEAM, RESULTS, PREREG, MANIFEST, REPORT)
        ],
        "limits": [
            "Analisis derivado de artefactos sellados; no es una pasada OOS.",
            "No se abre la DB, no se llama a la API y no se toca el 8765.",
            "El ranking es una propuesta con rubrica declarada, no una autorizacion.",
            "El neto reportado no carga el deficit del wallet (325,99 USD).",
        ],
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"checks: {payload['checks_passed']}/{payload['checks_total']} -> {payload['status']}")
    for item in failed:
        print(f"  FAIL {item['id']}: esperado={item.get('expected')!r} actual={item.get('actual')!r}")
    print(f"ranking: {', '.join(order)}")
    print(f"json: {OUT_PATH.relative_to(ROOT)} sha256={sha256(OUT_PATH)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
