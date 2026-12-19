#!/usr/bin/env python3
"""Construye INDEX_20261206.json y verifica doc <-> datos.

Cada check empareja un valor del JSON con la cadena formateada que aparece en el
documento. Si el doc y el dato divergen, falla. Solo lectura sobre los resultados;
no toca 8765, DB, freezes ni el pre-registro firmado.

Uso: python scripts/build_carry_backlog_review_20261206.py
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_backlog_review_20261206"
DOC = ROOT / "docs" / "CARRY_BACKLOG_CHALLENGE_F01_F13_2026-12-06.md"
F01 = OUT / "RESULTS_F01_20261206.json"
DL = OUT / "RESULTS_ALT_DELEVER_20261206.json"
F13 = OUT / "RESULTS_F13_CALL_SPREAD_20261206.json"
P01 = OUT / "PRE_REG_F01_HURDLE_20261206.json"
P13 = OUT / "PRE_REG_F13_CALL_SPREAD_20261206.json"

CHECKS: list[dict] = []
GENERATED_UTC = "2026-12-06T19:30:00Z"


def es(value: float, dec: int = 2) -> str:
    s = f"{value:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def check(name: str, value, expected, where: str) -> None:
    ok = value == expected
    CHECKS.append({"check": name, "value": value, "expected": expected, "where": where, "ok": ok})


def check_doc(name: str, value: float, dec: int, doc_text: str) -> None:
    text = es(value, dec)
    ok = text in doc_text
    CHECKS.append({"check": name, "value": text, "expected": "presente en el doc", "where": "doc", "ok": ok})


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    f01 = json.loads(F01.read_text(encoding="utf-8"))
    dl = json.loads(DL.read_text(encoding="utf-8"))
    f13 = json.loads(F13.read_text(encoding="utf-8"))
    p01 = json.loads(P01.read_text(encoding="utf-8"))
    p13 = json.loads(P13.read_text(encoding="utf-8"))
    doc = DOC.read_text(encoding="utf-8")

    # --- integridad de los resultados ---
    check("f01_checks", f01["checks_passed"], f01["checks_total"], "f01")
    check("f01_k1", f01["decision"]["k1_triggered"], True, "f01")
    check("f01_ceiling", round(f01["carry_only"]["ceiling_pct_on_capital"], 6), 4.165923, "f01")
    check("f01_econ_ceiling", round(f01["carry_only"]["economic_ceiling_pct_on_capital"], 6), 4.161934, "f01")
    check("f01_carry_only", round(f01["carry_only"]["usd"], 6), 6149.826889, "f01")
    check("f01_gap", round(f01["decision"]["gap_pp"], 6), 3.834077, "f01")
    check("f01_breakeven", round(f01["carry_only"]["breakeven_spread_pp"], 6), 8.319349, "f01")
    check("f01_capital_8pct", round(f01["what_would_have_to_change"]["capital_allowed_for_8pct_usd"], 2), 25997.97, "f01")
    check("f01_wallet_8pct", round(f01["what_would_have_to_change"]["wallet_allowed_for_8pct_usd"], 2), 997.97, "f01")
    check("f01_funding_needed", round(f01["what_would_have_to_change"]["funding_yield_needed_pct_on_notional"], 3), 15.976, "f01")
    check("f01_all_cells_fail", all(not row["beats_hurdle"] for row in f01["hurdle_table"]), True, "f01")
    check("f01_filter_slots", f01["funding_filter_bound"]["negative_slots"], 444, "f01")
    check("f01_filter_usd", round(f01["funding_filter_bound"]["negative_cost_fixed_notional_usd"], 2), -520.19, "f01")

    check("dl_checks", dl["checks_passed"], dl["checks_total"], "delever")
    check("dl_baseline_net", round(dl["baseline"]["net_usd"], 6), 6143.93782, "delever")
    check("dl_baseline_liq", dl["baseline"]["liquidated"], True, "delever")
    check("dl_headline_no_liq", dl["headline"]["liquidated"], False, "delever")
    check("dl_events", dl["headline"]["n_events"], 1, "delever")
    check("dl_net", round(dl["headline"]["net_usd"], 6), 5667.751202, "delever")
    check("dl_fees", round(dl["headline"]["fees_usd"], 6), 88.676738, "delever")
    check("dl_funding", round(dl["headline"]["funding_usd"], 6), 5839.8995, "delever")
    check("dl_min_x", round(dl["headline"]["min_distance_pct"], 4), 9.9956, "delever")
    check("dl_grid_all_survive", all(not g["liquidated"] for g in dl["grid"]), True, "delever")
    check("dl_grid_cells", len(dl["grid"]), 16, "delever")

    check("f13_cycles", f13["coverage"]["cycles_ok"], 12, "f13")
    check("f13_premium", round(f13["premium"]["total_usd"], 2), 8750.00, "f13")
    check("f13_premium_share", round(f13["premium"]["share_of_funding_pct"], 3), 142.280, "f13")
    check("f13_premium_year", round(f13["premium"]["pct_notional_per_year"], 3), 11.837, "f13")
    check("f13_payoff", round(f13["payoff"]["total_usd"], 2), 18292.92, "f13")
    check("f13_hedge_net", round(f13["hedge"]["net_usd"], 2), 9542.92, "f13")
    check("f13_delta", round(f13["hedge"]["avg_delta_spread"], 3), 0.140, "f13")
    check("f13_net", round(f13["net"]["net_1x_usd"], 2), 15686.86, "f13")
    check("f13_ret_2x", round(f13["net"]["return_2x_pct"], 2), 10.58, "f13")
    check("f13_flat", round(f13["net"]["premium_drag_flat_usd"], 2), -2606.06, "f13")
    check("f13_hedge_share", round(f13["net"]["hedge_share_of_net_pct"], 1), 60.8, "f13")
    check("f13_min_x", round(f13["critical_cycle"]["min_x_hedged_pct"], 2), 4.84, "f13")
    check("f13_cash_only_liq", f13["critical_cycle"]["liq_hedged_cash_only"], "2024-12-05T08:00:00Z", "f13")
    check("f13_gates", f13["gates_passed"], 2, "f13")
    check("f13_verdict", f13["verdict"], "FAIL", "f13")
    check("f13_max_protection", round(f13["critical_cycle"]["max_protection_usd"], 2), 3819.13, "f13")
    check("f13_protection_pct", round(f13["critical_cycle"]["protection_vs_loss_pct"], 1), 12.1, "f13")
    check("f13_k1_multiple", round(f13["critical_cycle"]["k1_vs_liq_multiple"], 1), 10.1, "f13")

    # --- doc <-> dato ---
    check_doc("doc_carry_only", f01["carry_only"]["usd"], 2, doc)
    check_doc("doc_econ_net", 6143.937820, 2, doc)
    check_doc("doc_ceiling", f01["carry_only"]["ceiling_pct_on_capital"], 4, doc)
    check_doc("doc_gap", f01["decision"]["gap_pp"], 2, doc)
    check_doc("doc_funding_needed", f01["what_would_have_to_change"]["funding_yield_needed_pct_on_notional"], 2, doc)
    check_doc("doc_capital_8pct", f01["what_would_have_to_change"]["capital_allowed_for_8pct_usd"], 2, doc)
    check_doc("doc_wallet_8pct", f01["what_would_have_to_change"]["wallet_allowed_for_8pct_usd"], 2, doc)
    check_doc("doc_delever_net", dl["headline"]["net_usd"], 2, doc)
    check_doc("doc_delever_fees", dl["headline"]["fees_usd"], 2, doc)
    check_doc("doc_delever_min_x", dl["headline"]["min_distance_pct"], 4, doc)
    check_doc("doc_premium", f13["premium"]["total_usd"], 2, doc)
    check_doc("doc_premium_share", f13["premium"]["share_of_funding_pct"], 1, doc)
    check_doc("doc_premium_year", f13["premium"]["pct_notional_per_year"], 2, doc)
    check_doc("doc_delta", f13["hedge"]["avg_delta_spread"], 3, doc)
    check_doc("doc_f13_net", f13["net"]["net_1x_usd"], 2, doc)
    check_doc("doc_flat", abs(f13["net"]["premium_drag_flat_usd"]), 2, doc)
    check_doc("doc_min_x", f13["critical_cycle"]["min_x_hedged_pct"], 2, doc)
    check_doc("doc_protection", f13["critical_cycle"]["max_protection_usd"], 2, doc)
    check_doc("doc_protection_pct", f13["critical_cycle"]["protection_vs_loss_pct"], 1, doc)
    check_doc("doc_payoff", f13["payoff"]["total_usd"], 2, doc)
    check_doc("doc_filter_usd", abs(f01["funding_filter_bound"]["negative_cost_fixed_notional_usd"]), 2, doc)
    check_doc("doc_filter_pp", abs(f01["funding_filter_bound"]["annual_pp_on_capital"]), 2, doc)

    passed = sum(1 for c in CHECKS if c["ok"])
    if passed != len(CHECKS):
        bad = [c for c in CHECKS if not c["ok"]]
        print(f"FAIL {passed}/{len(CHECKS)}")
        for c in bad:
            print("  ", c)
        return 1

    payload = {
        "schema": "carry-backlog-review-20261206-1",
        "id": "CR-CARRY-DN-2026-12-06-01",
        "generated_utc": GENERATED_UTC,
        "decision": {
            "verdict": "ARCHIVE_1X_ISOLATED_AT_50K",
            "k1_triggered": f01["decision"]["k1_triggered"],
            "k1_gap_pp": f01["decision"]["gap_pp"],
            "kept": ["F03_venue_capability_memo", "delever_rule", "carry_as_factor_at_scale"],
            "closed": ["F06", "F08", "F09", "F11", "F12", "F13"],
        },
        "f01": {
            "hurdle_pct": p01["hurdle"]["primary_pct_per_year"],
            "carry_only_usd": f01["carry_only"]["usd"],
            "annual_usd": f01["carry_only"]["annual_usd"],
            "ceiling_pct": f01["carry_only"]["ceiling_pct_on_capital"],
            "economic_ceiling_pct": f01["carry_only"]["economic_ceiling_pct_on_capital"],
            "breakeven_spread_pp": f01["carry_only"]["breakeven_spread_pp"],
            "gap_pp": f01["decision"]["gap_pp"],
            "funding_needed_pct": f01["what_would_have_to_change"]["funding_yield_needed_pct_on_notional"],
            "capital_for_8pct": f01["what_would_have_to_change"]["capital_allowed_for_8pct_usd"],
        },
        "delever": {
            "rule": dl["rule"],
            "baseline_net_usd": dl["baseline"]["net_usd"],
            "headline_net_usd": dl["headline"]["net_usd"],
            "headline_return_pct": dl["headline"]["return_on_capital_pct"],
            "events": dl["headline"]["n_events"],
            "fees_usd": dl["headline"]["fees_usd"],
            "funding_usd": dl["headline"]["funding_usd"],
            "liquidations": 0,
            "grid_cells": len(dl["grid"]),
        },
        "f13": {
            "premium_usd": f13["premium"]["total_usd"],
            "premium_share_funding_pct": f13["premium"]["share_of_funding_pct"],
            "premium_pct_notional_year": f13["premium"]["pct_notional_per_year"],
            "payoff_usd": f13["payoff"]["total_usd"],
            "hedge_net_usd": f13["hedge"]["net_usd"],
            "delta": f13["hedge"]["avg_delta_spread"],
            "delta1_cost_multiple": f13["hedge"]["delta_one_cost_multiple"],
            "net_1x_usd": f13["net"]["net_1x_usd"],
            "return_2x_pct": f13["net"]["return_2x_pct"],
            "flat_net_usd": f13["net"]["premium_drag_flat_usd"],
            "flat_return_pct": f13["net"]["premium_drag_flat_return_pct"],
            "hedge_share_of_net_pct": f13["net"]["hedge_share_of_net_pct"],
            "min_x_pct": f13["critical_cycle"]["min_x_hedged_pct"],
            "k1_vs_liq_multiple": f13["critical_cycle"]["k1_vs_liq_multiple"],
            "protection_vs_loss_pct": f13["critical_cycle"]["protection_vs_loss_pct"],
            "gates_passed": f13["gates_passed"],
            "verdict": f13["verdict"],
        },
        "backlog": {
            "items": 15,
            "direct_margin": ["F02", "F03"],
            "partial_margin": ["F04", "F14"],
            "denominator": ["F10"],
            "missing": [
                "delever_por_distancia",
                "gate_dominancia_tbill",
                "identidad_techo",
                "escala_minima",
                "carry_simetrico",
                "dispersion_basis_venues",
                "coste_liquidacion_forzada",
                "monitor_margen",
                "term_structure_basis",
            ],
        },
        "hashes": {
            "doc": sha256(DOC),
            "pre_reg_f01_json": sha256(P01),
            "pre_reg_f13_json": sha256(P13),
            "results_f01": sha256(F01),
            "results_delever": sha256(DL),
            "results_f13": sha256(F13),
        },
        "checks": CHECKS,
        "checks_passed": passed,
        "checks_total": len(CHECKS),
    }

    out = OUT / "INDEX_20261206.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"checks: {passed}/{len(CHECKS)} -> PASS")
    print(f"doc sha256: {payload['hashes']['doc']}")
    print(f"index: {out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
