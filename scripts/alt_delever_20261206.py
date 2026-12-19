#!/usr/bin/env python3
"""Contrafactual de la via simple que no esta en el backlog: de-lever simetrico.

Regla: cuando la distancia a liquidacion cae por debajo de `trigger`, se cierra
la misma fraccion de BTC en spot y en perp hasta restaurar `target`. No aporta
capital nuevo, no compra primas, mantiene delta neutro y solo paga fees.

Se mide sobre las 3.241 marcas selladas (misma ventana y mismo corte que el
NO-GO). No es OOS: es falsacion sobre la ventana ya vista.

Uso: python scripts/alt_delever_20261206.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_backlog_review_20261206"
BASE = ROOT / "reports" / "carry_full_pnl_20261205"
SPOT = BASE / "SERIE_SPOT_8H_2022_2026.csv"
PERP = BASE / "SERIE_PERP_8H_2022_2026.csv"
FUNDING = ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv"
RESULTS = BASE / "RESULTADOS_CARRY_FULL_PNL_20261205.json"

N = 25_000.0
CAPITAL = 50_000.0
COST_1X = 75.0
SPOT_COST = 37.5
PERP_COST = 37.5
MM_RATE = 0.005
FEE_RATE = 0.0015  # 37,5 / 25.000, el mismo coste por pata y lado del sello
MARKS = 3241
GENERATED_UTC = "2026-12-06T19:30:00Z"

TRIGGER_GRID = (0.08, 0.10, 0.12, 0.15)
TARGET_GRID = (0.20, 0.25, 0.30, 0.40)
HEADLINE = (0.10, 0.25)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_series(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return [
            {"ms": int(r["open_time_ms"]), "p": float(r["open"]), "iso": r["open_time_utc"]}
            for r in csv.DictReader(fh)
        ]


def load_funding() -> dict[int, float]:
    with FUNDING.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        tcol = next(c for c in fields if "time" in c and "ms" in c)
        rcol = next(c for c in fields if "rate" in c)
        return {int(r[tcol]): float(r[rcol]) for r in reader}


def simulate(
    spot: list[dict],
    perp: list[dict],
    funding: dict[int, float],
    trigger: float | None,
    target: float,
    horizon: int = MARKS,
) -> dict:
    S0, P0 = spot[0]["p"], perp[0]["p"]
    q_s = N / S0
    q_p = N / P0
    wallet = N - PERP_COST
    funding_cum = 0.0
    realized_spot = 0.0
    realized_perp = 0.0
    fees = 0.0
    events: list[dict] = []
    min_x = math.inf
    min_x_iso = None
    liquidated = None

    for index in range(min(horizon, len(spot))):
        s_row, p_row = spot[index], perp[index]
        S_t, P_t = s_row["p"], p_row["p"]
        rate = funding[s_row["ms"]]
        increment = rate * q_p * P_t
        funding_cum += increment

        perp_unreal = q_p * (P0 - P_t)
        notional = q_p * P_t
        wallet = N - PERP_COST + perp_unreal + funding_cum + realized_perp - fees
        mm = MM_RATE * notional
        ratio = wallet / notional if notional > 0 else -math.inf
        x = (ratio - MM_RATE) / (1.0 + MM_RATE)
        x_seen = x

        if mm >= wallet:
            liquidated = {
                "iso": s_row["iso"],
                "index": index,
                "wallet": round(wallet, 6),
                "mm": round(mm, 6),
            }
            break

        if x_seen < min_x:
            min_x, min_x_iso = x_seen, s_row["iso"]

        if trigger is not None and x_seen < trigger and notional > 0 and index + 1 < min(horizon, len(spot)):
            need_ratio = target * (1.0 + MM_RATE) + MM_RATE
            q_p_target = wallet / (P_t * need_ratio) if need_ratio > 0 else 0.0
            q_p_target = max(0.0, min(q_p_target, q_p))
            f = 1.0 - (q_p_target / q_p) if q_p > 0 else 0.0
            if f > 1e-6:
                dq_s = q_s * f
                dq_p = q_p * f
                sell_usd = dq_s * S_t
                buy_usd = dq_p * P_t
                fee = FEE_RATE * (sell_usd + buy_usd)
                realized_spot += dq_s * (S_t - S0)
                realized_perp += dq_p * (P0 - P_t)
                fees += fee
                q_s -= dq_s
                q_p -= dq_p
                wallet = N - PERP_COST + q_p * (P0 - P_t) + funding_cum + realized_perp - fees
                notional = q_p * P_t
                mm = MM_RATE * notional
                ratio = wallet / notional if notional > 0 else -math.inf
                x_after = (ratio - MM_RATE) / (1.0 + MM_RATE)
                x = x_after
                events.append(
                    {
                        "iso": s_row["iso"],
                        "x_before_pct": round(x_seen * 100, 4),
                        "x_after_pct": round(x_after * 100, 4),
                        "fraction_closed": round(f, 6),
                        "spot_sold_usd": round(sell_usd, 2),
                        "perp_bought_usd": round(buy_usd, 2),
                        "fee_usd": round(fee, 2),
                        "remaining_btc": round(q_p, 6),
                    }
                )
                if mm >= wallet:
                    liquidated = {
                        "iso": s_row["iso"],
                        "index": index,
                        "wallet": round(wallet, 6),
                        "mm": round(mm, 6),
                    }
                    break

    equity = (
        CAPITAL
        - COST_1X
        + funding_cum
        - fees
        + realized_spot
        + realized_perp
        + q_s * (spot[min(index, len(spot) - 1)]["p"] - S0)
        + q_p * (P0 - perp[min(index, len(perp) - 1)]["p"])
    )
    net = equity - CAPITAL
    last = spot[min(index, len(spot) - 1)]
    if liquidated is not None:
        net_sealed = q_s * spot[index]["p"] - SPOT_COST - CAPITAL
    else:
        net_sealed = net
    return {
        "trigger_pct": None if trigger is None else round(trigger * 100, 2),
        "target_pct": round(target * 100, 2),
        "liquidated": liquidated is not None,
        "liquidation": liquidated,
        "marks": index + 1,
        "end_utc": last["iso"],
        "min_distance_pct": round(min_x * 100, 4),
        "min_distance_utc": min_x_iso,
        "funding_usd": round(funding_cum, 6),
        "fees_usd": round(fees, 6),
        "net_usd": round(net, 6),
        "net_sealed_usd": round(net_sealed, 6),
        "return_on_capital_pct": round(net / CAPITAL * 100, 6),
        "events": events,
        "n_events": len(events),
        "remaining_btc": round(q_p, 6),
        "final_distance_pct": round(x * 100, 4),
    }


def main() -> int:
    spot = load_series(SPOT)
    perp = load_series(PERP)
    funding = load_funding()
    sealed = json.loads(RESULTS.read_text(encoding="utf-8"))

    baseline = simulate(spot, perp, funding, trigger=None, target=0.25)

    checks = []

    def check(name, value, expected, tol=1e-3):
        ok = abs(value - expected) <= tol
        checks.append({"check": name, "value": value, "expected": expected, "ok": ok})
        return ok

    check("baseline_liquidated", 1.0 if baseline["liquidated"] else 0.0, 1.0)
    ok_iso = baseline["liquidation"]["iso"] == sealed["liquidation"]["mark_utc"]
    checks.append(
        {
            "check": "baseline_liq_date",
            "value": baseline["liquidation"]["iso"],
            "expected": sealed["liquidation"]["mark_utc"],
            "ok": ok_iso,
        }
    )
    check("baseline_marks", float(baseline["marks"]), 3241.0, 0.0)
    check("baseline_funding", baseline["funding_usd"], 6224.826889, 1e-3)
    check("baseline_net_economic", baseline["net_usd"], 6143.937820, 1e-3)
    check("baseline_net_sealed", baseline["net_sealed_usd"], sealed["net_1x_usd"], 1e-3)
    check("baseline_min_distance", baseline["min_distance_pct"], 0.5987802687509092, 1e-4)

    grid = []
    for trig in TRIGGER_GRID:
        for targ in TARGET_GRID:
            if targ <= trig:
                continue
            grid.append(simulate(spot, perp, funding, trigger=trig, target=targ))

    headline = next(r for r in grid if r["trigger_pct"] == HEADLINE[0] * 100 and r["target_pct"] == HEADLINE[1] * 100)

    funding_lost = baseline["funding_usd"] - headline["funding_usd"]
    payload = {
        "schema": "carry-alt-delever-20261206-1",
        "id": "CARRY-ALT-DELEVER-20261206-01",
        "generated_utc": GENERATED_UTC,
        "nature": "contrafactual de falsacion sobre la ventana sellada; no es OOS ni autoriza despliegue",
        "rule": {
            "name": "de-lever simetrico por distancia de margen",
            "trigger": "x < 10 %",
            "action": "cerrar la misma fraccion de BTC en spot y perp hasta restaurar x = 25 %",
            "capital_new_usd": 0.0,
            "premium_usd": 0.0,
            "rationale": "el colateral que falta ya existe como plusvalia del spot; venderlo y recomprar el perp lo monetiza sin romper la neutralidad",
            "why_not_grid": "el grid completo se reporta para que la regla no se lea como un parametro ajustado",
        },
        "baseline": baseline,
        "headline": headline,
        "grid": grid,
        "comparison": {
            "funding_baseline_usd": baseline["funding_usd"],
            "funding_headline_usd": headline["funding_usd"],
            "funding_lost_usd": round(funding_lost, 6),
            "funding_lost_pct": round(funding_lost / baseline["funding_usd"] * 100, 6),
            "fees_headline_usd": headline["fees_usd"],
            "net_baseline_usd": baseline["net_usd"],
            "net_headline_usd": headline["net_usd"],
            "net_delta_usd": round(headline["net_usd"] - baseline["net_usd"], 6),
            "net_baseline_sealed_usd": baseline["net_sealed_usd"],
            "min_distance_baseline_pct": baseline["min_distance_pct"],
            "min_distance_headline_pct": headline["min_distance_pct"],
            "return_baseline_pct": baseline["return_on_capital_pct"],
            "return_headline_pct": headline["return_on_capital_pct"],
        },
        "checks": checks,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "limitations": [
            "Contrafactual sobre la misma ventana; no confirma fuera de muestra.",
            "Los fees de cada de-lever se cargan al 0,15 % por pata y lado, igual que el sello; no modela slippage de un cierre grande.",
            "q_s y q_p difieren en 0,014 % al entrar; el de-lever cierra la misma fraccion de ambas, no la misma cantidad.",
            "No modela llamadas de margen intravela ni ADL; la distancia se mide en la malla de 8 h como el sello.",
            "El efectivo de la venta de spot no se postea al wallet: se deja fuera para no aportar capital nuevo.",
        ],
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "RESULTS_ALT_DELEVER_20261206.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    csv_path = OUT / "DELEVER_GRID_20261206.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["trigger_pct", "target_pct", "liquidated", "n_events", "min_distance_pct", "funding_usd", "fees_usd", "net_usd", "return_pct"])
        for r in grid:
            wr.writerow(
                [
                    r["trigger_pct"],
                    r["target_pct"],
                    int(r["liquidated"]),
                    r["n_events"],
                    f"{r['min_distance_pct']:.4f}",
                    f"{r['funding_usd']:.2f}",
                    f"{r['fees_usd']:.2f}",
                    f"{r['net_usd']:.2f}",
                    f"{r['return_on_capital_pct']:.4f}",
                ]
            )

    print(f"checks: {payload['checks_passed']}/{payload['checks_total']}")
    for c in checks:
        if not c["ok"]:
            print("FAIL", c)
    print(
        f"baseline: liq={baseline['liquidated']} {baseline['liquidation']['iso']} "
        f"min_x={baseline['min_distance_pct']:.4f} % funding={baseline['funding_usd']:.2f} net={baseline['net_usd']:.2f}"
    )
    print(
        f"headline ({HEADLINE[0]*100:.0f}/{HEADLINE[1]*100:.0f}): liq={headline['liquidated']} "
        f"events={headline['n_events']} min_x={headline['min_distance_pct']:.4f} % "
        f"funding={headline['funding_usd']:.2f} fees={headline['fees_usd']:.2f} "
        f"net={headline['net_usd']:.2f} ret={headline['return_on_capital_pct']:.4f} %"
    )
    dead = [g for g in grid if g["liquidated"]]
    print(f"grid: {len(grid)} celdas, {len(dead)} liquidan, min ret={min(g['return_on_capital_pct'] for g in grid):.3f} max ret={max(g['return_on_capital_pct'] for g in grid):.3f}")
    print(f"written: RESULTS_ALT_DELEVER_20261206.json, {csv_path.name}")
    return 0 if all(c["ok"] for c in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
