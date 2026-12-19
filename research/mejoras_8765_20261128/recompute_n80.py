#!/usr/bin/env python3
"""Traza los cuatro N80 del informe del 8765.

Casos:
- manual_next_open frente a original (`L_minus_C`): el N80 publicado sale de
  la SD histórica por sesión, no del SE del bootstrap. Se marca explícitamente.
- `retr30`: N80 desde el bootstrap `vs_live_next_open` y la fórmula normal.
- `tp30`: N80 desde el mismo bootstrap; el valor publicado sólo coincide si se
  trunca a un decimal, no con redondeo normal.
- `excl_1130_1230`: se rehace desde los trades recomputados con bloque 20,
  10.000 réplicas y semilla 20250102; `live_base_bootstrap` sólo contrasta.

Escribe:
- research/mejoras_8765_20261128/n80_recomputed_20261128.json
- research/mejoras_8765_20261128/n80_recomputed_20261128.json.sha256

No toca el 8765, config, DB, H1, locks ni `data/forward`.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = Path(__file__).resolve().parent
for _path in (ROOT, ROOT / "reports" / "autoloop"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import run_improvement_proposals_20261126 as runner  # noqa: E402
from n80_common import (  # noqa: E402
    N80_FORMULA,
    n80_from_bootstrap,
    n80_from_candidate,
    n80_ops,
)

BASE_RUN = BASE_DIR / "recomputed_1x.json"
CUSTOM_RUN = BASE_DIR / "recomputed_custom.json"
CALENDAR = ROOT / "reports" / "autoloop" / "_delta_calendar.json"
LEGACY = ROOT / "reports" / "autoloop" / "live_base_bootstrap_20261126.json"
POWER = ROOT / "reports" / "autoloop" / "power_forward_3brazos_20261126.json"
PROPS = ROOT / "reports" / "autoloop" / "propuestas_rentabilidad_20261126.json"
RETR_EVIDENCE = (
    ROOT
    / "reports"
    / "autoloop"
    / "audit_8765_20261128"
    / "retr30_forward_evidence_20261128.json"
)
SHADOW = (
    ROOT
    / "reports"
    / "autoloop"
    / "pre_registro_shadow_retr30_tp30_20261128.lock.json"
)
EXCL_POWER = ROOT / "reports" / "autoloop" / "forward_power_exclusions_live_20261127.json"
OUT = BASE_DIR / "n80_recomputed_20261128.json"
SIDECAR = OUT.with_name(OUT.name + ".sha256")

EXPECTED_BLOCK = 20
EXPECTED_RESAMPLES = 10_000
EXPECTED_SEED = 20250102
EXPECTED_SESSIONS = 362

MANUAL_PUBLISHED = 27071.7
MANUAL_OPS_PUBLISHED = 5384
RETR_PUBLISHED = 1286.5
TP_PUBLISHED = 1101.7
EXCL_PUBLISHED = 4600
EXCL_OPS_PUBLISHED = 560

# z usados por los artefactos publicados (no los literales completos de
# NormalDist, que sólo usa n80_common para el caso excl).
MANUAL_Z_ALPHA = 2.241403
MANUAL_Z_POWER = 0.841621
RETR_TP_Z_ALPHA = 1.959964
RETR_TP_Z_POWER = 0.841621


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def check(
    name: str,
    actual: Any,
    expected: Any,
    tolerance: float = 0.0,
    failures: list[str] | None = None,
) -> dict[str, Any]:
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        ok = abs(float(actual) - float(expected)) <= tolerance
    else:
        ok = actual == expected
    if not ok and failures is not None:
        failures.append(f"{name}: actual={actual!r} expected={expected!r}")
    return {
        "name": name,
        "actual": actual,
        "expected": expected,
        "tolerance": tolerance,
        "ok": ok,
    }


def floor1(value: float) -> float:
    return math.floor(value * 10.0) / 10.0


def views(value: float) -> dict[str, Any]:
    return {
        "exact": value,
        "round1": round(value, 1),
        "floor1": floor1(value),
        "ceil": math.ceil(value),
    }


def source_entry(path: Path, role: str, **extra: Any) -> dict[str, Any]:
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "sha256": sha(path),
        "role": role,
        **extra,
    }


def candidate_from_bootstrap(delta: float, boot: dict[str, Any]) -> dict[str, Any]:
    """Adapta la salida de bootstrap_delta al contrato de n80_from_candidate."""
    return {
        "delta_net": delta,
        "bootstrap": {
            "ci95": {"low": boot["ci95"][0], "high": boot["ci95"][1]},
            "p_two_sided": boot["p_two_sided"],
        },
    }


def main() -> int:
    base = load(BASE_RUN)
    custom = load(CUSTOM_RUN)
    calendar = load(CALENDAR)["all"]
    legacy_payload = load(LEGACY)
    power_payload = load(POWER)
    props_payload = load(PROPS)
    retr_evidence = load(RETR_EVIDENCE)
    shadow = load(SHADOW)
    excl_power = load(EXCL_POWER)

    assert runner.BOOTSTRAP_BLOCK == EXPECTED_BLOCK
    assert runner.BOOTSTRAP_RESAMPLES == EXPECTED_RESAMPLES
    assert runner.BOOTSTRAP_SEED == EXPECTED_SEED
    assert len(calendar) == EXPECTED_SESSIONS

    # --- excl_1130_1230: bootstrap fresco desde trades recomputados ---------
    base_variant = base["variants"]["live_next_open"]
    custom_variant = custom["variants"]["excl_1130_1230"]
    base_trades = base_variant["trades"]
    custom_trades = custom_variant["trades"]
    assert len(base_trades) == 72
    assert len(custom_trades) == 44

    boot = runner.bootstrap_delta(custom_trades, base_trades, calendar)
    fresh_candidate = candidate_from_bootstrap(boot["point"], boot)
    excl_n80, excl_conservative_se = n80_from_candidate(fresh_candidate)
    excl_ops = n80_ops(excl_n80, len(custom_trades))
    excl_raw_se_n80 = n80_from_bootstrap(boot["point"], boot["se"])

    legacy_candidate = next(
        c
        for c in legacy_payload["regimes"]["x1"]["candidates"]
        if c["id"] == "excl_1130_1230"
    )
    legacy_boot = legacy_candidate["bootstrap"]
    legacy_n80, legacy_se = n80_from_candidate(legacy_candidate)
    legacy_ops = n80_ops(legacy_n80, legacy_candidate["stats"]["trades"])
    aggregate_delta = round(
        float(custom_variant["aggregate"]["net"])
        - float(base_variant["aggregate"]["net"]),
        2,
    )

    excl_case = {
        "id": "excl_1130_1230",
        "label": "Viva next_open con exclusión 11:30–12:30 frente a live_next_open",
        "sources": [source_entry(CUSTOM_RUN, "variante excl_1130_1230")],
        "comparison": {
            "delta_total_usd": boot["point"],
            "ci95": boot["ci95"],
            "p_two_sided": boot["p_two_sided"],
            "includes_zero": boot["includes_zero"],
            "active_sessions": boot["active_sessions"],
            "sessions": len(calendar),
            "variant_trades": len(custom_trades),
            "reference_trades": len(base_trades),
        },
        "variance": {
            "source": "bootstrap CI95% y p bilateral (SE conservador = máximo)",
            "formula": N80_FORMULA,
            "bootstrap_se_total_usd": boot["se"],
            "conservative_se_total_usd": excl_conservative_se,
            "alpha_two_sided": 0.05,
            "z_alpha": 1.959963984540054,
            "z_power": 0.8416212335729143,
            "block_length": EXPECTED_BLOCK,
            "resamples": EXPECTED_RESAMPLES,
            "seed": EXPECTED_SEED,
        },
        "published": {
            "n80_sessions": EXCL_PUBLISHED,
            "n80_ops": EXCL_OPS_PUBLISHED,
            "rounding": "ceil",
            "ops_rounding": "ceil",
            "sources": [
                source_entry(
                    EXCL_POWER,
                    "N80/N90 operativos publicados; T2 es la referencia primaria",
                )
            ],
        },
        "computed": {
            "n80": views(excl_n80),
            "ops_exact": excl_ops,
            "ops_round": round(excl_ops),
            "ops_ceil": math.ceil(excl_ops),
            "raw_bootstrap_se_n80": views(excl_raw_se_n80),
        },
        "reproduction": {
            "from_bootstrap": True,
            "from_formula": True,
            "matches_published_sessions": math.ceil(excl_n80) == EXCL_PUBLISHED,
            "matches_published_ops": math.ceil(excl_ops) == EXCL_OPS_PUBLISHED,
            "published_rounding": "ceil",
            "status": "reproduced",
        },
        "cross_check": {
            "legacy_n80": views(legacy_n80),
            "legacy_conservative_se_total_usd": legacy_se,
            "matches_point": boot["point"] == legacy_boot["point_delta"],
            "matches_ci95": boot["ci95"]
            == [legacy_boot["ci95"]["low"], legacy_boot["ci95"]["high"]],
            "matches_p": boot["p_two_sided"] == legacy_boot["p_two_sided"],
            "matches_n80": abs(excl_n80 - legacy_n80) <= 1e-6,
        },
    }

    # --- manual next_open frente a original --------------------------------
    manual = power_payload["contrasts"]["L_minus_C"]
    manual_delta = float(manual["delta_total_usd"])
    manual_sd = float(manual["sd_per_session_usd"])
    manual_mean = float(manual["mean_per_session_usd"])
    manual_boot_se = float(manual["bootstrap_se_total_usd"])
    # La fuente publica el N80 desde mean/sd redondeados a 6 decimales, no
    # desde delta_total/sessions; se replica esa fórmula literal.
    manual_from_session_sd = (
        (MANUAL_Z_ALPHA + MANUAL_Z_POWER) * manual_sd / abs(manual_mean)
    ) ** 2
    manual_from_bootstrap = n80_from_bootstrap(
        manual_delta,
        manual_boot_se,
        EXPECTED_SESSIONS,
        MANUAL_Z_ALPHA,
        MANUAL_Z_POWER,
    )
    manual_ops = n80_ops(manual_from_session_sd, 72)
    manual_boot_ops = n80_ops(manual_from_bootstrap, 72)

    manual_case = {
        "id": "manual_vs_original",
        "label": "Manual next_open frente a original (L_minus_C)",
        "sources": [
            source_entry(
                POWER,
                "contraste L_minus_C; N80 y SD por sesión publicados",
            )
        ],
        "comparison": {
            "delta_total_usd": manual_delta,
            "ci95": manual["ci95_total_usd"],
            "p_two_sided": round(
                2.0 * float(manual["p_one_sided_le0"]), 4
            ),
            "sessions": EXPECTED_SESSIONS,
            "ops": 72,
        },
        "variance": {
            "source": "sd_per_session_usd histórica, no el SE del bootstrap",
            "formula": "((z_alpha + z_power) * sd_per_session_usd / abs(mean_per_session_usd))^2",
            "sd_per_session_usd": manual_sd,
            "mean_per_session_usd": manual_mean,
            "alpha_two_sided": manual["alpha_two_sided"],
            "z_alpha": MANUAL_Z_ALPHA,
            "z_power": MANUAL_Z_POWER,
            "bootstrap_se_total_usd": manual_boot_se,
            "bootstrap_se_is_formula_input": False,
            "bootstrap_seed": power_payload["method"]["bootstrap"]["seed"],
            "bootstrap_resamples": power_payload["method"]["bootstrap"]["resamples"],
        },
        "published": {
            "n80_sessions": MANUAL_PUBLISHED,
            "n80_ops": MANUAL_OPS_PUBLISHED,
            "rounding": "round1",
            "ops_rounding": "round",
        },
        "computed": {
            "from_session_sd": views(manual_from_session_sd),
            "from_bootstrap_se": views(manual_from_bootstrap),
            "ops_from_session_sd": {
                "exact": manual_ops,
                "round": round(manual_ops),
                "ceil": math.ceil(manual_ops),
            },
            "ops_from_bootstrap_se": {
                "exact": manual_boot_ops,
                "round": round(manual_boot_ops),
            },
        },
        "reproduction": {
            "from_bootstrap": False,
            "from_formula": True,
            "formula_variance_input": "sd_per_session_usd",
            "matches_published_sessions": abs(
                round(manual_from_session_sd, 1) - MANUAL_PUBLISHED
            )
            <= 0.05,
            "matches_published_ops": abs(round(manual_ops) - MANUAL_OPS_PUBLISHED)
            <= 1,
            "published_rounding": "round1",
            "status": "not_reproduced_from_bootstrap",
        },
    }

    # --- retr30 ------------------------------------------------------------
    ranking = {item["name"]: item for item in props_payload["ranking"]}
    retr30 = ranking["next_open_retr30"]
    retr_boot = retr30["bootstrap"]["vs_live_next_open"]
    retr_n80 = n80_from_bootstrap(
        retr30["delta_live_net"],
        retr_boot["se"],
        EXPECTED_SESSIONS,
        RETR_TP_Z_ALPHA,
        RETR_TP_Z_POWER,
    )
    retr_ops = n80_ops(retr_n80, retr30["ops"])
    retr_power = retr_evidence["power"]

    retr_case = {
        "id": "retr30",
        "label": "next_open_retr30 frente a live_next_open",
        "sources": [
            source_entry(PROPS, "bootstrap vs_live_next_open de retr30"),
            source_entry(RETR_EVIDENCE, "N80 y fórmula publicados de retr30"),
            source_entry(SHADOW, "N80 pre-registrado R_minus_L"),
        ],
        "comparison": {
            "delta_total_usd": retr30["delta_live_net"],
            "ci95": retr_boot["ci95"],
            "p_two_sided": retr_boot["p_two_sided"],
            "sessions": retr_boot["sessions"],
            "active_sessions": retr_boot["active_sessions"],
            "ops": retr30["ops"],
        },
        "variance": {
            "source": "bootstrap vs_live_next_open",
            "formula": "sessions * ((z_alpha + z_power) * bootstrap_se_total_usd / abs(delta_total_usd))^2",
            "bootstrap_se_total_usd": retr_boot["se"],
            "mde80_total_usd": retr_boot["mde80"],
            "alpha_two_sided": retr_power["alpha_two_sided"],
            "z_alpha": RETR_TP_Z_ALPHA,
            "z_power": RETR_TP_Z_POWER,
            "block_length": EXPECTED_BLOCK,
            "resamples": EXPECTED_RESAMPLES,
            "seed": EXPECTED_SEED,
        },
        "published": {
            "n80_sessions": RETR_PUBLISHED,
            "n80_ops": retr_power["n80_ops_at_68_per_362"],
            "n80_ops_rounded": round(retr_ops),
            "rounding": "round1",
            "ops_rounding": "round",
            "sources": [
                source_entry(RETR_EVIDENCE, "power.n80_sessions y ops"),
                source_entry(SHADOW, "sample_size.n80_sessions.R_minus_L"),
            ],
        },
        "computed": {
            "n80": views(retr_n80),
            "ops_exact": retr_ops,
            "ops_round": round(retr_ops),
            "ops_ceil": math.ceil(retr_ops),
            "from_mde_check": EXPECTED_SESSIONS
            * (retr_boot["mde80"] / retr30["delta_live_net"]) ** 2,
        },
        "reproduction": {
            "from_bootstrap": True,
            "from_formula": True,
            "matches_published_sessions": abs(
                round(retr_n80, 1) - RETR_PUBLISHED
            )
            <= 0.05,
            "matches_published_ops": abs(
                float(retr_power["n80_ops_at_68_per_362"]) - retr_ops
            )
            <= 0.1,
            "published_rounding": "round1",
            "status": "reproduced",
        },
    }

    # --- tp30 --------------------------------------------------------------
    tp30 = ranking["next_open_tp30"]
    tp_boot = tp30["bootstrap"]["vs_live_next_open"]
    tp_n80 = n80_from_bootstrap(
        tp30["delta_live_net"],
        tp_boot["se"],
        EXPECTED_SESSIONS,
        RETR_TP_Z_ALPHA,
        RETR_TP_Z_POWER,
    )
    tp_ops = n80_ops(tp_n80, tp30["ops"])
    tp_round1 = round(tp_n80, 1)
    tp_floor1 = floor1(tp_n80)

    tp_case = {
        "id": "tp30",
        "label": "next_open_tp30 frente a live_next_open",
        "sources": [
            source_entry(PROPS, "bootstrap vs_live_next_open de tp30"),
            source_entry(SHADOW, "N80 pre-registrado T_minus_L"),
        ],
        "comparison": {
            "delta_total_usd": tp30["delta_live_net"],
            "ci95": tp_boot["ci95"],
            "p_two_sided": tp_boot["p_two_sided"],
            "sessions": tp_boot["sessions"],
            "active_sessions": tp_boot["active_sessions"],
            "ops": tp30["ops"],
        },
        "variance": {
            "source": "bootstrap vs_live_next_open",
            "formula": "sessions * ((z_alpha + z_power) * bootstrap_se_total_usd / abs(delta_total_usd))^2",
            "bootstrap_se_total_usd": tp_boot["se"],
            "mde80_total_usd": tp_boot["mde80"],
            "alpha_two_sided": 0.05,
            "z_alpha": RETR_TP_Z_ALPHA,
            "z_power": RETR_TP_Z_POWER,
            "block_length": EXPECTED_BLOCK,
            "resamples": EXPECTED_RESAMPLES,
            "seed": EXPECTED_SEED,
        },
        "published": {
            "n80_sessions": TP_PUBLISHED,
            "n80_ops": 219.1,
            "n80_ops_rounded": 219,
            "rounding": "truncate_to_1_decimal",
            "ops_rounding": "round",
            "sources": [
                source_entry(SHADOW, "sample_size.n80_sessions.T_minus_L"),
            ],
        },
        "computed": {
            "n80": views(tp_n80),
            "ops_exact": tp_ops,
            "ops_round": round(tp_ops),
            "ops_ceil": math.ceil(tp_ops),
        },
        "reproduction": {
            "from_bootstrap": True,
            "from_formula": True,
            "matches_published_sessions": tp_round1 == TP_PUBLISHED,
            "matches_published_round1": tp_round1 == TP_PUBLISHED,
            "matches_published_floor1": tp_floor1 == TP_PUBLISHED,
            "matches_published_ops": abs(219.1 - tp_ops) <= 0.1,
            "published_rounding": "truncate_to_1_decimal",
            "status": "formula_matches_but_published_rounding_is_truncated",
        },
    }

    cases = {
        "manual_vs_original": manual_case,
        "retr30": retr_case,
        "tp30": tp_case,
        "excl_1130_1230": excl_case,
    }

    failures: list[str] = []
    checks = [
        check("calendar.sessions", len(calendar), EXPECTED_SESSIONS, failures=failures),
        check("base.trades", len(base_trades), 72, failures=failures),
        check("custom.trades", len(custom_trades), 44, failures=failures),
        check("excl.delta.aggregate_vs_bootstrap", aggregate_delta, boot["point"], 0.01, failures),
        check("excl.bootstrap.point_vs_legacy", boot["point"], legacy_boot["point_delta"], 0.01, failures),
        check("excl.bootstrap.ci95.low_vs_legacy", boot["ci95"][0], legacy_boot["ci95"]["low"], 0.01, failures),
        check("excl.bootstrap.ci95.high_vs_legacy", boot["ci95"][1], legacy_boot["ci95"]["high"], 0.01, failures),
        check("excl.bootstrap.p_vs_legacy", boot["p_two_sided"], legacy_boot["p_two_sided"], 0.0001, failures),
        check("excl.legacy.block_length", legacy_boot["block_length"], EXPECTED_BLOCK, failures=failures),
        check("excl.legacy.resamples", legacy_boot["resamples"], EXPECTED_RESAMPLES, failures=failures),
        check("excl.legacy.seed", legacy_boot["seed"], EXPECTED_SEED, failures=failures),
        check("excl.n80.exact_vs_legacy", excl_n80, legacy_n80, 1e-6, failures),
        check("excl.n80.ceil", math.ceil(excl_n80), EXCL_PUBLISHED, failures=failures),
        check("excl.n80.ops_exact_vs_legacy", excl_ops, legacy_ops, 1e-6, failures),
        check("excl.n80.ops_ceil", math.ceil(excl_ops), EXCL_OPS_PUBLISHED, failures=failures),
        check("excl.n80.conservative_se_vs_legacy", excl_conservative_se, legacy_se, 1e-6, failures),
        check("excl.n80.raw_bootstrap_se", excl_raw_se_n80, 4546.310712332959, 1e-6, failures),
        check("manual.delta", manual_delta, 820.18, 0.01, failures),
        check("manual.sd_per_session", manual_sd, 120.915272, 1e-6, failures),
        check("manual.mean_per_session", manual_mean, 2.265691, 1e-6, failures),
        check("manual.n80.from_session_sd", manual_from_session_sd, 27071.652481147656, 1e-6, failures),
        check("manual.n80.round1", round(manual_from_session_sd, 1), MANUAL_PUBLISHED, 0.001, failures),
        check("manual.n80.from_bootstrap_se", manual_from_bootstrap, 26883.712478151836, 1e-6, failures),
        check("manual.n80.bootstrap_does_not_match_published", abs(round(manual_from_bootstrap, 1) - MANUAL_PUBLISHED) > 0.05, True, failures=failures),
        check("manual.ops.round", round(manual_ops), MANUAL_OPS_PUBLISHED, failures=failures),
        check("retr.bootstrap_se", retr_boot["se"], 1890.51, 0.01, failures),
        check("retr.delta", retr30["delta_live_net"], 2809.48, 0.01, failures),
        check("retr.n80", retr_n80, 1286.536896330491, 1e-6, failures),
        check("retr.n80.round1", round(retr_n80, 1), RETR_PUBLISHED, 0.001, failures),
        check("retr.n80.matches_published", abs(round(retr_n80, 1) - RETR_PUBLISHED) <= 0.05, True, failures=failures),
        check("retr.ops", retr_ops, 241.7, 0.1, failures),
        check("retr.from_mde_check", EXPECTED_SESSIONS * (retr_boot["mde80"] / retr30["delta_live_net"]) ** 2, 1286.5347304053832, 1e-6, failures),
        check("tp.bootstrap_se", tp_boot["se"], 1268.19, 0.01, failures),
        check("tp.delta", tp30["delta_live_net"], 2036.54, 0.01, failures),
        check("tp.n80", tp_n80, 1101.7902809573343, 1e-6, failures),
        check("tp.n80.round1", tp_round1, 1101.8, 0.001, failures),
        check("tp.n80.floor1", tp_floor1, TP_PUBLISHED, 0.001, failures),
        check("tp.n80.round1_not_published", tp_round1 != TP_PUBLISHED, True, failures=failures),
        check("tp.n80.floor1_is_published", tp_floor1 == TP_PUBLISHED, True, failures=failures),
        check("tp.ops", tp_ops, 219.1, 0.1, failures),
        check("shadow.retr_n80", shadow["sample_size"]["n80_sessions"]["R_minus_L"], RETR_PUBLISHED, 0.001, failures),
        check("shadow.tp_n80", shadow["sample_size"]["n80_sessions"]["T_minus_L"], TP_PUBLISHED, 0.001, failures),
        check("excl.published_n80", excl_power["targets"]["primary_n80_sessions"], EXCL_PUBLISHED, failures=failures),
        check("excl.published_ops", excl_power["targets"]["primary_n80_ops"]["T2"], EXCL_OPS_PUBLISHED, failures=failures),
    ]

    alerts = [
        {
            "case": "manual_vs_original",
            "kind": "not_reproduced_from_bootstrap",
            "published_n80_sessions": MANUAL_PUBLISHED,
            "bootstrap_n80_sessions": manual_from_bootstrap,
            "session_sd_n80_sessions": manual_from_session_sd,
            "detail": (
                "El N80 publicado (27071,7) sale de sd_per_session_usd=120,915272 "
                "y mean=2,265691, no del bootstrap_se=2292,57. Con el bootstrap "
                "sale 26883,7; el bootstrap no es el insumo de la fórmula publicada."
            ),
        },
        {
            "case": "tp30",
            "kind": "formula_matches_but_published_rounding_is_truncated",
            "published_n80_sessions": TP_PUBLISHED,
            "formula_n80_sessions": tp_n80,
            "round1": tp_round1,
            "floor1": tp_floor1,
            "detail": (
                "La fórmula desde el bootstrap da 1101,7903. El redondeo normal "
                "a un decimal da 1101,8; el lock publica 1101,7, que sólo coincide "
                "con truncamiento a un decimal."
            ),
        },
    ]

    summary = {
        "reproduced_from_bootstrap_and_formula": [
            "retr30",
            "tp30",
            "excl_1130_1230",
        ],
        "not_reproduced_from_bootstrap": ["manual_vs_original"],
        "rounding_mismatch_under_round1": ["tp30"],
        "explicit_alerts": len(alerts),
    }

    payload = {
        "schema": "n80-traceability-8765-20261128-v2",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generated_by": "research/mejoras_8765_20261128/recompute_n80.py",
        "purpose": (
            "Trazar los cuatro N80 del informe: manual−original, retr30, tp30 "
            "y excl_1130_1230. Para cada uno se registra la fuente, el bootstrap, "
            "la varianza usada, la fórmula, el valor exacto, el redondeo y si el "
            "valor publicado se reproduce desde el bootstrap."
        ),
        "scope": {
            "windows": ["W1", "W2", "W3", "W4", "W5", "W6"],
            "sessions": len(calendar),
            "holdout_used": False,
            "cases": list(cases),
        },
        "method": {
            "n80_formula": N80_FORMULA,
            "n80_rounding": "por caso: round1, truncate_to_1_decimal o ceil",
            "excl_bootstrap": "moving-block bootstrap circular, exact n, paired by session",
            "excl_block_length": EXPECTED_BLOCK,
            "excl_resamples": EXPECTED_RESAMPLES,
            "excl_seed": EXPECTED_SEED,
            "manual_variance": "sd_per_session_usd, no bootstrap_se_total_usd",
            "retr_tp_bootstrap": "vs_live_next_open de propuestas_rentabilidad_20261126.json",
            "implementation": "reports/autoloop/n80_common.py",
        },
        "sources": {
            "recomputed_1x": source_entry(
                BASE_RUN,
                "base live_next_open",
                variant="live_next_open",
                trades=len(base_trades),
                aggregate=base_variant["aggregate"],
            ),
            "recomputed_custom": source_entry(
                CUSTOM_RUN,
                "variante excl_1130_1230",
                variant="excl_1130_1230",
                trades=len(custom_trades),
                aggregate=custom_variant["aggregate"],
            ),
            "calendar": source_entry(
                CALENDAR,
                "calendario de 362 sesiones; no aporta PnL",
            ),
            "power_forward_3brazos": source_entry(
                POWER,
                "manual−original; N80 desde SD por sesión, bootstrap sólo contraste",
            ),
            "propuestas_rentabilidad": source_entry(
                PROPS,
                "bootstrap de retr30 y tp30",
            ),
            "retr30_forward_evidence": source_entry(
                RETR_EVIDENCE,
                "N80/fórmula publicados de retr30",
            ),
            "shadow_lock": source_entry(
                SHADOW,
                "N80 pre-registrado de retr30 y tp30",
            ),
            "excl_power": source_entry(
                EXCL_POWER,
                "N80/N90 operativos publicados de excl_1130",
            ),
            "legacy_live_base": source_entry(
                LEGACY,
                "sólo contraste de excl_1130; no insumo",
            ),
        },
        "cases": cases,
        "summary": summary,
        "alerts": alerts,
        "checks": checks,
        "failures": failures,
        "ok": not failures,
        "constraints": {
            "config_written": False,
            "db_written": False,
            "holdout_used": False,
            "live_process_touched": False,
            "legacy_used_as_input": False,
            "legacy_used_as_cross_check": True,
            "reports_read_only": True,
        },
    }

    OUT.write_bytes(
        (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )
    SIDECAR.write_bytes(
        f"{sha(OUT)}  {OUT.relative_to(ROOT).as_posix()}\n".encode("utf-8")
    )
    print(
        json.dumps(
            {
                "out": str(OUT.relative_to(ROOT)),
                "sha256": sha(OUT),
                "sidecar": str(SIDECAR.relative_to(ROOT)),
                "cases": {
                    key: {
                        "published": case["published"]["n80_sessions"],
                        "computed": (
                            case["computed"].get("n80")
                            or case["computed"]["from_session_sd"]
                        )["exact"],
                        "status": case["reproduction"]["status"],
                    }
                    for key, case in cases.items()
                },
                "alerts": [alert["kind"] for alert in alerts],
                "ok": payload["ok"],
                "failures": failures,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
