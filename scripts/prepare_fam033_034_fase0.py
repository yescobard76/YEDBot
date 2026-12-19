#!/usr/bin/env python3
"""Fase 0 de la familia 0,33 / 0,34 / 0,30 — preparación y verificación read-only.

Lee el snapshot congelado de la config viva (`1b981d…`) y el pre-registro v1.1,
materializa tres perfiles inmutables (R33, R34, R30), un manifiesto, una captura
draft y el checklist G0–G12. No crea ventana, captura, feed, DB, motor, replay,
backtest ni paper; no escribe la config del 8765 ni toca su proceso.

La fase 0 queda **bloqueada**, no ejecutable, por tres incompatibilidades de
ventana que el propio pre-registro no resuelve:

1. el piloto 742 empieza el 2026-12-07, dentro de P1 (2026-12-01..2029-11-30),
   que el v1.1 §2 declara no reutilizable;
2. desde el 2026-12-07 solo quedan ~738 sesiones hasta `FORWARD_END` (2029-11-30),
   menos que las 742 del piloto;
3. el confirmatorio 5.002 no cabe en el harness (3 años, ~742 sesiones).

`can_execute` permanece en `false`. Los bloqueos se registran, no se sortean.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from copy import deepcopy
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Mapping

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BASE_PATH = (
    PROJECT_ROOT
    / "reports"
    / "reprice_fill_audit_20261201"
    / "live_config_snapshot_20261201.json"
)
SPEC_PATH = (
    PROJECT_ROOT
    / "docs"
    / "PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md"
)
P1_LOCK_PATH = (
    PROJECT_ROOT
    / "reports"
    / "autoloop"
    / "pre_registro_forward_3brazos_20261126.lock.json"
)
WINDOWS_PATH = PROJECT_ROOT / "server" / "market" / "windows.py"
LIVE_CONFIG_PATH = PROJECT_ROOT / "profiles" / "live_8765" / "config.json"

OUT_DIR = PROJECT_ROOT / "reports" / "fase0_fam033_034_20261205"
MANIFEST_PATH = OUT_DIR / "FASE0_FAM033_034.json"
MD_PATH = OUT_DIR / "FASE0_FAM033_034.md"
CAPTURE_PATH = OUT_DIR / "CAPTURE_FAM033_034.md"
CHECKLIST_PATH = OUT_DIR / "CHECKLIST_G0_G12.md"
VERIFICATION_PATH = OUT_DIR / "verification_fam033_034_fase0.json"
SUMS_PATH = OUT_DIR / "SHA256SUMS"

SCHEMA = "fam033034-phase0-v1"
STATUS = "phase0_blocked_not_executable"
HYPOTHESIS_ID = "H-FWD-FAM-033-034-2026-12-05"
WINDOW_ID = "FAM033034-2026-12-07-A"
FEED_PATH = f"data/forward/{WINDOW_ID}/capture/bars_forward.csv"
PILOT_START = "2026-12-07"
PILOT_END = "2029-11-30"
PILOT_SESSIONS = 742
CONFIRMATORY_SESSIONS = 5002
ARMS = ("R33", "R34", "R30")
THRESHOLDS = {"R33": 0.33, "R34": 0.34, "R30": 0.30}
ROLES = {"R33": "primary", "R34": "sensitivity", "R30": "control"}
BASE_SHA256 = "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c"
BASE_FILL_MODEL = "signal_price"
BASE_SERIES_MODE = "adjusted"
BASE_LOOP_SESSIONS = True
BASE_RETRACEMENT = 0.382

ALLOWED_BASE_PATHS = (
    "execution.fill_model",
    "feed.csv_path",
    "feed.loop_sessions",
    "feed.series_mode",
    "strategy.or_retracement_pct",
)

GUARD_KEYS = (
    "window_created",
    "capture_created",
    "feed_created",
    "data_written",
    "database_created",
    "engine_started",
    "forward_executed",
    "replay_executed",
    "backtest_executed",
    "paper_executed",
    "http_8765_used",
    "db_8765_opened",
    "config_8765_written",
    "process_8765_touched",
    "live_profile_written",
    "holdout_h1_read",
    "window_742_sessions_used",
    "configs_modified",
    "commit_made",
)


class PreparationError(RuntimeError):
    """La fuente, un perfil o un artefacto no cumplen el contrato."""


def now_utc() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_bytes(payload: Mapping[str, Any]) -> bytes:
    return (
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PreparationError(f"no se puede leer {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise PreparationError(f"{path} debe contener un objeto JSON")
    return value


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        dir=str(path.parent), prefix=".fam033034-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def rel(path: Path) -> str:
    try:
        return Path(path).resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise PreparationError(message)


def get_path(payload: Mapping[str, Any], path: str) -> Any:
    current: Any = payload
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def diff_payloads(
    left: Mapping[str, Any], right: Mapping[str, Any], prefix: str = ""
) -> list[dict[str, Any]]:
    """Diff de hojas, ordenado por ruta; suficiente para los payloads de config."""
    result: list[dict[str, Any]] = []
    for key in sorted(set(left) | set(right)):
        path = f"{prefix}.{key}" if prefix else key
        if key not in left:
            result.append({"path": path, "left": None, "right": right[key]})
        elif key not in right:
            result.append({"path": path, "left": left[key], "right": None})
        elif isinstance(left[key], dict) and isinstance(right[key], dict):
            result.extend(diff_payloads(left[key], right[key], path))
        elif left[key] != right[key]:
            result.append(
                {"path": path, "left": left[key], "right": right[key]}
            )
    return result


def parse_forward_window() -> tuple[str, str]:
    text = WINDOWS_PATH.read_text(encoding="utf-8")
    pattern = (
        r"FORWARD_START\s*=\s*date\(\s*(\d{4})\s*,\s*(\d{1,2})\s*,\s*(\d{1,2})\s*\)"
        r"[\s\S]*?"
        r"FORWARD_END\s*=\s*date\(\s*(\d{4})\s*,\s*(\d{1,2})\s*,\s*(\d{1,2})\s*\)"
    )
    match = re.search(pattern, text)
    if not match:
        raise PreparationError(
            f"no se pudieron leer FORWARD_START/FORWARD_END de {WINDOWS_PATH}"
        )
    start = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    end = date(int(match.group(4)), int(match.group(5)), int(match.group(6)))
    return start.isoformat(), end.isoformat()


def load_sources() -> dict[str, Any]:
    base_raw = BASE_PATH.read_bytes()
    base_sha = sha256_bytes(base_raw)
    _expect(
        base_sha == BASE_SHA256,
        f"el snapshot base no coincide con 1b981d…: {base_sha}",
    )
    base = json.loads(base_raw)
    _expect(base.get("mode") == "paper", "la base debe ser paper")
    _expect(
        (base.get("live") or {}).get("live_enabled") is False,
        "la base debe tener live_enabled=false",
    )
    _expect(
        (base.get("execution") or {}).get("fill_model") == BASE_FILL_MODEL,
        f"la base debe tener fill_model={BASE_FILL_MODEL}",
    )
    _expect(
        (base.get("feed") or {}).get("series_mode") == BASE_SERIES_MODE,
        f"la base debe tener series_mode={BASE_SERIES_MODE}",
    )
    _expect(
        (base.get("feed") or {}).get("loop_sessions") is BASE_LOOP_SESSIONS,
        "la base debe tener loop_sessions=true",
    )
    _expect(
        (base.get("strategy") or {}).get("or_retracement_pct") == BASE_RETRACEMENT,
        "la base debe tener or_retracement_pct=0.382",
    )

    spec_sha = sha256_file(SPEC_PATH)
    p1 = load_json(P1_LOCK_PATH)
    sample = p1.get("sample") or {}
    p1_start = sample.get("start")
    p1_end = sample.get("end")
    p1_evaluated = sample.get("evaluated_sessions")
    _expect(
        p1_start == "2026-12-01" and p1_end == "2029-11-30",
        f"ventana P1 inesperada: {p1_start!r}..{p1_end!r}",
    )
    _expect(
        int(p1_evaluated) == 742,
        f"P1 debe declarar 742 sesiones evaluadas; declara {p1_evaluated!r}",
    )

    fwd_start, fwd_end = parse_forward_window()
    return {
        "base": base,
        "base_raw": base_raw,
        "base_sha256": base_sha,
        "spec_sha256": spec_sha,
        "p1": p1,
        "p1_start": p1_start,
        "p1_end": p1_end,
        "p1_evaluated": int(p1_evaluated),
        "forward_start": fwd_start,
        "forward_end": fwd_end,
    }


def build_profile(base: Mapping[str, Any], arm: str) -> dict[str, Any]:
    payload = deepcopy(base)
    payload["strategy"]["or_retracement_pct"] = THRESHOLDS[arm]
    payload["execution"]["fill_model"] = "next_open"
    payload["feed"]["csv_path"] = FEED_PATH
    payload["feed"]["series_mode"] = "raw"
    payload["feed"]["loop_sessions"] = False
    return payload


def _expected_base_diff(arm: str) -> list[dict[str, Any]]:
    return [
        {"path": "execution.fill_model", "left": BASE_FILL_MODEL, "right": "next_open"},
        {"path": "feed.csv_path", "left": "data/bars.csv", "right": FEED_PATH},
        {"path": "feed.loop_sessions", "left": True, "right": False},
        {"path": "feed.series_mode", "left": BASE_SERIES_MODE, "right": "raw"},
        {
            "path": "strategy.or_retracement_pct",
            "left": BASE_RETRACEMENT,
            "right": THRESHOLDS[arm],
        },
    ]


def _expected_pair_diff(left_arm: str, right_arm: str) -> list[dict[str, Any]]:
    return [
        {
            "path": "strategy.or_retracement_pct",
            "left": THRESHOLDS[left_arm],
            "right": THRESHOLDS[right_arm],
        }
    ]


def validate_profiles(
    base: Mapping[str, Any], profiles: Mapping[str, Mapping[str, Any]]
) -> dict[str, list[dict[str, Any]]]:
    _expect(set(profiles) == set(ARMS), f"brazos inesperados: {sorted(profiles)}")
    differences: dict[str, list[dict[str, Any]]] = {}
    for arm in ARMS:
        payload = profiles[arm]
        actual = diff_payloads(base, payload)
        expected = _expected_base_diff(arm)
        _expect(
            actual == expected,
            f"{arm}: diff contra la base inesperado: {actual!r}",
        )
        _expect(
            payload["strategy"]["or_retracement_pct"] == THRESHOLDS[arm],
            f"{arm}: or_retracement_pct inesperado",
        )
        _expect(payload["execution"]["fill_model"] == "next_open", f"{arm}: fill")
        _expect(payload["feed"]["csv_path"] == FEED_PATH, f"{arm}: feed path")
        _expect(payload["feed"]["series_mode"] == "raw", f"{arm}: series_mode")
        _expect(payload["feed"]["loop_sessions"] is False, f"{arm}: loop_sessions")
        _expect(payload["feed"]["exclude_roll_sessions"] is True, f"{arm}: rolls")
        _expect(payload["mode"] == "paper", f"{arm}: mode")
        _expect(payload["live"]["live_enabled"] is False, f"{arm}: live")
        _expect(
            payload["execution"]["commission_per_contract_side"] == 0.62,
            f"{arm}: comisión",
        )
        _expect(payload["execution"]["slippage_ticks"] == 1, f"{arm}: slippage")
        _expect(payload["risk"]["max_contracts"] == 8, f"{arm}: max_contracts")
        _expect(payload["risk"]["max_sl_ticks"] == 300, f"{arm}: max_sl_ticks")
        _expect(payload["strategy"]["tp_rr"] == 2.0, f"{arm}: tp_rr")
        _expect(
            payload["strategy"]["setup_validity_minutes"] == 210,
            f"{arm}: setup_validity_minutes",
        )
        _expect(
            payload["strategy"]["retest_tolerance_ticks"] == 24,
            f"{arm}: retest_tolerance_ticks",
        )
        differences[f"base_to_{arm}"] = actual

    for left_arm, right_arm in (("R33", "R34"), ("R33", "R30"), ("R34", "R30")):
        actual = diff_payloads(profiles[left_arm], profiles[right_arm])
        expected = _expected_pair_diff(left_arm, right_arm)
        _expect(
            actual == expected,
            f"{left_arm}->{right_arm}: diff inesperado: {actual!r}",
        )
        differences[f"{left_arm}_to_{right_arm}"] = actual
    return differences


def window_assessment(sources: Mapping[str, Any]) -> dict[str, Any]:
    """Evalúa la ventana planificada contra el harness y contra P1."""
    fwd_start = sources["forward_start"]
    fwd_end = sources["forward_end"]
    p1_start = sources["p1_start"]
    p1_end = sources["p1_end"]
    p1_evaluated = sources["p1_evaluated"]

    # P1 empieza el 2026-12-01; el piloto empieza el 2026-12-07. Los primeros
    # cuatro días de trading de P1 quedan fuera; 742 - 4 ≈ 738.
    pilot_available_approx = p1_evaluated - 4
    pilot_fits = pilot_available_approx >= PILOT_SESSIONS
    confirmatory_fits = CONFIRMATORY_SESSIONS <= p1_evaluated
    p1_overlap = not (PILOT_END < p1_start or PILOT_START > p1_end)

    return {
        "forward_start": fwd_start,
        "forward_end": fwd_end,
        "p1_start": p1_start,
        "p1_end": p1_end,
        "p1_evaluated_sessions": p1_evaluated,
        "pilot_start": PILOT_START,
        "pilot_end": PILOT_END,
        "pilot_sessions": PILOT_SESSIONS,
        "confirmatory_sessions": CONFIRMATORY_SESSIONS,
        "pilot_available_sessions_approx": pilot_available_approx,
        "pilot_fits": pilot_fits,
        "confirmatory_fits": confirmatory_fits,
        "p1_overlap": p1_overlap,
        "p1_disjoint": not p1_overlap,
        "start_inside_forward": fwd_start <= PILOT_START <= fwd_end,
        "end_inside_forward": fwd_start <= PILOT_END <= fwd_end,
    }


def blockers_for(assessment: Mapping[str, Any]) -> list[dict[str, str]]:
    blockers: list[dict[str, str]] = []
    if assessment["p1_overlap"]:
        blockers.append(
            {
                "id": "P1_WINDOW_OVERLAP",
                "severity": "critical",
                "detail": (
                    "El piloto empieza el 2026-12-07, dentro de P1 "
                    "(2026-12-01..2029-11-30, 742 sesiones evaluadas), que el "
                    "v1.1 §2 declara no reutilizable. El lock P1 "
                    "reports/autoloop/pre_registro_forward_3brazos_20261126.lock.json "
                    "reserva esa ventana y dice que solo un plan puede usarla."
                ),
                "unblock": (
                    "Decisión explícita de superseder P1 o de elegir una ventana "
                    "disjunta; cualquiera de las dos exige editar el pre-registro "
                    "o el lock, fuera de este acto."
                ),
            }
        )
    if not assessment["pilot_fits"]:
        blockers.append(
            {
                "id": "PILOT_DOES_NOT_FIT_FORWARD_WINDOW",
                "severity": "critical",
                "detail": (
                    "El harness solo permite 2026-12-01..2029-11-30. P1 tiene 742 "
                    "sesiones evaluadas desde el 2026-12-01; al empezar el "
                    "2026-12-07 quedan ~738, menos que las 742 del piloto. El "
                    "piloto terminaría después de FORWARD_END y guard_window lo "
                    "rechazaría."
                ),
                "unblock": (
                    "Empezar el 2026-12-01 (que es P1) o extender FORWARD_END "
                    "antes de la primera captura, con un nuevo pre-registro."
                ),
            }
        )
    if not assessment["confirmatory_fits"]:
        blockers.append(
            {
                "id": "CONFIRMATORY_DOES_NOT_FIT_FORWARD_WINDOW",
                "severity": "critical",
                "detail": (
                    "5.002 sesiones desde el 2026-12-07 son ~19,85 años (~2046), "
                    "muy por fuera de FORWARD_END=2029-11-30. El harness solo "
                    "permite ~742 sesiones; init_capture/guard_window rechazan "
                    "cualquier fecha posterior."
                ),
                "unblock": (
                    "Extender el harness a ~5.002 sesiones y actualizar el "
                    "pre-registro; o renunciar al confirmatorio y quedarse en un "
                    "piloto de 742 (que tampoco cabe desde el 2026-12-07)."
                ),
            }
        )
    return blockers


def profile_meta(arm: str, payload: Mapping[str, Any], raw: bytes) -> dict[str, Any]:
    return {
        "id": arm,
        "role": ROLES[arm],
        "or_retracement_pct": THRESHOLDS[arm],
        "config_path": f"reports/fase0_fam033_034_20261205/profiles/{arm}/config.json",
        "config_file_sha256": sha256_bytes(raw),
        "config_canonical_sha256": sha256_bytes(json_bytes(payload)),
        "mode": payload["mode"],
        "live_enabled": payload["live"]["live_enabled"],
        "fill_model": payload["execution"]["fill_model"],
        "feed_path": payload["feed"]["csv_path"],
        "series_mode": payload["feed"]["series_mode"],
        "loop_sessions": payload["feed"]["loop_sessions"],
        "max_contracts": payload["risk"]["max_contracts"],
        "max_sl_ticks": payload["risk"]["max_sl_ticks"],
        "tp_rr": payload["strategy"]["tp_rr"],
    }


def guards() -> dict[str, bool]:
    return {key: False for key in GUARD_KEYS}


def _manifest_payload(
    sources: Mapping[str, Any],
    profiles: Mapping[str, Mapping[str, Any]],
    differences: Mapping[str, list[dict[str, Any]]],
    assessment: Mapping[str, Any],
    blockers: list[dict[str, str]],
) -> dict[str, Any]:
    metas = {
        arm: profile_meta(arm, profiles[arm], json_bytes(profiles[arm]))
        for arm in ARMS
    }
    return {
        "schema": SCHEMA,
        "status": STATUS,
        "can_execute": False,
        "execution_authorized": False,
        "created_at": now_utc(),
        "hypothesis_id": HYPOTHESIS_ID,
        "source_spec": {
            "path": rel(SPEC_PATH),
            "sha256": sources["spec_sha256"],
            "version": "1.1",
            "status": "pre_registered_not_executed",
        },
        "source_base": {
            "path": rel(BASE_PATH),
            "sha256": sources["base_sha256"],
            "kind": "frozen_live_config_snapshot",
            "live_config_read": True,
            "live_config_written": False,
        },
        "source_forward_window": {
            "path": rel(WINDOWS_PATH),
            "sha256": sha256_file(WINDOWS_PATH),
            "forward_start": sources["forward_start"],
            "forward_end": sources["forward_end"],
        },
        "source_p1": {
            "path": rel(P1_LOCK_PATH),
            "sha256": sha256_file(P1_LOCK_PATH),
            "start": sources["p1_start"],
            "end": sources["p1_end"],
            "evaluated_sessions": sources["p1_evaluated"],
            "status": (sources["p1"].get("sample") or {}).get("status"),
        },
        "capture_plan": {
            "window_id": WINDOW_ID,
            "feed_path": FEED_PATH,
            "start": PILOT_START,
            "end": PILOT_END,
            "pilot_sessions": PILOT_SESSIONS,
            "confirmatory_sessions": CONFIRMATORY_SESSIONS,
            "pilot_fits_forward_window": assessment["pilot_fits"],
            "confirmatory_fits_forward_window": assessment["confirmatory_fits"],
            "p1_overlap": assessment["p1_overlap"],
            "p1_disjoint": assessment["p1_disjoint"],
            "pilot_available_sessions_approx": assessment[
                "pilot_available_sessions_approx"
            ],
            "blocks_confirmatory": [834, 834, 834, 834, 833, 833],
            "window_created": False,
            "capture_created": False,
            "feed_created": False,
            "note": (
                "Captura draft: no se creó ventana, feed ni skeleton. "
                "Las fechas y el ID son un compromiso de planificación, no "
                "un artefacto ejecutable."
            ),
        },
        "profiles": metas,
        "differences": dict(differences),
        "invariants": {
            "three_arms": set(profiles) == set(ARMS),
            "base_hash_matches": sources["base_sha256"] == BASE_SHA256,
            "only_allowed_keys_vs_base": all(
                [item["path"] for item in differences[f"base_to_{arm}"]]
                == list(ALLOWED_BASE_PATHS)
                for arm in ARMS
            ),
            "pairwise_only_retracement": all(
                differences[f"{left}_to_{right}"]
                == _expected_pair_diff(left, right)
                for left, right in (("R33", "R34"), ("R33", "R30"), ("R34", "R30"))
            ),
            "all_paper_live_false": all(
                item["mode"] == "paper" and item["live_enabled"] is False
                for item in metas.values()
            ),
            "all_next_open": all(
                item["fill_model"] == "next_open" for item in metas.values()
            ),
            "feed_absent": not (PROJECT_ROOT / FEED_PATH).exists(),
            "window_absent": not (PROJECT_ROOT / "data" / "forward" / WINDOW_ID).exists(),
            "pilot_fits": assessment["pilot_fits"],
            "confirmatory_fits": assessment["confirmatory_fits"],
            "p1_disjoint": assessment["p1_disjoint"],
            "can_execute": False,
        },
        "blockers": blockers,
        "gate_checklist": {
            "path": rel(CHECKLIST_PATH),
            "gates": [f"G{i}" for i in range(13)],
            "status": "blocked_window",
            "note": (
                "G0–G12 están definidos, pero no se pueden evaluar sin captura "
                "forward. La fase 0 no autoriza ejecución."
            ),
        },
        "guards": guards(),
        "pending": [
            "Resolver el solapamiento con P1: supersederlo explícitamente o elegir una ventana disjunta.",
            "Resolver la longitud: extender FORWARD_END a ~5.002 sesiones o renunciar al confirmatorio.",
            "Crear la ventana y la captura solo después de una autorización separada.",
            "Congelar el lock one-shot de ejecución y verificar el preflight 2×.",
        ],
        "limitations": [
            "Los perfiles son payloads de fase 0; no son lanzables por run.py.",
            "La captura es un draft; no se creó ventana, feed, DB ni skeleton.",
            "El piloto 742 y el confirmatorio 5.002 están bloqueados por la ventana del harness.",
            "La base es un snapshot congelado; la config viva se comprobó en solo lectura.",
            "El checklist es de preparación, no de resultados: no hay datos forward.",
        ],
    }


def _render_md(manifest: Mapping[str, Any]) -> str:
    arms = manifest["profiles"]
    cap = manifest["capture_plan"]
    lines: list[str] = []
    add = lines.append
    add("# Fase 0 — forward familia 0,33 / 0,34 / 0,30")
    add("")
    add(f"**Estado:** `{manifest['status']}` · **can_execute:** `false`  ")
    add(f"**Spec:** `{manifest['source_spec']['path']}`  ")
    add(f"**Base congelada:** `{manifest['source_base']['path']}`  ")
    add(f"**Ventana del harness:** `{manifest['source_forward_window']['forward_start']}` → `{manifest['source_forward_window']['forward_end']}`  ")
    add(f"**Ventana planificada:** `{cap['window_id']}` · `{cap['start']}` → `{cap['end']}`")
    add("")
    add("## 0. Respuesta corta")
    add("")
    add(
        "Los tres perfiles, la captura draft, el verificador y el checklist "
        "G0–G12 están materializados. La fase 0 **no es ejecutable**: el piloto "
        "742 empieza el `2026-12-07`, dentro de P1 "
        "(`2026-12-01..2029-11-30`), que el v1.1 declara no reutilizable; desde "
        "el `2026-12-07` solo quedan ~738 sesiones hasta `FORWARD_END`, menos "
        "que las 742 del piloto; y el confirmatorio de 5.002 no cabe en un "
        "harness de ~742 sesiones. `can_execute=false`."
    )
    add("")
    add("## 1. Perfiles")
    add("")
    add("| Brazo | Papel | `or_retracement_pct` | Cap | SL | TP | Fill | Perfil |")
    add("|---|---|---:|---:|---:|---:|---|---|")
    for arm in ARMS:
        item = arms[arm]
        add(
            f"| **{arm}** | {item['role']} | {item['or_retracement_pct']:.2f} | "
            f"{item['max_contracts']} | {item['max_sl_ticks']} | {item['tp_rr']:.1f} | "
            f"`{item['fill_model']}` | `{item['config_path']}` |"
        )
    add("")
    add("## 2. Diferencias")
    add("")
    add(
        "Contra la base, cada brazo cambia exactamente cinco claves: "
        "`execution.fill_model`, `feed.csv_path`, `feed.loop_sessions`, "
        "`feed.series_mode` y `strategy.or_retracement_pct`. Entre brazos solo "
        "cambia `strategy.or_retracement_pct`."
    )
    add("")
    add("```json")
    add(json.dumps(manifest["differences"]["base_to_R33"], indent=2, ensure_ascii=False))
    add("```")
    add("")
    add("## 3. Captura planificada")
    add("")
    add("| Campo | Valor |")
    add("|---|---|")
    add(f"| `window_id` | `{cap['window_id']}` |")
    add(f"| `feed_path` | `{cap['feed_path']}` |")
    add(f"| Inicio | `{cap['start']}` |")
    add(f"| Fin | `{cap['end']}` |")
    add(f"| Piloto | **{cap['pilot_sessions']}** sesiones |")
    add(f"| Confirmatorio | **{cap['confirmatory_sessions']}** sesiones |")
    add(f"| Piloto cabe en el harness | **{cap['pilot_fits_forward_window']}** |")
    add(f"| Confirmatorio cabe en el harness | **{cap['confirmatory_fits_forward_window']}** |")
    add(f"| Solapa P1 | **{cap['p1_overlap']}** |")
    add("")
    add("Comandos previstos, **no ejecutados**: ver `CAPTURE_FAM033_034.md`.")
    add("")
    add("## 4. Bloqueos")
    add("")
    for blocker in manifest["blockers"]:
        add(f"### `{blocker['id']}` — {blocker['severity']}")
        add("")
        add(blocker["detail"])
        add("")
        add(f"**Desbloqueo:** {blocker['unblock']}")
        add("")
    add("## 5. Checklist")
    add("")
    add(f"Ver `{manifest['gate_checklist']['path']}`. Los gates G0–G12 están definidos; ninguno se evalúa sin captura forward.")
    add("")
    add("## 6. Límites")
    add("")
    for item in manifest["limitations"]:
        add(f"- {item}")
    add("")
    return "\n".join(lines)


def _render_capture(manifest: Mapping[str, Any]) -> str:
    cap = manifest["capture_plan"]
    lines: list[str] = []
    add = lines.append
    add("# Captura forward — `FAM033034-2026-12-07-A` (draft, NO EJECUTAR)")
    add("")
    add("**Estado:** draft · **can_execute:** `false`  ")
    add("**Ventana del harness:** `2026-12-01..2029-11-30`  ")
    add("**Ventana planificada:** `2026-12-07..2029-11-30` · piloto 742 · confirmatorio 5.002")
    add("")
    add("## 0. Aviso")
    add("")
    add(
        "Este documento es un plan, no una autorización. No se creó ventana, "
        "captura, feed, DB, motor, replay, backtest ni paper. Los comandos de "
        "abajo **no se han ejecutado** y no deben ejecutarse hasta resolver los "
        "bloqueos de P1 y de `FORWARD_END`."
    )
    add("")
    add("## 1. Ventana y feed")
    add("")
    add("| Campo | Valor |")
    add("|---|---|")
    add(f"| `window_id` | `{cap['window_id']}` |")
    add(f"| `feed_path` | `{cap['feed_path']}` |")
    add(f"| `start` | `{cap['start']}` |")
    add(f"| `end` | `{cap['end']}` |")
    add(f"| `pilot_sessions` | {cap['pilot_sessions']} |")
    add(f"| `confirmatory_sessions` | {cap['confirmatory_sessions']} |")
    add(f"| `blocks_confirmatory` | {cap['blocks_confirmatory']} |")
    add("")
    add("## 2. Comandos previstos (no ejecutados)")
    add("")
    add("```bash")
    add("# 1) Crear la ventana T0 con tres brazos.")
    add(
        "python -m server.forward.init_window \\\n"
        f"  --window-id {cap['window_id']} \\\n"
        "  --kind forward \\\n"
        "  --arms retr33,retr34,retr30 \\\n"
        "  --base-config profiles/live_8765/config.json \\\n"
        f"  --start-date {cap['start']} \\\n"
        f"  --sessions-target {cap['pilot_sessions']} \\\n"
        "  --preserve-risk \\\n"
        "  --arm-fill-model retr33=next_open,retr34=next_open,retr30=next_open \\\n"
        "  --arm-overrides '{\"retr33\":{\"strategy\":{\"or_retracement_pct\":0.33}},"
        "\"retr34\":{\"strategy\":{\"or_retracement_pct\":0.34}},"
        "\"retr30\":{\"strategy\":{\"or_retracement_pct\":0.30}}}'"
    )
    add("")
    add("# 2) Crear el esqueleto de captura (solo cabeceras).")
    add(
        "python -m server.forward.capture init \\\n"
        f"  --window-id {cap['window_id']} \\\n"
        f"  --start {cap['start']} \\\n"
        f"  --end {cap['end']}"
    )
    add("")
    add("# 3) Capturar una sesión (requiere DATABENTO_API_KEY; no ejecutado).")
    add(
        "python -m server.forward.capture capture \\\n"
        f"  --window-id {cap['window_id']} \\\n"
        "  --date YYYY-MM-DD"
    )
    add("")
    add("# 4) Verificar la captura completa.")
    add(
        "python -m server.forward.capture verify \\\n"
        f"  --window-id {cap['window_id']}"
    )
    add("```")
    add("")
    add("## 3. Bloqueos")
    add("")
    for blocker in manifest["blockers"]:
        add(f"- **`{blocker['id']}`**: {blocker['detail']}")
    add("")
    add("## 4. Integridad que exigirá la captura")
    add("")
    add("- Cada sesión debe ser prospective: `captured_at` del mismo día ET y después del cierre.")
    add("- `bars_forward.csv` se reconstruye desde sesiones selladas; no se acepta backfill ni sintético.")
    add("- El manifiesto debe verificar `manifest_sha256`, hashes de streams, cabeceras y sesiones.")
    add("- El guard de holdout H1 y las ventanas W1–W6/2024/burn-in debe rechazar cualquier fecha prohibida.")
    add("- La captura no arranca el motor ni ejecuta backtests; el replay es una fase separada.")
    add("")
    return "\n".join(lines)


def _render_checklist(manifest: Mapping[str, Any]) -> str:
    lines: list[str] = []
    add = lines.append
    add("# Checklist G0–G12 — fase 0 read-only")
    add("")
    add("**Estado:** `BLOCKED_WINDOW` · **can_execute:** `false`  ")
    add("**Fuente:** `docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md`  ")
    add("**Perfiles:** `reports/fase0_fam033_034_20261205/profiles/`")
    add("")
    add("## 0. Checks de fase 0")
    add("")
    add("- [x] Base congelada `1b981d…` verificada.")
    add("- [x] Tres perfiles R33/R34/R30 materializados.")
    add("- [x] Diff contra la base: solo las cinco claves permitidas.")
    add("- [x] Diff entre brazos: solo `strategy.or_retracement_pct`.")
    add("- [x] `paper`, `live_enabled=false`, `fill_model=next_open`, `series_mode=raw`, `loop_sessions=false`.")
    add("- [x] Ventana/feed/DB ausentes; no se creó ningún artefacto de ejecución.")
    add("- [x] `can_execute=false` y `execution_authorized=false`.")
    add("- [ ] Ventana legal y disjunta de P1. **Bloqueado:** el piloto empieza dentro de P1.")
    add("- [ ] Piloto 742 dentro de `FORWARD_END`. **Bloqueado:** quedan ~738 sesiones desde 2026-12-07.")
    add("- [ ] Confirmatorio 5.002 dentro del harness. **Bloqueado:** el harness permite ~742.")
    add("")
    add("## 1. Gates G0–G12")
    add("")
    add("| # | Regla | Evidencia prevista | Estado |")
    add("|---|---|---|---|")
    gates = [
        ("G0", "`net_1x > 0`", "`analysis.json#net_1x`"),
        ("G1", "`PF_1x >= 1.10`", "`analysis.json#pf_1x`"),
        ("G2", "`net_1x(B5+B6) > 0`", "`analysis.json#oos_1x`"),
        ("G3", "`net_2x(B5+B6) > 0`", "`analysis.json#oos_2x`"),
        ("G4", "`DD_1x <= 2.000`", "`analysis.json#dd_1x`"),
        ("G5", "`DD_2x <= 2.000`", "`analysis.json#dd_2x`"),
        ("G6", "`net(B4) / net(total) <= 70 %`", "`analysis.json#b4_share`"),
        ("G7", "`max(net(Bi)) / net(total) <= 70 %`", "`analysis.json#max_block_share`"),
        ("G8", "`net(total) - net(B4) > 0`", "`analysis.json#ex_b4`"),
        ("G9", "`>= 5/6` bloques con neto positivo", "`analysis.json#positive_blocks`"),
        ("G10", "`>= 60` fills", "`ledger.jsonl#fills`"),
        ("G11", "100 % de señales conciliadas; 0 imputadas", "`capture/manifest.json` + `ledger.jsonl`"),
        ("G12", "`Δnet_1x(R33-R30) > 0`, IC95 inferior > 0, p < 0,0015625", "`analysis.json#primary`"),
    ]
    for gate, rule, evidence in gates:
        add(f"| **{gate}** | {rule} | {evidence} | **BLOCKED_WINDOW** |")
    add("")
    add("## 2. Pilot 742")
    add("")
    add("| Regla | Umbral | Estado |")
    add("|---|---|---|")
    add("| Daño R33 | `DD_1x > 2.000` o `DD_2x > 2.000` → `DESCARTA` | **BLOCKED_WINDOW** |")
    add("| Futilidad primaria | `Δnet_1x(R33-R30) < 2.500` → `INCONCLUSO` | **BLOCKED_WINDOW** |")
    add("| Futilidad direccional | `Δ <= 0` y p unilateral > 0,50 → `INCONCLUSO` | **BLOCKED_WINDOW** |")
    add("| Integridad | cobertura < 80 %, > 5 sesiones seguidas, hash distinto, fills no conciliados, `unclassifiable` > 10 % | **BLOCKED_WINDOW** |")
    add("")
    add("El pilot es una mirada de seguridad/futilidad/integridad: no declara PASS ni cambia N.")
    add("")
    add("## 3. Confirmatorio 5.002")
    add("")
    add("| Regla | Umbral | Estado |")
    add("|---|---|---|")
    add("| Ventana | 5.002 sesiones elegibles desde el mismo inicio | **BLOCKED_WINDOW** |")
    add("| Bloques | B1–B4 de 834; B5–B6 de 833 | **BLOCKED_WINDOW** |")
    add("| OOS | B5+B6 = 1.666 sesiones | **BLOCKED_WINDOW** |")
    add("| Cierre | una sola mirada; sin extensión | **BLOCKED_WINDOW** |")
    add("")
    add("## 4. Estados de decisión")
    add("")
    add("| Estado | Condición | Acción |")
    add("|---|---|---|")
    add("| **PASA_R33** | R33 pasa G0–G12; R30 con G10–G11 válidos | Habilita un nuevo pre-registro de despliegue; no toca el 8765 |")
    add("| **NO_PASA** | R33 falla G0–G9 o G12; o R30 no es control válido | Se mantiene el 8765; no se baja a R30 ni se promociona R34 |")
    add("| **INCONCLUSO** | < 60 fills, muestra incompleta, 2× ausente, cobertura < 80 %, fills no conciliados, p no evaluable | No se adopta; no se amplía |")
    add("| **ANULA** | H1/W1–W6/2024/burn-in/P1 reutilizados, backfill, cambio de config/feed/coste/código, análisis múltiple o muestra compartida | Se detiene y documenta; no se rescata |")
    add("")
    add("## 5. Bloqueos actuales")
    add("")
    for blocker in manifest["blockers"]:
        add(f"- **`{blocker['id']}`**: {blocker['detail']}")
    add("")
    add("## 6. Límites")
    add("")
    add("- No hay datos forward; los gates no se han evaluado.")
    add("- El checklist es de preparación, no de resultados.")
    add("- La fase 0 no autoriza promoción ni LIVE.")
    add("")
    return "\n".join(lines)


def _write_artifacts(
    sources: Mapping[str, Any],
    profiles: Mapping[str, Mapping[str, Any]],
    differences: Mapping[str, list[dict[str, Any]]],
    assessment: Mapping[str, Any],
    blockers: list[dict[str, str]],
) -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for arm in ARMS:
        atomic_write(
            OUT_DIR / "profiles" / arm / "config.json",
            json_bytes(profiles[arm]),
        )
    manifest = _manifest_payload(
        sources, profiles, differences, assessment, blockers
    )
    atomic_write(MANIFEST_PATH, json_bytes(manifest))
    atomic_write(MD_PATH, _render_md(manifest).encode("utf-8"))
    atomic_write(CAPTURE_PATH, _render_capture(manifest).encode("utf-8"))
    atomic_write(CHECKLIST_PATH, _render_checklist(manifest).encode("utf-8"))
    return manifest


def _verification_report(
    sources: Mapping[str, Any],
    profiles: Mapping[str, Mapping[str, Any]],
    differences: Mapping[str, list[dict[str, Any]]],
    blockers: list[dict[str, str]],
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    errors: list[str] = []

    def check(name: str, ok: bool, detail: Any = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            errors.append(f"{name}: {detail}")

    check("manifest existe", MANIFEST_PATH.exists(), rel(MANIFEST_PATH))
    check("md existe", MD_PATH.exists(), rel(MD_PATH))
    check("capture draft existe", CAPTURE_PATH.exists(), rel(CAPTURE_PATH))
    check("checklist existe", CHECKLIST_PATH.exists(), rel(CHECKLIST_PATH))
    if not MANIFEST_PATH.exists():
        return {
            "schema": SCHEMA,
            "status": "phase0_verify_failed",
            "ok": False,
            "can_execute": False,
            "checks": checks,
            "errors": errors,
            "blockers": blockers,
        }

    manifest = load_json(MANIFEST_PATH)
    check("schema", manifest.get("schema") == SCHEMA, manifest.get("schema"))
    check("status", manifest.get("status") == STATUS, manifest.get("status"))
    check(
        "can_execute",
        manifest.get("can_execute") is False,
        manifest.get("can_execute"),
    )
    check(
        "execution_authorized",
        manifest.get("execution_authorized") is False,
        manifest.get("execution_authorized"),
    )
    check(
        "source_spec sha256",
        (manifest.get("source_spec") or {}).get("sha256") == sources["spec_sha256"],
        (manifest.get("source_spec") or {}).get("sha256"),
    )
    check(
        "source_base sha256",
        (manifest.get("source_base") or {}).get("sha256") == BASE_SHA256,
        (manifest.get("source_base") or {}).get("sha256"),
    )
    check(
        "forward window sha256",
        (manifest.get("source_forward_window") or {}).get("sha256")
        == sha256_file(WINDOWS_PATH),
        (manifest.get("source_forward_window") or {}).get("sha256"),
    )
    check(
        "forward window constants",
        (manifest.get("source_forward_window") or {}).get("forward_start")
        == sources["forward_start"]
        and (manifest.get("source_forward_window") or {}).get("forward_end")
        == sources["forward_end"],
        manifest.get("source_forward_window"),
    )
    check(
        "p1 lock sha256",
        (manifest.get("source_p1") or {}).get("sha256")
        == sha256_file(P1_LOCK_PATH),
        (manifest.get("source_p1") or {}).get("sha256"),
    )
    check(
        "p1 window",
        (manifest.get("source_p1") or {}).get("start") == sources["p1_start"]
        and (manifest.get("source_p1") or {}).get("end") == sources["p1_end"],
        manifest.get("source_p1"),
    )

    manifest_profiles = manifest.get("profiles") or {}
    check(
        "tres brazos en manifiesto",
        set(manifest_profiles) == set(ARMS),
        sorted(manifest_profiles),
    )
    for arm in ARMS:
        path = OUT_DIR / "profiles" / arm / "config.json"
        check(f"{arm}: perfil existe", path.exists(), rel(path))
        if not path.exists():
            continue
        raw = path.read_bytes()
        payload = json.loads(raw)
        check(f"{arm}: bytes canónicos", raw == json_bytes(payload), rel(path))
        check(
            f"{arm}: config_file_sha256",
            sha256_bytes(raw)
            == (manifest_profiles.get(arm) or {}).get("config_file_sha256"),
            sha256_bytes(raw),
        )
        actual = diff_payloads(sources["base"], payload)
        check(
            f"{arm}: diff contra base",
            actual == _expected_base_diff(arm),
            actual,
        )
        check(
            f"{arm}: or_retracement_pct",
            payload["strategy"]["or_retracement_pct"] == THRESHOLDS[arm],
            payload["strategy"]["or_retracement_pct"],
        )
        check(
            f"{arm}: paper/live=false",
            payload["mode"] == "paper"
            and payload["live"]["live_enabled"] is False,
            {"mode": payload["mode"], "live": payload["live"]["live_enabled"]},
        )
        check(
            f"{arm}: next_open/raw/no loop",
            payload["execution"]["fill_model"] == "next_open"
            and payload["feed"]["series_mode"] == "raw"
            and payload["feed"]["loop_sessions"] is False,
            {
                "fill": payload["execution"]["fill_model"],
                "series": payload["feed"]["series_mode"],
                "loop": payload["feed"]["loop_sessions"],
            },
        )

    for left, right in (("R33", "R34"), ("R33", "R30"), ("R34", "R30")):
        left_payload = json.loads(
            (OUT_DIR / "profiles" / left / "config.json").read_text(encoding="utf-8")
        )
        right_payload = json.loads(
            (OUT_DIR / "profiles" / right / "config.json").read_text(encoding="utf-8")
        )
        actual = diff_payloads(left_payload, right_payload)
        check(
            f"{left}->{right}: solo retracement",
            actual == _expected_pair_diff(left, right),
            actual,
        )

    check(
        "feed ausente",
        not (PROJECT_ROOT / FEED_PATH).exists(),
        FEED_PATH,
    )
    check(
        "ventana ausente",
        not (PROJECT_ROOT / "data" / "forward" / WINDOW_ID).exists(),
        WINDOW_ID,
    )
    check(
        "sin artefactos de ejecución",
        not (OUT_DIR / "window.json").exists()
        and not (OUT_DIR / "capture").exists()
        and not list(OUT_DIR.rglob("yedbot.db")),
        "sin window/capture/DB",
    )
    check(
        "bloqueos declarados",
        len(manifest.get("blockers") or []) >= 2,
        [item.get("id") for item in manifest.get("blockers") or []],
    )
    check(
        "guards todos false",
        all(value is False for value in (manifest.get("guards") or {}).values()),
        manifest.get("guards"),
    )
    live_sha = sha256_file(LIVE_CONFIG_PATH) if LIVE_CONFIG_PATH.exists() else ""
    check(
        "config viva == base",
        live_sha == BASE_SHA256,
        {"live": live_sha, "base": BASE_SHA256},
    )

    return {
        "schema": SCHEMA,
        "status": STATUS,
        "ok": not errors,
        "can_execute": False,
        "checks": checks,
        "checks_total": len(checks),
        "checks_ok": sum(1 for item in checks if item["ok"]),
        "errors": errors,
        "blockers": manifest.get("blockers") or [],
        "profiles": {
            arm: (manifest_profiles.get(arm) or {}).get("config_file_sha256")
            for arm in ARMS
        },
        "differences": {key: value for key, value in differences.items()},
        "guards": manifest.get("guards") or guards(),
    }


def _write_sums() -> None:
    paths = [
        OUT_DIR / "profiles" / arm / "config.json" for arm in ARMS
    ] + [
        MANIFEST_PATH,
        MD_PATH,
        CAPTURE_PATH,
        CHECKLIST_PATH,
        VERIFICATION_PATH,
        Path(__file__).resolve(),
    ]
    lines = [
        f"{sha256_file(path)}  {rel(path)}"
        for path in paths
        if path.exists()
    ]
    atomic_write(SUMS_PATH, ("\n".join(lines) + "\n").encode("utf-8"))


def _check() -> dict[str, Any]:
    sources = load_sources()
    profiles = {arm: build_profile(sources["base"], arm) for arm in ARMS}
    differences = validate_profiles(sources["base"], profiles)
    assessment = window_assessment(sources)
    blockers = blockers_for(assessment)
    return {
        "schema": SCHEMA,
        "status": "phase0_checked_not_written",
        "write": False,
        "ok": True,
        "can_execute": False,
        "execution_authorized": False,
        "base_sha256": sources["base_sha256"],
        "spec_sha256": sources["spec_sha256"],
        "forward_window": {
            "start": sources["forward_start"],
            "end": sources["forward_end"],
        },
        "p1": {
            "start": sources["p1_start"],
            "end": sources["p1_end"],
            "evaluated_sessions": sources["p1_evaluated"],
        },
        "profiles": {
            arm: profile_meta(arm, profiles[arm], json_bytes(profiles[arm]))
            for arm in ARMS
        },
        "differences": differences,
        "assessment": assessment,
        "blockers": blockers,
        "guards": guards(),
    }


def _verify() -> dict[str, Any]:
    sources = load_sources()
    profiles = {arm: build_profile(sources["base"], arm) for arm in ARMS}
    differences = validate_profiles(sources["base"], profiles)
    assessment = window_assessment(sources)
    blockers = blockers_for(assessment)
    report = _verification_report(sources, profiles, differences, blockers)
    atomic_write(VERIFICATION_PATH, json_bytes(report))
    return report


def _prepare() -> dict[str, Any]:
    if OUT_DIR.exists():
        if MANIFEST_PATH.exists():
            report = _verify()
            if not report.get("ok"):
                raise PreparationError(
                    "los artefactos existentes no verifican: "
                    + "; ".join(report.get("errors") or [])
                )
            return report
        raise PreparationError(
            f"{OUT_DIR} existe sin manifiesto; no se sobrescribe"
        )

    sources = load_sources()
    profiles = {arm: build_profile(sources["base"], arm) for arm in ARMS}
    differences = validate_profiles(sources["base"], profiles)
    assessment = window_assessment(sources)
    blockers = blockers_for(assessment)
    _write_artifacts(sources, profiles, differences, assessment, blockers)
    report = _verification_report(sources, profiles, differences, blockers)
    atomic_write(VERIFICATION_PATH, json_bytes(report))
    if not report.get("ok"):
        raise PreparationError(
            "los artefactos se escribieron pero no verifican: "
            + "; ".join(report.get("errors") or [])
        )
    _write_sums()
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Fase 0 de la familia 0,33/0,34/0,30: perfiles, captura draft, "
            "checklist G0–G12 y verificación. No ejecuta el forward."
        )
    )
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="Valida en memoria; no escribe.")
    action.add_argument("--verify", action="store_true", help="Verifica artefactos; no los reescribe.")
    action.add_argument("--prepare", action="store_true", help="Materializa los artefactos (por defecto).")
    args = parser.parse_args(argv)
    try:
        if args.check:
            report = _check()
        elif args.verify:
            report = _verify()
        else:
            report = _prepare()
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report.get("ok") else 2
    except PreparationError as exc:
        print(f"FAM033034_FASE0_FAIL: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"FAM033034_FASE0_FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
