#!/usr/bin/env python3
"""Unica pasada OOS del carry delta-neutral full-P&L (CARRY-FULL-PNL-20261205-01).

Exige el freeze pre-ejecucion y los dos gates en exit 0. Se niega a correr dos
veces. No toca 8765, la config viva, la DB ni el holdout.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_full_pnl_20261205"
MANIFEST = OUT / "MANIFEST_CARRY_FULL_PNL_20261205.json"
FREEZE = OUT / "FREEZE_CARRY_FULL_PNL_20261205.json"
PREREG_MD = OUT / "PRE_REGISTRO_CARRY_FULL_PNL_20261205.md"
PREREG_JSON = OUT / "PRE_REGISTRO_CARRY_FULL_PNL_20261205.json"
FIRMA = OUT / "FIRMA_CARRY_FULL_PNL_20261205.json"
SPOT = OUT / "SERIE_SPOT_8H_2022_2026.csv"
PERP = OUT / "SERIE_PERP_8H_2022_2026.csv"
FUNDING = ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv"
RESULTS = OUT / "RESULTADOS_CARRY_FULL_PNL_20261205.json"
REPORT = OUT / "INFORME_CARRY_FULL_PNL_20261205.md"
BASIS = OUT / "SERIE_BASIS_20261205.csv"
GATES_SERIES = OUT / "SERIE_GATES_20261205.csv"

N = 25_000.0
CAPITAL = 50_000.0
COST_1X = 75.0
COST_2X = 150.0
SPOT_COST = 37.5
PERP_COST = 37.5
MM_RATE = 0.005
SHOCKS = (0.05, 0.10, 0.20, 0.30)
F_GO_RATE = 0.32212335000000003
F_GO_GROSS = 8053.08
E8_FLOOR = 0.003 - F_GO_RATE
SERIES_HEADER = [
    "open_time_utc",
    "open_time_ms",
    "S_t",
    "P_t",
    "basis_t",
    "perp_notional_usd",
    "funding_rate",
    "funding_increment_usd",
    "funding_cum_usd",
    "spot_pnl_usd",
    "perp_pnl_usd",
    "basis_residual_usd",
    "wallet_usd",
    "mm_usd",
    "equity_total_usd",
    "liq_distance_pct",
    "liquidation_flag",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def money(x: float) -> str:
    return f"{x:,.2f}"


def verify_freeze() -> dict:
    if not FREEZE.is_file():
        raise SystemExit("ABORT: no hay freeze")
    if RESULTS.exists():
        raise SystemExit("ABORT: ya existe RESULTADOS; pasada unica consumida")
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    if not freeze["oos"]["authorized"] or freeze["oos"]["executed"]:
        raise SystemExit("ABORT: freeze no autoriza la pasada")
    for gate in ("v1", "v2"):
        if freeze["gates"][gate]["exit_code"] != 0:
            raise SystemExit(f"ABORT: {gate} no verde en el freeze")
    checks = {
        "prereg.md": (PREREG_MD, freeze["prereg"]["md"]["sha256"]),
        "prereg.json": (PREREG_JSON, freeze["prereg"]["json"]["sha256"]),
        "firma": (FIRMA, freeze["prereg"]["firma"]["sha256"]),
        "manifest": (MANIFEST, freeze["manifest"]["sha256"]),
        "spot": (SPOT, freeze["inputs"]["spot_series"]["sha256"]),
        "perp": (PERP, freeze["inputs"]["perp_series"]["sha256"]),
        "funding": (FUNDING, freeze["inputs"]["funding_series"]["sha256"]),
    }
    for name, (path, expected) in checks.items():
        if not path.is_file() or sha256(path) != expected:
            raise SystemExit(f"ABORT: {name} no coincide con el freeze")
    return freeze


def main() -> int:
    verify_freeze()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    with FUNDING.open(encoding="utf-8", newline="") as fh:
        funding_rows = list(csv.DictReader(fh))
    funding = {int(r["funding_time_ms"]): float(r["funding_rate"]) for r in funding_rows}

    def load_series(path: Path) -> list[dict]:
        with path.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        return [
            {"ms": int(r["open_time_ms"]), "p": float(r["open"]), "iso": r["open_time_utc"]}
            for r in rows
        ]

    spot = load_series(SPOT)
    perp = load_series(PERP)
    if not (len(spot) == len(perp) == len(funding) == 5385):
        raise SystemExit("ABORT A3: conteos distintos")
    for s, p in zip(spot, perp):
        if s["ms"] != p["ms"]:
            raise SystemExit(f"ABORT A3: desalineacion en {s['iso']}")
    if [s["ms"] for s in spot] != [int(r["funding_time_ms"]) for r in funding_rows]:
        raise SystemExit("ABORT A3: funding desalineado")
    if spot[0]["ms"] != 1640995200000 or spot[-1]["ms"] != 1796054400000:
        raise SystemExit("ABORT A3: extremos de ventana inesperados")

    S0, P0 = spot[0]["p"], perp[0]["p"]
    if S0 <= 0 or P0 <= 0:
        raise SystemExit("ABORT A4: precios iniciales no positivos")
    q_s = N / S0
    q_p = N / P0

    rows: list[dict] = []
    wallet = N - PERP_COST
    funding_cum = 0.0
    funding_first = None
    peak = None
    dd_usd = 0.0
    dd_mark = None
    min_x = math.inf
    min_x_mark = None
    liquidation = None
    funding_by_year: dict[int, float] = defaultdict(float)
    shock_counts = {s: 0 for s in SHOCKS}
    shock_first = {s: None for s in SHOCKS}

    for index, (s_row, p_row) in enumerate(zip(spot, perp)):
        S_t, P_t = s_row["p"], p_row["p"]
        if S_t <= 0 or P_t <= 0:
            raise SystemExit(f"ABORT A4: precio no positivo en {s_row['iso']}")
        rate = funding[s_row["ms"]]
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
            raise SystemExit(f"ABORT A4: wallet/MM no finito en {s_row['iso']}")
        notional = q_p * P_t
        ratio = wallet / notional
        x = (ratio - MM_RATE) / (1.0 + MM_RATE)
        year = int(s_row["iso"][:4])
        funding_by_year[year] += increment

        if mm >= wallet:
            equity = q_s * S_t - SPOT_COST
            rows.append(
                {
                    "iso": s_row["iso"],
                    "ms": s_row["ms"],
                    "S": S_t,
                    "P": P_t,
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
                    "flag": 1,
                }
            )
            liquidation = {
                "mark_utc": s_row["iso"],
                "marks_survived": index,
                "wallet_at_liquidation": wallet,
                "liquidation_wallet_writeoff_usd": wallet,
                "liquidation_pnl_pct_over_entry": (P_t / P0 - 1) * 100.0,
                "liquidation_basis_pct": (P_t / S_t - 1) * 100.0,
                "perp_close": P_t,
                "spot_close": S_t,
            }
            if peak is None:
                peak = equity
            if peak - equity > dd_usd:
                dd_usd = peak - equity
                dd_mark = s_row["iso"]
            break

        equity = q_s * S_t - SPOT_COST + wallet
        rows.append(
            {
                "iso": s_row["iso"],
                "ms": s_row["ms"],
                "S": S_t,
                "P": P_t,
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
            }
        )
        if x < min_x:
            min_x = x
            min_x_mark = s_row["iso"]
        for shock in SHOCKS:
            if mm * (1.0 + shock) >= wallet - notional * shock:
                shock_counts[shock] += 1
                if shock_first[shock] is None:
                    shock_first[shock] = s_row["iso"]
        if peak is None:
            peak = equity
        peak = max(peak, equity)
        if peak - equity > dd_usd:
            dd_usd = peak - equity
            dd_mark = s_row["iso"]

    last = rows[-1]
    S_T, P_T = last["S"], last["P"]
    equity_final = last["equity"]
    net_1x = equity_final - CAPITAL
    funding_gross = funding_cum
    basis_res_T = last["basis_res"]
    spot_pnl_T = last["spot"]
    perp_pnl_T = last["perp"]
    costs_1x = COST_1X
    costs_2x = COST_2X
    net_2x = net_1x - (COST_2X - COST_1X)

    # Identidad de equity y de neto.
    identity_net = funding_gross + basis_res_T - costs_1x
    if liquidation:
        identity_net = (
            funding_gross + basis_res_T - costs_1x - liquidation["liquidation_wallet_writeoff_usd"]
        )
    if abs(net_1x - identity_net) > 0.01:
        raise SystemExit(f"ABORT A4: identidad de neto rota {net_1x} != {identity_net}")

    # Atribucion anual.
    last_by_year: dict[int, dict] = {}
    for row in rows:
        last_by_year[int(row["iso"][:4])] = row
    years = sorted(last_by_year)
    basis_delta: dict[int, float] = {}
    previous = 0.0
    for year in years:
        basis_delta[year] = last_by_year[year]["basis_res"] - previous
        previous = last_by_year[year]["basis_res"]
    costs_by_year = defaultdict(float)
    costs_by_year[years[0]] += SPOT_COST
    costs_by_year[years[-1]] += PERP_COST
    yearly = []
    for year in years:
        row = last_by_year[year]
        costs_y = costs_by_year.get(year, 0.0)
        net_y = funding_by_year[year] + basis_delta[year] - costs_y
        if liquidation and year == int(liquidation["mark_utc"][:4]):
            net_y -= liquidation["liquidation_wallet_writeoff_usd"]
        yearly.append(
            {
                "year": year,
                "last_mark_utc": row["iso"],
                "funding_usd": funding_by_year[year],
                "basis_delta_usd": basis_delta[year],
                "costs_usd": costs_y,
                "net_usd": net_y,
                "positive": net_y > 0,
            }
        )
    if abs(sum(item["net_usd"] for item in yearly) - net_1x) > 0.01:
        raise SystemExit("ABORT A4: atribucion anual no cuadra")

    r_T = P_T / P0
    s_T = S_T / S0
    f_T = funding_gross / N
    b_T = s_T - r_T
    net_go = F_GO_GROSS + basis_res_T - costs_1x
    if liquidation:
        net_go = net_go - liquidation["liquidation_wallet_writeoff_usd"]
    min_x_pct = min_x * 100.0
    entry_x = rows[0]["x"]
    dd_pct = dd_usd / CAPITAL * 100.0

    # Equivalencias algebraicas exigidas por el contrato. Solo valen en la
    # rama sin liquidacion (los umbrales suponen esa rama).
    equivalence = {
        "applicable": liquidation is None,
        "E7": abs((funding_gross - costs_1x > 0) - (f_T > 0.003)) == 0,
    }
    if liquidation is None:
        equivalence["E1"] = abs((net_1x > 0) - (b_T > 0.003 - f_T)) == 0
        equivalence["E2"] = abs((net_2x > 0) - (b_T > 0.006 - f_T)) == 0
        equivalence["E8"] = abs((net_go > 0) - (b_T > E8_FLOOR)) == 0
    else:
        equivalence["E1"] = None
        equivalence["E2"] = None
        equivalence["E8"] = None
    if not all(
        value is not False for key, value in equivalence.items() if key != "applicable"
    ):
        raise SystemExit(f"ABORT A4: equivalencias algebraicas rotas: {equivalence}")

    gates = {
        "E1_net_positive": {"pass": net_1x > 0, "value_usd": net_1x, "threshold": 0.0},
        "E2_cost_stress": {"pass": net_2x > 0, "value_usd": net_2x, "threshold": 0.0},
        "E3_drawdown": {
            "pass": dd_pct <= 10.0 and liquidation is None,
            "dd_usd": dd_usd,
            "dd_pct": dd_pct,
            "limit_pct": 10.0,
            "liquidation": liquidation is not None,
        },
        "E4_liquidation_distance": {
            "pass": min_x_pct > 5.0 and liquidation is None,
            "min_pct": min_x_pct,
            "min_mark_utc": min_x_mark,
            "threshold_pct": 5.0,
        },
        "E5_shock_5pct": {
            "pass": shock_counts[0.05] == 0 and liquidation is None,
            "liquidations": shock_counts[0.05],
            "first_mark_utc": shock_first[0.05],
        },
        "E6_yearly": {
            "pass": sum(1 for item in yearly if item["positive"]) >= 3,
            "positive_years": sum(1 for item in yearly if item["positive"]),
            "years": len(yearly),
            "threshold": 3,
        },
        "E7_funding_positive": {
            "pass": funding_gross - costs_1x > 0,
            "value_usd": funding_gross - costs_1x,
            "threshold_usd": 0.0,
        },
        "E8_funding_go_sensitivity": {
            "pass": net_go > 0,
            "net_go_usd": net_go,
            "threshold_usd": 0.0,
        },
    }
    failed = [key for key, value in gates.items() if not value["pass"]]
    decision = "GO_ECONOMIC" if not failed else "NO-GO"
    if liquidation:
        decision = "NO-GO"

    # Serie de gates marca por marca (auditoria derivada).
    gate_lines = [
        "open_time_utc,open_time_ms,r_t,s_t,b_t,f_t,e1_threshold_b,e2_threshold_b,"
        "e4_r_max,e4_ok,e5_ok,liquidation_flag"
    ]
    for row in rows:
        r_t = row["P"] / P0
        s_t = row["S"] / S0
        f_t = row["funding"] / N
        b_t = s_t - r_t
        r_max = (1.9985 + f_t) / 1.05525
        gate_lines.append(
            ",".join(
                [
                    row["iso"],
                    str(row["ms"]),
                    f"{r_t:.12f}",
                    f"{s_t:.12f}",
                    f"{b_t:.12f}",
                    f"{f_t:.12f}",
                    f"{0.003 - f_t:.12f}",
                    f"{0.006 - f_t:.12f}",
                    f"{r_max:.12f}",
                    "1" if r_t < r_max else "0",
                    "1" if row["flag"] == 0 and r_t < r_max else "0",
                    str(row["flag"]),
                ]
            )
        )
    GATES_SERIES.write_text("\n".join(gate_lines) + "\n", encoding="utf-8", newline="\n")

    series = [",".join(SERIES_HEADER)]
    for row in rows:
        series.append(
            ",".join(
                [
                    row["iso"],
                    str(row["ms"]),
                    f"{row['S']:.8f}",
                    f"{row['P']:.8f}",
                    f"{row['basis']:.12f}",
                    f"{row['notional']:.2f}",
                    f"{row['rate']:.12f}",
                    f"{row['inc']:.6f}",
                    f"{row['funding']:.6f}",
                    f"{row['spot']:.6f}",
                    f"{row['perp']:.6f}",
                    f"{row['basis_res']:.6f}",
                    f"{row['wallet']:.6f}",
                    f"{row['mm']:.6f}",
                    f"{row['equity']:.6f}",
                    f"{row['x']:.6f}",
                    str(row["flag"]),
                ]
            )
        )
    BASIS.write_text("\n".join(series) + "\n", encoding="utf-8", newline="\n")

    result = {
        "schema": "carry-full-pnl-oos-20261205-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prereg_id": "CARRY-DN-FULL-PNL-20261205-01",
        "freeze_sha256": sha256(FREEZE),
        "manifest_sha256": sha256(MANIFEST),
        "window": {
            "start": rows[0]["iso"],
            "end": rows[-1]["iso"],
            "marks": len(rows),
            "expected_marks": 5385,
            "truncated": liquidation is not None,
        },
        "funding_on_perp_notional_usd": funding_gross,
        "funding_gross_usd": funding_gross,
        "funding_net_usd": funding_gross - costs_1x,
        "funding_fixed_notional_go_usd": F_GO_GROSS,
        "funding_drift_vs_go_usd": funding_gross - F_GO_GROSS,
        "funding_first_mark_usd": funding_first,
        "spot_pnl_usd": spot_pnl_T,
        "perp_pnl_usd": perp_pnl_T,
        "basis_residual_usd": basis_res_T,
        "costs_1x_usd": costs_1x,
        "costs_2x_usd": costs_2x,
        "net_1x_usd": net_1x,
        "net_2x_usd": net_2x,
        "return_on_capital_pct": net_1x / CAPITAL * 100.0,
        "return_on_leg_notional_pct": net_1x / N * 100.0,
        "return_on_initial_equity_pct": net_1x / (CAPITAL - COST_1X) * 100.0,
        "dd_usd": dd_usd,
        "dd_pct_capital": dd_pct,
        "dd_mark_utc": dd_mark,
        "wallet_perp_usd": last["wallet"],
        "wallet_min_usd": min(row["wallet"] for row in rows),
        "mm_max_usd": max(row["mm"] for row in rows),
        "effective_leverage_perp": q_p * P0 / N,
        "notional_over_wallet_at_entry": q_p * P0 / (N - PERP_COST),
        "liq_distance_min_pct": min_x_pct,
        "liq_distance_min_mark_utc": min_x_mark,
        "liq_distance_at_entry_pct": entry_x,
        "shocks": {
            f"{int(s * 100)}pct": {
                "liquidations": shock_counts[s],
                "first_mark_utc": shock_first[s],
            }
            for s in SHOCKS
        },
        "liquidation": liquidation,
        "liquidation_wallet_writeoff_usd": (
            liquidation["liquidation_wallet_writeoff_usd"] if liquidation else 0.0
        ),
        "yearly": yearly,
        "terminal": {
            "r_T": r_T,
            "s_T": s_T,
            "b_T": b_T,
            "f_T": f_T,
            "e1_threshold_b": 0.003 - f_T,
            "e2_threshold_b": 0.006 - f_T,
            "e7_threshold_f": 0.003,
            "e8_threshold_b": E8_FLOOR,
            "max_r_allowed_by_E4": (1.9985 + f_T) / 1.05525,
            "r_liquidation": (1.9985 + f_T) / 1.005,
            "basis_min_pct": min(row["basis"] for row in rows) * 100.0,
            "basis_max_pct": max(row["basis"] for row in rows) * 100.0,
            "basis_mean_pct": sum(row["basis"] for row in rows) / len(rows) * 100.0,
            "delta_drift_max_usd": max(
                abs(N * ((row["S"] / S0) - (row["P"] / P0))) for row in rows
            ),
        },
        "equivalence_checks": equivalence,
        "gates": gates,
        "gates_passed": len(gates) - len(failed),
        "gates_failed": failed,
        "decision": decision,
        "series": {
            "basis_path": str(BASIS.relative_to(ROOT)).replace("\\", "/"),
            "basis_sha256": sha256(BASIS),
            "basis_rows": len(rows),
            "gates_path": str(GATES_SERIES.relative_to(ROOT)).replace("\\", "/"),
            "gates_sha256": sha256(GATES_SERIES),
            "gates_rows": len(rows),
        },
        "inputs": {
            "spot_sha256": sha256(SPOT),
            "perp_sha256": sha256(PERP),
            "funding_sha256": sha256(FUNDING),
            "funding_rate_sum": sum(float(r["funding_rate"]) for r in funding_rows),
            "funding_negative_slots": sum(1 for r in funding_rows if float(r["funding_rate"]) < 0),
        },
        "limitations": [
            "Precios open de velas 8h; no order book ni fills reales.",
            "Funding con el open 8h como proxy del mark price en el timestamp.",
            "Una entrada y una salida; sin rebalanceo; delta deriva con el basis.",
            "Margen aislado; sin cross-margin, ADL ni fondo de seguro.",
            "La primera marca incluye el primer funding por convencion y se reporta aislada.",
            "OOS de backtest; no autoriza despliegue.",
        ],
    }
    RESULTS.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Carry delta-neutral BTCUSDT — P&L neto consolidado (OOS unico)",
        "",
        f"**Pre-registro:** `{manifest['manifest_id']}` rev. 4 + AMEND-01, firmado.  ",
        f"**Freeze:** `{FREEZE.name}` `{result['freeze_sha256']}`.  ",
        f"**Ventana:** {rows[0]['iso']} .. {rows[-1]['iso']} ({len(rows)} marcas).  ",
        "**Naturaleza:** backtest OOS pre-registrado; no autoriza live.",
        "",
        "## 1. Datos y gates",
        "",
        "| Paso | Resultado | Evidencia |",
        "|---|---|---|",
        "| Serie spot 8h | 5.385 filas, 88 archivos (2026-11 diario) | `SERIE_SPOT_8H_2022_2026.csv` |",
        "| Serie perp 8h | 5.385 filas, 59 archivos | `SERIE_PERP_8H_2022_2026.csv` |",
        "| Gate v1 funding | PASS exit 0 | `GATE_V1.log` |",
        "| Gate v2 full | PASS exit 0 | `GATE_V2.log` |",
        "| Freeze | previo al OOS | `FREEZE_CARRY_FULL_PNL_20261205.json` |",
        "",
        "## 2. P&L",
        "",
        "| Concepto | USD |",
        "|---|---:|",
        f"| Funding sobre notional perp | {money(funding_gross)} |",
        f"| Residual de basis | {money(basis_res_T)} |",
        f"| Costes 1x | −{money(costs_1x)} |",
        f"| **Neto 1x** | **{money(net_1x)}** |",
        f"| Costes 2x | −{money(costs_2x)} |",
        f"| **Neto 2x** | **{money(net_2x)}** |",
        f"| Retorno sobre 50.000 | {result['return_on_capital_pct']:.2f}% |",
        f"| DD máximo | {money(dd_usd)} ({dd_pct:.2f}%) |",
        "",
        "## 3. Gates",
        "",
        "| Gate | Resultado | Valor |",
        "|---|---|---|",
    ]
    for key, value in gates.items():
        mark = "PASS" if value["pass"] else "FAIL"
        lines.append(f"| {key} | {mark} | {json.dumps(value, ensure_ascii=False)} |")
    lines += [
        "",
        f"**Veredicto: {decision}**" + (f" (fallan: {', '.join(failed)})" if failed else ""),
        "",
        "## 4. Trayectoria",
        "",
        f"- r_T = {r_T:.6f}; s_T = {s_T:.6f}; b_T = {b_T:.6f}; f_T = {f_T:.6f}.",
        f"- Distancia de liquidación mínima: {min_x_pct:.2f}% en {min_x_mark}.",
        f"- Distancia al entrar (0+): {entry_x:.2f}%.",
        f"- Máximo múltiplo admitido por E4: {(1.9985 + f_T) / 1.05525:.4f}; "
        f"liquidación en {(1.9985 + f_T) / 1.005:.4f}.",
        f"- Liquidación: {json.dumps(liquidation, ensure_ascii=False)}.",
        "",
        "## 5. Atribución anual",
        "",
        "| Año | Funding | Δ basis | Costes | Neto |",
        "|---|---:|---:|---:|---:|",
    ]
    for item in yearly:
        lines.append(
            f"| {item['year']} | {money(item['funding_usd'])} | {money(item['basis_delta_usd'])} | "
            f"−{money(item['costs_usd'])} | {money(item['net_usd'])} |"
        )
    lines += [
        "",
        "## 6. Límites",
        "",
        *[f"- {text}" for text in result["limitations"]],
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    print(
        json.dumps(
            {
                "decision": decision,
                "net_1x": round(net_1x, 2),
                "net_2x": round(net_2x, 2),
                "dd_pct": round(dd_pct, 4),
                "min_x_pct": round(min_x_pct, 4),
                "funding": round(funding_gross, 2),
                "basis": round(basis_res_T, 2),
                "failed": failed,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print(f"OUT {RESULTS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
