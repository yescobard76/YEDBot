#!/usr/bin/env python3
"""Prepara el forward P1 con el gate DD2000 exacto y 2x.

No ejecuta el motor, no arranca procesos, no escribe el feed raíz y no abre
la DB del 8765 ni el holdout. Solo crea artefactos de preparación:

- una ventana forward nueva con los brazos control (original 5/200/150/12) y
  treatment (P1 5/200/210/24), ambos con el mismo feed pre-registrado;
- un esqueleto de captura vacío;
- ``P1_DD_GATE.json`` con el gate exacto y 2x (ambos <= 2000 USD);
- ``PREPARATION.json`` con hashes, diferencias y guardas.

El lock P1 permanece inmutable y ``can_execute`` sigue false.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from server.forward.capture import init_capture, verify_capture  # noqa: E402
from server.forward.identity import (  # noqa: E402
    init_arm,
    now_utc,
    read_snapshot,
    verify_snapshot,
)
from server.forward.paths import (  # noqa: E402
    ARM_PORTS,
    FORWARD_ROOT,
    arm_dir,
    profile_dir,
    window_dir,
)

LOCK_PATH = PROJECT_ROOT / "docs" / "p1_5_200_210_24_forward.lock.json"
PROTOCOL_PATH = PROJECT_ROOT / "docs" / "P1_5_200_210_24_FORWARD.md"
CONTROL_BASE = PROJECT_ROOT / "profiles" / "backtest_real" / "config.json"
TREATMENT_BASE = PROJECT_ROOT / "profiles" / "p1_forward_control" / "config.json"
WINDOW_ID = "2026-12-01_p1_dd2000"
GATE_ID = "DD2000"
DD_LIMIT_USD = 2000.0
PREPARATION_SCHEMA = "p1-forward-preparation-v1"
GATE_SCHEMA = "p1-forward-dd-gate-v1"
WINDOW_SCHEMA = "forward-window-v1"
P1_STRESS_X2_DD_USD = 2044.14
P1_STRESS_X2_EXCESS_USD = 44.14


class PreparationError(RuntimeError):
    """La preparación no cumple el pre-registro o no puede escribir."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PreparationError(f"no se puede leer {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise PreparationError(f"{path} debe contener un objeto JSON")
    return value


def _json_bytes(payload: Mapping[str, Any]) -> bytes:
    return (
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        dir=str(path.parent), prefix=".p1-prepare-", suffix=".tmp"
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


def _rel(path: Path) -> str:
    try:
        return Path(path).resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def _deep_merge(base: dict[str, Any], patch: Mapping[str, Any]) -> None:
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def _diff(a: Any, b: Any, path: str = "") -> list[dict[str, Any]]:
    if type(a) is not type(b):
        return [{"path": path, "control": a, "treatment": b}]
    if isinstance(a, dict):
        result: list[dict[str, Any]] = []
        for key in sorted(set(a) | set(b)):
            child = f"{path}.{key}" if path else key
            if key not in a:
                result.append({"path": child, "control": "<missing>", "treatment": b[key]})
            elif key not in b:
                result.append({"path": child, "control": a[key], "treatment": "<missing>"})
            else:
                result.extend(_diff(a[key], b[key], child))
        return result
    if a != b:
        return [{"path": path, "control": a, "treatment": b}]
    return []


def _canonical_config(payload: Mapping[str, Any]) -> str:
    from server.config import Settings
    from server.experiments import config_sha256

    return config_sha256(Settings.model_validate(payload))


def _common_feed_overrides(lock: Mapping[str, Any]) -> dict[str, Any]:
    capture = lock.get("capture") or {}
    feed = capture.get("feed") or {}
    feed_override = capture.get("feed_override_common_to_both_arms") or {}
    required = (
        "provider",
        "csv_path",
        "series_mode",
        "exclude_roll_sessions",
        "loop_sessions",
        "replay_speed",
    )
    for key in required:
        if key not in feed or key not in feed_override:
            raise PreparationError(f"lock.capture feed incompleto: falta {key}")
        if feed[key] != feed_override[key]:
            raise PreparationError(
                f"lock.capture feed y feed_override difieren en {key}: "
                f"{feed[key]!r} != {feed_override[key]!r}"
            )
    return {
        "provider": feed["provider"],
        "csv_path": feed["csv_path"],
        "series_mode": feed["series_mode"],
        "exclude_roll_sessions": feed["exclude_roll_sessions"],
        "loop_sessions": feed["loop_sessions"],
        "replay_speed": feed["replay_speed"],
        "start_date": "",
    }


def _arm_payload(
    base: Mapping[str, Any],
    feed: Mapping[str, Any],
    *,
    frequency: tuple[int, int] | None,
) -> dict[str, Any]:
    payload = deepcopy(dict(base))
    _deep_merge(
        payload,
        {
            "mode": "paper",
            "feed": dict(feed),
            "live": {"live_enabled": False},
            "risk": {
                "max_contracts": 5,
                "max_sl_ticks": 200,
                "min_stop_or_ratio": 0.0,
            },
        },
    )
    if frequency is not None:
        _deep_merge(
            payload,
            {
                "strategy": {
                    "setup_validity_minutes": frequency[0],
                    "retest_tolerance_ticks": frequency[1],
                }
            },
        )
    return payload


def _validate_arm_settings(
    label: str, payload: Mapping[str, Any], *, frequency: tuple[int, int]
) -> None:
    from server.config import Settings

    settings = Settings.model_validate(payload)
    expected = {
        "risk.max_contracts": 5,
        "risk.max_sl_ticks": 200,
        "risk.min_stop_or_ratio": 0.0,
        "strategy.setup_validity_minutes": frequency[0],
        "strategy.retest_tolerance_ticks": frequency[1],
        "strategy.tp_rr": 3.0,
        "strategy.entry_reference": "or_mid",
        "strategy.entry_trigger": "close",
        "execution.fill_model": "next_open",
        "live.live_enabled": False,
    }
    actual = {
        "risk.max_contracts": settings.risk.max_contracts,
        "risk.max_sl_ticks": settings.risk.max_sl_ticks,
        "risk.min_stop_or_ratio": settings.risk.min_stop_or_ratio,
        "strategy.setup_validity_minutes": settings.strategy.setup_validity_minutes,
        "strategy.retest_tolerance_ticks": settings.strategy.retest_tolerance_ticks,
        "strategy.tp_rr": settings.strategy.tp_rr,
        "strategy.entry_reference": settings.strategy.entry_reference,
        "strategy.entry_trigger": settings.strategy.entry_trigger,
        "execution.fill_model": settings.execution.fill_model,
        "live.live_enabled": settings.live.live_enabled,
    }
    mismatches = {
        key: {"expected": value, "actual": actual[key]}
        for key, value in expected.items()
        if actual[key] != value
    }
    if mismatches:
        raise PreparationError(f"{label}: settings fuera del lock: {mismatches}")


def _validate_gate(lock: Mapping[str, Any]) -> dict[str, Any]:
    gate = (lock.get("analysis") or {}).get("drawdown_gate") or {}
    if gate.get("id") != GATE_ID:
        raise PreparationError(f"gate inesperado: {gate.get('id')!r}")
    if gate.get("both_required") is not True:
        raise PreparationError("el lock no exige ambos regímenes del gate")
    if "<= 2000 USD" not in str(gate.get("exact") or ""):
        raise PreparationError(f"gate exacto inesperado: {gate.get('exact')!r}")
    if "<= 2000 USD" not in str(gate.get("stress_x2") or ""):
        raise PreparationError(f"gate 2x inesperado: {gate.get('stress_x2')!r}")
    costs = lock.get("costs") or {}
    exact = costs.get("exact") or {}
    stress = costs.get("stress_x2") or {}
    if exact != {"commission_per_side": 0.62, "slippage_ticks_per_side": 1, "tick_value": 0.5}:
        raise PreparationError(f"costes exactos fuera del lock: {exact!r}")
    if stress != {"commission_per_side": 1.24, "slippage_ticks_per_side": 2, "tick_value": 0.5}:
        raise PreparationError(f"costes 2x fuera del lock: {stress!r}")
    if costs.get("both_required_for_dd_gate") is not True:
        raise PreparationError("costes: both_required_for_dd_gate debe ser true")
    return dict(gate)


def _source_bundle() -> dict[str, Any]:
    lock = _load_json(LOCK_PATH)
    protocol_sha256 = _sha256_file(PROTOCOL_PATH)
    if lock.get("protocol_sha256") != protocol_sha256:
        raise PreparationError(
            "protocol_sha256 del lock no coincide: "
            f"{lock.get('protocol_sha256')} != {protocol_sha256}"
        )

    execution = lock.get("execution_gate") or {}
    if execution.get("can_execute") is not False:
        raise PreparationError("el lock debe mantener can_execute=false")
    if execution.get("forward_executed") is not False:
        raise PreparationError("el lock no puede haber ejecutado forward")

    holdout = lock.get("holdout") or {}
    if (
        holdout.get("bars_read") is not False
        or holdout.get("executed") is not False
        or holdout.get("used_for_decision") is not False
    ):
        raise PreparationError("el holdout no está sellado en el lock")

    sample = lock.get("sample") or {}
    if sample.get("start") != "2026-12-01" or sample.get("end") != "2029-11-30":
        raise PreparationError(f"ventana inesperada en el lock: {sample!r}")

    base_profiles = lock.get("base_profiles") or {}
    control_meta = base_profiles.get("control_original") or {}
    treatment_meta = base_profiles.get("treatment_p1") or {}
    if _sha256_file(CONTROL_BASE) != control_meta.get("profile_base_file_sha256"):
        raise PreparationError("el perfil base del control cambió respecto al lock")
    if _sha256_file(TREATMENT_BASE) != treatment_meta.get("profile_file_sha256"):
        raise PreparationError("el perfil P1 cambió respecto al lock")

    feed = _common_feed_overrides(lock)
    control_payload = _arm_payload(
        _load_json(CONTROL_BASE), feed, frequency=(150, 12)
    )
    treatment_payload = _arm_payload(_load_json(TREATMENT_BASE), feed, frequency=None)
    control_canonical = _canonical_config(control_payload)
    treatment_canonical = _canonical_config(treatment_payload)
    if control_canonical != control_meta.get("canonical_sha256"):
        raise PreparationError(
            "control canónico distinto del lock: "
            f"{control_canonical} != {control_meta.get('canonical_sha256')}"
        )
    if treatment_canonical != treatment_meta.get("canonical_sha256"):
        raise PreparationError(
            "P1 canónico distinto del lock: "
            f"{treatment_canonical} != {treatment_meta.get('canonical_sha256')}"
        )

    _validate_arm_settings("control", control_payload, frequency=(150, 12))
    _validate_arm_settings("treatment", treatment_payload, frequency=(210, 24))

    only_difference = sorted(
        _diff(control_payload, treatment_payload), key=lambda item: item["path"]
    )
    expected_difference = sorted(
        [
            {
                "path": item["path"],
                "control": item["control"],
                "treatment": item["treatment"],
            }
            for item in (lock.get("only_difference") or [])
        ],
        key=lambda item: item["path"],
    )
    if only_difference != expected_difference:
        raise PreparationError(
            f"la única diferencia no coincide con el lock: {only_difference!r} "
            f"!= {expected_difference!r}"
        )

    gate = _validate_gate(lock)
    return {
        "lock": lock,
        "lock_sha256": _sha256_file(LOCK_PATH),
        "protocol_sha256": protocol_sha256,
        "control_base": CONTROL_BASE,
        "treatment_base": TREATMENT_BASE,
        "control_base_file_sha256": _sha256_file(CONTROL_BASE),
        "treatment_base_file_sha256": _sha256_file(TREATMENT_BASE),
        "control_canonical": control_canonical,
        "treatment_canonical": treatment_canonical,
        "control_payload": control_payload,
        "treatment_payload": treatment_payload,
        "only_difference": only_difference,
        "feed": feed,
        "gate": gate,
        "start": sample["start"],
        "end": sample["end"],
        "sessions_target": int(sample["evaluated_sessions"]),
    }


def _check_no_forward_data(bundle: Mapping[str, Any], *, window: Path) -> None:
    feed_path = PROJECT_ROOT / str(bundle["feed"]["csv_path"])
    if feed_path.exists():
        raise PreparationError(
            f"el feed forward ya existe y no es prospective para esta preparación: {feed_path}"
        )
    root_feed = window / "bars_forward.csv"
    if root_feed.exists():
        raise PreparationError(f"el feed raíz de la ventana ya existe: {root_feed}")
    output_dir = PROJECT_ROOT / str(
        ((bundle["lock"].get("artifacts") or {}).get("future_output_dir") or "")
    )
    if str(output_dir) != str(PROJECT_ROOT) and output_dir.exists():
        raise PreparationError(f"el directorio de salida ya existe: {output_dir}")


def _gate_payload(bundle: Mapping[str, Any]) -> dict[str, Any]:
    gate = bundle["gate"]
    return {
        "schema": GATE_SCHEMA,
        "id": GATE_ID,
        "window_id": WINDOW_ID,
        "hypothesis_id": bundle["lock"].get("hypothesis_id"),
        "status": "pending_not_evaluated",
        "can_execute": False,
        "applies_to": "T (P1)",
        "threshold_usd": DD_LIMIT_USD,
        "preregistered_gate": gate,
        "costs": bundle["lock"].get("costs"),
        "exact": gate.get("exact"),
        "stress_x2": gate.get("stress_x2"),
        "both_required": True,
        "failure": gate.get("failure"),
        "historical_reference": {
            "source": _rel(LOCK_PATH) + "#analysis.drawdown_gate.historical_status",
            "p1_stress_x2_max_drawdown_usd": P1_STRESS_X2_DD_USD,
            "excess_usd": P1_STRESS_X2_EXCESS_USD,
            "passes": False,
            "note": "Referencia histórica in-sample; no es una medición forward.",
        },
        "evaluation": {
            "exact": "max_drawdown_usd(P1, sealed forward, exact costs) <= 2000.0",
            "stress_x2": "max_drawdown_usd(P1, sealed forward, 2x costs) <= 2000.0",
            "pass_if": "exact <= 2000.0 AND stress_x2 <= 2000.0",
            "fail_if": "exact > 2000.0 OR stress_x2 > 2000.0",
            "not_evaluable_if": "missing sealed sessions or either regime unavailable",
        },
        "no_relaxation": True,
        "warnings": [
            "El 2x es obligatorio; un neto positivo no compensa un DD > 2000.",
            "El forward no asume que P1 pase el gate por su resultado histórico.",
        ],
        "lock": {"path": _rel(LOCK_PATH), "sha256": bundle["lock_sha256"]},
    }


def _window_payload(bundle: Mapping[str, Any], snapshots: Mapping[str, Any]) -> dict[str, Any]:
    arms: dict[str, Any] = {}
    for arm, snapshot in snapshots.items():
        arms[arm] = {
            "port": ARM_PORTS[arm],
            "profile_dir": f"arms/{arm}/profile",
            "config_file_sha256": snapshot["config_file_sha256"],
            "config_sha256": snapshot["config_sha256"],
            "code_sha256": snapshot["code_sha256"],
        }
    return {
        "schema": WINDOW_SCHEMA,
        "window_id": WINDOW_ID,
        "kind": "forward",
        "created_at": now_utc(),
        "start_date": bundle["start"],
        "end_date": bundle["end"],
        "sessions_target": bundle["sessions_target"],
        "note": (
            "P1 DD2000: control original 5/200/150/12 vs treatment P1 5/200/210/24. "
            "Preparado sin feed, sin ejecución y con can_execute=false."
        ),
        "holdout_used": False,
        "feed_path": bundle["feed"]["csv_path"],
        "gate_path": "P1_DD_GATE.json",
        "p1_lock": {
            "path": _rel(LOCK_PATH),
            "sha256": bundle["lock_sha256"],
            "protocol_sha256": bundle["protocol_sha256"],
            "hypothesis_id": bundle["lock"].get("hypothesis_id"),
            "gate_id": GATE_ID,
        },
        "arms": arms,
    }


def _preparation_payload(
    bundle: Mapping[str, Any],
    *,
    snapshots: Mapping[str, Any],
    capture: Mapping[str, Any],
    gate_sha256: str,
    window_sha256: str,
) -> dict[str, Any]:
    feed_path = PROJECT_ROOT / str(bundle["feed"]["csv_path"])
    capture_manifest = capture.get("manifest") or {}
    return {
        "schema": PREPARATION_SCHEMA,
        "window_id": WINDOW_ID,
        "status": "prepared_not_executed",
        "can_execute": False,
        "phase0": "partial_preparation_only",
        "prepared_at": now_utc(),
        "authorization": "user_request_2026-11-26_prepare_p1_forward",
        "authorization_basis": (
            "Solicitud explícita de preparar el forward; el lock sigue inmutable "
            "y can_execute permanece false."
        ),
        "source_lock": {
            "path": _rel(LOCK_PATH),
            "sha256": bundle["lock_sha256"],
            "protocol_sha256": bundle["protocol_sha256"],
            "status": bundle["lock"].get("status"),
            "execution_gate": bundle["lock"].get("execution_gate"),
        },
        "window": {
            "path": f"data/forward/{WINDOW_ID}",
            "sha256": window_sha256,
            "start": bundle["start"],
            "end": bundle["end"],
            "sessions_target": bundle["sessions_target"],
        },
        "arms": {
            "control": {
                "role": "control_original",
                "source_base": _rel(bundle["control_base"]),
                "source_file_sha256": bundle["control_base_file_sha256"],
                "source_canonical_sha256": bundle["control_canonical"],
                "window_profile": f"arms/control/profile/config.json",
                "window_config_file_sha256": snapshots["control"]["config_file_sha256"],
                "window_canonical_sha256": snapshots["control"]["config_sha256"],
                "frequency_patch": {
                    "strategy.setup_validity_minutes": 150,
                    "strategy.retest_tolerance_ticks": 12,
                },
                "materialized_as_forward_profile": True,
            },
            "treatment": {
                "role": "treatment_p1",
                "source_base": _rel(bundle["treatment_base"]),
                "source_file_sha256": bundle["treatment_base_file_sha256"],
                "source_canonical_sha256": bundle["treatment_canonical"],
                "window_profile": f"arms/treatment/profile/config.json",
                "window_config_file_sha256": snapshots["treatment"]["config_file_sha256"],
                "window_canonical_sha256": snapshots["treatment"]["config_sha256"],
                "materialized_as_forward_profile": True,
            },
        },
        "only_difference": bundle["only_difference"],
        "feed": {
            "configured_path": bundle["feed"]["csv_path"],
            "present": feed_path.exists(),
            "root_feed_present": (FORWARD_ROOT / WINDOW_ID / "bars_forward.csv").exists(),
            "capture_target_feed": capture_manifest.get("target_feed"),
            "note": (
                "Los perfiles apuntan a la ruta pre-registrada del lock. El "
                "esqueleto de captura es un contenedor aislado; el feed sellado "
                "debe copiarse a la ruta configurada antes de ejecutar."
            ),
        },
        "gate": {
            "path": "data/forward/" + WINDOW_ID + "/P1_DD_GATE.json",
            "sha256": gate_sha256,
            "id": GATE_ID,
            "threshold_usd": DD_LIMIT_USD,
            "exact": bundle["gate"].get("exact"),
            "stress_x2": bundle["gate"].get("stress_x2"),
            "both_required": True,
            "status": "pending_not_evaluated",
        },
        "capture": {
            "path": f"data/forward/{WINDOW_ID}/capture",
            "status": capture_manifest.get("status"),
            "manifest_sha256": capture_manifest.get("manifest_sha256"),
            "ok": bool(capture.get("ok")),
            "bars_rows": ((capture_manifest.get("streams") or {}).get("bars") or {}).get("rows"),
            "holdout": capture_manifest.get("holdout"),
        },
        "guards": {
            "existing_configs_modified": False,
            "live_8765_touched": False,
            "live_8765_config_touched": False,
            "database_accessed": False,
            "holdout_accessed": False,
            "backtests_run": False,
            "forward_executed": False,
            "capture_real_data": False,
            "feed_created": False,
            "analysis_created": False,
            "processes_started": False,
            "no_live_authorization": True,
        },
        "not_done": [
            "captura prospective diaria y feed sellado",
            "universo de 39 contratos y 36 rolls",
            "preflight/runner one-shot y lock de ejecución",
            "resolución del solapamiento de ventana",
            "evaluación del gate DD2000 en exacto y 2x",
        ],
    }


def _verify_payloads(
    *,
    bundle: Mapping[str, Any],
    window: Mapping[str, Any],
    gate: Mapping[str, Any],
    preparation: Mapping[str, Any],
    capture: Mapping[str, Any],
    snapshots: Mapping[str, Any],
    configs: Mapping[str, Mapping[str, Any]],
) -> list[str]:
    errors: list[str] = []
    if window.get("window_id") != WINDOW_ID:
        errors.append("window.json: window_id no coincide")
    if window.get("schema") != WINDOW_SCHEMA:
        errors.append("window.json: schema inesperado")
    if window.get("start_date") != bundle["start"] or window.get("end_date") != bundle["end"]:
        errors.append("window.json: fechas no coinciden con el lock")
    if window.get("p1_lock", {}).get("sha256") != bundle["lock_sha256"]:
        errors.append("window.json: lock sha256 no coincide")
    if window.get("feed_path") != bundle["feed"]["csv_path"]:
        errors.append("window.json: feed_path no coincide con el lock")
    if gate.get("id") != GATE_ID or gate.get("window_id") != WINDOW_ID:
        errors.append("P1_DD_GATE.json: identidad no coincide")
    if gate.get("can_execute") is not False:
        errors.append("P1_DD_GATE.json: can_execute debe ser false")
    if gate.get("threshold_usd") != DD_LIMIT_USD:
        errors.append("P1_DD_GATE.json: umbral distinto de 2000")
    if gate.get("both_required") is not True:
        errors.append("P1_DD_GATE.json: ambos regímenes no son obligatorios")
    if gate.get("exact") != bundle["gate"].get("exact"):
        errors.append("P1_DD_GATE.json: gate exacto no coincide con el lock")
    if gate.get("stress_x2") != bundle["gate"].get("stress_x2"):
        errors.append("P1_DD_GATE.json: gate 2x no coincide con el lock")
    if gate.get("costs") != bundle["lock"].get("costs"):
        errors.append("P1_DD_GATE.json: costes no coinciden con el lock")
    if gate.get("lock", {}).get("sha256") != bundle["lock_sha256"]:
        errors.append("P1_DD_GATE.json: lock sha256 no coincide")
    if preparation.get("window_id") != WINDOW_ID:
        errors.append("PREPARATION.json: window_id no coincide")
    if preparation.get("can_execute") is not False:
        errors.append("PREPARATION.json: can_execute debe ser false")
    if preparation.get("status") != "prepared_not_executed":
        errors.append("PREPARATION.json: estado inesperado")
    for arm in ("control", "treatment"):
        snapshot = snapshots.get(arm) or {}
        if snapshot.get("window_id") != WINDOW_ID or snapshot.get("arm") != arm:
            errors.append(f"snapshot {arm}: identidad no coincide")
            continue
        problems = verify_snapshot(profile_dir(WINDOW_ID, arm), snapshot)
        errors.extend(f"snapshot {arm}: {item}" for item in problems)
        config = configs.get(arm) or {}
        canonical = _canonical_config(config)
        if canonical != snapshot.get("config_sha256"):
            errors.append(f"snapshot {arm}: config_sha256 no coincide")
        frequency = (150, 12) if arm == "control" else (210, 24)
        try:
            _validate_arm_settings(arm, config, frequency=frequency)
        except PreparationError as exc:
            errors.append(str(exc))
        if config.get("feed", {}).get("csv_path") != bundle["feed"]["csv_path"]:
            errors.append(f"{arm}: feed.csv_path no coincide con el lock")
        if config.get("mode") != "paper":
            errors.append(f"{arm}: mode debe ser paper")
        if config.get("live", {}).get("live_enabled") is not False:
            errors.append(f"{arm}: live_enabled debe ser false")
    actual_difference = sorted(
        _diff(configs["control"], configs["treatment"]), key=lambda item: item["path"]
    )
    if actual_difference != bundle["only_difference"]:
        errors.append(
            "configs materializados: la única diferencia no coincide con el lock: "
            + json.dumps(actual_difference, ensure_ascii=False)
        )
    if not capture.get("ok"):
        errors.append("captura: verificación fallida: " + "; ".join(capture.get("errors") or []))
    manifest = capture.get("manifest") or {}
    if manifest.get("status") != "skeleton_awaiting_capture":
        errors.append("captura: el estado no es skeleton_awaiting_capture")
    if ((manifest.get("streams") or {}).get("bars") or {}).get("rows") != 0:
        errors.append("captura: el esqueleto tiene barras")
    if preparation.get("capture", {}).get("manifest_sha256") != manifest.get(
        "manifest_sha256"
    ):
        errors.append("PREPARATION.json: manifest de captura no coincide")
    if preparation.get("only_difference") != bundle["only_difference"]:
        errors.append("PREPARATION.json: diferencia de brazos no coincide")
    if preparation.get("window", {}).get("sha256") != _sha256_bytes(
        _json_bytes(window)
    ):
        errors.append("PREPARATION.json: window_sha256 no coincide")
    if preparation.get("gate", {}).get("sha256") != _sha256_bytes(_json_bytes(gate)):
        errors.append("PREPARATION.json: gate sha256 no coincide")
    if window.get("arms", {}).get("control", {}).get("config_file_sha256") != snapshots[
        "control"
    ].get("config_file_sha256"):
        errors.append("window.json: hash de config de control no coincide")
    if window.get("arms", {}).get("treatment", {}).get(
        "config_file_sha256"
    ) != snapshots["treatment"].get("config_file_sha256"):
        errors.append("window.json: hash de config de treatment no coincide")
    return errors


def _verify_window(bundle: Mapping[str, Any]) -> dict[str, Any]:
    root = window_dir(WINDOW_ID)
    required = [
        root / "window.json",
        root / "P1_DD_GATE.json",
        root / "PREPARATION.json",
        root / "capture" / "manifest.json",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise PreparationError("faltan artefactos de preparación: " + ", ".join(missing))
    window = _load_json(root / "window.json")
    gate = _load_json(root / "P1_DD_GATE.json")
    preparation = _load_json(root / "PREPARATION.json")
    capture = verify_capture(window_id=WINDOW_ID, root=FORWARD_ROOT)
    snapshots = {
        arm: read_snapshot(profile_dir(WINDOW_ID, arm)) for arm in ("control", "treatment")
    }
    configs = {
        arm: _load_json(profile_dir(WINDOW_ID, arm) / "config.json")
        for arm in ("control", "treatment")
    }
    errors = _verify_payloads(
        bundle=bundle,
        window=window,
        gate=gate,
        preparation=preparation,
        capture=capture,
        snapshots=snapshots,
        configs=configs,
    )
    return {
        "ok": not errors,
        "window_id": WINDOW_ID,
        "status": preparation.get("status"),
        "can_execute": preparation.get("can_execute"),
        "errors": errors,
        "window_sha256": _sha256_bytes(_json_bytes(window)),
        "gate_sha256": _sha256_bytes(_json_bytes(gate)),
        "capture_manifest_sha256": (capture.get("manifest") or {}).get("manifest_sha256"),
        "capture_status": (capture.get("manifest") or {}).get("status"),
        "arm_config_sha256": {
            arm: snapshots[arm].get("config_sha256") for arm in snapshots
        },
    }


def _create_window(bundle: Mapping[str, Any]) -> dict[str, Any]:
    root = window_dir(WINDOW_ID)
    _check_no_forward_data(bundle, window=root)
    if root.exists():
        raise PreparationError(f"la ventana ya existe: {root}")
    root.mkdir(parents=True, exist_ok=False)

    snapshots: dict[str, Any] = {}
    for arm, base, frequency in (
        ("control", bundle["control_base"], (150, 12)),
        ("treatment", bundle["treatment_base"], None),
    ):
        overrides = {
            "mode": "paper",
            "feed": dict(bundle["feed"]),
            "live": {"live_enabled": False},
            "risk": {
                "max_contracts": 5,
                "max_sl_ticks": 200,
                "min_stop_or_ratio": 0.0,
            },
        }
        if frequency is not None:
            overrides["strategy"] = {
                "setup_validity_minutes": frequency[0],
                "retest_tolerance_ticks": frequency[1],
            }
        snapshot = init_arm(
            window_id=WINDOW_ID,
            arm=arm,
            base_config_path=base,
            overrides=overrides,
            port=ARM_PORTS[arm],
            kind="forward",
            note="P1 DD2000 preparation; no feed, no execution.",
        )
        arm_path = arm_dir(WINDOW_ID, arm)
        for name in ("sessions", "logs"):
            (arm_path / name).mkdir(parents=True, exist_ok=True)
        (arm_path / "signals.jsonl").touch()
        snapshots[arm] = snapshot

    capture = init_capture(
        window_id=WINDOW_ID,
        root=FORWARD_ROOT,
        start=bundle["start"],
        end=bundle["end"],
    )
    capture_report = verify_capture(window_id=WINDOW_ID, root=FORWARD_ROOT)
    if not capture_report.get("ok"):
        raise PreparationError(
            "la captura no verifica: " + "; ".join(capture_report.get("errors") or [])
        )

    gate = _gate_payload(bundle)
    gate_bytes = _json_bytes(gate)
    _atomic_write(root / "P1_DD_GATE.json", gate_bytes)

    window = _window_payload(bundle, snapshots)
    window_bytes = _json_bytes(window)
    _atomic_write(root / "window.json", window_bytes)

    preparation = _preparation_payload(
        bundle,
        snapshots=snapshots,
        capture=capture_report,
        gate_sha256=_sha256_bytes(gate_bytes),
        window_sha256=_sha256_bytes(window_bytes),
    )
    _atomic_write(root / "PREPARATION.json", _json_bytes(preparation))

    verification = _verify_window(bundle)
    if not verification["ok"]:
        raise PreparationError(
            "la ventana se creó pero no verifica: " + "; ".join(verification["errors"])
        )
    return verification


def _preflight() -> dict[str, Any]:
    bundle = _source_bundle()
    window = window_dir(WINDOW_ID)
    feed_path = PROJECT_ROOT / str(bundle["feed"]["csv_path"])
    output_dir = PROJECT_ROOT / str(
        ((bundle["lock"].get("artifacts") or {}).get("future_output_dir") or "")
    )
    result: dict[str, Any] = {
        "ok": True,
        "window_id": WINDOW_ID,
        "window_exists": window.exists(),
        "feed_present": feed_path.exists(),
        "output_dir_present": str(output_dir) != str(PROJECT_ROOT) and output_dir.exists(),
        "can_execute": bundle["lock"].get("execution_gate", {}).get("can_execute"),
        "phase0_implementation_authorized": bundle["lock"]
        .get("execution_gate", {})
        .get("phase0_implementation_authorized"),
        "control_canonical_sha256": bundle["control_canonical"],
        "treatment_canonical_sha256": bundle["treatment_canonical"],
        "gate": {
            "id": bundle["gate"].get("id"),
            "exact": bundle["gate"].get("exact"),
            "stress_x2": bundle["gate"].get("stress_x2"),
            "both_required": bundle["gate"].get("both_required"),
        },
        "only_difference": bundle["only_difference"],
        "lock_sha256": bundle["lock_sha256"],
        "protocol_sha256": bundle["protocol_sha256"],
    }
    if result["feed_present"] or result["output_dir_present"]:
        result["ok"] = False
    if window.exists():
        try:
            verification = _verify_window(bundle)
            result["existing"] = verification
            if not verification["ok"]:
                result["ok"] = False
        except PreparationError as exc:
            result["existing_error"] = str(exc)
            result["ok"] = False
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Prepara la ventana forward P1 con gate DD2000 (sin ejecutar)."
    )
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--check",
        action="store_true",
        help="Valida fuentes y el gate sin crear ni modificar nada.",
    )
    action.add_argument(
        "--verify",
        action="store_true",
        help="Verifica una ventana ya preparada sin modificarla.",
    )
    action.add_argument(
        "--prepare",
        action="store_true",
        help="Crea la ventana si no existe y la verifica (por defecto).",
    )
    args = parser.parse_args(argv)

    try:
        if args.check:
            report = _preflight()
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0 if report["ok"] else 2

        bundle = _source_bundle()
        if args.verify:
            if not window_dir(WINDOW_ID).exists():
                raise PreparationError(f"no existe la ventana {WINDOW_ID}")
            report = _verify_window(bundle)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0 if report["ok"] else 2

        if window_dir(WINDOW_ID).exists():
            report = _verify_window(bundle)
            print(json.dumps({"status": "already_prepared", **report}, indent=2, ensure_ascii=False))
            return 0 if report["ok"] else 2

        report = _create_window(bundle)
        print(json.dumps({"status": "prepared", **report}, indent=2, ensure_ascii=False))
        return 0
    except PreparationError as exc:
        print(f"P1_PREPARE_FAIL: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"P1_PREPARE_FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
