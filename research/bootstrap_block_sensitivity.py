"""Sensibilidad del bootstrap del delta al tamaño de bloque.

Lee los dumps ya existentes de W1-W6, reconstruye la serie de delta por sesión
y repite el bootstrap con bloques de 10, 20 y 40 sesiones. No ejecuta
backtests, no usa el holdout y no toca el proceso 8765.

Se comparan dos cálculos:

- ``legacy_full_blocks``: el que reproduce al céntimo el artefacto
  ``coste_1x_2x_20261125.json`` (p x2 = 0.1966). Usa ceil(n / B) bloques
  completos, por lo que remuestrea 370/380/400 sesiones para n=362.
- ``exact_n``: el bootstrap corregido de ``research/validate_delta.py``, que
  recorta el último bloque y usa exactamente n=362 sesiones por réplica.

El p es el p percentil de dos colas del artefacto:
``2 * min(P(total <= 0), P(total >= 0))``, sin corrección +1.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server.timeutil import et_date_str  # noqa: E402

AUTOLOOP = ROOT / "reports/autoloop"
CALENDAR_PATH = AUTOLOOP / "_delta_calendar.json"
OUT_PATH = AUTOLOOP / "bootstrap_block_sensitivity_20261126.json"
COSTE_PATH = AUTOLOOP / "coste_1x_2x_20261125.json"
CANDIDATES_PATH = AUTOLOOP / "bootstrap_delta_candidates_20261126.json"

SEED = 20250102
RESAMPLES = 10_000
BLOCK_SIZES = (10, 20, 40)
VARIANT = "excl_1200_1400"

DUMPS = {
    "x1": {
        "base": "_delta_dump_manual_base.json",
        "variant": "_delta_dump_excl_1200_1400.json",
    },
    "x2": {
        "base": "_delta_x2_manual_base.json",
        "variant": "_delta_x2_excl_1200_1400.json",
        "equivalent_variant": "_delta_x2_excl_1200_1400_rerun.json",
    },
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def session_series(dump: dict) -> dict[str, float]:
    series: dict[str, float] = {}
    for trade in dump["trades"]:
        session = trade.get("session") or et_date_str(int(trade["exit_ts"]))
        series[session] = series.get(session, 0.0) + float(trade["pnl"])
    return series


def percentile(ordered: list[float], q: float) -> float:
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * q
    low = int(math.floor(pos))
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


def bootstrap(values: list[float], block_length: int, exact_n: bool) -> dict:
    """Bootstrap móvil circular del total de la serie de delta."""
    n = len(values)
    rng = random.Random(SEED)
    totals: list[float] = []
    for _ in range(RESAMPLES):
        total = 0.0
        if exact_n:
            remaining = n
            while remaining:
                start = rng.randrange(n)
                take = min(block_length, remaining)
                for offset in range(take):
                    total += values[(start + offset) % n]
                remaining -= take
        else:
            blocks_needed = math.ceil(n / block_length)
            for _ in range(blocks_needed):
                start = rng.randrange(n)
                for offset in range(block_length):
                    total += values[(start + offset) % n]
        totals.append(total)

    totals.sort()
    point = sum(values)
    low = percentile(totals, 0.025)
    high = percentile(totals, 0.975)
    below = sum(1 for total in totals if total <= 0.0) / len(totals)
    above = sum(1 for total in totals if total >= 0.0) / len(totals)
    p_value = min(1.0, 2.0 * min(below, above))
    return {
        "block_length": block_length,
        "n_resampled_sessions": n
        if exact_n
        else math.ceil(n / block_length) * block_length,
        "point_delta": round(point, 2),
        "ci95": {"low": round(low, 2), "high": round(high, 2)},
        "p_two_sided": round(p_value, 4),
        "share_boot_le_zero": round(below, 4),
        "contains_zero": bool(low <= 0.0 <= high),
    }


def artifact_bootstrap(document: dict, regime: str) -> dict:
    for result in document["regimes"][regime]["results"]:
        if result["id"] == VARIANT:
            return result["bootstrap_delta_all_sessions"]
    raise KeyError(f"{regime}: no está {VARIANT}")


def main() -> int:
    calendar = load_json(CALENDAR_PATH)
    days = [str(day) for day in calendar["all"]]
    coste = load_json(COSTE_PATH)
    candidates = load_json(CANDIDATES_PATH)

    expected_delta = {"x1": 1478.00, "x2": 1749.50}
    regimes: dict[str, dict] = {}
    checks: dict[str, bool] = {}

    for regime, paths in DUMPS.items():
        base_path = AUTOLOOP / paths["base"]
        variant_path = AUTOLOOP / paths["variant"]
        base = load_json(base_path)
        variant = load_json(variant_path)
        base_series = session_series(base)
        variant_series = session_series(variant)

        if paths.get("equivalent_variant"):
            equivalent = load_json(AUTOLOOP / paths["equivalent_variant"])
            checks[f"{regime}_variant_dumps_identical_by_session"] = (
                session_series(equivalent) == variant_series
            )

        unknown = sorted((set(base_series) | set(variant_series)) - set(days))
        if unknown:
            raise ValueError(f"{regime}: sesiones fuera del calendario: {unknown}")
        if {base.get("config_sha256"), variant.get("config_sha256")} != {
            calendar.get("config_sha256")
        }:
            raise ValueError(f"{regime}: los dumps no comparten config_sha256")

        deltas = [
            variant_series.get(day, 0.0) - base_series.get(day, 0.0)
            for day in days
        ]
        point_delta = round(sum(deltas), 2)
        if abs(point_delta - expected_delta[regime]) > 0.01:
            raise ValueError(f"{regime}: delta {point_delta} != {expected_delta[regime]}")
        if abs(sum(base_series.values()) - float(base["aggregate"]["net"])) > 0.01:
            raise ValueError(f"{regime}: la base no suma su agregado")
        if abs(sum(variant_series.values()) - float(variant["aggregate"]["net"])) > 0.01:
            raise ValueError(f"{regime}: la variante no suma su agregado")

        runs: dict[str, list[dict]] = {"legacy_full_blocks": [], "exact_n": []}
        for method, exact_n in (("legacy_full_blocks", False), ("exact_n", True)):
            for block_length in BLOCK_SIZES:
                runs[method].append(bootstrap(deltas, block_length, exact_n))

        legacy_20 = next(r for r in runs["legacy_full_blocks"] if r["block_length"] == 20)
        exact_20 = next(r for r in runs["exact_n"] if r["block_length"] == 20)
        coste_20 = artifact_bootstrap(coste, regime)
        candidate_20 = artifact_bootstrap(candidates, regime)
        checks[f"{regime}_legacy_20_matches_coste"] = all(
            (
                legacy_20["p_two_sided"] == coste_20["p_two_sided"],
                legacy_20["ci95"] == coste_20["ci95"],
                legacy_20["share_boot_le_zero"] == coste_20["share_boot_le_zero"],
                legacy_20["point_delta"] == coste_20["point_delta"],
            )
        )
        checks[f"{regime}_exact_20_matches_candidates"] = all(
            (
                exact_20["p_two_sided"] == candidate_20["p_two_sided"],
                exact_20["ci95"] == candidate_20["ci95"],
                exact_20["share_boot_le_zero"]
                == candidate_20["share_boot_le_zero"],
                exact_20["point_delta"] == candidate_20["point_delta"],
            )
        )

        regimes[regime] = {
            "point_delta": point_delta,
            "base_net": round(sum(base_series.values()), 2),
            "variant_net": round(sum(variant_series.values()), 2),
            "calendar_sessions": len(days),
            "active_sessions": len(set(base_series) | set(variant_series)),
            "non_zero_delta_sessions": sum(1 for value in deltas if value != 0.0),
            "source_dumps": {
                "base": paths["base"],
                "base_sha256": sha256(base_path),
                "variant": paths["variant"],
                "variant_sha256": sha256(variant_path),
            },
            "artifact_reference": {
                "legacy_block_20_p": coste_20["p_two_sided"],
                "legacy_block_20_ci95": coste_20["ci95"],
                "exact_n_block_20_p": candidate_20["p_two_sided"],
                "exact_n_block_20_ci95": candidate_20["ci95"],
            },
            "runs": runs,
        }

    all_checks_ok = all(checks.values())
    payload = {
        "schema": "bootstrap-block-sensitivity-v1",
        "generated_at": date.today().isoformat(),
        "scope": (
            "Sensibilidad del bootstrap del delta de excl_1200_1400 al tamaño "
            "de bloque (10/20/40 sesiones) en x1 y x2, usando dumps existentes."
        ),
        "holdout_used": False,
        "backtests_reexecuted": False,
        "process_8765_touched": False,
        "calendar": {
            "path": "_delta_calendar.json",
            "sha256": sha256(CALENDAR_PATH),
            "sessions": len(days),
            "first": days[0],
            "last": days[-1],
        },
        "seed": SEED,
        "resamples": RESAMPLES,
        "paired_by_session": True,
        "p_method": "2 * min(P(total<=0), P(total>=0)); p percentil, sin +1",
        "methods": {
            "legacy_full_blocks": (
                "ceil(n/B) bloques completos; última réplica de 370/380/400 "
                "sesiones para n=362. Reproduce el artefacto del p=0.1966."
            ),
            "exact_n": (
                "Bloques hasta agotar n; último bloque recortado. Exactamente "
                "362 sesiones por réplica (validate_delta.py actual)."
            ),
        },
        "block_sizes": list(BLOCK_SIZES),
        "artifact_sources": {
            "coste_1x_2x_20261125.json": sha256(COSTE_PATH),
            "bootstrap_delta_candidates_20261126.json": sha256(CANDIDATES_PATH),
            "research/validate_delta.py": sha256(ROOT / "research/validate_delta.py"),
        },
        "checks": checks,
        "all_checks_ok": all_checks_ok,
        "regimes": regimes,
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for regime, data in regimes.items():
        print(
            f"[{regime}] delta {data['point_delta']:.2f} "
            f"({data['base_net']:.2f} -> {data['variant_net']:.2f}); "
            f"activas {data['active_sessions']}, "
            f"delta distinto de 0 en {data['non_zero_delta_sessions']} sesiones"
        )
        for method, runs in data["runs"].items():
            for run in runs:
                print(
                    f"  {method:<18} B={run['block_length']:>2} "
                    f"n*={run['n_resampled_sessions']:>3} "
                    f"IC95 [{run['ci95']['low']:>9.2f},{run['ci95']['high']:>9.2f}] "
                    f"p={run['p_two_sided']:.4f} "
                    f"P<=0={run['share_boot_le_zero']:.4f}"
                )
    print(f"checks: {json.dumps(checks, ensure_ascii=False)}")
    print(f"all_checks_ok={all_checks_ok}; wrote {OUT_PATH.relative_to(ROOT)}")
    return 0 if all_checks_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
