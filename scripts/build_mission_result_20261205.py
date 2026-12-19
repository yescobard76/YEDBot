#!/usr/bin/env python3
"""Resultado estructurado de la mision 8765 + carry full-P&L 2026-12-05."""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CARRY = ROOT / "reports" / "carry_full_pnl_20261205"
CIERRE = ROOT / "reports" / "cierre_mision_8765_vs_original_20261205"
MISION = ROOT / "reports" / "mision_final_20261205"
OUT = MISION / "RESULTADO_MISION_20261205.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact(path: Path, label: str) -> dict:
    return {
        "label": label,
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "sha256": sha256(path),
        "bytes": path.stat().st_size,
    }


def main() -> int:
    carry = json.loads((CARRY / "RESULTADOS_CARRY_FULL_PNL_20261205.json").read_text(encoding="utf-8"))
    cierre = json.loads((CIERRE / "RESULTADOS_20261205.json").read_text(encoding="utf-8"))
    freeze = json.loads((CARRY / "FREEZE_CARRY_FULL_PNL_20261205.json").read_text(encoding="utf-8"))

    def daily(name: str) -> dict[str, float]:
        return {d["key"]: float(d["pnl"]) for d in cierre["aggregate"][name]["stats"]["daily"]}

    orig, live = daily("original"), daily("live")
    sessions = sorted(set(orig) | set(live))
    session_rows = [
        {
            "session": key,
            "original_pnl": round(orig.get(key, 0.0), 2),
            "live_pnl": round(live.get(key, 0.0), 2),
            "delta": round(live.get(key, 0.0) - orig.get(key, 0.0), 2),
        }
        for key in sessions
    ]
    top = sorted(session_rows, key=lambda item: abs(item["delta"]), reverse=True)[:10]

    def monthly(name: str) -> dict[str, float]:
        return {m["key"]: float(m["pnl"]) for m in cierre["aggregate"][name]["stats"]["monthly"]}

    mo, ml = monthly("original"), monthly("live")
    monthly_rows = [
        {
            "month": key,
            "original_pnl": round(mo.get(key, 0.0), 2),
            "live_pnl": round(ml.get(key, 0.0), 2),
            "delta": round(ml.get(key, 0.0) - mo.get(key, 0.0), 2),
        }
        for key in sorted(set(mo) | set(ml))
    ]

    def slim(name: str) -> dict:
        stats = cierre["aggregate"][name]["stats"]
        return {
            "trades": stats["trades"],
            "net_usd": stats["net_profit"],
            "profit_factor": stats["profit_factor"],
            "max_drawdown_usd": stats["max_drawdown"],
            "max_drawdown_pct": stats["max_drawdown_pct"],
            "win_rate_pct": stats["win_rate"],
            "expectancy_usd": stats["expectancy"],
            "fees_usd": stats["fees"],
            "worst_loss_streak": stats["worst_loss_streak"],
            "max_qty": cierre["aggregate"][name]["max_qty"],
            "ops_over_5": cierre["aggregate"][name]["ops_over_5"],
        }

    bot_improvements = [
        {"rank": 1, "change": "Retroceso 0,382 -> 0,33", "parameter": "strategy.or_retracement_pct",
         "expected_net_usd": 4948.30, "measured_net_usd": 6429.92, "dd_usd": 1438.12,
         "evidence": "ablacion same-feed 72 ops; 7/72 no-fills", "risk": "alto (sobreajuste)"},
        {"rank": 2, "change": "TP 2R -> 3R", "parameter": "strategy.tp_rr",
         "expected_net_usd": 2036.54, "measured_net_usd": 3518.16, "dd_usd": 1756.52,
         "evidence": "ablacion same-feed 72 ops", "risk": "medio"},
        {"rank": 3, "change": "Filtro min_stop_or_ratio 0,25", "parameter": "risk.min_stop_or_ratio",
         "expected_net_usd": 1730.42, "measured_net_usd": 4202.20, "dd_usd": None,
         "evidence": "sobre P2 10/200, no sobre la viva; 46->17 ops", "risk": "alto"},
        {"rank": 4, "change": "Contratos 8 -> 5", "parameter": "risk.max_contracts",
         "expected_net_usd": 18.62, "measured_net_usd": None, "dd_usd": -60.68,
         "evidence": "ablacion raw sobre la viva; 72 ops", "risk": "bajo (solo riesgo)"},
        {"rank": 5, "change": "Stop 300 -> 200", "parameter": "risk.max_sl_ticks",
         "expected_net_usd": -1468.36, "measured_net_usd": None, "dd_usd": 115.44,
         "evidence": "ablacion same-feed; 24 ops menos", "risk": "alto; no adoptar"},
        {"rank": 6, "change": "Frecuencia 210/24 -> 150/12", "parameter": "setup_validity_minutes/retest_tolerance_ticks",
         "expected_net_usd": -2515.36, "measured_net_usd": None, "dd_usd": 693.56,
         "evidence": "archivado viva_validity150", "risk": "alto; no adoptar"},
        {"rank": 7, "change": "Entrada or_mid/close", "parameter": "entry_reference/entry_trigger",
         "expected_net_usd": -1363.56, "measured_net_usd": None, "dd_usd": 492.08,
         "evidence": "archivado viva_entry_orig", "risk": "alto; no adoptar"},
        {"rank": 8, "change": "Sizing al fill (M2)", "parameter": "risk.size_at_fill",
         "expected_net_usd": 745.30, "measured_net_usd": None, "dd_usd": -266.84,
         "evidence": "E4 falla 1,038% / 4 ops >1%", "risk": "bloqueada bajo A4"},
    ]

    carry_improvements = [
        {"rank": 1, "change": "Salir al romper E4 (x_t <= 5%)",
         "expected_net_usd": 5487.53, "capital_usd": 50000.0, "return_pct": 10.98,
         "anchor": "E4/E5; primera ruptura 2024-11-22, 24 dias antes de liquidar",
         "status": "regla nueva -> pre-registro"},
        {"rank": 2, "change": "Wallet 37.556 con N=25.000",
         "expected_net_usd": 10535.50, "capital_usd": 62556.0, "return_pct": 16.84,
         "anchor": "W0/N >= 1,502240 (E4 en r=2,703845, f=0,352492)",
         "status": "post-hoc -> pre-registro"},
        {"rank": 3, "change": "N=16.641,81 con wallet 25.000",
         "expected_net_usd": 7013.19, "capital_usd": 50000.0, "return_pct": 14.03,
         "anchor": "mismo requisito E4, notional recortado",
         "status": "post-hoc -> pre-registro"},
        {"rank": 4, "change": "Funding sobre notional perp (q_p*P_t)",
         "expected_net_usd": -1828.25, "capital_usd": None, "return_pct": None,
         "anchor": "F_corr vs GO fijo; E7",
         "status": "implementado en este OOS"},
        {"rank": 5, "change": "E8/basis como diagnostico",
         "expected_net_usd": None, "capital_usd": None, "return_pct": None,
         "anchor": "f_T=0,4241 -> E8 liga; basis observado +0,03%",
         "status": "diagnostico"},
    ]

    result = {
        "schema": "mision-8765-20261205-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mission": "Valorar la config manual del 8765 frente a la original y ejecutar el OOS carry full-P&L pre-registrado.",
        "verdict": {
            "bot": "NO_CHANGE",
            "bot_reason": "Delta +820,18 USD no concluyente (p=0,73/0,74); DD +86,64; ambos brazos negativos ex-W4.",
            "carry": carry["decision"],
            "carry_reason": "Liquidacion 2024-12-16 con r=2,260533; fallan E3/E4/E5; funding y basis no son el problema.",
        },
        "bot": {
            "config_sha256": "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c",
            "api_equals_disk": True,
            "window": cierre["scope"],
            "aggregate": {
                "original": slim("original"),
                "live": slim("live"),
                "delta": cierre["delta"],
            },
            "windows": cierre["windows"],
            "sessions": {
                "count": len(session_rows),
                "live_wins": sum(1 for item in session_rows if item["delta"] > 0),
                "original_wins": sum(1 for item in session_rows if item["delta"] < 0),
                "ties": sum(1 for item in session_rows if item["delta"] == 0),
                "csv": "reports/mision_final_20261205/COMPARACION_SESIONES_20261205.csv",
                "top_10_by_abs_delta": top,
            },
            "monthly": monthly_rows,
            "common_signals": {
                "count": 32,
                "original_pnl_usd": 2019.18,
                "live_pnl_usd": -661.56,
                "delta_usd": -2680.74,
                "non_common_pnl_usd": 3500.92,
                "source": "INFORME_CONSOLIDADO_20261205.md §5",
            },
            "bootstrap": {
                "p_two_sided": [0.7266, 0.7354],
                "ci95_includes_zero": True,
                "source": "INFORME_CONSOLIDADO_20261205.md §5",
            },
            "ex_w4": {"live_net_usd": -1120.36, "original_net_usd": -1372.68},
            "verdict": "No cambiar el 8765; cualquier mejora va a forward pre-registrado.",
        },
        "carry": {
            "prereg_id": carry["prereg_id"],
            "freeze_sha256": carry["freeze_sha256"],
            "manifest_sha256": carry["manifest_sha256"],
            "gates_exit": {"v1": freeze["gates"]["v1"]["exit_code"], "v2": freeze["gates"]["v2"]["exit_code"]},
            "window": carry["window"],
            "funding": {
                "gross_usd": carry["funding_gross_usd"],
                "net_usd": carry["funding_net_usd"],
                "first_mark_usd": carry["funding_first_mark_usd"],
                "go_fixed_notional_usd": carry["funding_fixed_notional_go_usd"],
                "drift_vs_go_usd": carry["funding_drift_vs_go_usd"],
            },
            "basis_residual_usd": carry["basis_residual_usd"],
            "terminal": carry["terminal"],
            "liquidation": carry["liquidation"],
            "dd": {"usd": carry["dd_usd"], "pct": carry["dd_pct_capital"], "mark": carry["dd_mark_utc"]},
            "yearly": carry["yearly"],
            "gates": carry["gates"],
            "gates_passed": carry["gates_passed"],
            "gates_failed": carry["gates_failed"],
            "decision": carry["decision"],
            "series": carry["series"],
            "counterfactual": {
                "note": "Sensibilidad post-hoc sobre las 5.385 marcas; no es OOS ni cambia el veredicto.",
                "funding_total_usd": 10602.79,
                "f_T": 0.424112,
                "basis_total_usd": 7.71,
                "net_hold_usd": 10535.50,
                "max_r": 2.703845,
                "max_r_mark": "2025-10-06T16:00:00Z",
                "max_r_f": 0.352492,
                "e4_requirement_w0_over_n": 1.5022400101957103,
                "wallet_for_e4_with_n_25000_usd": 37556.00,
                "n_for_e4_with_wallet_25000_usd": 16641.81,
                "liq_requirement_w0_over_n": 1.3663718192168932,
                "wallet_for_liq_with_n_25000_usd": 34159.30,
                "n_for_liq_with_wallet_25000_usd": 18296.63,
                "exit_at_first_e4_usd": 5487.53,
                "exit_at_first_e4_mark": "2024-11-22T00:00:00Z",
                "exit_at_first_e4_wallet_usd": 2342.62,
            },
        },
        "improvements": {"bot": bot_improvements, "carry": carry_improvements},
        "invalidation": {
            "first_oos": "INVALIDADO: perp duplicado del spot por colision de cache (5.295/5.385 opens identicos).",
            "evidence": "reports/carry_full_pnl_20261205/INVALIDACION_OOS_20261205.md",
            "archived": "reports/carry_full_pnl_20261205/invalidado_20261205/",
            "valid_oos": "18:08:12Z, freeze c0b29ddf..., 3.241 marcas hasta la liquidacion.",
            "sequence": [
                "build #1; gate v1 PASS; gate v2 FAIL D7 (30 archivos spot 2026-11)",
                "correccion D7: un modo de fuente por mes; gate v2 PASS; freeze #1 11bc9a85... 18:04:20Z",
                "OOS intento 1 abortado por A4 (applicable dentro de all()); sin resultado",
                "OOS intento 2 18:04:45Z: liquidacion 2024-12-16, neto 6.469,93, basis 0 -> invalido",
                "deteccion: 5.295/5.385 opens identicos; ZIP 2022-01 46.216,93 vs 46.210,57",
                "rebuild: 5.384/5.385 opens distintos; gates v1/v2 PASS; freeze #2 c0b29ddf... 18:08:07Z",
                "OOS valido 18:08:12Z, una sola pasada, 3.241 marcas, NO-GO",
            ],
            "gate_v2_d7": "La primera version exigia un archivo por mes; 2026-11 spot usa 30 diarios reales. Se corrigio a un solo modo (mensual o diario) por mes, sin mezcla ni imputacion.",
        },
        "wallet_convention": {
            "liquidation_wallet_usd": -325.99,
            "floor_at_zero": True,
            "net_equity_identity_usd": 6469.93,
            "net_pure_carry_usd": 6143.94,
            "writeoff_usd": 325.99,
            "note": "El neto del informe usa la identidad de equity con suelo en 0; la lectura conservadora (hueco como pasivo) es 6.143,94. El veredicto no depende de la convencion.",
        },
        "post_freeze": {
            "executed_copies": "reports/carry_full_pnl_20261205/ejecutado_20261205/",
            "executed_hashes": {
                "builder": "bf929d0072d7d53f5e900639c13b9bc9887d02c26f3618b84a34dd6cfefe08af",
                "gate_v2": "59dd11dacb79657fda3b8d5eb6cce9c8e43dc63d8e9737cf6227797ffd0d5f4b",
                "runner": "2d26e7cf1746801698f88f3d19506d65903a132bdbda22ae0e244da61345fa83",
                "freeze": "3e9e678d2a301d2cf0ebb8ee6302b0df1a31aaf27adb80b4d8d9f91cebe52f1c",
            },
            "live_hashes": {
                "builder": "6368c0bfaeca945bccff3c078a266285efc6214db06b853820e68c00aff79534",
                "gate_v2": "ab389d4466af97a6bf33f330c8d697bc513452d6596bc25a56f9810f1f26dcf8",
                "runner": "143d2f2087d0b8913a96f4bdcd15c4f3f59903e1a3f941ec02ac5c009feb0d1f",
            },
            "simplification": "cosmetica; entry[market] del builder revertido; gate/runner sin cambios de logica; builder/gate/OOS no re-ejecutados; el freeze sigue apuntando a las copias ejecutadas",
            "equivalence": {
                "gate_v2": {
                    "executed_sha256": "59dd11dacb79657fda3b8d5eb6cce9c8e43dc63d8e9737cf6227797ffd0d5f4b",
                    "live_sha256": "ab389d4466af97a6bf33f330c8d697bc513452d6596bc25a56f9810f1f26dcf8",
                    "manifest": "reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json",
                    "exit_codes": [0, 0],
                    "checks": "6/6 PASS",
                    "stdout_identical": True,
                    "stderr_identical": True,
                    "stdout_sha256": "cdc71230770e3f9f684999e444936b4b05b53e584f22cc4b36a96774349134b9",
                    "sealed_log": "cp1252; texto identico tras iconv",
                },
                "d7": {
                    "corpus_names": 20981,
                    "classifier_mismatches": 1,
                    "mismatch_type": "nombre mensual + salto de linea final; inalcanzable por el chequeo known previo",
                    "d7_visible_mismatches": 0,
                    "archived_rows": 10770,
                    "archived_class_mismatches": 0,
                    "per_month_modes_identical": True,
                },
                "builder": {
                    "entry_market_reverted": True,
                    "parse_zip_write_series_build_market_identical": True,
                    "status_unused": True,
                    "fetch_cache_bytes_identical": True,
                    "full_builder_rerun": False,
                    "full_rerun_reason": "sin ZIPs archivados; requeriria red, prohibida",
                },
                "runner": {
                    "IM_RATE_unused": True,
                    "freeze_return_unused": True,
                    "verify_freeze_identical": True,
                    "dead_line_noop": True,
                    "archived_identities": "todas PASS",
                    "oos_rerun": False,
                },
            },
            "note": "reports/carry_full_pnl_20261205/POST_FREEZE_AJUSTES_20261205.md",
        },
        "prereg_prospective": {
            "id": "CARRY-E4-EXIT-20261205-01",
            "revision": 1,
            "status": "DRAFT_PROSPECTIVE",
            "signed": False,
            "execution_authorized": False,
            "executed": False,
            "window": "2026-12-01T00:00:00Z..2028-11-30T16:00:00Z",
            "marks": 2193,
            "arms": ["A: salir al primer x<=5% (primaria)", "B: wallet 40.000, N=25.000, W0/N=1,6", "B2: N=15.625, wallet 25.000, W0/N=1,6"],
            "data_phase": "BLOCKED_UNTIL_WINDOW_CLOSES",
            "note": "No ejecutado; sin datos de la ventana; no se usa como OOS del estudio previo.",
        },
        "isolation": {
            "live_pid": 16016,
            "live_port": 8765,
            "live_config_sha256": "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c",
            "live_db_mtime": "2026-11-26 00:24",
            "data_db_mtime": "2026-11-23 19:53",
            "holdout_used": False,
            "forward_paper_touched": False,
            "m2": "detenido bajo A4",
            "line_022": "cerrada",
            "head": "58beff9",
            "commits": "ninguno",
        },
        "artifacts": [
            artifact(CARRY / "PRE_REGISTRO_CARRY_FULL_PNL_20261205.md", "pre-registro MD"),
            artifact(CARRY / "PRE_REGISTRO_CARRY_FULL_PNL_20261205.json", "pre-registro JSON"),
            artifact(CARRY / "FIRMA_CARRY_FULL_PNL_20261205.json", "firma"),
            artifact(CARRY / "MANIFEST_CARRY_FULL_PNL_20261205.json", "manifiesto"),
            artifact(CARRY / "KLINES_SOURCES_20261205.json", "procedencia klines"),
            artifact(CARRY / "SERIE_SPOT_8H_2022_2026.csv", "serie spot"),
            artifact(CARRY / "SERIE_PERP_8H_2022_2026.csv", "serie perp"),
            artifact(CARRY / "GATE_V1.log", "gate v1 log"),
            artifact(CARRY / "GATE_V2.log", "gate v2 log"),
            artifact(CARRY / "FREEZE_CARRY_FULL_PNL_20261205.json", "freeze"),
            artifact(CARRY / "RESULTADOS_CARRY_FULL_PNL_20261205.json", "resultados OOS"),
            artifact(CARRY / "INFORME_CARRY_FULL_PNL_20261205.md", "informe OOS"),
            artifact(CARRY / "SERIE_BASIS_20261205.csv", "serie basis"),
            artifact(CARRY / "SERIE_GATES_20261205.csv", "serie gates"),
            artifact(CARRY / "INVALIDACION_OOS_20261205.md", "invalidacion"),
            artifact(CIERRE / "RESULTADOS_20261205.json", "ledger bot"),
            artifact(CIERRE / "INFORME_CONSOLIDADO_20261205.md", "informe bot"),
            artifact(CARRY / "POST_FREEZE_AJUSTES_20261205.md", "ajustes post-freeze"),
            artifact(CARRY / "ejecutado_20261205/build_carry_full_pnl_20261205.py", "builder ejecutado"),
            artifact(CARRY / "ejecutado_20261205/btc_full_pnl_quality_gate.py", "gate v2 ejecutado"),
            artifact(CARRY / "ejecutado_20261205/run_carry_full_pnl_20261205.py", "runner ejecutado"),
            artifact(CARRY / "ejecutado_20261205/freeze_carry_full_pnl_20261205.py", "freeze script ejecutado"),
            artifact(ROOT / "reports/carry_e4_exit_prereg_20261205/PRE_REGISTRO_CARRY_E4_EXIT_20261205.md", "pre-registro prospectivo MD"),
            artifact(ROOT / "reports/carry_e4_exit_prereg_20261205/PRE_REGISTRO_CARRY_E4_EXIT_20261205.json", "pre-registro prospectivo JSON"),
            artifact(ROOT / "reports/carry_e4_exit_prereg_20261205/SHA256SUMS", "sello pre-registro"),
            artifact(MISION / "COMPARACION_SESIONES_20261205.csv", "sesiones bot"),
            artifact(MISION / "INFORME_MISION_20261205.md", "informe mision"),
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OUT {OUT.relative_to(ROOT)} sha256={sha256(OUT)} bytes={OUT.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
