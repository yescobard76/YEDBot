"""Laboratorio gate: pre-registration, YEDBot gates and learned ideas.

The gate reuses the existing research tooling: ``scripts/research_tendencia``
for the W1-W6 backtest and gates, ``server/experiments.AttemptRegistry`` for
the multiple-testing counter, and ``server/montecarlo`` through the research
script. It never opens the holdout, never changes the live config and never
auto-merges an idea.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import math
import os
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

from .config import BASE_DIR, apply_settings
from .experiments import AttemptRegistry
from .lab import (
    ALLOWED_PARAMETER_PATCHES,
    TREND_FILTERS,
    change_key,
    current_config,
)
from .timeutil import et_date, et_date_str

DD_LIMIT_USD = 8750.0
PF_MIN = 1.335
COST2X_PF_MIN = 1.10
MC_P_MAX_LOSS_MAX = 0.25
MC_DD_LIMIT_USD = 8750.0
OOS_PF_MIN = 1.0

_GATE_LOCK = threading.Lock()


class LabIdeaNotFound(LookupError):
    """The idea id does not exist in the lab queue."""


class LabGateUnavailable(RuntimeError):
    """The gate cannot run right now (for example, missing W1-W6 data)."""


def lab_root() -> Path:
    raw = os.environ.get("YED_LAB_ROOT", "").strip()
    if raw:
        path = Path(raw).expanduser()
        return path if path.is_absolute() else BASE_DIR / path
    return BASE_DIR


def _same_value(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return abs(float(left) - float(right)) < 1e-9
    return bool(left == right)


def _validate_value(spec: Mapping[str, Any], value: Any) -> tuple[Any, str]:
    kind = spec.get("type")
    if kind == "bool":
        if not isinstance(value, bool):
            return None, "must be true or false"
        return value, ""
    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            return None, "must be an integer"
        if value < int(spec["min"]) or value > int(spec["max"]):
            return None, f"must be between {spec['min']} and {spec['max']}"
        return value, ""
    if kind == "float":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None, "must be a number"
        number = float(value)
        if math.isnan(number) or math.isinf(number):
            return None, "must be finite"
        if number < float(spec["min"]) or number > float(spec["max"]):
            return None, f"must be between {spec['min']} and {spec['max']}"
        return number, ""
    if kind == "choice":
        choices = list(spec["choices"])
        if value not in choices:
            return None, f"must be one of {', '.join(str(item) for item in choices)}"
        return value, ""
    if kind in ("time", "time_or_empty"):
        if kind == "time_or_empty" and value in ("", None):
            return "", ""
        if not isinstance(value, str):
            return None, "must be HH:MM"
        text = value.strip()
        parts = text.split(":")
        if len(parts) != 2 or not all(part.isdigit() for part in parts):
            return None, "must be HH:MM"
        hour, minute = int(parts[0]), int(parts[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None, "must be HH:MM"
        return f"{hour:02d}:{minute:02d}", ""
    return None, "has an unknown type"


def _live_values(live_config: Mapping[str, Any] | None) -> dict[str, Any]:
    source = current_config() if live_config is None else live_config
    out: dict[str, Any] = {}
    for section, values in source.items():
        if isinstance(values, Mapping):
            out[str(section)] = dict(values)
    return out


def validate_change(
    change: Any,
    live_config: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any] | None, str]:
    """Return a safe patch or a clear reason why it cannot be tested."""
    if not isinstance(change, Mapping) or not change:
        return None, "change is empty"
    if "trend_filter" in change:
        if len(change) != 1:
            return None, "trend_filter must be the only key"
        name = change["trend_filter"]
        if not isinstance(name, str) or name not in TREND_FILTERS:
            return None, f"unknown trend filter: {name!r}"
        return {"trend_filter": name}, ""
    live = _live_values(live_config)
    normalised: dict[str, Any] = {}
    for section, raw_params in change.items():
        if section not in ALLOWED_PARAMETER_PATCHES:
            return None, f"unknown section: {section}"
        if not isinstance(raw_params, Mapping) or not raw_params:
            return None, f"section {section} must be a non-empty object"
        params = ALLOWED_PARAMETER_PATCHES[str(section)]
        out_section: dict[str, Any] = {}
        for key, raw_value in raw_params.items():
            if key not in params:
                return None, f"unknown parameter: {section}.{key}"
            value, error = _validate_value(params[str(key)], raw_value)
            if error:
                return None, f"{section}.{key} {error}"
            current = (live.get(str(section)) or {}).get(str(key))
            if current is not None and _same_value(value, current):
                continue
            out_section[str(key)] = value
        if out_section:
            normalised[str(section)] = out_section
    if not normalised:
        return None, "change equals live config"
    return normalised, ""


def evaluate_gate(
    derived: Mapping[str, Any],
    cost2x: Mapping[str, Any],
    base_gates: Mapping[str, Mapping[str, Any]],
    oos: Mapping[str, Any],
    attempts: int,
) -> dict[str, dict[str, Any]]:
    """Add the lab gates (OOS, MC, PF, DD, cost 2x, drop top-5) to G/Y gates."""
    gates: dict[str, dict[str, Any]] = {
        str(key): dict(value) for key, value in base_gates.items() if key != "PASS"
    }
    pf = derived.get("pf")
    dd = derived.get("dd")
    cost_dd = cost2x.get("dd")
    cost_pf = cost2x.get("pf")
    mc = derived.get("monte_carlo")
    mc_data = mc if isinstance(mc, Mapping) else {}
    p_max_loss = mc_data.get("p_max_loss")
    p_target = mc_data.get("p_target")
    mc_dd = mc_data.get("expected_max_drawdown")
    oos_net = oos.get("net")
    oos_pf = oos.get("profit_factor")
    oos_pass = (
        oos_net is not None
        and float(oos_net) > 0
        and (oos_pf is None or float(oos_pf) >= OOS_PF_MIN)
    )
    mc_pass = (
        p_max_loss is not None
        and float(p_max_loss) <= MC_P_MAX_LOSS_MAX
        and p_target is not None
        and float(p_target) >= float(p_max_loss)
        and mc_dd is not None
        and float(mc_dd) <= MC_DD_LIMIT_USD
    )
    gates["OOS"] = {
        "pass": oos_pass,
        "value": f"net {oos_net} · PF {oos_pf}",
    }
    gates["MC"] = {
        "pass": mc_pass,
        "value": f"p_max_loss {p_max_loss} · p_target {p_target} · DD esp. {mc_dd}",
    }
    gates["PF"] = {
        "pass": pf is not None and float(pf) > PF_MIN,
        "value": pf,
    }
    gates["DD"] = {
        "pass": (
            dd is not None
            and cost_dd is not None
            and float(dd) <= DD_LIMIT_USD
            and float(cost_dd) <= DD_LIMIT_USD
        ),
        "value": f"1x {dd} · 2x {cost_dd}",
    }
    gates["COST2X"] = {
        "pass": cost_pf is not None and float(cost_pf) >= COST2X_PF_MIN,
        "value": cost_pf,
    }
    gates["DROP_TOP5"] = {
        "pass": float(derived.get("drop_best5_net") or 0.0) > 0,
        "value": derived.get("drop_best5_net"),
    }
    gates["PASS"] = {
        "pass": all(item.get("pass") is True for item in gates.values()),
        "value": None,
    }
    return gates


def _oos_stats(trades: list[dict[str, Any]], trend: Any) -> dict[str, Any]:
    subset = [
        trade
        for trade in trades
        if trend._window_of(et_date(int(trade["exit_ts"]))) in ("W5", "W6")
    ]
    pnls = [float(trade["pnl"]) for trade in subset]
    wins = sum(value for value in pnls if value > 0)
    losses = sum(-value for value in pnls if value < 0)
    net = sum(pnls)
    pf = wins / losses if losses > 0 else None
    return {
        "trades": len(subset),
        "net": round(net, 2),
        "profit_factor": round(pf, 2) if pf is not None else None,
    }


def default_gate_runner(
    change: Mapping[str, Any],
    attempts: int,
    *,
    root: Path | None = None,
) -> dict[str, Any]:
    """Run W1-W6 development gates with the existing research script."""
    base = Path(root or lab_root())
    data_csv = base / "data" / "bars.csv"
    if not data_csv.is_file():
        raise LabGateUnavailable(
            "data/bars.csv not found; the gate needs the W1-W6 development data."
        )
    trend = importlib.import_module("scripts.research_tendencia_20261225")
    settings = trend.base_settings()
    sessions, source, dataset = trend.load_sessions(settings)
    dataset_ok = trend.dataset_integrity(dataset, len(sessions))
    indicators = trend.build_indicators(sessions, settings)
    if "trend_filter" in change:
        variant = trend.VARIANTS[str(change["trend_filter"])]
        variant_settings = settings
    else:
        variant = {"kind": "none"}
        variant_settings = apply_settings(settings, dict(change))
    variant_cache: dict[Any, Any] = {}
    result, _blocked = trend.run_variant(
        variant_settings,
        sessions,
        source,
        dataset,
        "lab",
        variant,
        indicators,
        variant_cache,
    )
    trades = list(result["trades"])
    derived = trend._derived(trades, result["metrics"], None)
    cost_settings = apply_settings(variant_settings, trend.COST_2X)
    cost_result, _cost_blocked = trend.run_variant(
        cost_settings,
        sessions,
        source,
        dataset,
        "lab-cost2x",
        variant,
        indicators,
        variant_cache,
    )
    cost_derived = trend._derived(cost_result["trades"], cost_result["metrics"], None)
    base_cache: dict[Any, Any] = {}
    determinism_ok = trend.determinism_check(
        settings, sessions, source, dataset, indicators, base_cache
    )
    raw_adjusted_ok = trend.raw_adjusted_check(
        settings, sessions, source, dataset, indicators, base_cache
    )
    base_gates = trend._gates(
        derived,
        cost_derived,
        dataset_ok,
        determinism_ok,
        raw_adjusted_ok,
    )
    oos = _oos_stats(trades, trend)
    gates = evaluate_gate(derived, cost_derived, base_gates, oos, attempts)
    passed = bool(gates["PASS"]["pass"])
    if passed:
        verdict = "PASS"
    elif not gates.get("G4", {}).get("pass"):
        verdict = "INCONCLUSIVE"
    else:
        verdict = "FAIL"
    metrics = {
        "trades": derived.get("trades"),
        "net": derived.get("net"),
        "pf": derived.get("pf"),
        "avg_r": derived.get("avg_r"),
        "dd": derived.get("dd"),
        "dd_2x": cost_derived.get("dd"),
        "cost2x_pf": cost_derived.get("pf"),
        "cost2x_net": cost_derived.get("net"),
        "oos_w5w6": derived.get("oos_w5w6"),
        "oos_pf": oos.get("profit_factor"),
        "oos_trades": oos.get("trades"),
        "drop_best5_net": derived.get("drop_best5_net"),
        "top5_share_gross_pct": derived.get("top5_share_gross_pct"),
        "positive_blocks": derived.get("positive_blocks"),
        "blocks": derived.get("blocks"),
        "monte_carlo": derived.get("monte_carlo"),
        "attempts": attempts,
        "bonferroni_alpha": round(0.05 / max(1, attempts), 5),
    }
    return {
        "gates": gates,
        "pass": passed,
        "verdict": verdict,
        "metrics": metrics,
    }


def _sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _gates_table() -> str:
    return "\n".join(
        [
            "| ID | Rule | Threshold |",
            "|---|---|---|",
            "| G1 | Dataset integrity | 362/362 sessions, aligned, no gaps, valid CSV |",
            "| G2 | Determinism | Repeating W1 gives identical trades |",
            "| G3 | Raw vs adjusted | Same W1 trades in both series modes |",
            "| G4 | Sample | >= 60 trades, >= 15 long and >= 15 short |",
            "| G5 | Net edge | PF >= 1.10 and avg R >= +0.05 |",
            "| G6 | Risk | Max drawdown <= 8,750 USD in 1x and 2x |",
            "| G7 | Consistency | >= 5/6 positive blocks; no block with >= 15 trades and PF < 0.70 |",
            "| G8 | Cost robustness | PF >= 1.10 with cost 2x |",
            "| G9 | Outliers | Net > 0 after dropping the 5 best trades |",
            "| G10 | Concentration | Top 5 <= 50% of gross profit; best block <= 70% of net; ex-best block > 0 |",
            "| G11 | Statistics | Bootstrap 80% lower bound of mean R > 0 |",
            "| G12 | Shorts | Short PF >= 0.95 and short avg R >= -0.05 with >= 15 shorts |",
            "| G13 | Ambiguity | Ambiguous bars <= 5% of trades |",
            "| G14 | Result integrity | Every trade has signal_id, contract and expiry; no duplicates |",
            "| Y1 | Sample | >= 40 closed trades |",
            "| Y2 | Net edge | PF >= 1.335 in 1x |",
            "| Y3 | Double costs | PF >= 1.10 in 2x |",
            "| OOS | Out of sample W5+W6 | Net > 0 and PF >= 1.00 |",
            "| MC | Monte Carlo | p_max_loss <= 0.25, p_target >= p_max_loss, expected max DD <= 8,750 USD |",
            "| PF | Profit factor | PF > 1.335 |",
            "| DD | Drawdown | <= 8,750 USD in 1x and 2x |",
            "| COST2X | Cost 2x | PF >= 1.10 |",
            "| DROP_TOP5 | Without top 5 | Net > 0 |",
        ]
    )


def render_prereg(
    idea: Mapping[str, Any],
    hypothesis_id: str,
    change: Mapping[str, Any],
    attempts: int,
    now: int,
) -> str:
    date_text = et_date_str(now)
    alpha = round(0.05 / max(1, attempts), 5)
    change_json = json.dumps(dict(change), ensure_ascii=False, sort_keys=True)
    return f"""# Pre-registration {hypothesis_id} - {idea.get('name', '')}

**Version:** 1.0
**Date:** {date_text}
**Hypothesis:** {hypothesis_id}
**Status:** pre-registered, not run yet. Lock: `reports/lab/{hypothesis_id}.lock.json`
**Base:** live config `profiles/live_8765/config.json` (read-only), `paper`, `next_open`.
**Idea id:** {idea.get('id')}
**Motivating stat:** {idea.get('motivating_stat', '')}
**Hypothesis text:** {idea.get('hypothesis', '')}
**Proposed change:** {idea.get('change_proposed', '')}
**Structured change:** `{change_json}`

## Scope

- Development sample: W1-W6, 2025-01-10 to 2026-06-30, 362 sessions, `data/bars.csv`.
- Holdout H1 (2026-07-01 to 2026-10-30) is sealed and is not opened.
- Forward gate is sealed until 2027-06-14.
- This is in-sample research. A PASS is a candidate for a PR with tests, not a live config change.
- The gate never changes `server/strategy/strategy.py`, `engine.py`, `execution.py`, `config.py`, `risk.py`, `data/config.json` or the live config.

## Gates

{_gates_table()}

## Multiple testing

- Attempt number: {attempts}
- Bonferroni alpha: {alpha}
- Every tested idea is recorded once in `reports/experiments/attempts.jsonl`.

## Decision

- PASS: all gates pass -> candidate for a PR with tests; live config unchanged; holdout stays sealed.
- FAIL: any gate fails -> learned; do not repeat.
- INCONCLUSIVE: G4 is not met -> learned; do not repeat.
"""


def write_prereg(
    root: Path,
    idea: Mapping[str, Any],
    hypothesis_id: str,
    change: Mapping[str, Any],
    attempts: int,
    now: int,
) -> tuple[str, str]:
    safe_id = re.sub(r"[^A-Za-z0-9._-]+", "-", hypothesis_id).strip("-")
    if not safe_id:
        safe_id = f"H-LAB-{idea.get('id', 0)}"
    lab_dir = root / "reports" / "lab"
    lab_dir.mkdir(parents=True, exist_ok=True)
    doc_path = lab_dir / f"{safe_id}.md"
    lock_path = lab_dir / f"{safe_id}.lock.json"
    doc = render_prereg(idea, safe_id, change, attempts, now)
    doc_path.write_text(doc, encoding="utf-8")
    lock = {
        "schema": "lab-prereg-lock-v1",
        "hypothesis_id": safe_id,
        "idea_id": idea.get("id"),
        "created_at": datetime.fromtimestamp(now, tz=timezone.utc).isoformat(),
        "doc_path": str(doc_path.relative_to(root)).replace("\\", "/"),
        "doc_sha256": hashlib.sha256(doc.encode("utf-8")).hexdigest(),
        "change": dict(change),
        "attempts": attempts,
        "live_config_sha256": _sha256_file(root / "profiles" / "live_8765" / "config.json"),
        "data_sha256": _sha256_file(root / "data" / "bars.csv"),
    }
    lock_path.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return str(doc_path.relative_to(root)).replace("\\", "/"), str(lock_path.relative_to(root)).replace("\\", "/")


def _fmt(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{float(value):.2f}"
    return str(value)


def summary_text(
    verdict: str,
    gates: Mapping[str, Mapping[str, Any]],
    metrics: Mapping[str, Any],
    attempts: int,
) -> str:
    mc = metrics.get("monte_carlo")
    mc_data = mc if isinstance(mc, Mapping) else {}
    parts = [
        f"PF {_fmt(metrics.get('pf'))}",
        f"DD {_fmt(metrics.get('dd'))}",
        f"OOS {_fmt(metrics.get('oos_w5w6'))}",
        f"cost 2x PF {_fmt(metrics.get('cost2x_pf'))}",
        f"MC p_max_loss {_fmt(mc_data.get('p_max_loss'))}",
        f"attempts {attempts}",
    ]
    if verdict == "PASS":
        return "PASS: all gates passed (" + ", ".join(parts) + "). Candidate for a PR with tests; live config unchanged."
    failed = [
        str(key)
        for key, value in gates.items()
        if key != "PASS" and isinstance(value, Mapping) and not value.get("pass")
    ]
    if verdict == "INCONCLUSIVE":
        return "INCONCLUSIVE: G4 not met (" + ", ".join(parts) + "). Learned; do not repeat."
    return "FAIL: failed gates " + ", ".join(failed) + " (" + ", ".join(parts) + "). Learned; do not repeat."


def _parse_change(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def run_gate(
    idea: Mapping[str, Any],
    *,
    root: Path | None = None,
    runner: Callable[[Mapping[str, Any], int], dict[str, Any]] | None = None,
    registry: AttemptRegistry | None = None,
    now: int | None = None,
) -> dict[str, Any]:
    base = Path(root or lab_root())
    now_ts = int(now if now is not None else time.time())
    change, reason = validate_change(_parse_change(idea.get("change_json")))
    if change is None:
        note = f"Not auto-testable: {reason}"
        return {
            "status": "pending",
            "note": note,
            "result": note,
            "gates": {},
            "attempts": 0,
            "prereg_path": "",
            "hypothesis_id": "",
            "result_json": {"note": reason},
        }
    date_text = et_date_str(now_ts)
    hypothesis_id = str(idea.get("hypothesis_id") or f"H-LAB-{idea.get('id')}-{date_text}")
    attempts_registry = registry or AttemptRegistry()
    next_attempt = attempts_registry.count() + 1
    prereg_path, lock_path = write_prereg(base, idea, hypothesis_id, change, next_attempt, now_ts)
    try:
        if runner is None:
            outcome = default_gate_runner(change, next_attempt, root=base)
        else:
            outcome = runner(change, next_attempt)
    except LabGateUnavailable as exc:
        note = f"Gate not run: {exc}"
        return {
            "status": "pending",
            "note": note,
            "result": note,
            "gates": {},
            "attempts": attempts_registry.count(),
            "prereg_path": prereg_path,
            "hypothesis_id": hypothesis_id,
            "result_json": {"note": str(exc), "lock_path": lock_path},
        }
    attempts_registry.record(
        hypothesis_id,
        title=str(idea.get("name") or ""),
        description=str(idea.get("change_proposed") or ""),
        meta={
            "idea_id": idea.get("id"),
            "change": change,
            "motivating_stat": idea.get("motivating_stat") or "",
        },
    )
    attempts = attempts_registry.count()
    gates: dict[str, dict[str, Any]] = {}
    gates_raw = outcome.get("gates")
    if isinstance(gates_raw, Mapping):
        for key, value in gates_raw.items():
            if isinstance(value, Mapping):
                gates[str(key)] = dict(value)
    passed = bool(outcome.get("pass"))
    verdict = str(outcome.get("verdict") or ("PASS" if passed else "FAIL"))
    metrics: dict[str, Any] = {}
    metrics_raw = outcome.get("metrics")
    if isinstance(metrics_raw, Mapping):
        metrics = {str(key): value for key, value in metrics_raw.items()}
    summary = summary_text(verdict, gates, metrics, attempts)
    proposal = None
    if passed:
        proposal = outcome.get("proposal") or {
            "status": "ready_for_pr",
            "title": f"Lab idea: {idea.get('name', '')}",
            "tests": ["tests/test_lab_gate.py", "tests/test_lab_api.py"],
            "note": (
                "Open a PR with the pre-registration, gate results and tests. "
                "Do not change the live config or data/config.json. Holdout H1 stays sealed."
            ),
        }
    result_json = {
        "hypothesis_id": hypothesis_id,
        "prereg_path": prereg_path,
        "lock_path": lock_path,
        "attempts": attempts,
        "bonferroni_alpha": round(0.05 / max(1, attempts), 5),
        "verdict": verdict,
        "pass": passed,
        "failed_gates": [
            str(key)
            for key, value in gates.items()
            if key != "PASS" and isinstance(value, Mapping) and not value.get("pass")
        ],
        "gates": gates,
        "metrics": metrics,
        "proposal": proposal,
    }
    return {
        "status": "passed" if passed else "rejected",
        "note": summary,
        "result": summary,
        "gates": gates,
        "attempts": attempts,
        "prereg_path": prereg_path,
        "hypothesis_id": hypothesis_id,
        "result_json": result_json,
    }


def test_idea(
    store: Any,
    idea_id: int,
    *,
    root: Path | None = None,
    runner: Callable[[Mapping[str, Any], int], dict[str, Any]] | None = None,
    registry: AttemptRegistry | None = None,
    now: int | None = None,
) -> dict[str, Any]:
    """Run the gate once for one idea and store the result."""
    now_ts = int(now if now is not None else time.time())
    idea = store.get_lab_idea(idea_id)
    if idea is None:
        raise LabIdeaNotFound(f"Lab idea {idea_id} not found")
    if idea["status"] in ("passed", "rejected"):
        return {
            "ok": True,
            "idea": idea,
            "message": "Idea already tested.",
            "already_tested": True,
        }
    if not _GATE_LOCK.acquire(blocking=False):
        return {
            "ok": False,
            "idea": idea,
            "message": "Another gate is running. Try again later.",
            "already_tested": False,
        }
    try:
        change, _reason = validate_change(_parse_change(idea.get("change_json")))
        if change is not None:
            key = change_key(change)
            for other in store.list_lab_ideas(limit=1000):
                if other["id"] == idea_id or other["status"] != "rejected":
                    continue
                other_change, _other_reason = validate_change(
                    _parse_change(other.get("change_json"))
                )
                if other_change is not None and change_key(other_change) == key:
                    label = other.get("hypothesis_id") or f"idea {other['id']}"
                    note = f"Already tested as {label} (rejected). Learned; do not repeat."
                    updated = store.update_lab_idea(
                        idea_id,
                        status="pending",
                        result=note,
                        result_json={"note": note, "duplicate_of": other["id"]},
                        updated_ts=now_ts,
                    )
                    return {
                        "ok": False,
                        "idea": updated,
                        "message": note,
                        "already_tested": False,
                    }
        store.update_lab_idea(
            idea_id,
            status="testing",
            result="Gate running...",
            updated_ts=now_ts,
        )
        try:
            gate = run_gate(
                idea,
                root=root,
                runner=runner,
                registry=registry,
                now=now_ts,
            )
        except Exception as exc:
            note = f"Gate error: {exc}"
            updated = store.update_lab_idea(
                idea_id,
                status="pending",
                result=note,
                result_json={"error": str(exc)},
                updated_ts=now_ts,
            )
            return {
                "ok": False,
                "idea": updated,
                "message": note,
                "already_tested": False,
            }
        status = str(gate.get("status") or "pending")
        updated = store.update_lab_idea(
            idea_id,
            status=status,
            result=str(gate.get("result") or gate.get("note") or ""),
            result_json=gate.get("result_json") or {},
            prereg_path=str(gate.get("prereg_path") or ""),
            hypothesis_id=str(gate.get("hypothesis_id") or ""),
            attempts=int(gate.get("attempts") or 0),
            updated_ts=now_ts,
        )
        return {
            "ok": status in ("passed", "rejected"),
            "idea": updated,
            "message": str(gate.get("result") or gate.get("note") or ""),
            "already_tested": False,
        }
    finally:
        _GATE_LOCK.release()
