#!/usr/bin/env python3
"""Materializa la fase 0 del pre-registro L/S/R/RS sin ejecutar nada.

Lee el lock ya congelado y el snapshot P1 ``1b98…`` (no la config viva), y
escribe únicamente bajo ``reports/auditoria_8765_rentabilidad_20261129/
fase0_lsrrs``:

- cuatro perfiles inmutables L, S, R y RS;
- ``FASE0_LSRRS.json`` con hashes, diferencias exactas y guardas;
- ``FASE0_LSRRS.md`` con el contrato de la fase 0.

No crea ventana, captura, CSV, DB, motor, replay, backtest ni paper. No
consulta el 8765, no lee H1 ni usa sesiones de la ventana de 742.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from server.config import Settings  # noqa: E402
from server.experiments import config_sha256  # noqa: E402
from server.forward import lsrrs  # noqa: E402
from server.forward.lsrrs import (  # noqa: E402
    ARM_IDS,
    ARM_SPECS,
    BOOTSTRAP_BLOCK,
    BOOTSTRAP_RESAMPLES,
    BOOTSTRAP_SEED,
    COST_REGIMES,
    EXPECTED_DIFFS,
    FIXED_RISK_CAP,
    FIXED_RISK_USD,
    MIN_VALID_RESAMPLES,
    RESERVED_FEED_PATH,
    RESERVED_WINDOW_ID,
    TARGET_SESSIONS,
    diff_configs,
    locked_settings,
)

LOCK_PATH = (
    PROJECT_ROOT
    / "reports"
    / "auditoria_8765_rentabilidad_20261129"
    / "PRE_REGISTRO_VALIDACION_SIZING_RETR30.lock.json"
)
PROTOCOL_PATH = (
    PROJECT_ROOT
    / "reports"
    / "auditoria_8765_rentabilidad_20261129"
    / "PRE_REGISTRO_VALIDACION_SIZING_RETR30.md"
)
BASE_PATH = PROJECT_ROOT / "logs" / "live_manual_profile_1b981d247b6c.json"
OUT_DIR = (
    PROJECT_ROOT
    / "reports"
    / "auditoria_8765_rentabilidad_20261129"
    / "fase0_lsrrs"
)
MANIFEST_PATH = OUT_DIR / "FASE0_LSRRS.json"
MD_PATH = OUT_DIR / "FASE0_LSRRS.md"

SCHEMA = "lsrrs-phase0-v1"
STATUS = "phase0_implemented_not_executed"
LOCK_SCHEMA = "forward-sizing-retr30-preregistration-lock-v1"


class PreparationError(RuntimeError):
    """La fuente, el perfil o el artefacto no cumplen el contrato."""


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
        dir=str(path.parent), prefix=".lsrrs-", suffix=".tmp"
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


def _source_bundle() -> dict[str, Any]:
    lock = load_json(LOCK_PATH)
    _expect(lock.get("schema") == LOCK_SCHEMA, f"lock schema inesperado: {lock.get('schema')!r}")
    _expect(
        lock.get("status") == "pre_registered_not_executed",
        f"lock status inesperado: {lock.get('status')!r}",
    )
    _expect(lock.get("can_execute") is False, "el lock debe mantener can_execute=false")

    protocol_sha = sha256_file(PROTOCOL_PATH)
    _expect(
        lock.get("protocol_sha256") == protocol_sha,
        "protocol_sha256 del lock no coincide con el protocolo",
    )

    source_hashes = lock.get("source_hashes") or {}
    for relative, expected in source_hashes.items():
        path = PROJECT_ROOT / relative
        _expect(path.exists(), f"falta la fuente del lock: {relative}")
        actual = sha256_file(path)
        _expect(actual == expected, f"hash de fuente distinto: {relative}")

    base_sha = sha256_file(BASE_PATH)
    _expect(
        base_sha == source_hashes.get("profiles/live_8765/config.json"),
        "el snapshot P1 no coincide con el hash vivo congelado en el lock",
    )

    alias = lock.get("sizing_alias") or {}
    _expect(
        float(alias.get("fixed_risk_usd", -1)) == FIXED_RISK_USD,
        f"sizing_alias.fixed_risk_usd inesperado: {alias.get('fixed_risk_usd')!r}",
    )
    _expect(
        int(alias.get("max_contracts", -1)) == FIXED_RISK_CAP,
        f"sizing_alias.max_contracts inesperado: {alias.get('max_contracts')!r}",
    )

    sample = lock.get("sample_size") or {}
    _expect(
        int(sample.get("target_sessions", -1)) == TARGET_SESSIONS,
        f"target_sessions inesperado: {sample.get('target_sessions')!r}",
    )
    stats = (lock.get("statistics") or {}).get("bootstrap") or {}
    _expect(
        int(stats.get("block_sessions", -1)) == BOOTSTRAP_BLOCK,
        f"bootstrap.block_sessions inesperado: {stats.get('block_sessions')!r}",
    )
    _expect(
        int(stats.get("resamples", -1)) == BOOTSTRAP_RESAMPLES,
        f"bootstrap.resamples inesperado: {stats.get('resamples')!r}",
    )
    _expect(
        int(stats.get("seed", -1)) == BOOTSTRAP_SEED,
        f"bootstrap.seed inesperado: {stats.get('seed')!r}",
    )
    _expect(
        int(stats.get("minimum_valid_resamples", -1)) == MIN_VALID_RESAMPLES,
        "bootstrap.minimum_valid_resamples inesperado",
    )

    costs = lock.get("costs") or {}
    for name, regime in COST_REGIMES.items():
        block = costs.get(name) or {}
        _expect(
            float(block.get("commission_per_contract_side", -1))
            == regime.commission_per_contract_side,
            f"coste {name}: comisión distinta del protocolo",
        )
        _expect(
            int(block.get("slippage_ticks", -1)) == regime.slippage_ticks,
            f"coste {name}: slippage distinto del protocolo",
        )

    arms = lock.get("arms") or {}
    for arm in ARM_IDS:
        spec = ARM_SPECS[arm]
        entry = arms.get(arm) or {}
        settings = entry.get("settings") or {}
        _expect(entry.get("id") == arm, f"lock.arms.{arm}: id inesperado")
        _expect(
            float(settings.get("strategy.or_retracement_pct", -1))
            == spec.retracement_pct,
            f"lock.arms.{arm}: retracement distinto",
        )
        _expect(
            int(settings.get("risk.max_contracts", -1)) == spec.sizing.max_contracts,
            f"lock.arms.{arm}: max_contracts distinto",
        )
        _expect(
            float(settings.get("strategy.tp_rr", -1)) == 2.0
            and int(settings.get("strategy.setup_validity_minutes", -1)) == 210
            and int(settings.get("strategy.retest_tolerance_ticks", -1)) == 24,
            f"lock.arms.{arm}: señal fuera de 210/24/TP2",
        )
        _expect(
            settings.get("execution.fill_model") == "next_open"
            and settings.get("mode") == "paper"
            and settings.get("live.live_enabled") is False,
            f"lock.arms.{arm}: paper/next_open/live=false incompleto",
        )
        sizing = entry.get("sizing") or {}
        _expect(
            sizing.get("mode") == spec.sizing.mode,
            f"lock.arms.{arm}: sizing.mode distinto",
        )
        if spec.sizing.fixed_risk_usd is not None:
            _expect(
                float(sizing.get("fixed_risk_usd", -1)) == FIXED_RISK_USD
                and int(sizing.get("max_contracts", -1)) == FIXED_RISK_CAP,
                f"lock.arms.{arm}: sizing fijo distinto de 250/2",
            )

    base_payload = load_json(BASE_PATH)
    return {
        "lock": lock,
        "lock_sha256": sha256_file(LOCK_PATH),
        "protocol_sha256": protocol_sha,
        "base_sha256": base_sha,
        "base_payload": base_payload,
    }


def _build_profiles(base_payload: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    profiles: dict[str, dict[str, Any]] = {}
    for arm in ARM_IDS:
        payload = lsrrs.build_arm_config(base_payload, arm)
        profiles[arm] = payload
    problems = lsrrs.verify_arm_differences(profiles)
    _expect(not problems, "diferencias de brazos: " + "; ".join(problems))
    for arm, payload in profiles.items():
        lsrrs.parse_arm_payload(payload, arm)
    return profiles


def _arm_meta(arm: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    loaded = lsrrs.parse_arm_payload(payload, arm)
    raw = json_bytes(payload)
    return {
        "id": arm,
        "role": ARM_SPECS[arm].role,
        "config_path": f"profiles/{arm}/config.json",
        "config_file_sha256": sha256_bytes(raw),
        "config_sha256": config_sha256(loaded.settings),
        "sizing": loaded.sizing.as_dict(),
        "max_contracts": loaded.settings.risk.max_contracts,
        "or_retracement_pct": loaded.settings.strategy.or_retracement_pct,
        "locked_settings": {
            key: (
                None
                if _value is None
                else _value
            )
            for key, _value in locked_settings(arm).items()
        },
    }


def _differences(profiles: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for (left, right), expected in EXPECTED_DIFFS.items():
        key = f"{left}_to_{right}"
        out[key] = {
            "expected_paths": list(expected),
            "actual": diff_configs(profiles[left], profiles[right]),
        }
    return out


def _manifest(
    bundle: Mapping[str, Any],
    profiles: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    lock = bundle["lock"]
    arms = {arm: _arm_meta(arm, profiles[arm]) for arm in ARM_IDS}
    differences = _differences(profiles)
    return {
        "schema": SCHEMA,
        "status": STATUS,
        "can_execute": False,
        "created_at": now_utc(),
        "hypothesis_id": lock.get("hypothesis_id"),
        "source_lock": {
            "path": rel(LOCK_PATH),
            "sha256": bundle["lock_sha256"],
            "protocol": rel(PROTOCOL_PATH),
            "protocol_sha256": bundle["protocol_sha256"],
            "status": lock.get("status"),
            "can_execute": lock.get("can_execute"),
        },
        "source_base": {
            "path": rel(BASE_PATH),
            "sha256": bundle["base_sha256"],
            "kind": "snapshot_p1_frozen",
            "matches_live_sha256_in_lock": True,
            "live_profile_read": False,
            "live_profile_written": False,
        },
        "reserved_window": {
            "window_id": RESERVED_WINDOW_ID,
            "feed_path": RESERVED_FEED_PATH,
            "window_created": False,
            "capture_created": False,
            "feed_created": False,
            "note": "Identificador de planificación; no existe ninguna ruta de ventana.",
        },
        "policy": {
            "mode": "fixed_risk_usd",
            "fixed_risk_usd": FIXED_RISK_USD,
            "max_contracts": FIXED_RISK_CAP,
            "formula": "qty = max(1, min(2, floor(250 / (|fill - stop| * 2.00))))",
            "risk_per_contract": "|fill - stop| * 2.00 USD/punto = stop_ticks * 0.50 USD/tick",
            "not_current_equity_pct": True,
            "production_risk_manager_changed": False,
            "settings_field_added": False,
        },
        "arms": arms,
        "differences": differences,
        "invariants": {
            "four_arms": set(arms) == set(ARM_IDS),
            "differences_exact": all(
                tuple(item["path"] for item in block["actual"])
                == tuple(block["expected_paths"])
                for block in differences.values()
            ),
            "risk_manager_hash_matches_lock": (
                sha256_file(PROJECT_ROOT / "server" / "risk.py")
                == (lock.get("source_hashes") or {}).get("server/risk.py")
            ),
            "profiles_are_payloads_not_launchable_profiles": True,
            "window_absent": not (PROJECT_ROOT / "data" / "forward" / RESERVED_WINDOW_ID).exists(),
            "feed_absent": not (PROJECT_ROOT / RESERVED_FEED_PATH).exists(),
        },
        "synthetic_tests": {
            "path": "tests/test_forward_lsrrs.py",
            "areas": [
                "sizing_fixed_250_cap_2",
                "alignment_by_session",
                "costs_1x_2x",
                "power_bootstrap_n80",
                "no_fills_ids_fill_rate_no_imputation",
                "profile_differences_exact",
            ],
            "command": "PYTHONIOENCODING=utf-8 python -m pytest tests/test_forward_lsrrs.py -q",
            "executed_by_this_script": False,
        },
        "guards": {
            "window_created": False,
            "capture_created": False,
            "feed_created": False,
            "database_created": False,
            "engine_started": False,
            "replay_executed": False,
            "backtest_executed": False,
            "paper_executed": False,
            "http_8765_used": False,
            "holdout_h1_read": False,
            "window_742_sessions_used": False,
            "live_profile_written": False,
            "configs_modified": False,
            "commit_made": False,
        },
        "pending": [
            "Extender el runner forward a cuatro brazos para que aplique la política del arnés.",
            "Crear el T0 de 1.287 sesiones y su captura; hoy no existe ventana ni feed.",
            "Preflight 2x, snapshot de código/config y lock one-shot antes de capturar.",
        ],
        "limitations": [
            "Los perfiles son payloads de fase 0; el motor de producción ignora el bloque sizing.",
            "La política fija no se ha conectado a RiskManager ni al runner porque el pre-registro lo prohíbe en este acto.",
            "La evidencia histórica L/S/R/RS es in-sample; estos tests son sintéticos y no miden rentabilidad.",
            "next_open sigue siendo una modelización, no un fill real de bróker.",
        ],
    }


def _render_md(manifest: Mapping[str, Any]) -> str:
    arms = manifest["arms"]
    diffs = manifest["differences"]
    lines: list[str] = []
    add = lines.append
    add("# Fase 0 — arnés L/S/R/RS")
    add("")
    add(f"**Estado:** `{manifest['status']}` · **can_execute:** `false`  ")
    add(f"**Lock:** `{manifest['source_lock']['path']}`  ")
    add(f"**Base P1 congelada:** `{manifest['source_base']['path']}`")
    add("")
    add("## 0. Respuesta corta")
    add("")
    add(
        "La política `fixed_risk_usd=250` con cap 2 y los cuatro brazos L/S/R/RS "
        "están implementados en el arnés (`server/forward/lsrrs.py`) y materializados "
        "como perfiles inmutables de fase 0. Los tests sintéticos cubren sizing, "
        "alineación, costes 1×/2×, potencia y contabilidad de no-fills. "
        "**No se creó ventana, captura, feed, DB ni se ejecutó motor, replay, "
        "backtest o paper; el 8765, H1 y las sesiones de 742 no se tocaron.**"
    )
    add("")
    add("## 1. Política")
    add("")
    add("```text")
    add("qty = max(1, min(2, floor(250 / (|fill - stop| * 2.00))))")
    add("riesgo_contrato = |fill - stop| * 2.00 USD/punto")
    add("```")
    add("")
    add(
        "**250 USD es 1 % de 25.000 inicial, no 1 % del equity corriente.** "
        "La config viva P1 (`L`) sigue usando 1 % del equity con cap 8; "
        "`S` y `RS` usan el presupuesto fijo y no reescalan. "
        "`server/risk.py` no se modificó."
    )
    add("")
    add("## 2. Brazos")
    add("")
    add("| Brazo | Papel | `or_retracement_pct` | Sizing | Cap | Perfil |")
    add("|---|---|---:|---|---:|---|")
    for arm in ARM_IDS:
        item = arms[arm]
        sizing = item["sizing"]
        mode = "250 fijos" if sizing["mode"] == "fixed_risk_usd" else "1 % equity"
        add(
            f"| **{arm}** | {item['role']} | {item['or_retracement_pct']:.3f} | "
            f"{mode} | {item['max_contracts']} | `{item['config_path']}` |"
        )
    add("")
    add("## 3. Diferencias exactas")
    add("")
    add("| Par | Única diferencia |")
    add("|---|---|")
    for key, block in diffs.items():
        paths = ", ".join(f"`{path}`" for path in block["expected_paths"])
        add(f"| `{key}` | {paths} |")
    add("")
    add(
        "Cada par de perfiles difiere solo en la palanca declarada; "
        "no hay cambios de feed, coste, señal o sizing fuera del par."
    )
    add("")
    add("## 4. Tests sintéticos")
    add("")
    add(f"Archivo: `{manifest['synthetic_tests']['path']}`")
    add("")
    add("| Área | Qué fija |")
    add("|---|---|")
    add("| Sizing | Fórmula 250/cap 2, mínimo 1, independencia del equity y semántica dinámica de P1. |")
    add("| Alineación | Unidad sesión, ceros explícitos, huecos reportados y no imputados. |")
    add("| Costes | 1× = 2,24 USD/contrato ida y vuelta; 2× = 4,48; el 2× duplica exacto. |")
    add("| Potencia | Bootstrap de bloques 20, 10.000 réplicas, semilla 20250102, N80 y potencia. |")
    add("| No-fills | IDs, fill rate, no imputación, reconciliación L/S y R/RS. |")
    add("")
    add("```bash")
    add(manifest["synthetic_tests"]["command"])
    add("```")
    add("")
    add("## 5. Artefactos e integridad")
    add("")
    add("| Perfil | `config_file_sha256` | `config_sha256` |")
    add("|---|---|---|")
    for arm in ARM_IDS:
        item = arms[arm]
        add(
            f"| {arm} | `{item['config_file_sha256'][:16]}…` | "
            f"`{item['config_sha256'][:16]}…` |"
        )
    add("")
    add(
        "- `config_file_sha256` cubre el payload completo, incluido `sizing`; "
        "`config_sha256` es el hash canónico de `Settings`, que ignora `sizing`."
    )
    add(
        "- No existe `data/forward/"
        + RESERVED_WINDOW_ID
        + "` ni `"
        + RESERVED_FEED_PATH
        + "`; la ventana y el feed quedan para el T0."
    )
    add(
        "- Estos perfiles viven bajo `reports/.../fase0_lsrrs/` y no son "
        "lanzables por `run.py`; evitan que el motor ignore el sizing fijo."
    )
    add("")
    add("## 6. Pendiente antes de ejecutar")
    add("")
    for item in manifest["pending"]:
        add(f"- {item}")
    add("")
    add("## 7. Límites")
    add("")
    for item in manifest["limitations"]:
        add(f"- {item}")
    add("")
    add("## 8. Verificación")
    add("")
    add("- `tests_lsrrs_fase0.log`: salida literal de la suite sintética.")
    add("- `verification_lsrrs_fase0.json`: verificación de perfiles, hashes y guardas.")
    add("")
    return "\n".join(lines)


def _check_absence() -> None:
    window = PROJECT_ROOT / "data" / "forward" / RESERVED_WINDOW_ID
    feed = PROJECT_ROOT / RESERVED_FEED_PATH
    _expect(not window.exists(), f"la ventana reservada ya existe: {window}")
    _expect(not feed.exists(), f"el feed reservado ya existe: {feed}")
    if OUT_DIR.exists():
        _expect(
            not (OUT_DIR / "window.json").exists()
            and not (OUT_DIR / "capture").exists()
            and not list(OUT_DIR.rglob("yedbot.db")),
            "el directorio de fase 0 contiene artefactos de ejecución",
        )


def _prepare(bundle: Mapping[str, Any]) -> dict[str, Any]:
    if OUT_DIR.exists():
        if MANIFEST_PATH.exists():
            return _verify_report()
        raise PreparationError(
            f"{OUT_DIR} existe sin manifiesto; no se sobrescribe un artefacto incompleto"
        )
    profiles = _build_profiles(bundle["base_payload"])
    _check_absence()
    for arm, payload in profiles.items():
        atomic_write(OUT_DIR / "profiles" / arm / "config.json", json_bytes(payload))
    manifest = _manifest(bundle, profiles)
    atomic_write(MANIFEST_PATH, json_bytes(manifest))
    atomic_write(MD_PATH, _render_md(manifest).encode("utf-8"))
    report = _verify_report()
    if not report["ok"]:
        raise PreparationError("los artefactos se escribieron pero no verifican: " + "; ".join(report["errors"]))
    return report


def _verify_report() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    errors: list[str] = []

    def check(name: str, ok: bool, detail: Any = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            errors.append(f"{name}: {detail}")

    if not MANIFEST_PATH.exists():
        raise PreparationError(f"falta el manifiesto: {MANIFEST_PATH}")
    manifest = load_json(MANIFEST_PATH)
    check("schema", manifest.get("schema") == SCHEMA, manifest.get("schema"))
    check("status", manifest.get("status") == STATUS, manifest.get("status"))
    check("can_execute", manifest.get("can_execute") is False, manifest.get("can_execute"))

    bundle = _source_bundle()
    check(
        "lock sha256",
        manifest.get("source_lock", {}).get("sha256") == bundle["lock_sha256"],
        manifest.get("source_lock", {}).get("sha256"),
    )
    check(
        "source base sha256",
        manifest.get("source_base", {}).get("sha256") == bundle["base_sha256"],
        manifest.get("source_base", {}).get("sha256"),
    )
    check(
        "risk.py sin cambios",
        sha256_file(PROJECT_ROOT / "server" / "risk.py")
        == (bundle["lock"].get("source_hashes") or {}).get("server/risk.py"),
        "hash de server/risk.py",
    )

    profiles: dict[str, dict[str, Any]] = {}
    for arm in ARM_IDS:
        path = OUT_DIR / "profiles" / arm / "config.json"
        check(f"{arm}: perfil existe", path.exists(), rel(path))
        if not path.exists():
            continue
        raw = path.read_bytes()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            check(f"{arm}: JSON válido", False, str(exc))
            continue
        profiles[arm] = payload
        loaded = lsrrs.parse_arm_payload(payload, arm)
        meta = manifest.get("arms", {}).get(arm, {})
        check(
            f"{arm}: config_file_sha256",
            sha256_bytes(raw) == meta.get("config_file_sha256"),
            sha256_bytes(raw),
        )
        canonical = config_sha256(loaded.settings)
        check(
            f"{arm}: config_sha256",
            canonical == meta.get("config_sha256"),
            canonical,
        )
        check(
            f"{arm}: sizing fijo/dinámico",
            loaded.sizing.as_dict() == meta.get("sizing"),
            loaded.sizing.as_dict(),
        )

    if len(profiles) == len(ARM_IDS):
        problems = lsrrs.verify_arm_differences(profiles)
        check("diferencias exactas", not problems, problems)
        for key, expected in EXPECTED_DIFFS.items():
            left, right = key
            actual = tuple(
                item["path"] for item in diff_configs(profiles[left], profiles[right])
            )
            check(f"diff {left}->{right}", actual == expected, actual)

    check("ventana ausente", not (PROJECT_ROOT / "data" / "forward" / RESERVED_WINDOW_ID).exists(), RESERVED_WINDOW_ID)
    check("feed ausente", not (PROJECT_ROOT / RESERVED_FEED_PATH).exists(), RESERVED_FEED_PATH)
    check(
        "sin artefactos de ejecución",
        not (OUT_DIR / "window.json").exists()
        and not (OUT_DIR / "capture").exists()
        and not list(OUT_DIR.rglob("yedbot.db")),
        "sin window/capture/DB",
    )
    check("markdown", MD_PATH.exists() and MD_PATH.stat().st_size > 0, rel(MD_PATH))
    invariants = manifest.get("invariants") or {}
    check(
        "invariantes del manifiesto",
        bool(invariants) and all(bool(value) for value in invariants.values()),
        invariants,
    )
    guards = manifest.get("guards") or {}
    check(
        "guardas de no ejecución",
        bool(guards)
        and not any(bool(value) for key, value in guards.items() if key != "commit_made"),
        guards,
    )

    return {
        "ok": not errors,
        "schema": SCHEMA,
        "status": manifest.get("status"),
        "can_execute": manifest.get("can_execute"),
        "checks": checks,
        "errors": errors,
        "profiles": {
            arm: manifest.get("arms", {}).get(arm, {}).get("config_file_sha256")
            for arm in ARM_IDS
        },
        "differences": {
            key: block.get("expected_paths")
            for key, block in (manifest.get("differences") or {}).items()
        },
        "guards": guards,
    }


def _check_report(bundle: Mapping[str, Any]) -> dict[str, Any]:
    profiles = _build_profiles(bundle["base_payload"])
    _check_absence()
    problems = lsrrs.verify_arm_differences(profiles)
    return {
        "ok": not problems,
        "write": False,
        "schema": SCHEMA,
        "status": "phase0_checked_not_written",
        "can_execute": False,
        "lock_sha256": bundle["lock_sha256"],
        "base_sha256": bundle["base_sha256"],
        "profiles": {
            arm: {
                "config_file_sha256": sha256_bytes(json_bytes(payload)),
                "config_sha256": config_sha256(
                    Settings.model_validate(payload)
                ),
            }
            for arm, payload in profiles.items()
        },
        "differences": _differences(profiles),
        "problems": problems,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fase 0 del pre-registro L/S/R/RS (sin ejecutar)."
    )
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="Valida y construye en memoria; no escribe.")
    action.add_argument("--verify", action="store_true", help="Verifica artefactos existentes; no escribe.")
    action.add_argument("--prepare", action="store_true", help="Materializa perfiles y manifiesto (por defecto).")
    args = parser.parse_args(argv)

    try:
        bundle = _source_bundle()
        if args.check:
            report = _check_report(bundle)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0 if report["ok"] else 2
        if args.verify:
            report = _verify_report()
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0 if report["ok"] else 2
        report = _prepare(bundle)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ok"] else 2
    except PreparationError as exc:
        print(f"LSRRS_FASE0_FAIL: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"LSRRS_FASE0_FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
