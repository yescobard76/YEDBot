#!/usr/bin/env python3
"""F13 — prima real de un call spread 20/40 sobre BTC (Deribit, instrumentos expirados).

Cumple CARRY-F13-CALLSPREAD-20261206-01: strikes, tenor, tamano y gates se fijan
antes de descargar cotizaciones. Solo lectura sobre la ventana sellada; no es OOS.
No toca 8765, DB, holdout ni freezes.

Uso:
  python scripts/f13_call_spread_20261206.py            # fetch + analisis
  python scripts/f13_call_spread_20261206.py --probe    # solo cobertura de datos
"""

from __future__ import annotations

import csv
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_backlog_review_20261206"
BASE = ROOT / "reports" / "carry_full_pnl_20261205"
CACHE = OUT / "cache" / "deribit"
SPOT = BASE / "SERIE_SPOT_8H_2022_2026.csv"
BASIS = BASE / "SERIE_BASIS_20261205.csv"
RESULTS = BASE / "RESULTADOS_CARRY_FULL_PNL_20261205.json"
PREREG = OUT / "PRE_REG_F13_CALL_SPREAD_20261206.json"

N = 25_000.0
CAPITAL = 49_925.0
COSTS_1X = 75.0
COSTS_2X = 150.0
K1_MULT = 1.20
K2_MULT = 1.40
TENOR_DAYS = 90
TENOR_MIN = 60
TENOR_MAX = 130
PREMIUM_GATE = 3_074.913444
HURDLE = 0.08
GENERATED_UTC = "2026-12-06T19:30:00Z"
API = "https://www.deribit.com/api/v2/public/"
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def api(method: str, **params) -> dict | None:
    url = API + method + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=45) as fh:
                payload = json.load(fh)
            if "error" in payload:
                return None
            return payload.get("result")
        except Exception:
            time.sleep(1.0 + attempt)
    return None


def chart(name: str, start_ms: int, end_ms: int, res: str = "1D") -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    key = CACHE / f"{name}_{res}_{start_ms}_{end_ms}.json"
    if key.exists():
        return json.loads(key.read_text(encoding="utf-8"))
    res_obj = api(
        "get_tradingview_chart_data",
        instrument_name=name,
        start_timestamp=start_ms,
        end_timestamp=end_ms,
        resolution=res,
    )
    key.write_text(json.dumps(res_obj or {}, ensure_ascii=False), encoding="utf-8")
    time.sleep(0.2)
    return res_obj or {}


def bars(res_obj: dict) -> dict[int, dict]:
    ticks = res_obj.get("ticks") or []
    out = {}
    for i, ms in enumerate(ticks):
        out[int(ms)] = {
            "open": float(res_obj["open"][i]),
            "close": float(res_obj["close"][i]),
        }
    return out


def month_expiries(year_from: int = 2021, year_to: int = 2026) -> list[datetime]:
    out = []
    for year in range(year_from, year_to + 1):
        for month in range(1, 13):
            if month == 12:
                first_next = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
            else:
                first_next = datetime(year, month + 1, 1, tzinfo=timezone.utc)
            day = first_next - timedelta(days=1)
            while day.weekday() != 4:  # viernes
                day -= timedelta(days=1)
            out.append(day.replace(hour=8, minute=0, second=0, microsecond=0))
    return out


EXPIRIES = month_expiries()


def pick_expiry(roll: datetime) -> datetime:
    candidates = []
    for exp in EXPIRIES:
        days = (exp - roll).total_seconds() / 86400.0
        if TENOR_MIN <= days <= TENOR_MAX:
            candidates.append((abs(days - TENOR_DAYS), exp))
    if not candidates:
        raise SystemExit(f"ABORT F13: sin expiracion en [{TENOR_MIN},{TENOR_MAX}] para {roll}")
    return min(candidates)[1]


def instrument(expiry: datetime, strike: int, kind: str) -> str:
    return f"BTC-{expiry.day:02d}{MONTHS[expiry.month - 1]}{expiry.year % 100:02d}-{strike}-{kind}"


def load_spot() -> list[dict]:
    with SPOT.open(newline="", encoding="utf-8") as fh:
        return [
            {"ms": int(r["open_time_ms"]), "p": float(r["open"]), "iso": r["open_time_utc"]}
            for r in csv.DictReader(fh)
        ]


def spot_at(spot: list[dict], ms: int) -> float:
    for row in spot:
        if row["ms"] == ms:
            return row["p"]
    raise SystemExit(f"ABORT F13: sin spot en {ms}")


def find_leg(expiry: datetime, target: float, kind: str, start_ms: int, end_ms: int, entry_from: int) -> dict | None:
    base = int(round(target / 1000.0) * 1000)
    offsets = [0, -1000, 1000, -2000, 2000, -3000, 3000, -4000, 4000]
    tried = []
    for off in offsets:
        strike = base + off
        if strike <= 0:
            continue
        name = instrument(expiry, strike, kind)
        tried.append(name)
        res_obj = chart(name, start_ms, end_ms, "1D")
        b = bars(res_obj)
        if not b:
            continue
        eligible = [ms for ms in b if entry_from <= ms <= entry_from + 86400_000 and b[ms]["open"] > 0]
        if not eligible:
            continue
        first = min(eligible)
        return {
            "name": name,
            "strike": strike,
            "entry_ms": first,
            "entry_age_days": round((first - entry_from) / 86400_000, 3),
            "entry_btc": b[first]["open"],
            "target": target,
            "tried": tried,
        }
    return None


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def black76(price_usd: float, s: float, k: float, t_years: float) -> tuple[float, float] | None:
    """IV y delta de un call europeo con r=0, a partir del precio en USD."""
    if price_usd <= 0 or s <= 0 or k <= 0 or t_years <= 0:
        return None
    intrinsic = max(0.0, s - k)
    if price_usd <= intrinsic + 1e-9:
        return None
    lo, hi = 0.01, 5.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        vol_sqrt = mid * math.sqrt(t_years)
        d1 = (math.log(s / k) + 0.5 * mid * mid * t_years) / vol_sqrt
        d2 = d1 - vol_sqrt
        model = s * norm_cdf(d1) - k * norm_cdf(d2)
        if model > price_usd:
            hi = mid
        else:
            lo = mid
    iv = 0.5 * (lo + hi)
    vol_sqrt = iv * math.sqrt(t_years)
    d1 = (math.log(s / k) + 0.5 * iv * iv * t_years) / vol_sqrt
    return iv, norm_cdf(d1)


def main() -> int:
    probe = "--probe" in sys.argv
    spot = load_spot()
    spot_by_ms = {r["ms"]: r["p"] for r in spot}
    sealed = json.loads(RESULTS.read_text(encoding="utf-8"))

    cycles = []
    roll = datetime(2022, 1, 1, 8, tzinfo=timezone.utc)
    roll_ms = int(roll.timestamp()) * 1000
    while roll < datetime(2024, 11, 1, tzinfo=timezone.utc):
        expiry = pick_expiry(roll)
        exp_ms = int(expiry.timestamp()) * 1000
        s0 = spot_at(spot, roll_ms)
        win_start = roll_ms - 2 * 86400_000
        win_end = exp_ms + 2 * 86400_000
        c1 = find_leg(expiry, K1_MULT * s0, "C", win_start, win_end, roll_ms)
        c2 = find_leg(expiry, K2_MULT * s0, "C", win_start, win_end, roll_ms)
        if c1 is None or c2 is None:
            print(f"  missing {roll.date()} -> {expiry.date()} c1={bool(c1)} c2={bool(c2)}")
            cycles.append(
                {
                    "roll_utc": roll.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "expiry_utc": expiry.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "ok": False,
                }
            )
        else:
            s_e = spot_by_ms.get(exp_ms)
            if s_e is None:
                raise SystemExit(f"ABORT F13: sin spot de vencimiento en {expiry}")
            cycles.append(
                {
                    "roll_utc": roll.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "roll_ms": roll_ms,
                    "expiry_utc": expiry.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "expiry_ms": exp_ms,
                    "days": round((expiry - roll).total_seconds() / 86400.0, 2),
                    "S0": s0,
                    "SE": s_e,
                    "k1": c1["strike"],
                    "k2": c2["strike"],
                    "c1_name": c1["name"],
                    "c2_name": c2["name"],
                    "c1_btc": c1["entry_btc"],
                    "c2_btc": c2["entry_btc"],
                    "c1_entry_ms": c1["entry_ms"],
                    "c2_entry_ms": c2["entry_ms"],
                    "c1_age_days": c1["entry_age_days"],
                    "c2_age_days": c2["entry_age_days"],
                    "ok": True,
                }
            )
        roll = expiry
        roll_ms = exp_ms

    ok_cycles = [c for c in cycles if c["ok"]]
    print(f"cycles: {len(ok_cycles)}/{len(cycles)} con ambas patas")
    if probe:
        for c in cycles:
            if c["ok"]:
                print(
                    f"{c['roll_utc'][:10]} -> {c['expiry_utc'][:10]} ({c['days']:.0f}d) "
                    f"S0={c['S0']:.0f} K1={c['k1']} K2={c['k2']} "
                    f"C1={c['c1_btc']:.5f} C2={c['c2_btc']:.5f} BTC"
                )
            else:
                print(f"{c['roll_utc'][:10]} -> MISSING")
        return 0

    if len(ok_cycles) < 10:
        raise SystemExit("ABORT F13: menos de 10 ciclos con cotizacion (regla del pre-registro)")

    qty = 0.0
    premium_total = 0.0
    payoff_total = 0.0
    delta_num = 0.0
    delta_den = 0.0
    for c in ok_cycles:
        c["qty_btc"] = N / c["S0"]
        c["premium_btc"] = c["c1_btc"] - c["c2_btc"]
        c["premium_usd"] = c["qty_btc"] * c["premium_btc"] * c["S0"]
        c["payoff_usd"] = c["qty_btc"] * (max(0.0, c["SE"] - c["k1"]) - max(0.0, c["SE"] - c["k2"]))
        c["net_usd"] = c["payoff_usd"] - c["premium_usd"]
        c["premium_pct_notional"] = c["premium_usd"] / N * 100
        t_years = (c["expiry_ms"] - c["roll_ms"]) / 86400_000 / 365.25
        p1 = c["c1_btc"] * c["S0"]
        p2 = c["c2_btc"] * c["S0"]
        b1 = black76(p1, c["S0"], c["k1"], t_years)
        b2 = black76(p2, c["S0"], c["k2"], t_years)
        c["iv_k1_pct"] = round(b1[0] * 100, 4) if b1 else None
        c["iv_k2_pct"] = round(b2[0] * 100, 4) if b2 else None
        c["delta_k1"] = round(b1[1], 6) if b1 else None
        c["delta_k2"] = round(b2[1], 6) if b2 else None
        c["delta_spread"] = round((b1[1] - b2[1]), 6) if (b1 and b2) else None
        premium_total += c["premium_usd"]
        payoff_total += c["payoff_usd"]
        if c["delta_spread"]:
            delta_num += c["delta_spread"] * c["premium_usd"]
            delta_den += c["premium_usd"]

    avg_delta = delta_num / delta_den if delta_den else None
    years = 2.956882  # 1.080 dias / 365,25: ventana del carry, no el calendario de coberturas
    hedge_net = payoff_total - premium_total
    funding_net = float(sealed["funding_net_usd"])
    basis = float(sealed["basis_residual_usd"])
    net_with_hedge = funding_net + basis + hedge_net
    net_2x = net_with_hedge - (COSTS_2X - COSTS_1X)
    ret_with_hedge = net_with_hedge / years / CAPITAL
    ret_2x = net_2x / years / CAPITAL
    flat_net = funding_net + basis - premium_total
    flat_ret = flat_net / years / CAPITAL
    winning = [c for c in ok_cycles if c["payoff_usd"] > 0]
    top_cycle = max(ok_cycles, key=lambda c: c["payoff_usd"])
    hedge_share = hedge_net / net_with_hedge if net_with_hedge else None

    # Replay del ciclo critico con MTM real de la opcion.
    critical = next(c for c in ok_cycles if c["roll_ms"] <= 1_732_147_200_000 <= c["expiry_ms"])
    crit_start = critical["roll_ms"] - 3600_000
    crit_end = critical["expiry_ms"] + 3600_000
    leg1 = bars(chart(critical["c1_name"], crit_start, crit_end, "120"))
    leg2 = bars(chart(critical["c2_name"], crit_start, crit_end, "120"))
    with BASIS.open(newline="", encoding="utf-8") as fh:
        basis_rows = list(csv.DictReader(fh))
    crit_rows = []
    entry_marks = sorted(ms for ms in leg1 if ms >= critical["roll_ms"])
    entry_ms = entry_marks[0] if entry_marks else None
    c1_entry = leg1[entry_ms]["open"] if entry_ms in leg1 else critical["c1_btc"]
    c2_entry = leg2[entry_ms]["open"] if entry_ms in leg2 else critical["c2_btc"]
    qty_c = critical["qty_btc"]
    s_entry = critical["S0"]
    prem_entry = qty_c * (c1_entry - c2_entry) * s_entry

    def leg_mark(leg: dict, ms: int) -> float | None:
        if ms in leg:
            return leg[ms]["close"]
        prior = [k for k in leg if k <= ms]
        return leg[max(prior)]["close"] if prior else None

    min_x_base = math.inf
    min_x_hedge = math.inf
    min_x_cash = math.inf
    liq_base = None
    liq_hedge = None
    liq_cash = None
    for row in basis_rows:
        ms = int(row["open_time_ms"])
        if ms < critical["roll_ms"] or ms > min(critical["expiry_ms"], 1_734_307_200_000):
            continue
        if ms < entry_ms:
            continue
        wallet = float(row["wallet_usd"])
        notional = float(row["perp_notional_usd"])
        mm = float(row["mm_usd"])
        x_base = (wallet / notional - 0.005) / 1.005
        m1 = leg_mark(leg1, ms)
        m2 = leg_mark(leg2, ms)
        mtm = qty_c * ((m1 - m2) * float(row["S_t"]) - (c1_entry - c2_entry) * s_entry) if (m1 is not None and m2 is not None) else -prem_entry
        wallet_h = wallet + mtm
        x_h = (wallet_h / notional - 0.005) / 1.005
        wallet_c = wallet - prem_entry
        x_c = (wallet_c / notional - 0.005) / 1.005
        min_x_base = min(min_x_base, x_base)
        min_x_hedge = min(min_x_hedge, x_h)
        min_x_cash = min(min_x_cash, x_c)
        if mm >= wallet and liq_base is None:
            liq_base = row["open_time_utc"]
        if mm >= wallet_h and liq_hedge is None:
            liq_hedge = row["open_time_utc"]
        if mm >= wallet_c and liq_cash is None:
            liq_cash = row["open_time_utc"]
        crit_rows.append(
            {
                "iso": row["open_time_utc"],
                "S": float(row["S_t"]),
                "wallet": wallet,
                "mtm": round(mtm, 2),
                "wallet_hedged": round(wallet_h, 2),
                "x_base_pct": round(x_base * 100, 4),
                "x_hedged_pct": round(x_h * 100, 4),
            }
        )

    k1_distance_pct = (critical["k1"] / critical["S0"] - 1) * 100
    liq_threshold_pct = 2.2064
    delta1_cost_multiple = 1.0 / avg_delta if avg_delta else None
    total_notional = sum(c["qty_btc"] * c["S0"] for c in ok_cycles)
    annual_premium = premium_total / years

    gates = [
        {
            "gate": "0_liquidaciones",
            "pass": liq_hedge is None,
            "value": liq_hedge,
            "threshold": None,
            "note": "MTM de la opcion cuenta como colateral",
        },
        {
            "gate": "distancia_minima_5pct",
            "pass": min_x_hedge * 100 >= 5.0,
            "value": round(min_x_hedge * 100, 4),
            "threshold": 5.0,
        },
        {
            "gate": "prima_50pct_funding",
            "pass": premium_total <= PREMIUM_GATE,
            "value": round(premium_total, 4),
            "threshold": PREMIUM_GATE,
        },
        {
            "gate": "neto_8pct_2x",
            "pass": ret_2x >= HURDLE,
            "value": round(ret_2x * 100, 4),
            "threshold": HURDLE * 100,
        },
    ]
    passed = sum(1 for g in gates if g["pass"])

    payload = {
        "schema": "carry-f13-results-20261206-1",
        "id": "CARRY-F13-CALLSPREAD-20261206-01",
        "generated_utc": GENERATED_UTC,
        "prereg_sha256": __import__("hashlib").sha256(PREREG.read_bytes()).hexdigest(),
        "amendment": "CARRY-F13-CALLSPREAD-20261206-01-AMEND-01",
        "amendment_sha256": __import__("hashlib").sha256((OUT / "AMEND_01_F13_ENTRY_20261206.json").read_bytes()).hexdigest(),
        "spec": {
            "k1_mult": K1_MULT,
            "k2_mult": K2_MULT,
            "tenor_days_target": TENOR_DAYS,
            "size": "25.000 / S(roll) BTC (1:1 nocional)",
            "venue": "Deribit",
            "source": "public/get_tradingview_chart_data, expired instruments, 1D",
        },
        "coverage": {
            "cycles_ok": len(ok_cycles),
            "cycles_total": len(cycles),
            "rolls": [c["roll_utc"][:10] for c in ok_cycles],
            "mean_tenor_days": round(sum(c["days"] for c in ok_cycles) / len(ok_cycles), 2),
            "max_entry_age_days": max(max(c["c1_age_days"], c["c2_age_days"]) for c in ok_cycles),
            "all_entries_within_1d": all(c["c1_age_days"] <= 1.0 and c["c2_age_days"] <= 1.0 for c in ok_cycles),
        },
        "cycles": ok_cycles,
        "premium": {
            "total_usd": round(premium_total, 4),
            "annual_usd": round(annual_premium, 4),
            "pct_notional_total": round(premium_total / N * 100, 4),
            "pct_notional_per_year": round(annual_premium / N * 100, 4),
            "max_cycle_usd": round(max(c["premium_usd"] for c in ok_cycles), 2),
            "min_cycle_usd": round(min(c["premium_usd"] for c in ok_cycles), 2),
            "share_of_funding_pct": round(premium_total / funding_net * 100, 4),
        },
        "payoff": {
            "total_usd": round(payoff_total, 4),
            "annual_usd": round(payoff_total / years, 4),
            "cycles_with_payoff": len(winning),
            "cycles_total": len(ok_cycles),
            "top_cycle_usd": round(top_cycle["payoff_usd"], 2),
            "top_cycle_expiry": top_cycle["expiry_utc"][:10],
            "top_cycle_share_pct": round(top_cycle["payoff_usd"] / payoff_total * 100, 4),
        },
        "hedge": {
            "net_usd": round(hedge_net, 4),
            "avg_delta_spread": round(avg_delta, 6) if avg_delta else None,
            "delta_one_cost_multiple": round(delta1_cost_multiple, 4) if delta1_cost_multiple else None,
            "delta_one_annual_premium_pct_notional": round(annual_premium / N * 100 * delta1_cost_multiple, 4) if delta1_cost_multiple else None,
        },
        "critical_cycle": {
            "roll_utc": critical["roll_utc"],
            "expiry_utc": critical["expiry_utc"],
            "k1": critical["k1"],
            "k2": critical["k2"],
            "S0": critical["S0"],
            "premium_usd": round(prem_entry, 2),
            "k1_distance_pct": round(k1_distance_pct, 4),
            "liquidation_threshold_pct": liq_threshold_pct,
            "k1_vs_liq_multiple": round(k1_distance_pct / liq_threshold_pct, 4),
            "max_protection_usd": round(qty_c * (critical["k2"] - critical["k1"]), 2),
            "perp_loss_at_liquidation_usd": float(sealed["perp_pnl_usd"]),
            "protection_vs_loss_pct": round(qty_c * (critical["k2"] - critical["k1"]) / abs(float(sealed["perp_pnl_usd"])) * 100, 4),
            "min_x_margin_over_gate_pp": round(min_x_hedge * 100 - 5.0, 4),
            "liq_baseline": liq_base,
            "liq_hedged_collateral": liq_hedge,
            "liq_hedged_cash_only": liq_cash,
            "min_x_base_pct": round(min_x_base * 100, 4),
            "min_x_hedged_pct": round(min_x_hedge * 100, 4),
            "min_x_hedged_cash_only_pct": round(min_x_cash * 100, 4),
            "path": crit_rows,
        },
        "net": {
            "funding_net_usd": funding_net,
            "basis_usd": basis,
            "hedge_net_usd": round(hedge_net, 4),
            "net_1x_usd": round(net_with_hedge, 4),
            "net_2x_usd": round(net_2x, 4),
            "return_1x_pct": round(ret_with_hedge * 100, 4),
            "return_2x_pct": round(ret_2x * 100, 4),
            "baseline_net_economic_usd": 6143.937820167872,
            "baseline_net_reported_usd": float(sealed["net_1x_usd"]),
            "delta_net_vs_baseline_economic_usd": round(net_with_hedge - 6143.937820167872, 4),
            "note_costs": "funding_net ya descuenta los 75 USD de costes 1x; no se restan otra vez",
            "premium_drag_flat_usd": round(flat_net, 4),
            "premium_drag_flat_return_pct": round(flat_ret * 100, 4),
            "hedge_share_of_net_pct": round(hedge_share * 100, 4) if hedge_share else None,
            "note": "premium_drag_flat aisla el coste cierto: mismo carry, sin payoff direccional del spread",
        },
        "gates": gates,
        "gates_passed": passed,
        "verdict": "FAIL" if passed < 4 else "PASS",
        "reading": (
            "La prima se compara con el funding neto, no con el nocional. "
            "El delta del spread mide la proteccion real: un call spread 20/40 no es una cobertura 1:1."
        ),
        "limitations": [
            "Cotizaciones diarias de opciones expiradas via API publica; el precio de entrada es el open de la vela del dia del roll.",
            "El settlement usa el spot Binance a las 08:00 UTC, no el indice Deribit exacto.",
            "La IV y el delta se invierten con Black-76 r=0 sobre la prima cotizada en USD.",
            "El MTM del ciclo critico usa velas de 120 min; en marcas sin vela se arrastra el ultimo cierre.",
            "No modela el margen propio del spread (debito pagado, sin MM) ni un shock de vol.",
            "Contrafactual sobre la ventana sellada; no confirma fuera de muestra.",
        ],
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "RESULTS_F13_CALL_SPREAD_20261206.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    with (OUT / "F13_CYCLES_20261206.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(
            [
                "roll_utc",
                "expiry_utc",
                "days",
                "S0",
                "K1",
                "K2",
                "qty_btc",
                "C1_btc",
                "C2_btc",
                "premium_usd",
                "SE",
                "payoff_usd",
                "net_usd",
                "premium_pct_notional",
                "delta_spread",
                "iv_k1_pct",
                "iv_k2_pct",
            ]
        )
        for c in ok_cycles:
            wr.writerow(
                [
                    c["roll_utc"],
                    c["expiry_utc"],
                    f"{c['days']:.0f}",
                    f"{c['S0']:.2f}",
                    c["k1"],
                    c["k2"],
                    f"{c['qty_btc']:.6f}",
                    f"{c['c1_btc']:.6f}",
                    f"{c['c2_btc']:.6f}",
                    f"{c['premium_usd']:.2f}",
                    f"{c['SE']:.2f}",
                    f"{c['payoff_usd']:.2f}",
                    f"{c['net_usd']:.2f}",
                    f"{c['premium_pct_notional']:.4f}",
                    "" if c["delta_spread"] is None else f"{c['delta_spread']:.4f}",
                    "" if c["iv_k1_pct"] is None else f"{c['iv_k1_pct']:.2f}",
                    "" if c["iv_k2_pct"] is None else f"{c['iv_k2_pct']:.2f}",
                ]
            )

    with (OUT / "F13_CRITICAL_PATH_20261206.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["iso", "S", "wallet", "hedge_mtm", "wallet_hedged", "x_base_pct", "x_hedged_pct"])
        for r in crit_rows:
            wr.writerow(
                [
                    r["iso"],
                    f"{r['S']:.2f}",
                    f"{r['wallet']:.2f}",
                    f"{r['mtm']:.2f}",
                    f"{r['wallet_hedged']:.2f}",
                    f"{r['x_base_pct']:.4f}",
                    f"{r['x_hedged_pct']:.4f}",
                ]
            )

    print(f"coverage: {len(ok_cycles)}/{len(cycles)} ciclos, tenor medio {payload['coverage']['mean_tenor_days']:.1f}d")
    print(f"prima total: {premium_total:,.2f} USD ({premium_total/N*100:.2f} % nocional; {annual_premium/N*100:.2f} %/ano)")
    print(f"prima / funding neto: {premium_total/funding_net*100:.1f} %  gate <= {PREMIUM_GATE:,.2f}")
    print(f"payoff total: {payoff_total:,.2f} USD  neto cobertura: {hedge_net:,.2f}")
    print(f"delta medio del spread: {avg_delta:.3f}  coste delta-1: x{delta1_cost_multiple:.2f} -> {annual_premium/N*100*delta1_cost_multiple:.1f} %/ano")
    print(f"neto con cobertura: {net_with_hedge:,.2f} (1x) {net_2x:,.2f} (2x)  ret {ret_2x*100:.2f} %/ano 2x")
    print(f"sin payoff direccional: {flat_net:,.2f} USD ({flat_ret*100:.2f} %/ano)  peso del hedge en el neto: {hedge_share*100:.1f} %")
    print(f"payoff: {len(winning)}/{len(ok_cycles)} ciclos pagan; top {top_cycle['expiry_utc'][:10]} {top_cycle['payoff_usd']:,.2f} ({top_cycle['payoff_usd']/payoff_total*100:.1f} %)")
    print(f"critico: K1 +{k1_distance_pct:.1f} % vs liquidacion +{liq_threshold_pct} % -> {k1_distance_pct/liq_threshold_pct:.1f}x")
    print(f"critico: liq base={liq_base} hedge={liq_hedge} cash_only={liq_cash} min_x hedge={min_x_hedge*100:.2f} %")
    print(f"gates: {passed}/4  verdict {payload['verdict']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
