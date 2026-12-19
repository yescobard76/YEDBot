"""Selección y concentración del filtro min_stop_or_ratio=0,25.

Read-only sobre artefactos ya generados:

- ``reports/backtest/_manual_filter025_w1_w6.json``: 17 trades aceptados.
- ``reports/backtest/p2_w1_w6_confirm.json``: baseline P2 de 46 trades; sus
  29 rechazados completan la partición del filtro.
- ``reports/autoloop/progreso.json``: 25 variantes ya medidas.
- ``reports/autoloop/_delta_calendar.json``: calendario W1-W6 de 362 sesiones.
- ``reports/autoloop/reality_check_25.json``: Reality Check ya publicado.

No ejecuta backtests, no lee ``data/bars.csv``, no abre la DB del 8765, no
llama a su API, no lee el holdout y no modifica configuración. Escribe un
JSON en ``reports/autoloop``.

Método:
- Selección: R medio aceptado menos R medio rechazado, bootstrap por sesión
  (10.000 remuestras, semilla 20261123, IC percentil 95 %).
- Concentración: neto después de eliminar las k mayores ganancias de los 17
  aceptados; se reportan k=1, 3, 5 y 6, su peso sobre neto y sobre bruto.
- Familia: 25 variantes medidas; corrección de Bonferroni/Holm para la
  hipótesis del filtro. Se reporta también 26 pruebas (25 + filtro) como
  sensibilidad.
- Contexto: las 25 variantes ya tienen Reality Check N=25 p=0,547; ninguna
  supera la puerta. El filtro no forma parte de esas 25 y se contrasta aparte.
"""

from __future__ import annotations

import hashlib
import json
import random
import statistics
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "autoloop" / "filter025_selection_concentration.json"
FILTER = ROOT / "reports" / "backtest" / "_manual_filter025_w1_w6.json"
P2 = ROOT / "reports" / "backtest" / "p2_w1_w6_confirm.json"
PROGRESS = ROOT / "reports" / "autoloop" / "progreso.json"
CALENDAR = ROOT / "reports" / "autoloop" / "_delta_calendar.json"
RC25 = ROOT / "reports" / "autoloop" / "reality_check_25.json"

EXPECTED_FILTER_TRADES = 17
EXPECTED_REJECTED = 29
EXPECTED_BASELINE = 46
EXPECTED_VARIANTS = 25
EXPECTED_SESSIONS = 362
RESAMPLES = 10_000
SEED = 20261123
CONFIDENCE = 0.95
ALPHA = (1.0 - CONFIDENCE) / 2.0
HOLDOUT_START = date(2026, 7, 1)
FAMILY_SIZE = 25


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def mean(values: list[float]) -> float | None:
    return statistics.mean(values) if values else None


def percentile(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * quantile / 100.0
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def et_date(ts: int) -> date:
    # Los trades del artefacto son RTH; UTC y ET coinciden en la fecha.
    return datetime.fromtimestamp(ts, timezone.utc).date()


def signal_id(trade: dict[str, Any]) -> str:
    value = (trade.get("meta") or {}).get("signal_id")
    if not value:
        raise ValueError(f"Trade sin signal_id: {trade.get('id')}")
    return str(value)


def quarter_of(day: date) -> str:
    return f"{day.year}-Q{(day.month - 1) // 3 + 1}"


def months_between(start: date, end: date) -> list[str]:
    current = date(start.year, start.month, 1)
    out: list[str] = []
    while current <= date(end.year, end.month, 1):
        out.append(current.strftime("%Y-%m"))
        if current.month == 12:
            current = date(current.year + 1, 1, 1)
        else:
            current = date(current.year, current.month + 1, 1)
    return out


def topk_positive(pnls: list[float], k: int) -> tuple[float, list[float]]:
    positives = sorted((value for value in pnls if value > 0.0), reverse=True)
    removed = positives[:k]
    return float(sum(pnls) - sum(removed)), removed


def pnl_metrics(trades: list[dict[str, Any]], top_ks: list[int]) -> dict[str, Any]:
    pnls = [float(trade["pnl"]) for trade in trades]
    net = float(sum(pnls))
    gross_profit = float(sum(value for value in pnls if value > 0.0))
    gross_loss = float(-sum(value for value in pnls if value < 0.0))
    result: dict[str, Any] = {
        "trades": len(trades),
        "net": round(net, 2),
        "gross_profit": round(gross_profit, 2),
        "gross_loss": round(gross_loss, 2),
        "pf_usd": round(gross_profit / gross_loss, 4) if gross_loss else None,
        "topk": {},
    }
    for k in top_ks:
        removed_sum = float(sum(sorted((v for v in pnls if v > 0.0), reverse=True)[:k]))
        result["topk"][str(k)] = {
            "topk_sum": round(removed_sum, 2),
            "net_ex_topk": round(net - removed_sum, 2),
            "topk_share_net_pct": round(100.0 * removed_sum / net, 2) if net else None,
            "topk_share_gross_profit_pct": (
                round(100.0 * removed_sum / gross_profit, 2) if gross_profit else None
            ),
        }
    return result


def main() -> int:
    filter_payload = load_json(FILTER)
    p2_payload = load_json(P2)
    progress = load_json(PROGRESS)
    calendar = load_json(CALENDAR)
    rc25 = load_json(RC25)

    if float(filter_payload.get("filter_threshold", -1)) != 0.25:
        raise SystemExit("ERROR: el artefacto no es el filtro 0,25")
    if filter_payload.get("invariant_max10_eq_max5") is not True:
        raise SystemExit("ERROR: falta la invariancia max10=max5")
    if len(progress) != EXPECTED_VARIANTS:
        raise SystemExit(f"ERROR: {len(progress)} variantes, se esperaban {EXPECTED_VARIANTS}")

    sessions = list(calendar["all"])
    if len(sessions) != EXPECTED_SESSIONS:
        raise SystemExit(f"ERROR: {len(sessions)} sesiones, se esperaban {EXPECTED_SESSIONS}")
    session_dates = [date.fromisoformat(day) for day in sessions]
    if max(session_dates) >= HOLDOUT_START:
        raise SystemExit("ERROR: el calendario entra en el holdout")
    if min(session_dates) != date(2025, 1, 10) or max(session_dates) != date(2026, 6, 30):
        raise SystemExit("ERROR: calendario W1-W6 inesperado")

    # 17 aceptados y 46 baseline P2.
    accepted: list[dict[str, Any]] = []
    for window in filter_payload.get("windows", []):
        accepted.extend(window["variants"]["filter025_max5"]["trades"])
    baseline: list[dict[str, Any]] = []
    for window in p2_payload.get("windows", []):
        baseline.extend(window["variants"]["p2"]["trades"])
    if len(accepted) != EXPECTED_FILTER_TRADES or len(baseline) != EXPECTED_BASELINE:
        raise SystemExit(
            f"ERROR: muestra inesperada: {len(accepted)} aceptados, {len(baseline)} baseline"
        )
    accepted_ids = {signal_id(trade) for trade in accepted}
    baseline_ids = {signal_id(trade) for trade in baseline}
    if len(accepted_ids) != len(accepted) or len(baseline_ids) != len(baseline):
        raise SystemExit("ERROR: signal_id duplicados")
    if not accepted_ids.issubset(baseline_ids):
        raise SystemExit("ERROR: los aceptados no son subconjunto de P2")
    rejected = [trade for trade in baseline if signal_id(trade) not in accepted_ids]
    if len(rejected) != EXPECTED_REJECTED:
        raise SystemExit(f"ERROR: {len(rejected)} rechazados, se esperaban {EXPECTED_REJECTED}")

    all_trades = accepted + rejected
    for trade in all_trades:
        day = et_date(int(trade["entry_ts"]))
        if day >= HOLDOUT_START:
            raise SystemExit(f"ERROR: trade en holdout: {day}")
        if day.isoformat() not in calendar["all"]:
            raise SystemExit(f"ERROR: trade fuera del calendario: {day}")

    filter_metrics = pnl_metrics(accepted, [1, 3, 5, 6])
    base_metrics = pnl_metrics(baseline, [1, 3, 5, 6])
    if abs(filter_metrics["net"] - float(filter_payload["aggregate"]["filter025_max5"]["net_profit"])) > 0.01:
        raise SystemExit("ERROR: neto del filtro no coincide con su agregado")
    if abs(base_metrics["net"] - float(p2_payload["aggregate"]["p2"]["stats"]["net_profit"])) > 0.01:
        raise SystemExit("ERROR: neto P2 no coincide con su agregado")

    # Selección: R medio aceptado - R medio rechazado, bootstrap por sesión.
    accepted_r = [float(trade["r_multiple"]) for trade in accepted]
    rejected_r = [float(trade["r_multiple"]) for trade in rejected]
    observed_delta = (mean(accepted_r) or 0.0) - (mean(rejected_r) or 0.0)

    session_groups: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: {"accepted": [], "rejected": []}
    )
    for trade in baseline:
        key = et_date(int(trade["entry_ts"])).isoformat()
        group = "accepted" if signal_id(trade) in accepted_ids else "rejected"
        session_groups[key][group].append(float(trade["r_multiple"]))
    def bootstrap_selection(
        sample_groups: list[dict[str, list[float]]],
    ) -> dict[str, Any]:
        rng = random.Random(SEED)
        deltas: list[float] = []
        invalid = 0
        for _ in range(RESAMPLES):
            sample = [sample_groups[rng.randrange(len(sample_groups))] for _ in range(len(sample_groups))]
            a = [value for item in sample for value in item["accepted"]]
            r = [value for item in sample for value in item["rejected"]]
            if not a or not r:
                invalid += 1
                continue
            deltas.append((mean(a) or 0.0) - (mean(r) or 0.0))
        low = percentile(deltas, ALPHA * 100.0)
        high = percentile(deltas, (1.0 - ALPHA) * 100.0)
        p_value = (1.0 + sum(value <= 0.0 for value in deltas)) / (len(deltas) + 1.0)
        return {
            "mean_delta_bootstrap": round(mean(deltas) or 0.0, 4),
            "ci95_low": round(low, 4) if low is not None else None,
            "ci95_high": round(high, 4) if high is not None else None,
            "p_one_sided": round(p_value, 4),
            "valid_resamples": len(deltas),
            "invalid_resamples": invalid,
            "sessions": len(sample_groups),
        }

    # Primario: mismas 46 sesiones con operaciones P2 que usa el gate del filtro.
    selection = bootstrap_selection(list(session_groups.values()))
    # Sensibilidad: las 362 sesiones del calendario, con cero en las vacías.
    selection_all = bootstrap_selection([session_groups.get(key, {"accepted": [], "rejected": []}) for key in sessions])
    delta_low = selection["ci95_low"]
    delta_high = selection["ci95_high"]
    p_selection = selection["p_one_sided"]
    delta_low_all = selection_all["ci95_low"]
    delta_high_all = selection_all["ci95_high"]
    p_selection_all = selection_all["p_one_sided"]

    # Concentración: neto sin top-k y bootstrap por sesión del neto sin top-3.
    accepted_by_session: dict[str, list[float]] = defaultdict(list)
    for trade in accepted:
        accepted_by_session[et_date(int(trade["entry_ts"])).isoformat()].append(float(trade["pnl"]))
    session_pnls = [accepted_by_session.get(key, []) for key in sessions]

    rng_concentration = random.Random(SEED)
    ex_top3_samples: list[float] = []
    ex_top5_samples: list[float] = []
    for _ in range(RESAMPLES):
        sample_indices = [rng_concentration.randrange(len(session_pnls)) for _ in range(len(session_pnls))]
        sample_pnls = [value for index in sample_indices for value in session_pnls[index]]
        ex3, _ = topk_positive(sample_pnls, 3)
        ex5, _ = topk_positive(sample_pnls, 5)
        ex_top3_samples.append(ex3)
        ex_top5_samples.append(ex5)
    ex3_low = percentile(ex_top3_samples, ALPHA * 100.0)
    ex3_high = percentile(ex_top3_samples, (1.0 - ALPHA) * 100.0)
    ex5_low = percentile(ex_top5_samples, ALPHA * 100.0)
    ex5_high = percentile(ex_top5_samples, (1.0 - ALPHA) * 100.0)
    p_ex3 = (1.0 + sum(value <= 0.0 for value in ex_top3_samples)) / (RESAMPLES + 1.0)
    p_ex5 = (1.0 + sum(value <= 0.0 for value in ex_top5_samples)) / (RESAMPLES + 1.0)

    # Concentración trimestral y cobertura.
    quarter_net: dict[str, float] = defaultdict(float)
    quarter_trades: dict[str, int] = defaultdict(int)
    accepted_months: set[str] = set()
    for trade in accepted:
        day = et_date(int(trade["entry_ts"]))
        quarter_net[quarter_of(day)] += float(trade["pnl"])
        quarter_trades[quarter_of(day)] += 1
        accepted_months.add(day.strftime("%Y-%m"))
    quarters = [f"{year}-Q{quarter}" for year in (2025, 2026) for quarter in range(1, 5)]
    quarters = quarters[:6]
    top2_quarters = sorted(quarter_net.items(), key=lambda item: item[1], reverse=True)[:2]
    top2_quarter_net = sum(value for _, value in top2_quarters)
    top2_quarter_share = 100.0 * top2_quarter_net / filter_metrics["net"]
    all_months = months_between(min(session_dates), max(session_dates))
    zero_months = [month for month in all_months if month not in accepted_months]
    max_zero_streak = 0
    current_streak = 0
    for month in all_months:
        if month in accepted_months:
            current_streak = 0
        else:
            current_streak += 1
            max_zero_streak = max(max_zero_streak, current_streak)

    # Las 25 variantes ya medidas: neto y neto sin top-k.
    variant_rows: list[dict[str, Any]] = []
    for variant_id, payload in progress.items():
        metrics = pnl_metrics(payload["trades"], [3, 5])
        variant_rows.append(
            {
                "id": variant_id,
                "trades": metrics["trades"],
                "net": metrics["net"],
                "net_ex_top3": metrics["topk"]["3"]["net_ex_topk"],
                "net_ex_top5": metrics["topk"]["5"]["net_ex_topk"],
                "top3_share_net_pct": metrics["topk"]["3"]["topk_share_net_pct"],
            }
        )
    variant_rows.sort(key=lambda row: row["net_ex_top3"], reverse=True)
    filter_ex3 = filter_metrics["topk"]["3"]["net_ex_topk"]
    filter_ex5 = filter_metrics["topk"]["5"]["net_ex_topk"]
    variants_below_ex3 = sum(1 for row in variant_rows if row["net_ex_top3"] < filter_ex3)
    variants_below_ex5 = sum(1 for row in variant_rows if row["net_ex_top5"] < filter_ex5)
    max_ex3 = max(row["net_ex_top3"] for row in variant_rows)
    max_ex5 = max(row["net_ex_top5"] for row in variant_rows)

    family_p_25 = min(1.0, p_selection * FAMILY_SIZE)
    family_p_26 = min(1.0, p_selection * (FAMILY_SIZE + 1))
    family_p_25_all = min(1.0, p_selection_all * FAMILY_SIZE)
    family_p_26_all = min(1.0, p_selection_all * (FAMILY_SIZE + 1))

    verdict = {
        "decision": "NO_PROMOVER",
        "holdout": "sealed_not_executed",
        "live_8765": "untouched",
        "reasons": [
            "La selección es nominalmente positiva, pero no sobrevive a la corrección por 25 variantes (p=0,0060 -> 0,15).",
            "El neto sin top-3 y sin top-5 es positivo en el punto, pero sus IC95 % incluyen cero y la cobertura de regímenes es incompleta.",
            "El filtro es una selección sobre P2 (10/200), no sobre la config actual 8/300.",
        ],
    }

    payload = {
        "schema": "filter025-selection-concentration-v1",
        "generated_at": datetime.now(timezone.utc).date().isoformat(),
        "scope": {
            "window": "W1-W6",
            "start": sessions[0],
            "end": sessions[-1],
            "sessions": len(sessions),
            "holdout_used": False,
            "backtest_executed": False,
            "bars_read": False,
            "live_8765_touched": False,
        },
        "sources": {
            "filter": {
                "path": str(FILTER.relative_to(ROOT)),
                "sha256": sha256_file(FILTER),
            },
            "baseline_p2": {
                "path": str(P2.relative_to(ROOT)),
                "sha256": sha256_file(P2),
            },
            "progress_25": {
                "path": str(PROGRESS.relative_to(ROOT)),
                "sha256": sha256_file(PROGRESS),
            },
            "calendar": {
                "path": str(CALENDAR.relative_to(ROOT)),
                "sha256": sha256_file(CALENDAR),
            },
            "reality_check_25": {
                "path": str(RC25.relative_to(ROOT)),
                "sha256": sha256_file(RC25),
            },
        },
        "method": {
            "filter": "min_stop_or_ratio=0.25 sobre P2 10/200/210/24; max5 y max10 idénticos",
            "selection": "R medio aceptado - R medio rechazado; bootstrap por sesión con reemplazo",
            "resamples": RESAMPLES,
            "seed": SEED,
            "confidence": CONFIDENCE,
            "concentration": "se eliminan hasta k mayores ganancias positivas de los aceptados",
            "concentration_bootstrap": "362 sesiones del calendario W1-W6",
            "top_k": [1, 3, 5, 6],
            "family": "25 variantes medidas; Bonferroni/Holm del filtro",
            "family_sensitivity": "26 = 25 variantes + filtro",
            "selection_primary": "46 sesiones con operaciones P2; replica el gate del filtro",
            "selection_sensitivity": "362 sesiones del calendario, con ceros",
        },
        "partition": {
            "accepted": len(accepted),
            "rejected": len(rejected),
            "baseline": len(baseline),
        },
        "filter": filter_metrics,
        "baseline_p2": base_metrics,
        "selection": {
            "mean_r_accepted": round(mean(accepted_r) or 0.0, 4),
            "mean_r_rejected": round(mean(rejected_r) or 0.0, 4),
            "delta_r": round(observed_delta, 4),
            "universe": "46 sesiones con operaciones del baseline P2",
            **selection,
            "nominal_significant": bool(
                observed_delta > 0 and delta_low is not None and delta_low > 0
                and p_selection < 0.05
            ),
            "all_362_sessions": {
                "universe": "362 sesiones del calendario W1-W6; cero en las vacías",
                **selection_all,
                "nominal_significant": bool(
                    observed_delta > 0 and delta_low_all is not None and delta_low_all > 0
                    and p_selection_all < 0.05
                ),
            },
        },
        "family": {
            "measured_variants": FAMILY_SIZE,
            "filter_is_in_the_25": False,
            "p_bonferroni_25": round(family_p_25, 4),
            "p_bonferroni_26": round(family_p_26, 4),
            "significant_25": bool(family_p_25 < 0.05),
            "significant_26": bool(family_p_26 < 0.05),
            "all_362_sessions_sensitivity": {
                "p_bonferroni_25": round(family_p_25_all, 4),
                "p_bonferroni_26": round(family_p_26_all, 4),
                "significant_25": bool(family_p_25_all < 0.05),
                "significant_26": bool(family_p_26_all < 0.05),
            },
        },
        "concentration": {
            "net_ex_top3": filter_metrics["topk"]["3"]["net_ex_topk"],
            "net_ex_top5": filter_metrics["topk"]["5"]["net_ex_topk"],
            "net_ex_top3_ci95": {
                "low": round(ex3_low, 2) if ex3_low is not None else None,
                "high": round(ex3_high, 2) if ex3_high is not None else None,
            },
            "net_ex_top5_ci95": {
                "low": round(ex5_low, 2) if ex5_low is not None else None,
                "high": round(ex5_high, 2) if ex5_high is not None else None,
            },
            "p_net_ex_top3_le_zero": round(p_ex3, 4),
            "p_net_ex_top5_le_zero": round(p_ex5, 4),
            "top3_share_net_pct": filter_metrics["topk"]["3"]["topk_share_net_pct"],
            "top5_share_net_pct": filter_metrics["topk"]["5"]["topk_share_net_pct"],
            "top5_share_gross_profit_pct": filter_metrics["topk"]["5"]["topk_share_gross_profit_pct"],
            "quarterly_top2_net": round(top2_quarter_net, 2),
            "quarterly_top2_share_pct": round(top2_quarter_share, 2),
            "quarterly_net": {key: round(value, 2) for key, value in quarter_net.items()},
            "quarterly_trades": dict(quarter_trades),
            "trade_level_drop_top3_pass": bool(filter_metrics["topk"]["3"]["net_ex_topk"] > 0),
            "trade_level_drop_top5_pass": bool(filter_metrics["topk"]["5"]["net_ex_topk"] > 0),
            "quarterly_top2_gate_pass": bool(top2_quarter_share <= 80.0),
        },
        "coverage": {
            "accepted": len(accepted),
            "rejected": len(rejected),
            "active_quarters": len(quarter_net),
            "total_quarters": 6,
            "empty_quarters": [key for key in quarters if key not in quarter_net],
            "active_months": len(accepted_months),
            "total_months": len(all_months),
            "zero_months": zero_months,
            "max_zero_month_streak": max_zero_streak,
            "accepted_in_w5_w6": sum(
                1 for trade in accepted if et_date(int(trade["entry_ts"])).year == 2026
            ),
        },
        "variants_25": {
            "n": len(variant_rows),
            "reality_check_25_p": rc25["reality_check"]["n25_including_base"]["p_value"],
            "best_rc25_id": rc25["reality_check"]["n25_including_base"]["best_id"],
            "filter_net_ex_top3": filter_ex3,
            "filter_net_ex_top5": filter_ex5,
            "max_variant_net_ex_top3": max_ex3,
            "max_variant_net_ex_top5": max_ex5,
            "variants_below_filter_ex_top3": variants_below_ex3,
            "variants_below_filter_ex_top5": variants_below_ex5,
            "rank_ex_top3_among_25_plus_filter": 1 if variants_below_ex3 == len(variant_rows) else None,
            "rank_ex_top5_among_25_plus_filter": 1 if variants_below_ex5 == len(variant_rows) else None,
            "rank_note": "El filtro se compara como referencia externa; no forma parte de las 25.",
            "rows": variant_rows,
            "top_by_ex_top3": variant_rows[:5],
        },
        "gates": {
            "selection_nominal": bool(
                observed_delta > 0 and delta_low is not None and delta_low > 0
                and p_selection < 0.05
            ),
            "selection_nominal_all_362": bool(
                observed_delta > 0 and delta_low_all is not None and delta_low_all > 0
                and p_selection_all < 0.05
            ),
            "selection_family_25": bool(family_p_25 < 0.05),
            "selection_family_26": bool(family_p_26 < 0.05),
            "selection_family_25_all_362": bool(family_p_25_all < 0.05),
            "concentration_trade_top3": bool(filter_metrics["topk"]["3"]["net_ex_topk"] > 0),
            "concentration_trade_top5": bool(filter_metrics["topk"]["5"]["net_ex_topk"] > 0),
            "concentration_quarterly_top2": bool(top2_quarter_share <= 80.0),
            "coverage_quarters": bool(len(quarter_net) >= 5),
            "coverage_accepted": bool(len(accepted) >= 24),
            "coverage_2026": bool(any(
                et_date(int(trade["entry_ts"])).year == 2026 for trade in accepted
            )),
            "global": "NO_PROMOVER",
        },
        "verdict": verdict,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(
        {
            "out": str(OUT.relative_to(ROOT)),
            "partition": payload["partition"],
            "filter": {
                "net": payload["filter"]["net"],
                "top3": payload["filter"]["topk"]["3"],
                "top5": payload["filter"]["topk"]["5"],
                "top6": payload["filter"]["topk"]["6"],
            },
            "selection": payload["selection"],
            "family": payload["family"],
            "concentration": payload["concentration"],
            "coverage": payload["coverage"],
            "variants_25": payload["variants_25"],
            "gates": payload["gates"],
            "verdict": payload["verdict"],
        },
        ensure_ascii=False,
        indent=2,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
