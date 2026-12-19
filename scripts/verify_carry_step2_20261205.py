#!/usr/bin/env python3
"""Paso 2 del carry delta-neutral: validez economica + red team causal.

Sobre las series selladas de ``CARRY_FULL_PNL_20261205`` (rev. 4 + AMEND-01):

2a. coste de capital (oportunidad 25.000 - yield buffer+colateral, sin doble
    conteo) e impacto en C3-C8, con C5 recalculado sobre 50.000 / 49.925.
2b. margen path-dependent con extremos intrabar (high/low), mantenimiento 0,5 %,
    comision de liquidacion, isolated/cross, pata spot bajo estres y escenarios
    historicos (LUNA, FTX, agosto 2024; 2021-05 fuera de ventana).
2c. regla causal de huecos: sin entrada/salida en barra ausente, marca al ultimo
    precio valido y ejecucion en la primera barra valida siguiente, sin interpolar.
2d. red team causal: mutacion de futuro, allow_exact_matches=False, entrada en la
    apertura siguiente al funding realizado, primer cobro en t+8h, fronteras
    00/08/16 UTC y marks ausentes/duplicados/intervalos != 8 h.

Solo lectura sobre datos, freezes, DB, holdout y 8765. No ejecuta el OOS ni
modifica el pre-registro firmado: escribe artefactos nuevos en
``reports/carry_step2_20261205`` y deja el pre-registro de ejecucion en
DRAFT_UNSIGNED con execution_authorized=false.
"""

from __future__ import annotations

import bisect
import csv
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_step2_20261205"
FULL = ROOT / "reports" / "carry_full_pnl_20261205"
SPOT_PATH = FULL / "SERIE_SPOT_8H_2022_2026.csv"
PERP_PATH = FULL / "SERIE_PERP_8H_2022_2026.csv"
FUNDING_PATH = ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv"
FREEZE_PATH = FULL / "FREEZE_CARRY_FULL_PNL_20261205.json"
RESULTS_PATH = FULL / "RESULTADOS_CARRY_FULL_PNL_20261205.json"
MANIFEST_PATH = FULL / "MANIFEST_CARRY_FULL_PNL_20261205.json"
PREREG_PATH = FULL / "PRE_REGISTRO_CARRY_FULL_PNL_20261205.json"

N = 25_000.0
CAPITAL = 50_000.0
COST_1X = 75.0
COST_2X = 150.0
SPOT_COST = 37.5
PERP_COST = 37.5
MM_RATE = 0.005
IM_RATE = 0.10
SHOCKS = (5, 10, 20, 30)
F_GO_RATE = 0.32212335000000003
F_GO_GROSS = 8053.08
SLOT_MS = 28_800_000
EXPECTED_MARKS = 5385
START_MS = 1_640_995_200_000
END_MS = 1_796_054_400_000
DAYS_PER_YEAR = 365.25

# Escenarios de coste de capital. r_op = rendimiento alternativo del USD;
# r_y = yield del colateral perp (wallet 25.000 = IM 2.500 + buffer 22.500).
CAP_BASE = {
    "r_op_pct": 4.0,
    "r_y_pct": 3.0,
    "label": "base documentado (T-bill ~4,0 %; colateral flexible ~3,0 %)",
    "source": "SUPUESTO_DOCUMENTADO",
}
CAP_STRESS = {
    "r_op_pct": 5.0,
    "r_y_pct": 0.0,
    "label": "estres (oportunidad 5,0 %; colateral sin yield)",
    "source": "SUPUESTO_DOCUMENTADO",
}
CAP_SCENARIOS = [
    (0.0, 0.0, "sin coste de capital"),
    (2.0, 0.0, "oportunidad 2 %, sin yield"),
    (4.0, 0.0, "oportunidad 4 %, sin yield"),
    (4.0, 3.0, "base: oportunidad 4 %, yield 3 %"),
    (5.0, 0.0, "estres: oportunidad 5 %, sin yield"),
    (5.5, 4.0, "oportunidad 5,5 %, yield 4 %"),
    (6.0, 0.0, "oportunidad 6 %, sin yield"),
    (8.0, 0.0, "oportunidad 8 %, sin yield"),
    (9.0, 0.0, "oportunidad 9 %, sin yield"),
]


class Abort(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(text: str) -> int:
    return int(
        datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
        .replace(tzinfo=timezone.utc)
        .timestamp()
        * 1000
    )


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def money(value: float) -> str:
    return f"{value:,.2f}"


def years_between(start_ms: int, end_ms: int) -> float:
    return (end_ms - start_ms) / 86_400_000 / DAYS_PER_YEAR


def load_series(path: Path, role: str) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    out = []
    for index, row in enumerate(rows, start=2):
        ms = int(row["open_time_ms"])
        o, h, l, c = (float(row[k]) for k in ("open", "high", "low", "close"))
        if not all(math.isfinite(x) and x > 0 for x in (o, h, l, c)):
            raise Abort("A4", f"{role} linea {index}: precio no positivo")
        if h < max(o, c) or l > min(o, c):
            raise Abort("A4", f"{role} linea {index}: OHLC incoherente")
        out.append(
            {
                "ms": ms,
                "iso": row["open_time_utc"],
                "open": o,
                "high": h,
                "low": l,
                "close": c,
                "source_file": row["source_file"],
                "role": row["source_role"],
            }
        )
    return out


def load_funding() -> list[dict]:
    with FUNDING_PATH.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return [
        {
            "ms": int(row["funding_time_ms"]),
            "iso": row["funding_time_utc"],
            "rate": float(row["funding_rate"]),
            "interval": int(row["funding_interval_hours"]),
        }
        for row in rows
    ]


def validate_alignment(spot: list[dict], perp: list[dict], funding: list[dict]) -> dict:
    if not (len(spot) == len(perp) == len(funding) == EXPECTED_MARKS):
        raise Abort(
            "A3",
            f"conteos {len(spot)}/{len(perp)}/{len(funding)} != {EXPECTED_MARKS}",
        )
    for index, (s_row, p_row, f_row) in enumerate(zip(spot, perp, funding)):
        if not (s_row["ms"] == p_row["ms"] == f_row["ms"]):
            raise Abort("A3", f"desalineacion en indice {index}: {s_row['iso']}")
        if index and s_row["ms"] - spot[index - 1]["ms"] != SLOT_MS:
            raise Abort("A3", f"intervalo != 8 h en {s_row['iso']}")
        if f_row["interval"] != 8:
            raise Abort("A3", f"funding_interval_hours != 8 en {f_row['iso']}")
    if len({row["ms"] for row in spot}) != EXPECTED_MARKS:
        raise Abort("A3", "timestamps duplicados en spot")
    if len({row["ms"] for row in perp}) != EXPECTED_MARKS:
        raise Abort("A3", "timestamps duplicados en perp")
    if len({row["ms"] for row in funding}) != EXPECTED_MARKS:
        raise Abort("A3", "timestamps duplicados en funding")
    if spot[0]["ms"] != START_MS or spot[-1]["ms"] != END_MS:
        raise Abort("A3", "extremos de ventana inesperados")
    boundaries = {"00": 0, "08": 0, "16": 0}
    off: list[str] = []
    for row in spot:
        hour = row["iso"][11:13]
        if hour in boundaries and row["ms"] % SLOT_MS == 0:
            boundaries[hour] += 1
        else:
            off.append(row["iso"])
    if off:
        raise Abort("A3", f"{len(off)} marcas fuera de 00/08/16 UTC; primera {off[0]}")
    return {"counts": [len(spot), len(perp), len(funding)], "boundaries": boundaries}


def replay(
    spot: list[dict],
    perp: list[dict],
    funding: list[dict],
    *,
    intrabar: bool = False,
    liquidation_fee: float = 0.0,
    stop_at_liquidation: bool = True,
) -> dict:
    """Motor secuencial identico al runner sellado, con overlay intrabar opcional.

    Orden por marca: mark-to-market, devengo de funding, actualizacion del wallet,
    calculo de MM y comprobacion de liquidacion; despues el shock intrabar.
    """
    S0, P0 = spot[0]["open"], perp[0]["open"]
    q_s, q_p = N / S0, N / P0
    wallet = N - PERP_COST
    funding_cum = 0.0
    funding_first = None
    peak = None
    dd_usd = 0.0
    dd_mark = None
    min_x = math.inf
    min_x_mark = None
    min_x_intrabar = math.inf
    min_x_intrabar_mark = None
    liquidation = None
    rows: list[dict] = []

    for index, (s_row, p_row, f_row) in enumerate(zip(spot, perp, funding)):
        S_t, P_t = s_row["open"], p_row["open"]
        rate = f_row["rate"]
        perp_pnl = q_p * (P0 - P_t)
        spot_pnl = q_s * (S_t - S0)
        basis_res = N * ((S_t / S0 - 1) - (P_t / P0 - 1))
        increment = rate * q_p * P_t
        if funding_first is None:
            funding_first = increment
        funding_cum += increment
        wallet = N - PERP_COST + perp_pnl + funding_cum
        mm = MM_RATE * q_p * P_t
        if not (math.isfinite(wallet) and math.isfinite(mm)):
            raise Abort("A4", f"wallet/MM no finito en {s_row['iso']}")
        notional = q_p * P_t
        x = (wallet / notional - MM_RATE) / (1.0 + MM_RATE)
        equity = q_s * S_t - SPOT_COST + wallet

        record = {
            "index": index,
            "ms": s_row["ms"],
            "iso": s_row["iso"],
            "S": S_t,
            "P": P_t,
            "high": p_row["high"],
            "low": p_row["low"],
            "basis": P_t / S_t - 1,
            "notional": notional,
            "rate": rate,
            "inc": increment,
            "funding": funding_cum,
            "spot": spot_pnl,
            "perp": perp_pnl,
            "basis_res": basis_res,
            "wallet": wallet,
            "mm": mm,
            "equity": equity,
            "x": x * 100.0,
            "flag": 0,
            "intrabar_breach": False,
            "r_star": (1.9985 + funding_cum / N) / (1.0 + MM_RATE + liquidation_fee),
            "r_star_no_fee": (1.9985 + funding_cum / N) / (1.0 + MM_RATE),
            "r_high": p_row["high"] / P0,
            "r_low": p_row["low"] / P0,
        }

        if mm >= wallet:
            record["flag"] = 1
            rows.append(record)
            liquidation = {
                "trigger": "mark",
                "mark_utc": s_row["iso"],
                "marks_survived": index,
                "wallet_at_liquidation": wallet,
                "perp_close": P_t,
                "spot_close": S_t,
                "funding_cum_usd": funding_cum,
                "basis_res_usd": basis_res,
            }
            if peak is None:
                peak = equity
            if peak - equity > dd_usd:
                dd_usd = peak - equity
                dd_mark = s_row["iso"]
            break

        rows.append(record)
        if x < min_x:
            min_x = x
            min_x_mark = s_row["iso"]
        if peak is None:
            peak = equity
        peak = max(peak, equity)
        if peak - equity > dd_usd:
            dd_usd = peak - equity
            dd_mark = s_row["iso"]

        if intrabar:
            P_star = record["r_star"] * P0
            # Distancia adicional que aun puede subir el perp desde el high
            # observado de la barra hasta P*; <= 0 implica breach intrabar.
            x_ib = (P_star - p_row["high"]) / p_row["high"]
            record["x_intrabar"] = x_ib * 100.0
            record["p_star"] = P_star
            if x_ib < min_x_intrabar:
                min_x_intrabar = x_ib
                min_x_intrabar_mark = s_row["iso"]
            if p_row["high"] >= P_star:
                record["intrabar_breach"] = True
                record["flag"] = 1
                spot_alt = S_t * (P_star / P_t)
                liquidation = {
                    "trigger": "intrabar_high",
                    "mark_utc": s_row["iso"],
                    "marks_survived": index,
                    "wallet_at_liquidation": wallet,
                    "perp_liquidation_price": P_star,
                    "perp_high": p_row["high"],
                    "spot_at_mark": S_t,
                    "spot_if_beta1": spot_alt,
                    "funding_cum_usd": funding_cum,
                    "basis_res_usd": basis_res,
                    "liquidation_fee": liquidation_fee,
                }
                break
        else:
            record["x_intrabar"] = None
            record["p_star"] = None

    last = rows[-1]
    net = last["equity"] - CAPITAL
    if liquidation:
        net = q_s * last["S"] - SPOT_COST - CAPITAL
        identity = (
            liquidation["funding_cum_usd"]
            + liquidation["basis_res_usd"]
            - COST_1X
            - liquidation["wallet_at_liquidation"]
        )
        if abs(net - identity) > 0.02:
            raise Abort("A4", f"identidad de neto rota: {net} != {identity}")
    return {
        "rows": rows,
        "liquidation": liquidation,
        "funding_cum": funding_cum,
        "funding_first": funding_first,
        "dd_usd": dd_usd,
        "dd_mark": dd_mark,
        "min_x_pct": min_x * 100.0,
        "min_x_mark": min_x_mark,
        "min_x_intrabar_pct": min_x_intrabar * 100.0 if intrabar else None,
        "min_x_intrabar_mark": min_x_intrabar_mark,
        "net": net,
        "equity_final": last["equity"],
        "spot_pnl": last["spot"],
        "perp_pnl": last["perp"],
        "basis_res": last["basis_res"],
        "q_s": q_s,
        "q_p": q_p,
        "S0": S0,
        "P0": P0,
    }


def yearly_attribution(rows: list[dict], liquidation: dict | None) -> list[dict]:
    last_by_year: dict[int, dict] = {}
    funding_by_year: dict[int, float] = {}
    for row in rows:
        year = int(row["iso"][:4])
        funding_by_year[year] = funding_by_year.get(year, 0.0) + row["inc"]
        last_by_year[year] = row
    years = sorted(last_by_year)
    basis_delta: dict[int, float] = {}
    previous = 0.0
    for year in years:
        basis_delta[year] = last_by_year[year]["basis_res"] - previous
        previous = last_by_year[year]["basis_res"]
    costs = {year: 0.0 for year in years}
    costs[years[0]] += SPOT_COST
    costs[years[-1]] += PERP_COST
    out = []
    for year in years:
        net = funding_by_year[year] + basis_delta[year] - costs[year]
        if liquidation and year == int(liquidation["mark_utc"][:4]):
            net -= liquidation["wallet_at_liquidation"]
        out.append(
            {
                "year": year,
                "last_mark_utc": last_by_year[year]["iso"],
                "funding_usd": funding_by_year[year],
                "basis_delta_usd": basis_delta[year],
                "costs_usd": costs[year],
                "net_usd": net,
                "positive": net > 0,
            }
        )
    return out


def capital_cost_usd(spread_pct: float, years: float) -> float:
    """Coste neto de capital: oportunidad sobre 25.000 spot menos yield del
    colateral perp de 25.000 (IM 2.500 + buffer 22.500, contado una sola vez)."""
    return N * (spread_pct / 100.0) * years


def full_window_figures(spot: list[dict], perp: list[dict], funding: list[dict]) -> dict:
    S0, P0 = spot[0]["open"], perp[0]["open"]
    q_p = N / P0
    funding_cum = 0.0
    by_year: dict[int, float] = {}
    for s_row, p_row, f_row in zip(spot, perp, funding):
        increment = f_row["rate"] * q_p * p_row["open"]
        funding_cum += increment
        by_year[int(s_row["iso"][:4])] = by_year.get(int(s_row["iso"][:4]), 0.0) + increment
    basis_res = N * ((spot[-1]["open"] / S0 - 1) - (perp[-1]["open"] / P0 - 1))
    years = years_between(spot[0]["ms"], spot[-1]["ms"])
    return {
        "funding_usd": funding_cum,
        "basis_res_usd": basis_res,
        "net_usd": funding_cum + basis_res - COST_1X,
        "carry_only_net_usd": funding_cum - COST_1X,
        "years": years,
        "funding_by_year": by_year,
        "r_T": perp[-1]["open"] / P0,
        "s_T": spot[-1]["open"] / S0,
        "f_T": funding_cum / N,
        "b_T": (spot[-1]["open"] / S0) - (perp[-1]["open"] / P0),
    }


def capital_block(
    executed: dict, full: dict, years_exec: float
) -> dict:
    scenarios = []
    for r_op, r_y, label in CAP_SCENARIOS:
        spread = r_op - r_y
        k_exec = capital_cost_usd(spread, years_exec)
        k_full = capital_cost_usd(spread, full["years"])
        net_exec = executed["net"] - k_exec
        net_full = full["net_usd"] - k_full
        carry_exec = executed["funding_cum"] - COST_1X - k_exec
        carry_full = full["carry_only_net_usd"] - k_full
        scenarios.append(
            {
                "label": label,
                "r_op_pct": r_op,
                "r_y_pct": r_y,
                "spread_pct": spread,
                "capital_cost_as_executed_usd": k_exec,
                "net_as_executed_usd": net_exec,
                "return_as_executed_pct": net_exec / CAPITAL * 100.0,
                "return_as_executed_on_initial_equity_pct": net_exec
                / (CAPITAL - COST_1X)
                * 100.0,
                "carry_only_as_executed_usd": carry_exec,
                "c5_as_executed": carry_exec > 0,
                "capital_cost_full_window_usd": k_full,
                "net_full_window_survival_usd": net_full,
                "return_full_window_pct": net_full / CAPITAL * 100.0,
                "return_full_window_on_initial_equity_pct": net_full
                / (CAPITAL - COST_1X)
                * 100.0,
                "carry_only_full_window_usd": carry_full,
                "c5_full_window": carry_full > 0,
                "c8_as_executed_2x": net_exec - (COST_2X - COST_1X) > 0,
            }
        )
    scenarios.sort(key=lambda item: (item["spread_pct"], item["r_op_pct"]))
    breakeven_exec = (
        executed["funding_cum"] - COST_1X
    ) / (N * years_exec) * 100.0
    breakeven_full = full["carry_only_net_usd"] / (N * full["years"]) * 100.0
    return {
        "definition": {
            "capital_gross_usd": CAPITAL,
            "initial_equity_usd": CAPITAL - COST_1X,
            "spot_leg_capital_usd": N,
            "perp_wallet_usd": N,
            "initial_margin_usd": IM_RATE * N,
            "margin_buffer_usd": (1 - IM_RATE) * N,
            "opportunity_base_usd": N,
            "yield_base_usd": N,
            "formula": "coste_neto = 25.000 * (r_op - r_y) * anios",
            "year_basis": "365,25 dias",
            "no_double_count": "el buffer (22.500) forma parte del colateral de 25.000 y se cuenta una sola vez en el yield; no se suma otra vez a la base de oportunidad",
            "im_yield_sensitivity": "si el IM de 2.500 no devenga yield, el coste sube 2.500*r_y (75 USD/ano al 3 %); no cambia el signo",
            "elapsed_years_as_executed": years_exec,
            "elapsed_years_full_window": full["years"],
        },
        "scenarios": scenarios,
        "breakeven_spread_as_executed_pct": breakeven_exec,
        "breakeven_spread_full_window_pct": breakeven_full,
        "alternative_reading": {
            "rule": "oportunidad sobre los 50.000 y yield solo sobre el buffer de 22.500",
            "annual_cost_usd_base": CAPITAL * (CAP_BASE["r_op_pct"] / 100.0)
            - (1 - IM_RATE) * N * (CAP_BASE["r_y_pct"] / 100.0),
            "formula": "50.000 * r_op - 22.500 * r_y",
            "note": "lectura conservadora alternativa; no es la primaria",
        },
        "base": CAP_BASE,
        "stress": CAP_STRESS,
    }


def drawdown_with_accrual(rows: list[dict], spread_pct: float, start_ms: int) -> dict:
    peak = None
    worst = 0.0
    worst_mark = None
    for row in rows:
        accrual = capital_cost_usd(spread_pct, years_between(start_ms, row["ms"]))
        equity = row["equity"] - accrual
        if peak is None:
            peak = equity
        peak = max(peak, equity)
        if peak - equity > worst:
            worst = peak - equity
            worst_mark = row["iso"]
    return {"dd_usd": worst, "dd_mark_utc": worst_mark, "spread_pct": spread_pct}


def gate_impact_c3_c8(
    spot: list[dict],
    perp: list[dict],
    funding: list[dict],
    executed: dict,
    full: dict,
    capital: dict,
    base_dd: dict,
    legacy_metrics: dict,
) -> dict:
    base = next(item for item in capital["scenarios"] if item["spread_pct"] == 1.0)
    stress = next(item for item in capital["scenarios"] if item["spread_pct"] == 5.0)
    spacing_ok = all(
        spot[i]["ms"] - spot[i - 1]["ms"] == SLOT_MS for i in range(1, len(spot))
    )
    max_abs_rate = max(abs(row["rate"]) for row in funding)
    dd_old_limit = 0.03 * N
    dd_base = drawdown_with_accrual(
        executed["rows"], base["spread_pct"], spot[0]["ms"]
    )
    years_full = sorted(full["funding_by_year"])
    basis_last = 0.0
    yearly_full = []
    # Atribucion anual del contrafactual de supervivencia (sin liquidacion).
    by_year_last: dict[int, dict] = {}
    for row in executed["rows"]:
        by_year_last[int(row["iso"][:4])] = row
    # Para 2025-2026 se usan las series completas.
    full_rows_cache: dict[int, dict] = {}
    S0, P0 = spot[0]["open"], perp[0]["open"]
    q_p = N / P0
    for s_row, p_row, f_row in zip(spot, perp, funding):
        year = int(s_row["iso"][:4])
        full_rows_cache[year] = {
            "iso": s_row["iso"],
            "S": s_row["open"],
            "P": p_row["open"],
            "funding": full["funding_by_year"].get(year, 0.0),
        }
    previous_basis = 0.0
    for year in years_full:
        row = full_rows_cache[year]
        basis_res = N * ((row["S"] / S0 - 1) - (row["P"] / P0 - 1))
        delta = basis_res - previous_basis
        previous_basis = basis_res
        costs = 0.0
        if year == years_full[0]:
            costs += SPOT_COST
        if year == years_full[-1]:
            costs += PERP_COST
        days = years_between(
            parse_iso(f"{year}-01-01T00:00:00Z"),
            min(parse_iso(f"{year + 1}-01-01T00:00:00Z"), spot[-1]["ms"]),
        )
        k = capital_cost_usd(base["spread_pct"], days)
        net = full["funding_by_year"].get(year, 0.0) + delta - costs - k
        yearly_full.append(
            {
                "year": year,
                "funding_usd": full["funding_by_year"].get(year, 0.0),
                "basis_delta_usd": delta,
                "costs_usd": costs,
                "capital_cost_usd": k,
                "net_usd": net,
                "positive": net > 0,
            }
        )
    return {
        "C3_spacing": {
            "pass": spacing_ok,
            "detail": "5.385 marcas a 28.800.000 ms exactos",
            "capital_cost_sensitive": False,
        },
        "C4_rate_sanity": {
            "pass": max_abs_rate <= 0.02 and all(row["interval"] == 8 for row in funding),
            "max_abs_rate": max_abs_rate,
            "detail": "|rate| <= 0,02 por 8 h; intervalo 8 h",
            "capital_cost_sensitive": False,
        },
        "C5_net_positive": {
            "pass_base": base["c5_as_executed"],
            "pass_stress": stress["c5_as_executed"],
            "base_net_usd": base["carry_only_as_executed_usd"],
            "stress_net_usd": stress["carry_only_as_executed_usd"],
            "full_window_base_usd": base["carry_only_full_window_usd"],
            "full_window_stress_usd": stress["carry_only_full_window_usd"],
            "c5_go_reference_usd": F_GO_GROSS - COST_1X - base["capital_cost_as_executed_usd"],
            "base": "F_corr - 75 - coste_capital sobre 50.000 (49.925 en t0)",
            "detail": "C5 se recalcula sobre la base de capital y costes de AMEND-01",
            "capital_cost_sensitive": True,
        },
        "C6_drawdown": {
            "old_rule_limit_usd": dd_old_limit,
            "legacy_funding_curve_dd_usd": legacy_metrics["max_drawdown_usd"],
            "legacy_funding_curve_dd_pct": legacy_metrics["max_drawdown_pct"],
            "equity_dd_with_accrual_usd": base_dd["dd_usd"],
            "old_rule_dd_usd": base_dd["dd_usd"],
            "old_rule_pass": base_dd["dd_usd"] <= dd_old_limit,
            "path_labels": {
                "legacy": "curva de funding de notional fijo (OOS de funding)",
                "amended": "DD de equity AMEND-01 con devengo de coste de capital",
            },
            "dd_mark_utc": base_dd["dd_mark_utc"],
            "amended_E3_limit_usd": 0.10 * CAPITAL,
            "amended_E3_pass": False,
            "amended_E3_reason": "liquidacion en la trayectoria base",
            "capital_cost_sensitive": True,
        },
        "C7_yearly_stability": {
            "as_executed_years": len({int(row["iso"][:4]) for row in executed["rows"]}),
            "as_executed_positive": sum(
                1 for item in yearly_attribution(executed["rows"], executed["liquidation"]) if item["positive"]
            ),
            "as_executed_evaluable": len({int(row["iso"][:4]) for row in executed["rows"]}) == 5,
            "full_window_years": len(yearly_full),
            "full_window_positive": sum(1 for item in yearly_full if item["positive"]),
            "full_window_pass": sum(1 for item in yearly_full if item["positive"]) >= 3,
            "full_window_detail": yearly_full,
            "detail": "3 de 5 anos; sobre la trayectoria truncada solo existen 3 anos y la regla no es evaluable",
            "capital_cost_sensitive": True,
        },
        "C8_cost_stress": {
            "pass_base": base["c8_as_executed_2x"],
            "pass_stress": stress["c8_as_executed_2x"],
            "net_2x_base_usd": base["net_as_executed_usd"] - (COST_2X - COST_1X),
            "net_2x_stress_usd": stress["net_as_executed_usd"] - (COST_2X - COST_1X),
            "detail": "neto con coste 2x (150 USD) y coste de capital",
            "capital_cost_sensitive": True,
        },
    }


def intrabar_block(
    spot: list[dict],
    perp: list[dict],
    funding: list[dict],
    base_replay: dict,
) -> dict:
    no_fee = replay(spot, perp, funding, intrabar=True, liquidation_fee=0.0)
    with_fee = replay(spot, perp, funding, intrabar=True, liquidation_fee=0.005)
    S0, P0 = spot[0]["open"], perp[0]["open"]
    q_s = N / S0

    def event(rep: dict, label: str) -> dict:
        liq = rep["liquidation"]
        if not liq:
            return {"label": label, "liquidation": None, "net_usd": rep["net"]}
        spot_stress = []
        for bps in (0, 5, 10, 25):
            net = rep["net"] - q_s * liq["spot_at_mark"] * bps / 10_000
            spot_stress.append({"spot_slippage_bps": bps, "net_usd": net})
        alt_net = q_s * liq.get("spot_if_beta1", liq["spot_at_mark"]) - SPOT_COST - CAPITAL
        return {
            "label": label,
            "liquidation": liq,
            "net_usd": rep["net"],
            "net_if_spot_beta1_usd": alt_net,
            "min_x_intrabar_pct": rep["min_x_intrabar_pct"],
            "min_x_intrabar_mark": rep["min_x_intrabar_mark"],
            "spot_slippage": spot_stress,
            "marks_survived": liq["marks_survived"],
            "funding_to_liquidation_usd": liq["funding_cum_usd"],
            "wallet_writeoff_usd": liq["wallet_at_liquidation"],
            "perp_move_pct": (liq["perp_liquidation_price"] / P0 - 1) * 100,
            "mark_move_pct": (liq["perp_high"] / P0 - 1) * 100,
        }

    # Escenarios historicos sobre la trayectoria viva (mark-based hasta el evento).
    windows = [
        ("2021-05", "2021-05-01T00:00:00Z", "2021-06-01T00:00:00Z", "fuera de la ventana oficial; no se importa 2021"),
        ("LUNA", "2022-05-09T00:00:00Z", "2022-05-14T00:00:00Z", "colapso UST/LUNA"),
        ("FTX", "2022-11-06T00:00:00Z", "2022-11-15T00:00:00Z", "colapso FTX"),
        ("agosto_2024", "2024-08-04T00:00:00Z", "2024-08-06T00:00:00Z", "unwind del carry JPY"),
        ("blowoff_2024", "2024-11-20T00:00:00Z", "2024-12-17T00:00:00Z", "tramo final hasta la liquidacion"),
    ]
    marks = {row["ms"]: row for row in no_fee["rows"]}
    scenarios = []
    for name, start, end, note in windows:
        start_ms, end_ms = parse_iso(start), parse_iso(end)
        if start_ms < spot[0]["ms"] or start_ms > spot[-1]["ms"]:
            scenarios.append(
                {
                    "name": name,
                    "applicable": False,
                    "reason": note,
                    "window": [start, end],
                }
            )
            continue
        indices = [i for i, row in enumerate(spot) if start_ms <= row["ms"] < end_ms]
        live = [i for i in indices if spot[i]["ms"] in marks]
        if not live:
            scenarios.append(
                {"name": name, "applicable": True, "reason": "sin marcas vivas (post-liquidacion)", "window": [start, end]}
            )
            continue
        first, last = live[0], live[-1]
        base_row = marks[spot[first]["ms"]]
        max_high = max(perp[i]["high"] / P0 for i in live)
        min_low = min(perp[i]["low"] / P0 for i in live)
        max_bar = max(perp[i]["high"] / perp[i]["open"] - 1 for i in live)
        min_bar = min(perp[i]["low"] / perp[i]["open"] - 1 for i in live)
        r_star_min = min(
            (1.9985 + marks[spot[i]["ms"]]["funding"] / N) / (1.0 + MM_RATE)
            for i in live
        )
        breached = [
            spot[i]["iso"]
            for i in live
            if perp[i]["high"] / P0 >= (1.9985 + marks[spot[i]["ms"]]["funding"] / N) / (1.0 + MM_RATE)
        ]
        scenarios.append(
            {
                "name": name,
                "applicable": True,
                "note": note,
                "window": [spot[first]["iso"], spot[last]["iso"]],
                "bars": len(live),
                "wallet_at_start_usd": base_row["wallet"],
                "funding_at_start_usd": base_row["funding"],
                "r_max_high": max_high,
                "r_min_low": min_low,
                "max_bar_high_pct": max_bar * 100,
                "min_bar_low_pct": min_bar * 100,
                "r_star_min": r_star_min,
                "intrabar_breach": bool(breached),
                "first_breach_utc": breached[0] if breached else None,
            }
        )

    # Cross-margin estilo portfolio (spot como colateral), fuera del pre-registro.
    # Se recorre la ventana completa con el wallet de supervivencia (sin liquidar)
    # para comparar r_t con el umbral cross en cada marca.
    q_s_cross, q_p_cross = N / S0, N / P0
    wallet_cross = N - PERP_COST
    funding_cross = 0.0
    cross_all = []
    for s_row, p_row, f_row in zip(spot, perp, funding):
        funding_cross += f_row["rate"] * q_p_cross * p_row["open"]
        wallet_cross = (
            N - PERP_COST + q_p_cross * (P0 - p_row["open"]) + funding_cross
        )
        s_t = s_row["open"] / S0
        r_t = p_row["open"] / P0
        r_cross = (s_t + wallet_cross / N + r_t) / (1.0 + MM_RATE)
        cross_all.append(
            {
                "mark_utc": s_row["iso"],
                "r_mark": r_t,
                "r_cross_liquidation": r_cross,
                "safety_pct": (r_cross - r_t) / r_t * 100.0,
                "survives": r_t < r_cross,
                "wallet_usd": wallet_cross,
            }
        )
    breaches = [item for item in cross_all if not item["survives"]]
    cross_rows = cross_all[:: max(1, len(cross_all) // 12)]
    return {
        "model": {
            "maintenance_margin_pct": MM_RATE,
            "liquidation_rule": "MM_t >= W_t en la marca; intrabar si high_t >= P*_t",
            "liquidation_price_formula": "P*_t = P0 * (1,9985 + f_t) / (1 + mm + fee_liq)",
            "liquidation_fee_scenarios": [0.0, 0.005],
            "fee_note": "0,5 % de comision de liquidacion como supuesto conservador; el remanente hasta MM se consume y el deficit no se carga (convencion del pre-registro)",
            "order_per_mark": "mark-to-market -> funding -> wallet -> MM -> marca -> shock intrabar",
            "isolated": True,
            "cross_margin": "no modelado para el veredicto; se reporta la sensibilidad",
            "spot_as_collateral": "no admitido en Binance USD-M aislado; solo Portfolio Margin",
        },
        "mark_based": {
            "liquidation": base_replay["liquidation"],
            "net_usd": base_replay["net"],
            "min_x_pct": base_replay["min_x_pct"],
            "min_x_mark": base_replay["min_x_mark"],
        },
        "intrabar_no_fee": event(no_fee, "sin comision de liquidacion"),
        "intrabar_with_fee": event(with_fee, "comision 0,5 %"),
        "intrabar_series_rows": len(no_fee["rows"]),
        "min_x_intrabar_pct": no_fee["min_x_intrabar_pct"],
        "min_x_intrabar_mark": no_fee["min_x_intrabar_mark"],
        "min_x_intrabar_with_fee_pct": with_fee["min_x_intrabar_pct"],
        "min_x_intrabar_with_fee_mark": with_fee["min_x_intrabar_mark"],
        "fee_net_invariance": {
            "net_no_fee_usd": no_fee["net"],
            "net_with_fee_usd": with_fee["net"],
            "same_net": abs(no_fee["net"] - with_fee["net"]) < 1e-9,
            "reason": "el wallet positivo se agota integro; la comision solo adelanta P* (102.321,80 vs 102.830,87)",
        },
        "historical": scenarios,
        "cross_margin_sensitivity": {
            "samples": cross_rows,
            "marks_evaluated": len(cross_all),
            "r_cross_min": min(row["r_cross_liquidation"] for row in cross_all),
            "min_safety_pct": min(row["safety_pct"] for row in cross_all),
            "all_survive": not breaches,
            "breaches": len(breaches),
            "first_breach_utc": breaches[0]["mark_utc"] if breaches else None,
            "note": "cross estilo portfolio con el spot como colateral (no disponible en USD-M aislado): recorre la ventana completa con el wallet de supervivencia; no forma parte del pre-registro y no rescata el veredicto",
        },
        "spot_leg_stress": {
            "rule": "la pata spot no tiene margin call; al liquidar la pata perp queda una exposicion larga desnuda que el pre-registro no computa",
            "extra_slippage_bps": [0, 5, 10, 25],
            "note": "el coste de salida de 37,50 USD ya esta provisionado; el slippage extra se resta del neto",
        },
    }


def gap_rule_block(spot: list[dict], perp: list[dict], funding: list[dict]) -> dict:
    """2c: regla causal de huecos, verificada sobre el dato base y con huecos inyectados."""
    marks = [row["ms"] for row in spot]
    gaps = [
        {"from": spot[i - 1]["iso"], "to": spot[i]["iso"], "delta_ms": spot[i]["ms"] - spot[i - 1]["ms"]}
        for i in range(1, len(spot))
        if spot[i]["ms"] - spot[i - 1]["ms"] != SLOT_MS
    ]

    def first_valid_after(available: list[int], target: int) -> int | None:
        index = bisect.bisect_right(available, target)
        return available[index] if index < len(available) else None

    def last_valid_at_or_before(available: list[int], target: int) -> int | None:
        index = bisect.bisect_right(available, target) - 1
        return available[index] if index >= 0 else None

    tests = []
    removed_mark = parse_iso("2023-06-15T08:00:00Z")
    available = [ms for ms in marks if ms != removed_mark]
    nxt = first_valid_after(available, removed_mark)
    last = last_valid_at_or_before(available, removed_mark)
    spot_by_ms = {row["ms"]: row for row in spot}
    perp_by_ms = {row["ms"]: row for row in perp}
    funding_by_ms = {row["ms"]: row for row in funding}

    def execute_with_gaps(target_ms: int, exit_ms: int, notional: float = N) -> dict:
        """Ejecutor de prueba: sin accion en la barra ausente, marca al ultimo
        valido y fill en la primera barra valida siguiente con precio real."""
        available_local = [ms for ms in marks if ms != target_ms]
        fill = first_valid_after(available_local, target_ms)
        mark = last_valid_at_or_before(available_local, target_ms)
        if fill is None or mark is None:
            return {"executed": False}
        s_fill = spot_by_ms[fill]["open"]
        p_fill = perp_by_ms[fill]["open"]
        s_exit = spot_by_ms[exit_ms]["open"]
        p_exit = perp_by_ms[exit_ms]["open"]
        q_s = notional / s_fill
        q_p = notional / p_fill
        gross = q_s * (s_exit - s_fill) + q_p * (p_fill - p_exit)
        cost = notional * 0.0030
        net = gross - cost
        return {
            "executed": True,
            "fill_ms": fill,
            "fill_utc": iso(fill),
            "fill_spot": s_fill,
            "fill_perp": p_fill,
            "exit_utc": iso(exit_ms),
            "marked_utc": iso(mark),
            "marked_spot": spot_by_ms[mark]["open"],
            "notional_usd": notional,
            "gross_usd": gross,
            "cost_usd": cost,
            "net_usd": net,
            "net_matches": abs(net - (gross - cost)) < 1e-9,
            "interpolated": False,
        }

    probe = (
        execute_with_gaps(removed_mark, nxt + SLOT_MS) if nxt is not None else None
    )
    mark_price = spot_by_ms[last]["open"] if last is not None else None
    fill_spot = spot_by_ms[nxt]["open"] if nxt else None
    fill_perp = perp_by_ms[nxt]["open"] if nxt else None
    interpolated_spot = (
        (spot_by_ms[last]["open"] + spot_by_ms[nxt]["open"]) / 2
        if last is not None and nxt is not None
        else None
    )
    tests.append(
        {
            "test": "hueco_consistente_en_entrada",
            "removed_mark_utc": iso(removed_mark),
            "action_at_missing_bar": "ninguna",
            "fill_ms": iso(nxt) if nxt else None,
            "fill_spot_price": fill_spot,
            "fill_perp_price": fill_perp,
            "fill_price_equals_real_open": fill_spot == spot_by_ms[nxt]["open"]
            and fill_perp == perp_by_ms[nxt]["open"]
            if nxt
            else False,
            "marked_price_at_gap": mark_price,
            "marked_price_source": "ultimo open valido (spot)",
            "marked_is_last_valid": last is not None
            and mark_price == spot_by_ms[last]["open"],
            "interpolated": False,
            "interpolated_price_would_be": interpolated_spot,
            "fill_differs_from_interpolation": fill_spot != interpolated_spot
            if fill_spot is not None and interpolated_spot is not None
            else False,
            "funding_mark_present": funding_by_ms.get(removed_mark) is not None,
            "costs_applied_once_usd": COST_1X,
            "probe_execution": probe,
            "pass": bool(
                nxt == parse_iso("2023-06-15T16:00:00Z")
                and fill_spot == spot_by_ms[nxt]["open"]
                and fill_perp == perp_by_ms[nxt]["open"]
                and mark_price == spot_by_ms[last]["open"]
                and fill_spot != interpolated_spot
                and funding_by_ms.get(removed_mark) is not None
                and probe is not None
                and probe.get("net_matches") is True
                and probe.get("cost_usd") == COST_1X
            ),
        }
    )
    exit_target = marks[-1]
    available_exit = [ms for ms in marks if ms != exit_target]
    nxt_exit = first_valid_after(available_exit, exit_target)
    tests.append(
        {
            "test": "hueco_en_salida_sin_barra_siguiente",
            "removed_mark_utc": iso(exit_target),
            "action_at_missing_bar": "ninguna",
            "fill_ms": iso(nxt_exit) if nxt_exit else None,
            "rule": "sin barra valida siguiente no se ejecuta; la posicion queda abierta y se marca al ultimo precio valido",
            "interpolated": False,
            "pass": nxt_exit is None,
        }
    )
    # Hueco inconsistente: spot sin la marca pero perp/funding con ella -> A3.
    inconsistent_abort = True
    try:
        validate_alignment([row for row in spot if row["ms"] != removed_mark], perp, funding)
        inconsistent_abort = False
    except Abort as exc:
        inconsistent = {"code": exc.code, "message": exc.message}
    else:
        inconsistent = {}
    tests.append(
        {
            "test": "hueco_inconsistente_spot_solo",
            "expected": "ABORT A3 (desalineacion)",
            "aborted": inconsistent_abort,
            "abort": inconsistent,
            "pass": inconsistent_abort,
        }
    )
    return {
        "base_data_gaps": gaps,
        "base_data_gap_count": len(gaps),
        "base_data_rule_applied": "sin efecto: 5.385/5.385 marcas presentes en las tres series",
        "rule": {
            "missing_bar": "no se entra ni se sale en la barra ausente",
            "marking": "se marca al ultimo precio valido observado",
            "execution": "se ejecuta en la primera barra valida siguiente con su precio real y los costes",
            "interpolation": "prohibida",
        },
        "tests": tests,
        "status": "PASS" if all(test["pass"] for test in tests) else "FAIL",
    }


def decision_probe(
    marks: list[int],
    funding_cum: list[float],
    distance: list[float],
) -> list[dict]:
    """Senal causal de prueba: en t solo usa datos estrictamente anteriores a t."""
    out = []
    for index, ms in enumerate(marks):
        if index == 0:
            out.append({"ms": ms, "funding_prev": None, "distance_prev": None, "signal": "NO_ACTION"})
            continue
        funding_prev = funding_cum[index - 1]
        distance_prev = distance[index - 1]
        if distance_prev <= 5.0:
            signal = "EXIT"
        elif funding_prev > COST_1X:
            signal = "ENTER"
        else:
            signal = "HOLD"
        out.append(
            {
                "ms": ms,
                "funding_prev": funding_prev,
                "distance_prev": distance_prev,
                "signal": signal,
            }
        )
    return out


def redteam_block(spot: list[dict], perp: list[dict], funding: list[dict], base: dict) -> dict:
    tests = []
    marks = [row["ms"] for row in spot]
    funding_cum = [row["funding"] for row in base["rows"]]
    distance = [row["x"] for row in base["rows"]]
    signals = decision_probe(marks[: len(base["rows"])], funding_cum, distance)

    # T1: allow_exact_matches=False (implementacion bisect vs pandas merge_asof).
    exact_ok = True
    pandas_ok = True
    try:
        import pandas as pd

        left = pd.DataFrame({"ms": marks[:2000]})
        right = pd.DataFrame(
            {"ms": [row["ms"] for row in funding], "rate": [row["rate"] for row in funding]}
        ).sort_values("ms")
        merged = pd.merge_asof(
            left.sort_values("ms"),
            right,
            on="ms",
            direction="backward",
            allow_exact_matches=False,
        )
        for index in range(2000):
            expected_index = bisect.bisect_left([row["ms"] for row in funding], marks[index]) - 1
            expected = funding[expected_index]["rate"] if expected_index >= 0 else None
            actual = merged.iloc[index]["rate"]
            if expected is None:
                pandas_ok &= bool(pd.isna(actual))
            else:
                pandas_ok &= bool(abs(float(actual) - expected) < 1e-18)
    except Exception as exc:  # noqa: BLE001
        pandas_ok = False
        tests.append({"test": "T1_pandas_merge_asof", "pass": False, "error": str(exc)})
    tests.append(
        {
            "test": "T1_allow_exact_matches_false",
            "detail": "en t se usa el ultimo funding estrictamente anterior; el evento exacto en t no entra en la decision de t",
            "bisect_equivalent_pandas": pandas_ok,
            "pass": pandas_ok,
        }
    )

    # T2: mutacion de futuro. Se compara el prefijo completo campo a campo.
    cut_indices = [0, 50, 200, 500, 1000, 1500, 2000, 2500, 3000]
    if base["liquidation"]:
        cut_indices.append(base["liquidation"]["marks_survived"] - 1)
    cut_indices = sorted({index for index in cut_indices if 0 <= index < len(base["rows"])})
    fields = [
        "wallet",
        "mm",
        "equity",
        "funding",
        "basis_res",
        "x",
        "flag",
        "rate",
        "inc",
        "S",
        "P",
    ]
    mutation_results = []
    for cut in cut_indices:
        variants = {}
        # precios x3 despues del corte
        spot_m = [dict(row) for row in spot]
        perp_m = [dict(row) for row in perp]
        for index in range(cut + 1, len(spot_m)):
            for key in ("open", "high", "low", "close"):
                spot_m[index][key] *= 3.0
                perp_m[index][key] *= 2.0
        variants["precios_x3_x2"] = (spot_m, perp_m, funding)
        # funding x-5 despues del corte
        funding_m = [dict(row) for row in funding]
        for index in range(cut + 1, len(funding_m)):
            funding_m[index]["rate"] *= -5.0
        variants["funding_x_-5"] = (spot, perp, funding_m)
        # ambos
        funding_m2 = [dict(row) for row in funding]
        for index in range(cut + 1, len(funding_m2)):
            funding_m2[index]["rate"] = 0.05
        variants["precios_y_funding"] = (spot_m, perp_m, funding_m2)
        for name, (s_m, p_m, f_m) in variants.items():
            mutated = replay(s_m, p_m, f_m, intrabar=False)
            mismatches = []
            if len(mutated["rows"]) < cut + 1:
                mismatches.append(
                    {
                        "index": cut,
                        "field": "prefix_length",
                        "mutated": len(mutated["rows"]),
                        "base": len(base["rows"]),
                    }
                )
            for index in range(min(cut + 1, len(mutated["rows"]), len(base["rows"]))):
                for field in fields:
                    a = mutated["rows"][index][field]
                    b = base["rows"][index][field]
                    if a != b:
                        mismatches.append(
                            {"index": index, "field": field, "mutated": a, "base": b}
                        )
            mutation_results.append(
                {
                    "cut_index": cut,
                    "cut_utc": iso(marks[cut]),
                    "mutation": name,
                    "compared_rows": min(cut + 1, len(mutated["rows"])),
                    "mismatches": len(mismatches),
                    "examples": mismatches[:3],
                    "pass": not mismatches,
                }
            )
    tests.append(
        {
            "test": "T2_mutacion_de_futuro",
            "detail": "mutar precios y funding posteriores a t no altera ninguna fila <= t",
            "cuts": len(cut_indices),
            "variants_per_cut": 3,
            "comparisons": len(mutation_results),
            "mismatches": sum(item["mismatches"] for item in mutation_results),
            "note": "el motor es un bucle hacia delante; T2 es una prueba de regresion de prefijo. La causalidad de la decision la cubren T1/T3/T4/T5.",
            "pass": all(item["pass"] for item in mutation_results),
            "cases": mutation_results,
        }
    )

    # T3: exact-match exclusion con shock dirigido.
    target = next(
        (
            index
            for index, signal in enumerate(signals)
            if signal["signal"] == "ENTER"
        ),
        None,
    )
    if target is None or target + 1 >= len(signals):
        tests.append({"test": "T3_shock_en_t", "pass": False, "error": "sin marca ENTER"})
    else:
        shocked_funding = [dict(row) for row in funding]
        shocked_funding[target]["rate"] -= 10.0
        # recalcular solo el probe (no el motor) con el funding de t alterado
        cum = []
        running = 0.0
        q_p = base["q_p"]
        for s_row, p_row, f_row in zip(spot, perp, shocked_funding):
            running += f_row["rate"] * q_p * p_row["open"]
            cum.append(running)
        shocked_signals = decision_probe(marks[: len(base["rows"])], cum, distance)
        before_ok = signals[target]["signal"] == shocked_signals[target]["signal"]
        after_changed = signals[target + 1]["signal"] != shocked_signals[target + 1]["signal"]
        tests.append(
            {
                "test": "T3_shock_en_t",
                "target_utc": iso(marks[target]),
                "signal_at_t": signals[target]["signal"],
                "signal_at_t_after_shock": shocked_signals[target]["signal"],
                "unchanged_at_t": before_ok,
                "changed_at_t_plus_1": after_changed,
                "signal_at_t_plus_1": signals[target + 1]["signal"],
                "signal_at_t_plus_1_after_shock": shocked_signals[target + 1]["signal"],
                "pass": bool(before_ok and after_changed),
            }
        )

    # T4: protocolo de entrada en rejilla 1h sintetica.
    hourly = []
    start = parse_iso("2024-01-01T00:00:00Z")
    for hour in range(24):
        ms = start + hour * 3_600_000
        hourly.append({"ms": ms, "iso": iso(ms), "open": 100.0 + hour, "high": 0.0, "low": 0.0, "close": 0.0})
    decision_ms = parse_iso("2024-01-01T08:00:00Z")
    fill_ms = next((row["ms"] for row in hourly if row["ms"] > decision_ms), None)
    first_funding_ms = decision_ms + SLOT_MS
    rate_decision, rate_next, q_test, price_test = 0.0005, 0.0002, 1.0, 100.0
    first_credit = rate_next * q_test * price_test
    wrong_credit = rate_decision * q_test * price_test
    entry_1h_ok = (
        fill_ms == parse_iso("2024-01-01T09:00:00Z")
        and first_funding_ms == parse_iso("2024-01-01T16:00:00Z")
        and abs(first_credit - wrong_credit) > 1e-12
    )
    tests.append(
        {
            "test": "T4_entrada_1h",
            "detail": "decision en t (funding realizado) -> entrada en la apertura de la vela 1h siguiente -> primer cobro en t+8h",
            "decision_utc": iso(decision_ms),
            "fill_utc": iso(fill_ms) if fill_ms else None,
            "first_funding_utc": iso(first_funding_ms),
            "synthetic_rates": {"at_decision": rate_decision, "at_t_plus_8h": rate_next},
            "first_credit_usd": first_credit,
            "wrong_credit_if_decision_mark_usd": wrong_credit,
            "funding_at_decision_not_credited": abs(first_credit - wrong_credit) > 1e-12,
            "pass": entry_1h_ok,
        }
    )

    # T5: protocolo sobre la rejilla 8h real.
    # Se elige una marca en la que el funding de la decision y el de la entrada
    # difieren, para probar que se cobra el de t+8h y no el de t.
    idx = next(
        index
        for index in range(1, min(len(base["rows"]) - 2, len(funding) - 2))
        if funding[index]["rate"] != funding[index + 1]["rate"]
        and funding[index]["rate"] != 0.0
    )
    decision_8h = marks[idx]
    next_open = marks[idx + 1]
    rate_next = funding[idx + 1]["rate"]
    expected_first = rate_next * base["q_p"] * perp[idx + 1]["open"]
    wrong_first = funding[idx]["rate"] * base["q_p"] * perp[idx + 1]["open"]
    actual_first = base["rows"][idx + 1]["inc"]
    tests.append(
        {
            "test": "T5_entrada_8h_real",
            "decision_utc": iso(decision_8h),
            "fill_utc": iso(next_open),
            "fill_price": perp[idx + 1]["open"],
            "first_funding_rate": rate_next,
            "rate_at_decision": funding[idx]["rate"],
            "first_funding_usd": expected_first,
            "would_be_if_decision_mark_credited_usd": wrong_first,
            "inc_at_entry_mark_usd": actual_first,
            "first_funding_matches_engine": abs(actual_first - expected_first) < 1e-12,
            "funding_at_decision_credited": abs(actual_first - wrong_first) < 1e-12,
            "pass": bool(
                next_open == decision_8h + SLOT_MS
                and abs(actual_first - expected_first) < 1e-12
                and abs(actual_first - wrong_first) > 1e-12
            ),
        }
    )

    # T6: fronteras 00/08/16.
    boundaries = {"00:00": 0, "08:00": 0, "16:00": 0}
    off = []
    for ms in marks:
        stamp = iso(ms)
        key = stamp[11:16]
        if key in boundaries:
            boundaries[key] += 1
        else:
            off.append(stamp)
    tests.append(
        {
            "test": "T6_fronteras_utc",
            "counts": boundaries,
            "off_boundary": off[:5],
            "pass": not off and sum(boundaries.values()) == EXPECTED_MARKS,
        }
    )

    # T7-T9: marks duplicados, intervalo != 8h y ausentes.
    duplicated = [dict(row) for row in spot]
    duplicated_perp = [dict(row) for row in perp]
    duplicated_funding = [dict(row) for row in funding]
    for series in (duplicated, duplicated_perp, duplicated_funding):
        series[200] = dict(series[100])  # misma marca repetida, conteo intacto
    dup_abort = None
    try:
        validate_alignment(duplicated, duplicated_perp, duplicated_funding)
    except Abort as exc:
        dup_abort = {"code": exc.code, "message": exc.message}
    tests.append(
        {
            "test": "T7_mark_duplicado_intervalo",
            "detail": "la misma marca se repite en las tres series; A3 aborta por espaciado antes de cualquier uso (el guard de duplicados es posterior)",
            "aborted": dup_abort is not None,
            "abort": dup_abort,
            "pass": dup_abort is not None and dup_abort["code"] == "A3",
        }
    )
    shifted = [dict(row) for row in spot]
    shifted_perp = [dict(row) for row in perp]
    shifted_funding = [dict(row) for row in funding]
    for series in (shifted, shifted_perp, shifted_funding):
        series[100]["ms"] = series[100]["ms"] + 3_600_000
        series[100]["iso"] = iso(series[100]["ms"])
    interval_abort = None
    try:
        validate_alignment(shifted, shifted_perp, shifted_funding)
    except Abort as exc:
        interval_abort = {"code": exc.code, "message": exc.message}
    tests.append(
        {
            "test": "T8_intervalo_distinto_8h",
            "aborted": interval_abort is not None,
            "abort": interval_abort,
            "pass": interval_abort is not None and interval_abort["code"] == "A3",
        }
    )
    missing = [row for row in spot if row["ms"] != parse_iso("2023-03-01T08:00:00Z")]
    missing_abort = None
    try:
        validate_alignment(missing, perp, funding)
    except Abort as exc:
        missing_abort = {"code": exc.code, "message": exc.message}
    tests.append(
        {
            "test": "T9_mark_ausente",
            "aborted": missing_abort is not None,
            "abort": missing_abort,
            "pass": missing_abort is not None and missing_abort["code"] == "A3",
        }
    )

    return {
        "status": "PASS" if all(test["pass"] for test in tests) else "FAIL",
        "protocol": {
            "allow_exact_matches": False,
            "entry": "apertura de la vela siguiente al funding realizado",
            "first_credit": "t+8h (la marca de entrada por convencion; se reporta aislada)",
            "boundaries_utc": ["00:00", "08:00", "16:00"],
            "missing_marks": "no se actua; marca al ultimo valido; ejecucion en la primera barra valida siguiente",
            "duplicates": "ABORT A3",
            "interval_not_8h": "ABORT A3",
        },
        "tests": tests,
        "mutation_cases": mutation_results,
    }


def build_scope() -> dict:
    manifest2_path = (
        ROOT
        / "reports"
        / "carry_delta_neutral_20261205"
        / "MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json"
    )
    manifest2 = json.loads(manifest2_path.read_text(encoding="utf-8"))
    scope_artifact = (
        ROOT / "reports" / "carry_scope_20261205" / "SCOPE_OFICIAL_CARRY_20261205.json"
    )
    return {
        "scope_id": "CARRY-DN-59M-20261205",
        "artifact": (
            {
                "path": scope_artifact.relative_to(ROOT).as_posix(),
                "sha256": sha256_path(scope_artifact),
            }
            if scope_artifact.is_file()
            else None
        ),
        "status": "OFFICIAL",
        "official_universe": {
            "months": 59,
            "period": "2022-01 .. 2026-11",
            "events": EXPECTED_MARKS,
            "historical_events_2022_01_2026_10": EXPECTED_MARKS - 90,
            "events_2026_11": 90,
            "window_start": iso(START_MS),
            "window_end": iso(END_MS),
            "interval_hours": 8,
        },
        "canonical_manifest": {
            "path": "reports/carry_delta_neutral_20261205/MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json",
            "manifest_id": manifest2["manifest_id"],
            "files": len(manifest2["files"]),
            "sha256": sha256_path(manifest2_path),
        },
        "execution_manifest": {
            "path": "reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json",
            "files": 5,
            "note": "superconjunto de ejecucion (spot/perp/funding); no amplia el universo",
        },
        "timestamp_policy": {
            "normalization": "calc_time redondeado al slot de 8 h UTC",
            "max_abs_offset_ms": 31,
            "no_imputation": True,
        },
        "excluded": {
            "2021": "fuera del alcance oficial; no se importa ni se reconstruye",
            "external_213_files": "fuera del alcance; no forman parte del universo YEDBot",
        },
    }


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    OUT.mkdir(parents=True, exist_ok=True)

    freeze = json.loads(FREEZE_PATH.read_text(encoding="utf-8"))
    sealed = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))

    # A2: los insumos deben coincidir con el freeze antes de analizar.
    inputs = {
        "spot": (SPOT_PATH, freeze["inputs"]["spot_series"]["sha256"]),
        "perp": (PERP_PATH, freeze["inputs"]["perp_series"]["sha256"]),
        "funding": (FUNDING_PATH, freeze["inputs"]["funding_series"]["sha256"]),
        "manifest": (MANIFEST_PATH, freeze["manifest"]["sha256"]),
    }
    integrity = {}
    for name, (path, expected) in inputs.items():
        actual = sha256_path(path)
        integrity[name] = {"sha256": actual, "expected": expected, "ok": actual == expected}
    if not all(item["ok"] for item in integrity.values()):
        raise Abort("A2", f"hash no coincide con el freeze: {integrity}")

    spot = load_series(SPOT_PATH, "spot")
    perp = load_series(PERP_PATH, "perp")
    funding = load_funding()
    alignment = validate_alignment(spot, perp, funding)

    base = replay(spot, perp, funding)
    if not base["liquidation"]:
        raise Abort("A4", "la trayectoria sellada deberia liquidar")
    if base["liquidation"]["mark_utc"] != sealed["liquidation"]["mark_utc"]:
        raise Abort("A4", "la replay no reproduce la marca de liquidacion sellada")
    if abs(base["funding_cum"] - sealed["funding_on_perp_notional_usd"]) > 0.05:
        raise Abort("A4", "la replay no reproduce el funding sellado")
    if abs(base["net"] - sealed["net_1x_usd"]) > 0.05:
        raise Abort("A4", "la replay no reproduce el neto sellado")
    replay_check = {
        "marks": len(base["rows"]),
        "liquidation_utc": base["liquidation"]["mark_utc"],
        "funding_usd": base["funding_cum"],
        "funding_sealed_usd": sealed["funding_on_perp_notional_usd"],
        "net_usd": base["net"],
        "net_sealed_usd": sealed["net_1x_usd"],
        "dd_usd": base["dd_usd"],
        "dd_sealed_usd": sealed["dd_usd"],
        "pass": True,
    }

    years_exec = years_between(spot[0]["ms"], base["rows"][-1]["ms"])
    full = full_window_figures(spot, perp, funding)
    capital = capital_block(
        {
            "net": base["net"],
            "funding_cum": base["funding_cum"],
        },
        full,
        years_exec,
    )
    base_dd = drawdown_with_accrual(
        base["rows"], CAP_BASE["r_op_pct"] - CAP_BASE["r_y_pct"], spot[0]["ms"]
    )
    funding_oos = json.loads(
        (
            ROOT
            / "reports"
            / "carry_delta_neutral_20261205"
            / "RUN_CARRY_OOS_20261205.json"
        ).read_text(encoding="utf-8")
    )
    gates_c = gate_impact_c3_c8(
        spot, perp, funding, base, full, capital, base_dd, funding_oos["metrics"]
    )
    intrabar = intrabar_block(spot, perp, funding, base)
    gaps = gap_rule_block(spot, perp, funding)
    redteam = redteam_block(spot, perp, funding, base)

    # Gates E1-E8 sobre la trayectoria con liquidacion intrabar (sin comision).
    ib = intrabar["intrabar_no_fee"]
    ib_liq = ib["liquidation"]
    ib_net = ib["net_usd"]
    ib_net_2x = ib_net - (COST_2X - COST_1X)
    spread_base = CAP_BASE["r_op_pct"] - CAP_BASE["r_y_pct"]
    k_ib = capital_cost_usd(spread_base, years_between(spot[0]["ms"], parse_iso(ib_liq["mark_utc"])))
    yearly_ib = yearly_attribution(
        [row for row in base["rows"] if row["ms"] <= parse_iso(ib_liq["mark_utc"])],
        {"mark_utc": ib_liq["mark_utc"], "wallet_at_liquidation": ib_liq["wallet_at_liquidation"]},
    )
    gates_e = {
        "E1_net_positive": {
            "pass": ib_net - k_ib > 0,
            "value_usd": ib_net - k_ib,
            "without_capital_cost_usd": ib_net,
        },
        "E2_cost_stress": {
            "pass": ib_net_2x - k_ib > 0,
            "value_usd": ib_net_2x - k_ib,
        },
        "E3_drawdown": {
            "pass": False,
            "reason": "liquidacion en la trayectoria (intrabar); DD <= 10 % no rescata",
            "dd_usd": base_dd["dd_usd"],
            "limit_usd": 0.10 * CAPITAL,
        },
        "E4_liquidation_distance": {
            "pass": False,
            "min_pct_marks": base["min_x_pct"],
            "min_pct_intrabar": intrabar["min_x_intrabar_with_fee_pct"],
            "min_pct_intrabar_no_fee": intrabar["min_x_intrabar_pct"],
            "min_mark_utc": base["min_x_mark"],
            "min_mark_intrabar": intrabar["min_x_intrabar_with_fee_mark"],
            "threshold_pct": 5.0,
            "label": "camino conservador con comision de liquidacion 0,5 %",
        },
        "E5_shock_5pct": {
            "pass": False,
            "reason": "el shock de +5 % liquida en marcas vivas; el intrabar observado tambien rompe el umbral",
            "shock_marks_liquidations": sealed["shocks"]["5pct"]["liquidations"],
            "shock_marks_label": "conteo del shock de +5 % sobre marcas; no es el conteo intrabar",
            "first_mark_utc": sealed["shocks"]["5pct"]["first_mark_utc"],
        },
        "E6_yearly": {
            "pass": gates_c["C7_yearly_stability"]["full_window_pass"],
            "status": "PASS_SOLO_CONTRAFACTUAL",
            "evaluable_as_executed": False,
            "as_executed": {
                "years": len(yearly_ib),
                "positive": sum(1 for item in yearly_ib if item["positive"]),
                "evaluable": len(yearly_ib) == 5,
            },
            "full_window": {
                "years": gates_c["C7_yearly_stability"]["full_window_years"],
                "positive": gates_c["C7_yearly_stability"]["full_window_positive"],
            },
        },
        "E7_funding_positive": {
            "pass": ib_liq["funding_cum_usd"] - COST_1X > 0,
            "value_usd": ib_liq["funding_cum_usd"] - COST_1X,
        },
        "E8_funding_go_sensitivity": {
            "pass": F_GO_GROSS + ib_liq["basis_res_usd"] - COST_1X - ib_liq["wallet_at_liquidation"] > 0,
            "net_go_usd": F_GO_GROSS + ib_liq["basis_res_usd"] - COST_1X - ib_liq["wallet_at_liquidation"],
        },
    }
    failed = [key for key, value in gates_e.items() if not value["pass"]]
    gates_c["C8_cost_stress"]["mark_path_label"] = "marca (hasta 2024-12-16T00:00:00Z)"
    gates_c["C8_cost_stress"]["intrabar_path_label"] = "intrabar (hasta 2024-12-05T00:00:00Z)"
    gates_c["C8_cost_stress"]["intrabar_path_net_2x_after_capital_usd"] = gates_e[
        "E2_cost_stress"
    ]["value_usd"]

    status = "NO-GO" if failed else "GO_ECONOMIC"
    decision = {
        "verdict": status,
        "gates_failed": failed,
        "binding_failure": "margen path-dependent: la posicion liquida antes de fin de ventana; E3/E4/E5 fallan",
        "capital_cost_effect": "reduce el carry entre un 12 % y un 60 % segun el spread; no cambia el veredicto",
        "oos": "no ejecutado en este paso; el pre-registro de ejecucion queda DRAFT_UNSIGNED",
    }

    economic = {
        "schema": "carry-step2-economic-validity-20261205-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prereg_id": prereg["prereg_id"],
        "revision": prereg["revision"],
        "amendment": prereg["amendment"],
        "nature": "analisis derivado de series selladas; no es una nueva pasada OOS",
        "scope": build_scope(),
        "integrity": integrity,
        "alignment": alignment,
        "replay_check": replay_check,
        "step_2a_capital": capital,
        "step_2a_gate_impact": gates_c,
        "step_2b_intrabar": intrabar,
        "step_2b_gates_E": gates_e,
        "step_2c_gaps": gaps,
        "decision": decision,
        "limitations": [
            "El open de la vela 8 h es el precio de marca y el proxy del mark price; no hay order book ni fills.",
            "La liquidacion intrabar usa el high 8 h y un precio de liquidacion P*; no el tick exacto.",
            "La comision de liquidacion (0,5 %) es un supuesto; su efecto sobre el umbral se reporta aparte.",
            "El coste de capital usa supuestos documentados de r_op y r_y; el break-even se reporta para no depender de ellos.",
            "Cross-margin y el spot como colateral no estan disponibles en USD-M aislado; se reportan como sensibilidad, no como rescate.",
            "2021-05 queda fuera del alcance oficial; no se importa el bloque 2021.",
        ],
    }
    (OUT / "STEP2_ECONOMIC_VALIDITY_20261205.json").write_text(
        json.dumps(economic, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    redteam_payload = {
        "schema": "carry-step2-redteam-causal-20261205-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prereg_id": prereg["prereg_id"],
        "nature": "red team causal sobre el motor sellado y el protocolo de ejecucion",
        "status": redteam["status"],
        "protocol": redteam["protocol"],
        "tests": redteam["tests"],
        "mutation_cases": redteam["mutation_cases"],
        "limitations": [
            "La rejilla real es de 8 h; la entrada a 1 h se demuestra en una rejilla sintetica porque no hay velas 1 h en el universo.",
            "Las decisiones probadas son el motor de marcas y una senal causal de prueba; no cambian la estrategia sellada.",
        ],
    }
    (OUT / "REDTEAM_CAUSAL_20261205.json").write_text(
        json.dumps(redteam_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Serie intrabar de evidencia.
    series_rows = [
        "open_time_utc,open_time_ms,open,high,low,wallet_usd,mm_usd,r_star_no_fee,r_star_fee,r_high,x_intrabar_pct,flag"
    ]
    for row in replay(spot, perp, funding, intrabar=True, liquidation_fee=0.005)["rows"]:
        series_rows.append(
            ",".join(
                [
                    row["iso"],
                    str(row["ms"]),
                    f"{row['P']:.8f}",
                    f"{row['high']:.8f}",
                    f"{row['low']:.8f}",
                    f"{row['wallet']:.6f}",
                    f"{row['mm']:.6f}",
                    f"{row['r_star_no_fee']:.12f}",
                    f"{row['r_star']:.12f}",
                    f"{row['r_high']:.12f}",
                    f"{row['x_intrabar']:.6f}",
                    str(row["flag"]),
                ]
            )
        )
    (OUT / "SERIE_INTRABAR_20261205.csv").write_text(
        "\n".join(series_rows) + "\n", encoding="utf-8", newline="\n"
    )

    # Pre-registro de ejecucion en DRAFT_UNSIGNED (no autoriza OOS).
    draft = {
        "prereg_id": "carry-execution-prereg-v1",
        "revision": 1,
        "amendment": "AMEND-01",
        "status": "DRAFT_UNSIGNED",
        "execution_authorized": False,
        "oos_authorized_now": False,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "supersedes_for_execution": "CARRY-DN-FULL-PNL-20261205-01 (rev. 4, firmado; su unica pasada OOS ya se consumio y su veredicto sellado es NO-GO)",
        "historical_prereg": {
            "prereg_id": prereg["prereg_id"],
            "revision": prereg["revision"],
            "status": prereg["status"],
            "sha256_md": freeze["prereg"]["md"]["sha256"],
            "sha256_json": freeze["prereg"]["json"]["sha256"],
            "note": "no se modifica: su firma y su freeze siguen sellando el OOS ya ejecutado",
        },
        "scope": build_scope(),
        "capital_and_costs": {
            "capital_gross_usd": CAPITAL,
            "initial_equity_usd": CAPITAL - COST_1X,
            "cost_1x_usd": COST_1X,
            "cost_2x_usd": COST_2X,
            "capital_cost": "25.000 * (r_op - r_y) * anios; r_op/r_y son parametros a fijar antes de firmar",
            "current_estimate_break_even_spread_pct": capital[
                "breakeven_spread_full_window_pct"
            ],
        },
        "step2_evidence": {
            "economic": "reports/carry_step2_20261205/STEP2_ECONOMIC_VALIDITY_20261205.json",
            "redteam": "reports/carry_step2_20261205/REDTEAM_CAUSAL_20261205.json",
            "verdict": status,
        },
        "pending_before_signature": [
            "revision del operador de los resultados del Paso 2",
            "decision explicita sobre el fallo de margen (E3/E4/E5): no reoptimizar dentro de esta ventana",
            "fijar r_op y r_y del coste de capital",
            "auditoria externa independiente",
            "autorizacion explicita de una nueva pasada OOS",
        ],
        "execution": {
            "single_pass": True,
            "no_tuning": True,
            "no_rerun_after_failure": True,
            "oos_authorized_now": False,
        },
        "isolation": {
            "live_process_8765": "intacto (PID 16016)",
            "live_config_sha256": "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c",
            "db": "no se abre",
            "holdout": "intacto",
            "freezes": "no se modifican",
            "commits": "ninguno",
        },
    }
    (OUT / "PRE_REGISTRO_CARRY_EXECUTION_V1_DRAFT.json").write_text(
        json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "PRE_REGISTRO_CARRY_EXECUTION_V1_DRAFT.md").write_text(
        "\n".join(
            [
                "# Pre-registro de ejecucion carry delta-neutral (v1)",
                "",
                "**ID:** `carry-execution-prereg-v1`  ",
                "**Estado:** DRAFT_UNSIGNED  ",
                "**execution_authorized:** `false`  ",
                "**AMEND-01:** capital 50.000 USD brutos / 49.925,00 tras provision de 75,00 en t0  ",
                "**Alcance:** 59 meses (2022-01..2026-11), 5.385 eventos  ",
                "",
                "## Por que no esta firmado",
                "",
                "El Paso 2 (validez economica y red team) devuelve **NO-GO**: la posicion liquida",
                "antes del final de la ventana y fallan E3/E4/E5. No se firma ni se ejecuta un",
                "nuevo OOS hasta que el operador revise estos resultados y decida el tratamiento",
                "del fallo de margen. El pre-registro firmado anterior (`CARRY-DN-FULL-PNL-20261205-01`,",
                "rev. 4) no se modifica: sigue sellando el OOS ya ejecutado.",
                "",
                "## Pendiente antes de firmar",
                "",
                "- Revision del operador de `STEP2_ECONOMIC_VALIDITY_20261205.json` y `REDTEAM_CAUSAL_20261205.json`.",
                "- Decision explicita sobre E3/E4/E5 (sin reoptimizar dentro de esta ventana).",
                "- Fijar `r_op` y `r_y` del coste de capital.",
                "- Auditoria externa independiente.",
                "- Autorizacion explicita de una nueva pasada OOS.",
                "",
                "## Aislamiento",
                "",
                "- 8765 intacto (PID 16016, config `1b981d24...f81c`).",
                "- DB, holdout y freezes sin tocar; sin commits.",
                "",
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )

    # Informe humano.
    base_scenario = next(
        item for item in capital["scenarios"] if item["spread_pct"] == spread_base
    )
    stress_scenario = next(
        item for item in capital["scenarios"] if item["spread_pct"] == 5.0
    )
    carry_gross_exec = (
        base_scenario["carry_only_as_executed_usd"]
        + base_scenario["capital_cost_as_executed_usd"]
    )
    base_share = base_scenario["capital_cost_as_executed_usd"] / carry_gross_exec * 100.0
    stress_share = (
        stress_scenario["capital_cost_as_executed_usd"] / carry_gross_exec * 100.0
    )
    cross_block = intrabar["cross_margin_sensitivity"]
    if cross_block["all_survive"]:
        cross_text = (
            "cross estilo portfolio con el spot como colateral (no disponible en USD-M aislado) "
            f"sobrevive la ventana completa, con seguridad minima {cross_block['min_safety_pct']:.2f} %; "
            "queda fuera del pre-registro y no rescata el veredicto del modelo aislado"
        )
    else:
        cross_text = (
            "cross estilo portfolio con el spot como colateral (no disponible en USD-M aislado) "
            f"rompe en {cross_block['breaches']} marcas, la primera {cross_block['first_breach_utc']}; "
            "queda fuera del pre-registro y no rescata el veredicto del modelo aislado"
        )
    sealed_sidecar_mtime = datetime.fromtimestamp(
        (ROOT / "reports" / "carry_full_pnl_20261205" / "SHA256SUMS").stat().st_mtime,
        timezone.utc,
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        "# Paso 2 — validez economica y red team causal (carry delta-neutral)",
        "",
        "**Pre-registro de referencia:** `CARRY-DN-FULL-PNL-20261205-01` rev. 4 + AMEND-01 (sellado).  ",
        "**Naturaleza:** analisis derivado de las series selladas; **no** es una nueva pasada OOS.  ",
        "**Alcance oficial:** 59 meses, 5.385 eventos, `calc_time` normalizado al slot de 8 h (offset maximo 31 ms).  ",
        f"**Veredicto del Paso 2:** **{status}** (fallan {', '.join(failed)}).  ",
        "**Pre-registro de ejecucion:** `carry-execution-prereg-v1` en `DRAFT_UNSIGNED`, `execution_authorized=false`.",
        "",
        "## 0. Integridad y reproduccion",
        "",
        "| Insumo | SHA-256 | Contra freeze |",
        "|---|---|---|",
        *[
            f"| {name} | `{item['sha256'][:16]}...` | {'OK' if item['ok'] else 'FALLA'} |"
            for name, item in integrity.items()
        ],
        "",
        f"La replay reproduce el resultado sellado: {replay_check['marks']} marcas, "
        f"liquidacion {replay_check['liquidation_utc']}, funding {money(replay_check['funding_usd'])} USD "
        f"(sellado {money(replay_check['funding_sealed_usd'])}), neto {money(replay_check['net_usd'])} USD "
        f"(sellado {money(replay_check['net_sealed_usd'])}).",
        "",
        "**Nota de integridad sobre `INVALIDACION_OOS_20261205.md`:** la nota afirma que el neto de 6.469,93 USD es artefacto de la duplicacion. El OOS valido alcanza el **mismo** neto terminal: la invalidacion cambia funding (+2,4932), basis (-5,8891) y writeoff (-3,3958), que suman cero. Lo invalidado es la serie y su descomposicion, no el neto terminal. La nota sellada no se edita.",
        "",
        "## 1. Paso 2a — coste de capital",
        "",
        "Definicion aplicada, sin doble conteo del buffer:",
        "",
        "- Capital bruto 50.000 = 25.000 spot + 25.000 wallet perp (2.500 IM + 22.500 buffer).",
        "- Coste de oportunidad sobre los 25.000 de la pata spot.",
        "- Yield sobre los 25.000 del colateral perp (IM + buffer), contado **una sola vez**.",
        "- `coste_neto = 25.000 x (r_op - r_y) x anios`.",
        "",
        "| Escenario | Spread | Coste (ejecutado) | Neto ejecutado | Carry-only | Coste (ventana completa) | Neto si sobrevive |",
        "|---|---:|---:|---:|---:|---:|---:|",
        *[
            f"| {item['label']} | {item['spread_pct']:.1f} pp | {money(item['capital_cost_as_executed_usd'])} | "
            f"{money(item['net_as_executed_usd'])} | {money(item['carry_only_as_executed_usd'])} | "
            f"{money(item['capital_cost_full_window_usd'])} | {money(item['net_full_window_survival_usd'])} |"
            for item in capital["scenarios"]
        ],
        "",
        f"**Break-even del spread:** {capital['breakeven_spread_as_executed_pct']:.2f} % anual sobre la trayectoria ejecutada; "
        f"{capital['breakeven_spread_full_window_pct']:.2f} % sobre la ventana completa. "
        f"Con el escenario base (1,0 pp) el coste es {money(base_scenario['capital_cost_as_executed_usd'])} USD "
        f"({base_share:.1f} % del carry bruto); "
        f"con el de estres (5,0 pp), {money(stress_scenario['capital_cost_as_executed_usd'])} USD ({stress_share:.1f} %).",
        f"Sobre 49.925,00 USD de equity inicial (AMEND-01), el retorno base es "
        f"{base_scenario['return_as_executed_on_initial_equity_pct']:.2f} % en la trayectoria ejecutada y "
        f"{base_scenario['return_full_window_on_initial_equity_pct']:.2f} % en la ventana completa.",
        "",
        "### Impacto en C3-C8",
        "",
        "| Criterio | Resultado | Detalle |",
        "|---|---|---|",
        f"| C3 spacing | {'PASS' if gates_c['C3_spacing']['pass'] else 'FAIL'} | 5.385 marcas a 8 h exactas; no sensible al capital |",
        f"| C4 rate sanity | {'PASS' if gates_c['C4_rate_sanity']['pass'] else 'FAIL'} | max |rate| {gates_c['C4_rate_sanity']['max_abs_rate']:.8f} <= 0,02 |",
        f"| C5 net positive | {'PASS' if gates_c['C5_net_positive']['pass_base'] else 'FAIL'} (base) / {'PASS' if gates_c['C5_net_positive']['pass_stress'] else 'FAIL'} (estres) | carry-only {money(gates_c['C5_net_positive']['base_net_usd'])} / {money(gates_c['C5_net_positive']['stress_net_usd'])} USD sobre 50.000 |",
        f"| C6 drawdown | {'PASS' if gates_c['C6_drawdown']['old_rule_pass'] else 'FAIL'} (ambas curvas) | DD legacy de funding {money(gates_c['C6_drawdown']['legacy_funding_curve_dd_usd'])} ({gates_c['C6_drawdown']['legacy_funding_curve_dd_pct']:.2f} %) y DD de equity AMEND-01 {money(gates_c['C6_drawdown']['equity_dd_with_accrual_usd'])}; limite 750; con liquidacion, E3 falla |",
        f"| C7 yearly | {'PASS' if gates_c['C7_yearly_stability']['full_window_pass'] else 'FAIL'} (ventana completa) | {gates_c['C7_yearly_stability']['full_window_positive']}/{gates_c['C7_yearly_stability']['full_window_years']} anos positivos; en la truncada solo hay {gates_c['C7_yearly_stability']['as_executed_years']} y no es evaluable |",
        f"| C8 cost stress | {'PASS' if gates_c['C8_cost_stress']['pass_base'] else 'FAIL'} (base) / {'PASS' if gates_c['C8_cost_stress']['pass_stress'] else 'FAIL'} (estres) | neto 2x marca {money(gates_c['C8_cost_stress']['net_2x_base_usd'])} / {money(gates_c['C8_cost_stress']['net_2x_stress_usd'])} USD; intrabar {money(gates_e['E2_cost_stress']['value_usd'])} USD |",
        "",
        "C5 se recalcula sobre la base de AMEND-01 (50.000 brutos; 49.925,00 tras la provision de 75,00 en t0).",
        f"El coste de capital consume el {base_share:.1f} % del carry en el escenario base y el {stress_share:.1f} % en el de estres,",
        "pero **no** lo invierte en ningun escenario plausible: el break-even esta en ~8,3-8,6 % anual de spread.",
        "El fallo vinculante sigue siendo el margen, no el coste de capital.",
        "",
        "## 2. Paso 2b — margen path-dependent",
        "",
        "Modelo: mark-to-market -> funding -> wallet -> MM (0,5 %) -> comprobacion en la marca -> shock intrabar",
        "con el `high` de la vela de 8 h. Precio de liquidacion `P* = P0*(1,9985+f_t)/(1+mm+fee_liq)`.",
        "",
        "| Variante | Fecha | Marcas | Precio liq. | High de la barra | Wallet en la marca | Neto |",
        "|---|---|---:|---:|---:|---:|---:|",
        f"| Marca (sellado) | {intrabar['mark_based']['liquidation']['mark_utc']} | {intrabar['mark_based']['liquidation']['marks_survived']} | {intrabar['mark_based']['liquidation']['perp_close']:.2f} | - | {money(intrabar['mark_based']['liquidation']['wallet_at_liquidation'])} | {money(intrabar['mark_based']['net_usd'])} |",
    ]
    for key, label in (("intrabar_no_fee", "Intrabar, sin comision"), ("intrabar_with_fee", "Intrabar, comision 0,5 %")):
        item = intrabar[key]
        if item["liquidation"]:
            liq = item["liquidation"]
            lines.append(
                f"| {label} | {liq['mark_utc']} | {liq['marks_survived']} | {liq['perp_liquidation_price']:.2f} | "
                f"{liq['perp_high']:.2f} | {money(liq['wallet_at_liquidation'])} | {money(item['net_usd'])} |"
            )
    lines += [
        "",
        "Un wallet negativo en la marca es un deficit; la convencion del pre-registro lo escribe a 0 y no lo carga al operador. Un wallet positivo es el margen remanente que se consume al liquidar.",
        "La comision de liquidacion no altera el neto: el wallet positivo se agota integro; solo adelanta `P*` (102.321,80 vs 102.830,87). Por eso ambas filas muestran el mismo neto.",
        "",
        f"- Distancia minima en la marca: **{intrabar['mark_based']['min_x_pct']:.4f} %** en {intrabar['mark_based']['min_x_mark']}.",
        f"- Distancia minima intrabar (comision 0,5 %): **{intrabar['min_x_intrabar_with_fee_pct']:.4f} %** en {intrabar['min_x_intrabar_with_fee_mark']}; sin comision: {intrabar['min_x_intrabar_pct']:.4f} %.",
        f"- La liquidacion intrabar ocurre **antes** que la de la marca; el neto baja de "
        f"{money(intrabar['mark_based']['net_usd'])} a {money(ib_net)} USD.",
        "- El neto positivo **no es el carry**: al liquidar, la equity final es la pata spot; el funding queda dentro del wallet escrito a cero. E1/E2/E8 pasan por la apreciacion del spot, no por captura de funding.",
        f"- Si la pata spot se ejecuta con 10 pb extra de slippage: {money(ib['spot_slippage'][2]['net_usd'])} USD; con 25 pb: {money(ib['spot_slippage'][3]['net_usd'])} USD.",
        f"- Si el spot se moviera 1:1 con el perp hasta `P*` (comision 0,5 %): {money(intrabar['intrabar_with_fee']['net_if_spot_beta1_usd'])} USD.",
        f"- **C8/E2 con la trayectoria intrabar (hasta 2024-12-05):** neto 2x {money(gates_e['E2_cost_stress']['value_usd'])} USD tras coste de capital -> "
        f"{'PASS' if gates_e['E2_cost_stress']['pass'] else 'FAIL'}; el fallo vinculante sigue siendo E3/E4/E5, no el coste.",
        "- **E6** solo es evaluable como contrafactual de ventana completa: en la trayectoria truncada hay 3 anos y la regla «3 de 5» no se puede aplicar.",
        "",
        "### Escenarios historicos",
        "",
        "| Escenario | Aplicable | Ventana | Barras | High/P0 | Low/P0 | Barra max | Barra min | Breach intrabar |",
        "|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for item in intrabar["historical"]:
        if not item["applicable"]:
            lines.append(f"| {item['name']} | NO | - | - | - | - | - | - | {item['reason']} |")
            continue
        if "bars" not in item:
            lines.append(f"| {item['name']} | SI | {item['window'][0]}..{item['window'][1]} | 0 | - | - | - | - | {item['reason']} |")
            continue
        lines.append(
            f"| {item['name']} | SI | {item['window'][0]}..{item['window'][1]} | {item['bars']} | "
            f"{item['r_max_high']:.4f} | {item['r_min_low']:.4f} | {item['max_bar_high_pct']:.2f} % | "
            f"{item['min_bar_low_pct']:.2f} % | {'SI' if item['intrabar_breach'] else 'NO'} |"
        )
    lines += [
        "",
        "- **Lectura historica:** LUNA, FTX y agosto de 2024 no rompen el umbral de liquidacion con el wallet de esas fechas; "
        "el tramo 2024-11-20..2024-12-05 si lo rompe. El riesgo del carry no es un crash con el perp barato, sino la subida del perp con el wallet ya consumido.",
        f"- **Cross-margin:** {cross_text}.",
        "- **Pata spot bajo estres:** no tiene margin call; tras liquidar el perp queda una exposicion larga desnuda "
        "que el pre-registro no computa. El coste de salida ya provisionado es 37,50 USD.",
        "",
        "### Gates E1-E8 con la trayectoria intrabar",
        "",
        "| Gate | Resultado | Valor |",
        "|---|---|---|",
        *[
            f"| {key} | {'PASS' if value['pass'] else 'FAIL'} | {json.dumps({k: v for k, v in value.items() if k != 'pass'}, ensure_ascii=False)} |"
            for key, value in gates_e.items()
        ],
        "",
        f"**Veredicto: {status}.** Fallan {', '.join(failed)}. E3, E4 y E5 son el mismo fallo de margen; "
        "el coste de capital no lo cambia.",
        "",
        "## 3. Paso 2c — regla causal de huecos",
        "",
        f"- Huecos en el dato base: **{gaps['base_data_gap_count']}**; la regla no tiene efecto porque estan las 5.385 marcas en las tres series.",
        f"- Estado de las pruebas: **{gaps['status']}**.",
        "",
        "| Prueba | Resultado | Evidencia |",
        "|---|---|---|",
        *[
            f"| {test['test']} | {'PASS' if test['pass'] else 'FAIL'} | {json.dumps({k: v for k, v in test.items() if k not in ('test', 'pass')}, ensure_ascii=False)[:220]} |"
            for test in gaps["tests"]
        ],
        "",
        "Regla aplicada: sin entrada ni salida en la barra ausente; marca al ultimo precio valido; ejecucion en la",
        "primera barra valida siguiente con su precio real y los costes; sin interpolacion.",
        "",
        "## 4. Paso 2d — red team causal",
        "",
        f"- Estado: **{redteam['status']}**.",
        f"- Casos de mutacion de futuro: **{len(redteam['mutation_cases'])}**; discrepancias: **{sum(item['mismatches'] for item in redteam['mutation_cases'])}**.",
        "",
        "| Prueba | Resultado | Evidencia |",
        "|---|---|---|",
        *[
            f"| {test['test']} | {'PASS' if test['pass'] else 'FAIL'} | {json.dumps({k: v for k, v in test.items() if k not in ('test', 'pass', 'cases')}, ensure_ascii=False)[:240]} |"
            for test in redteam["tests"]
        ],
        "",
        "Protocolo verificado: `allow_exact_matches=False` (el funding realizado en t no decide en t);",
        "entrada en la apertura de la vela siguiente al funding; primer cobro en t+8h; fronteras 00/08/16 UTC;",
        "marks ausentes sin accion y ejecucion en la primera barra valida; duplicados e intervalos != 8 h abortan A3.",
        "",
        "## 5. Decision y estado",
        "",
        f"- Veredicto del Paso 2: **{status}**.",
        "- El pre-registro de ejecucion `carry-execution-prereg-v1` queda en **DRAFT_UNSIGNED** con `execution_authorized=false`.",
        "- No se ejecuta un nuevo OOS. El pre-registro firmado rev. 4 y su freeze no se modifican.",
        "- No se toca 8765, DB, holdout ni freezes; sin commits.",
        f"- **Cambio externo en el directorio sellado:** fuera de este analisis se anadieron `POST_FREEZE_AJUSTES_20261205.md` y `ejecutado_20261205/` (copias de los scripts ejecutados) y se re-sello `SHA256SUMS` en al menos dos ocasiones (18:34:47Z y la ultima marca {sealed_sidecar_mtime}). Las copias ejecutadas coinciden con el freeze; las versiones vivas son simplificaciones cosmeticas documentadas. Ver `CLOSURE_POST_RESEAL_20261205.json`.",
        "",
        "## 6. Limites",
        "",
        *[f"- {text}" for text in economic["limitations"]],
        "",
    ]
    (OUT / "INFORME_STEP2_20261205.md").write_text(
        "\n".join(lines), encoding="utf-8", newline="\n"
    )

    # Registro de estado del pre-registro.
    state = {
        "schema": "carry-prereg-state-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "active_prereg": {
            "prereg_id": "carry-execution-prereg-v1",
            "status": "DRAFT_UNSIGNED",
            "execution_authorized": False,
            "path": "reports/carry_step2_20261205/PRE_REGISTRO_CARRY_EXECUTION_V1_DRAFT.json",
        },
        "sealed_prereg": {
            "prereg_id": prereg["prereg_id"],
            "revision": prereg["revision"],
            "status": prereg["status"],
            "execution_authorized_at_signing": prereg.get("execution_authorized"),
            "oos_consumed": True,
            "oos_verdict": sealed["decision"],
            "note": "sellado; no se modifica",
        },
        "oos_new_pass_authorized": False,
    }
    (OUT / "REGISTRO_ESTADO_PREREG_20261205.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # SHA256SUMS del directorio.
    files = sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "SHA256SUMS")
    sums = []
    for path in files:
        sums.append(f"{sha256_path(path)} *{path.relative_to(ROOT).as_posix()}")
    (OUT / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")

    summary = {
        "status": status,
        "gates_failed": failed,
        "capital_base_cost_usd": base_scenario["capital_cost_as_executed_usd"],
        "breakeven_spread_pct": capital["breakeven_spread_full_window_pct"],
        "liquidation_mark": intrabar["mark_based"]["liquidation"]["mark_utc"],
        "liquidation_intrabar": ib_liq["mark_utc"],
        "net_mark": round(intrabar["mark_based"]["net_usd"], 2),
        "net_intrabar": round(ib_net, 2),
        "gaps_status": gaps["status"],
        "redteam_status": redteam["status"],
        "prereg_status": "DRAFT_UNSIGNED",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"OUT {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Abort as exc:
        print(f"ABORT {exc}")
        sys.exit(2)
