#!/usr/bin/env python3
"""F01 — hurdle y economics del carry-only sobre las cifras selladas.

Solo lectura sobre RESULTADOS_CARRY_FULL_PNL_20261205.json y el CSV de funding.
No ejecuta OOS, no toca 8765, no escribe en DB ni en freezes.

Uso: python scripts/f01_carry_only_20261206.py
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_backlog_review_20261206"
RESULTS = ROOT / "reports" / "carry_full_pnl_20261205" / "RESULTADOS_CARRY_FULL_PNL_20261205.json"
FUNDING = ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv"
PREREG = OUT / "PRE_REG_F01_HURDLE_20261206.json"

CAPITAL = 49_925.0
GENERATED_UTC = "2026-12-06T19:30:00Z"
NOTIONAL = 25_000.0
CAPITAL_50K = 50_000.0
HURDLES = (0.06, 0.08, 0.10)
SPREADS = (0.0, 0.01, 0.03, 0.05)

TOL = 1e-6


def years_between(a_ms: int, b_ms: int) -> float:
    return (b_ms - a_ms) / 86_400_000.0 / 365.25


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_funding_rates() -> list[tuple[int, float]]:
    with FUNDING.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        tcol = next(c for c in fields if "time" in c and "ms" in c)
        rcol = next(c for c in fields if "rate" in c)
        return [(int(row[tcol]), float(row[rcol])) for row in reader]


def money(x: float) -> str:
    s = f"{x:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def main() -> int:
    res = json.loads(RESULTS.read_text(encoding="utf-8"))
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))

    marks = int(res["window"]["marks"])

    def iso_ms(iso: str) -> int:
        dt = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return int(dt.timestamp()) * 1000

    start_ms = iso_ms(res["window"]["start"])
    end_ms = iso_ms(res["liquidation"]["mark_utc"])
    years = years_between(start_ms, end_ms)

    funding_gross = float(res["funding_gross_usd"])
    funding_net = float(res["funding_net_usd"])
    spot_pnl = float(res["spot_pnl_usd"])
    perp_pnl = float(res["perp_pnl_usd"])
    basis_res = float(res["basis_residual_usd"])
    costs = float(res["costs_1x_usd"])
    net_1x = float(res["net_1x_usd"])
    deficit = abs(float(res["liquidation_wallet_writeoff_usd"]))
    econ_net = net_1x - deficit

    checks: list[dict] = []

    def check(name: str, value: float, expected: float, tol: float = TOL) -> None:
        ok = abs(value - expected) <= tol
        checks.append({"check": name, "value": value, "expected": expected, "ok": ok})
        if not ok:
            raise SystemExit(f"ABORT F01: {name} = {value!r}, esperado {expected!r}")

    check("funding_gross", funding_gross, 6_224.826889034486)
    check("funding_net", funding_net, 6_149.826889034486)
    check("spot_pnl", spot_pnl, 31_507.425958409614)
    check("perp_pnl", perp_pnl, -31_513.31502727623)
    check("basis_residual", basis_res, -5.889068866604674)
    check("costs_1x", costs, 75.0)
    check("net_1x", net_1x, 6_469.925958409614)
    check("deficit", deficit, 325.9881382417425)
    check("economic_net", econ_net, 6_143.937820167872)
    check("years", years, 2.95688, 1e-5)
    check("marks", float(marks), 3_241.0)

    identity = funding_gross + spot_pnl + perp_pnl - costs
    check("identity_sum", identity, 6_143.937820167872)

    carry_only = funding_net
    carry_annual = carry_only / years
    ceiling = carry_annual / CAPITAL
    econ_annual = econ_net / years
    econ_ceiling = econ_annual / CAPITAL
    total_annual = net_1x / years
    total_return = total_annual / CAPITAL
    funding_yield_notional = carry_annual / NOTIONAL

    check("breakeven_spread_pp", funding_yield_notional * 100.0, 8.32, 0.01)

    # Coste de capital declarado en el sello (4 % operativo - 3 % colateral = 1 pp).
    capital_cost_base = 739.22
    net_base = net_1x - capital_cost_base
    base_return = net_base / years / CAPITAL
    check("net_base", net_base, 5_730.71, 0.01)

    table = []
    for h in HURDLES:
        required_annual = h * CAPITAL
        required_capital = carry_annual / h
        required_wallet = required_capital - NOTIONAL
        required_funding_yield = required_annual / NOTIONAL
        for s in SPREADS:
            net_h = carry_only - NOTIONAL * s * years
            ret = net_h / years / CAPITAL
            table.append(
                {
                    "hurdle_pct": round(h * 100, 2),
                    "spread_pp": round(s * 100, 2),
                    "net_usd": round(net_h, 2),
                    "return_on_capital_pct": round(ret * 100, 4),
                    "beats_hurdle": ret >= h,
                }
            )

    breakeven_by_hurdle = {
        f"{h*100:.0f}pct": round(((carry_annual - h * CAPITAL) / NOTIONAL) * 100, 4)
        for h in HURDLES
    }

    # Ventana completa (5.385 marcas) con nocional fijo: sensibilidad, no sello.
    rates = load_funding_rates()
    full_sum = sum(r for _, r in rates)
    full_years = years_between(rates[0][0], rates[-1][0])
    full_funding_fixed = full_sum * NOTIONAL
    full_carry_fixed = full_funding_fixed - costs
    full_ceiling_fixed = full_carry_fixed / full_years / CAPITAL
    sealed_breakeven_full_pp = 8.57
    sealed_full_carry = NOTIONAL * full_years * sealed_breakeven_full_pp / 100.0
    full_ceiling_sealed = (sealed_full_carry - costs) / full_years / CAPITAL

    neg_rates = [r for _, r in rates[:marks] if r < 0]
    negative_cost = sum(neg_rates) * NOTIONAL
    filter_bound_pp = -negative_cost / years / CAPITAL * 100

    k1 = ceiling < 0.08
    verdict = "K1_TRIGGERED" if k1 else "K1_NOT_TRIGGERED"

    payload = {
        "schema": "carry-f01-results-20261206-1",
        "id": "CARRY-F01-HURDLE-20261206-01",
        "generated_utc": GENERATED_UTC,
        "prereg_sha256": sha256(PREREG),
        "source_sha256": sha256(RESULTS),
        "hurdle": {
            "primary_pct_per_year": prereg["hurdle"]["primary_pct_per_year"],
            "floor_pct_per_year": prereg["hurdle"]["secondary_floor_pct_per_year"],
            "stretch_pct_per_year": prereg["hurdle"]["stretch_pct_per_year"],
            "capital_usd": CAPITAL,
            "basis": prereg["hurdle"]["basis"],
        },
        "window": {
            "marks": marks,
            "years": round(years, 8),
            "start_utc": "2022-01-01T00:00:00Z",
            "end_utc": "2024-12-16T00:00:00Z",
        },
        "sealed_figures": {
            "funding_gross_usd": funding_gross,
            "costs_usd": costs,
            "funding_net_usd": funding_net,
            "spot_pnl_usd": spot_pnl,
            "perp_pnl_usd": perp_pnl,
            "basis_residual_usd": basis_res,
            "net_reported_usd": net_1x,
            "deficit_uncarried_usd": deficit,
            "net_economic_usd": econ_net,
            "capital_cost_base_usd": capital_cost_base,
            "net_base_usd": net_base,
        },
        "carry_only": {
            "usd": carry_only,
            "annual_usd": round(carry_annual, 4),
            "funding_yield_on_notional_pct": round(funding_yield_notional * 100, 6),
            "ceiling_pct_on_capital": round(ceiling * 100, 6),
            "economic_ceiling_pct_on_capital": round(econ_ceiling * 100, 6),
            "total_return_pct_on_capital": round(total_return * 100, 6),
            "base_return_pct_on_capital": round(base_return * 100, 6),
            "return_on_50k_pct": round(carry_annual / CAPITAL_50K * 100, 6),
            "breakeven_spread_pp": round(funding_yield_notional * 100, 6),
        },
        "what_would_have_to_change": {
            "funding_yield_needed_pct_on_notional": round(0.08 * CAPITAL / NOTIONAL * 100, 6),
            "funding_multiple_needed": round((0.08 * CAPITAL / NOTIONAL) / funding_yield_notional, 6),
            "capital_allowed_for_8pct_usd": round(carry_annual / 0.08, 2),
            "wallet_allowed_for_8pct_usd": round(carry_annual / 0.08 - NOTIONAL, 2),
            "wallet_multiple_vs_maintenance": round((carry_annual / 0.08 - NOTIONAL) / (0.005 * NOTIONAL), 4),
            "costs_share_of_carry_pct": round(costs / carry_only * 100, 6),
            "note": "el coste solo pesa 1,22 % del carry: no hay recorte de costes que cierre 3,83 pp",
        },
        "hurdle_table": table,
        "breakeven_spread_by_hurdle": breakeven_by_hurdle,
        "funding_filter_bound": {
            "negative_slots": len(neg_rates),
            "negative_cost_fixed_notional_usd": round(negative_cost, 4),
            "annual_pp_on_capital": round(filter_bound_pp, 6),
            "note": "cota superior ex-post de F08: evitar todos los slots negativos; no es implementable",
        },
        "full_window_sensitivity": {
            "marks": len(rates),
            "years": round(full_years, 8),
            "funding_fixed_notional_usd": round(full_funding_fixed, 4),
            "carry_fixed_notional_usd": round(full_carry_fixed, 4),
            "ceiling_fixed_notional_pct": round(full_ceiling_fixed * 100, 6),
            "sealed_breakeven_pp": sealed_breakeven_full_pp,
            "sealed_full_carry_usd": round(sealed_full_carry, 4),
            "ceiling_sealed_pct": round(full_ceiling_sealed * 100, 6),
            "note": "nocional fijo subestima el funding real porque el corto crece en USD con el precio",
        },
        "decision": {
            "k1_triggered": k1,
            "verdict": verdict,
            "gap_pp": round((0.08 - ceiling) * 100, 6),
            "reading": (
                "El techo del carry-only (4,17 %/año) queda 3,83 pp por debajo del hurdle del 8 %. "
                "No es un problema de margen ni de costes: es aritmética de funding por unidad de capital."
            ),
            "survival_caveat": (
                "El techo presupone que la posición sobrevive: el funding devengado (6.224,83) estaba dentro "
                "del wallet cuando liquidó y se perdió. Es un límite superior, no un resultado realizable."
            ),
        },
        "checks": checks,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "limitations": [
            "Análisis derivado sobre cifras ya selladas; no es una pasada OOS nueva.",
            "El carry-only no incluye el coste de sobrevivir (colateral extra o de-lever), que reduce el numerador.",
            "La ventana completa usa nocional fijo y por tanto subestima el funding; se reporta como sensibilidad.",
            "No verificado contra un segundo motor independiente.",
        ],
    }

    OUT.mkdir(parents=True, exist_ok=True)
    out_json = OUT / "RESULTS_F01_20261206.json"
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    csv_path = OUT / "F01_HURDLE_TABLE_20261206.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["hurdle_pct", "spread_pp", "net_usd", "return_on_capital_pct", "beats_hurdle"])
        for row in table:
            wr.writerow(
                [
                    row["hurdle_pct"],
                    row["spread_pp"],
                    f"{row['net_usd']:.2f}",
                    f"{row['return_on_capital_pct']:.4f}",
                    int(row["beats_hurdle"]),
                ]
            )

    print(f"checks: {payload['checks_passed']}/{payload['checks_total']}")
    print(f"carry_only: {money(carry_only)} USD  anual: {money(carry_annual)}")
    print(f"techo: {ceiling*100:.4f} %/ano  neto economico: {money(econ_net)} ({econ_ceiling*100:.4f} %)")
    print(f"total con basis: {total_return*100:.4f} %/ano  base con coste capital: {base_return*100:.4f} %/ano")
    print(f"funding necesario para 8 %: {0.08*CAPITAL/NOTIONAL*100:.2f} %/ano sobre nocional")
    print(f"capital permitido para 8 %: {carry_annual/0.08:,.2f} USD  wallet: {carry_annual/0.08-NOTIONAL:,.2f}")
    print(f"breakeven por hurdle (pp): {breakeven_by_hurdle}")
    print(f"ventana completa: techo fijo {full_ceiling_fixed*100:.4f} %  sello {full_ceiling_sealed*100:.4f} %")
    print(f"decision: {verdict}  gap { (0.08-ceiling)*100:.4f} pp")
    print(f"escrito: {out_json.name}, {csv_path.name}")
    return 0 if all(c["ok"] for c in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
