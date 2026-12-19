#!/usr/bin/env python3
"""Materializa la fase 0 de retr30 sin ejecutar el forward ni tocar el 8765.

Lee el lock v1.1 ya congelado y el snapshot P1 ``1b98…`` (nunca la config
viva), y escribe únicamente bajo ``reports/fase0_retr30_20261130``:

- dos perfiles inmutables, L y R, con una sola diferencia:
  ``strategy.or_retracement_pct`` (0,382 -> 0,30);
- un snapshot estático de código y configuración, con hashes verificables;
- el manifiesto y la guía de la fase 0.

No crea ventana, captura, CSV, DB, motor, replay, backtest ni paper. No
consulta el 8765, no lee el holdout H1 y no usa las sesiones de la ventana 742.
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
from server.forward.identity import code_identity  # noqa: E402

LOCK_PATH = (
    PROJECT_ROOT
    / "reports"
    / "pre_registro_retr30_20261130"
    / "pre_registro_retr30_20261130.lock.json"
)
PROTOCOL_PATH = (
    PROJECT_ROOT
    / "reports"
    / "pre_registro_retr30_20261130"
    / "PRE_REGISTRO_RETR30_20261130.md"
)
BASE_PATH = PROJECT_ROOT / "logs" / "live_manual_profile_1b981d247b6c.json"
OUT_DIR = PROJECT_ROOT / "reports" / "fase0_retr30_20261130"
MANIFEST_PATH = OUT_DIR / "FASE0_RETR30.json"
SNAPSHOT_PATH = OUT_DIR / "FASE0_RETR30_SNAPSHOT.json"
MD_PATH = OUT_DIR / "FASE0_RETR30.md"
VERIFICATION_PATH = OUT_DIR / "verification_retr30_fase0.json"
TEST_LOG_PATH = OUT_DIR / "tests_retr30_fase0.log"
TEST_PATH = PROJECT_ROOT / "tests" / "test_forward_retr30_fase0.py"

SCHEMA = "retr30-phase0-v1"
SNAPSHOT_SCHEMA = "retr30-phase0-snapshot-v1"
STATUS = "phase0_prepared_not_executed"
RESERVED_WINDOW_ID = "RETR30-2029-12-03-A"
RESERVED_FEED_PATH = (
    f"data/forward/{RESERVED_WINDOW_ID}/capture/bars_forward.csv"
)
ARMS = ("L", "R")
EXPECTED_DIFF = {
    "path": "strategy.or_retracement_pct",
    "left": 0.382,
    "right": 0.30,
}
FROZEN_SOURCE_FILES = (
    "server/forward/lsrrs.py",
    "server/forward/identity.py",
    "server/execution.py",
    "server/config.py",
    "scripts/prepare_retr30_fase0.py",
    "tests/test_forward_retr30_fase0.py",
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
    "holdout_h1_read",
    "window_742_sessions_used",
    "live_profile_written",
    "configs_modified",
    "commit_made",
)
INVARIANT_KEYS = (
    "two_arms_L_R",
    "one_key_difference",
    "both_next_open",
    "both_paper_live_false",
    "feed_absent",
    "window_absent",
)
SNAPSHOT_KEYS = (
    "schema",
    "kind",
    "status",
    "can_execute",
    "is_t0_capture",
    "created_at",
    "hypothesis_id",
    "source_lock",
    "source_base",
    "code",
    "frozen_source_files",
    "configs",
    "scope",
    "sample_plan",
    "guards",
)
MANIFEST_KEYS = (
    "schema",
    "status",
    "can_execute",
    "execution_authorized",
    "created_at",
    "hypothesis_id",
    "source_lock",
    "source_base",
    "snapshot",
    "arms",
    "differences",
    "sample_plan",
    "invariants",
    "synthetic_tests",
    "guards",
    "pending",
    "limitations",
)


def guards() -> dict[str, bool]:
    """Guardas de no ejecución; todas deben ser explícitas y falsas."""
    return {key: False for key in GUARD_KEYS}


def sample_plan() -> dict[str, Any]:
    return {
        "window_id": RESERVED_WINDOW_ID,
        "feed_path": RESERVED_FEED_PATH,
        "warmup": {"start": "2029-12-03", "end": "2029-12-14", "included": False},
        "first_target_session": "2029-12-17",
        "target_sessions": 1287,
        "prior_742_used": False,
        "h1_used": False,
        "w1_w6_used": False,
        "year_2024_used": False,
        "capture_created": False,
        "window_created": False,
        "note": (
            "Snapshot estático de perfiles/código; no es un T0 de captura. "
            "La captura y el lock one-shot quedan pendientes."
        ),
    }


def manifest_sample_plan() -> dict[str, Any]:
    plan = sample_plan()
    keys = (
        "window_id",
        "feed_path",
        "warmup",
        "first_target_session",
        "target_sessions",
        "capture_created",
        "window_created",
    )
    return {key: plan[key] for key in keys}


def invariants(arm_meta: Mapping[str, Mapping[str, Any]], differences: list[dict[str, Any]]) -> dict[str, bool]:
    """Invariantes derivados, nunca afirmados a mano en el manifiesto."""
    return {
        "two_arms_L_R": set(arm_meta) == set(ARMS),
        "one_key_difference": differences
        == [
            {
                "path": EXPECTED_DIFF["path"],
                "left": EXPECTED_DIFF["left"],
                "right": EXPECTED_DIFF["right"],
            }
        ],
        "both_next_open": all(
            item.get("fill_model") == "next_open" for item in arm_meta.values()
        ),
        "both_paper_live_false": all(
            item.get("mode") == "paper" and item.get("live_enabled") is False
            for item in arm_meta.values()
        ),
        "feed_absent": not (PROJECT_ROOT / RESERVED_FEED_PATH).exists(),
        "window_absent": not (
            PROJECT_ROOT / "data" / "forward" / RESERVED_WINDOW_ID
        ).exists(),
    }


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
        dir=str(path.parent), prefix=".retr30-", suffix=".tmp"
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
    _expect(lock.get("schema_version") == "1.0", "schema_version del lock inesperado")
    _expect(
        lock.get("kind") == "pre_registro_forward_retr30",
        f"kind del lock inesperado: {lock.get('kind')!r}",
    )
    _expect(lock.get("version") == "1.1", f"versión del lock inesperada: {lock.get('version')!r}")
    _expect(
        lock.get("status") == "pre_registered_not_executed",
        f"estado del lock inesperado: {lock.get('status')!r}",
    )
    _expect(lock.get("can_execute") is False, "el lock debe mantener can_execute=false")
    _expect(lock.get("execution_authorized") is False, "el lock no autoriza ejecución")
    _expect(lock.get("live_enabled") is False, "el lock debe mantener live_enabled=false")
    _expect(lock.get("mode") == "paper", "el lock debe mantener mode=paper")

    protocol_sha = sha256_file(PROTOCOL_PATH)
    _expect(
        (lock.get("protocol") or {}).get("sha256") == protocol_sha,
        "protocol.sha256 del lock no coincide con el protocolo",
    )

    base_sha = sha256_file(BASE_PATH)
    _expect(
        (lock.get("integrity") or {}).get("live_config_sha256") == base_sha,
        "el snapshot P1 no coincide con live_config_sha256 del lock",
    )
    _expect(
        (lock.get("integrity") or {}).get("port_8765_http_requests") == 0,
        "el lock no declara cero peticiones al 8765",
    )

    scope = lock.get("scope") or {}
    _expect(scope.get("candidate") == "retr30", "scope.candidate inesperado")
    _expect(scope.get("contrast") == "R - L", "scope.contrast inesperado")
    single = scope.get("single_change") or {}
    _expect(
        single.get("key") == EXPECTED_DIFF["path"]
        and float(single.get("L_control")) == EXPECTED_DIFF["left"]
        and float(single.get("R_candidate")) == EXPECTED_DIFF["right"]
        and int(single.get("other_changes", -1)) == 0,
        f"scope.single_change inesperado: {single!r}",
    )
    _expect(scope.get("execution_model") == "next_open", "execution_model distinto")
    _expect(scope.get("cost_regimes") == ["1x", "2x"], "cost_regimes distinto")

    arms = lock.get("arms") or {}
    _expect(
        set(arms) == set(ARMS) | {"difference_keys", "C_benchmark"},
        f"el lock contiene brazos o metadatos inesperados: {sorted(arms)}",
    )
    _expect(
        arms.get("difference_keys") == [EXPECTED_DIFF["path"]],
        "arms.difference_keys distinto",
    )
    _expect(
        arms.get("C_benchmark")
        == {
            "role": "historical_mission_benchmark_only",
            "is_forward_arm": False,
            "is_gate": False,
        },
        "arms.C_benchmark no es un benchmark histórico inerte",
    )
    for arm in ARMS:
        entry = arms.get(arm) or {}
        expected = {
            "role": "control_manual" if arm == "L" else "candidate_retr30",
            "risk.max_contracts": 8,
            "risk.max_sl_ticks": 300,
            "risk.risk_per_trade_pct": 1.0,
            "risk.max_trades_per_day": 3,
            "risk.max_concurrent_positions": 1,
            "risk.min_stop_or_ratio": 0.0,
            "strategy.setup_validity_minutes": 210,
            "strategy.retest_tolerance_ticks": 24,
            "strategy.tp_rr": 2.0,
            "strategy.entry_reference": "or_retracement",
            "strategy.entry_trigger": "touch",
            "strategy.or_retracement_pct": (
                EXPECTED_DIFF["left"] if arm == "L" else EXPECTED_DIFF["right"]
            ),
            "execution.fill_model": "next_open",
            "mode": "paper",
            "live.live_enabled": False,
        }
        for key, value in expected.items():
            _expect(
                entry.get(key) == value,
                f"arms.{arm}.{key}: esperado {value!r}, actual {entry.get(key)!r}",
            )

    sample = lock.get("sample") or {}
    _expect(
        sample.get("first_target_session") == "2029-12-17",
        "sample.first_target_session distinto",
    )
    _expect(
        int(sample.get("target_sessions", -1)) == 1287,
        "sample.target_sessions distinto",
    )
    _expect(
        (sample.get("prior_742") or {}).get("used") is False,
        "el lock debe declarar la ventana 742 sin usar",
    )

    no_fills = lock.get("no_fill_accounting") or {}
    gate = no_fills.get("gate") or {}
    _expect(
        int(gate.get("reconciled_pct", -1)) == 100
        and int(gate.get("imputed", -1)) == 0
        and int(gate.get("converted_to_trades", -1)) == 0
        and int(gate.get("orphan_or_duplicate_ids", -1)) == 0,
        f"gate de no-fills inesperado: {gate!r}",
    )

    stats = (lock.get("statistics") or {}).get("bootstrap") or {}
    _expect(
        int(stats.get("block_sessions", -1)) == lsrrs.BOOTSTRAP_BLOCK
        and int(stats.get("resamples", -1)) == lsrrs.BOOTSTRAP_RESAMPLES
        and int(stats.get("seed", -1)) == lsrrs.BOOTSTRAP_SEED
        and int(stats.get("min_valid_resamples", -1)) == lsrrs.MIN_VALID_RESAMPLES,
        "bootstrap del lock distinto del arnés",
    )

    costs = lock.get("costs") or {}
    for name, regime in lsrrs.COST_REGIMES.items():
        block = costs.get(name) or {}
        _expect(
            float(block.get("commission_per_contract_side_usd", -1))
            == regime.commission_per_contract_side,
            f"coste {name}: comisión distinta",
        )
        _expect(
            int(block.get("slippage_ticks", -1)) == regime.slippage_ticks,
            f"coste {name}: slippage distinto",
        )

    return {
        "lock": lock,
        "lock_sha256": sha256_file(LOCK_PATH),
        "protocol_sha256": protocol_sha,
        "base_sha256": base_sha,
        "base_payload": load_json(BASE_PATH),
    }


def _build_profiles(base_payload: Mapping[str, Any]) -> dict[str, lsrrs.LoadedArm]:
    profiles: dict[str, lsrrs.LoadedArm] = {}
    for arm in ARMS:
        payload = lsrrs.build_arm_config(
            base_payload, arm, feed_path=RESERVED_FEED_PATH
        )
        # ``parse_arm_payload`` ya valida fill, paper/live y retracement contra
        # ``locked_settings``; aquí solo añadimos el feed, que no está en el lock.
        loaded = lsrrs.parse_arm_payload(payload, arm)
        _expect(
            loaded.settings.feed.csv_path == RESERVED_FEED_PATH,
            f"{arm}: feed reservado distinto",
        )
        _expect(
            loaded.settings.feed.series_mode == "raw"
            and loaded.settings.feed.loop_sessions is False,
            f"{arm}: el feed no está congelado en raw/sin loop",
        )
        profiles[arm] = loaded
    # ``verify_arm_differences`` espera los cuatro brazos L/S/R/RS; para
    # retr30 comprobamos el par L/R directamente.
    actual = lsrrs.diff_configs(profiles["L"].payload, profiles["R"].payload)
    _expect(
        actual
        == [
            {
                "path": EXPECTED_DIFF["path"],
                "left": EXPECTED_DIFF["left"],
                "right": EXPECTED_DIFF["right"],
            }
        ],
        f"R - L debe ser exactamente una clave: {actual!r}",
    )
    return profiles


def _profile_meta(arm: str, loaded: lsrrs.LoadedArm) -> dict[str, Any]:
    raw = json_bytes(loaded.payload)
    return {
        "id": arm,
        "role": "control_manual" if arm == "L" else "candidate_retr30",
        "config_path": f"profiles/{arm}/config.json",
        "config_file_sha256": sha256_bytes(raw),
        "config_sha256": config_sha256(loaded.settings),
        "sizing": loaded.sizing.as_dict(),
        "max_contracts": loaded.settings.risk.max_contracts,
        "or_retracement_pct": loaded.settings.strategy.or_retracement_pct,
        "fill_model": loaded.settings.execution.fill_model,
        "mode": loaded.settings.mode,
        "live_enabled": loaded.settings.live.live_enabled,
        "feed_path": loaded.settings.feed.csv_path,
        "series_mode": loaded.settings.feed.series_mode,
        "loop_sessions": loaded.settings.feed.loop_sessions,
    }


def _snapshot_payload(
    bundle: Mapping[str, Any],
    arm_meta: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    code = code_identity()
    source_files = {
        path: sha256_file(PROJECT_ROOT / path)
        for path in FROZEN_SOURCE_FILES
    }
    return {
        "schema": SNAPSHOT_SCHEMA,
        "kind": "static_code_config_snapshot",
        "status": STATUS,
        "can_execute": False,
        "is_t0_capture": False,
        "created_at": now_utc(),
        "hypothesis_id": (bundle["lock"] or {}).get("hypothesis_id"),
        "source_lock": {
            "path": rel(LOCK_PATH),
            "sha256": bundle["lock_sha256"],
            "protocol": rel(PROTOCOL_PATH),
            "protocol_sha256": bundle["protocol_sha256"],
        },
        "source_base": {
            "path": rel(BASE_PATH),
            "sha256": bundle["base_sha256"],
            "kind": "snapshot_p1_frozen",
            "live_profile_read": False,
            "live_profile_written": False,
        },
        "code": {
            "sha256": code["sha256"],
            "algorithm": code["algorithm"],
            "roots": code["roots"],
            "files": code["files"],
        },
        "frozen_source_files": source_files,
        "configs": arm_meta,
        "scope": {
            "candidate": "retr30",
            "contrast": "R - L",
            "single_change": {
                "key": EXPECTED_DIFF["path"],
                "L_control": EXPECTED_DIFF["left"],
                "R_candidate": EXPECTED_DIFF["right"],
                "other_changes": 0,
            },
            "execution_model": "next_open",
            "cost_regimes": ["1x", "2x"],
        },
        "sample_plan": sample_plan(),
        "guards": guards(),
    }


def _manifest_payload(
    bundle: Mapping[str, Any],
    arms: Mapping[str, Mapping[str, Any]],
    differences: list[dict[str, Any]],
    snapshot_sha256: str,
    checks: Mapping[str, bool],
) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "status": STATUS,
        "can_execute": False,
        "execution_authorized": False,
        "created_at": now_utc(),
        "hypothesis_id": (bundle["lock"] or {}).get("hypothesis_id"),
        "source_lock": {
            "path": rel(LOCK_PATH),
            "sha256": bundle["lock_sha256"],
            "protocol": rel(PROTOCOL_PATH),
            "protocol_sha256": bundle["protocol_sha256"],
            "status": (bundle["lock"] or {}).get("status"),
            "can_execute": (bundle["lock"] or {}).get("can_execute"),
        },
        "source_base": {
            "path": rel(BASE_PATH),
            "sha256": bundle["base_sha256"],
            "kind": "snapshot_p1_frozen",
            "live_profile_read": False,
            "live_profile_written": False,
        },
        "snapshot": {
            "path": rel(SNAPSHOT_PATH),
            "sha256": snapshot_sha256,
            "schema": SNAPSHOT_SCHEMA,
            "is_t0_capture": False,
        },
        "arms": arms,
        "differences": {
            "L_to_R": {
                "expected_paths": [EXPECTED_DIFF["path"]],
                "actual": differences,
            }
        },
        "sample_plan": manifest_sample_plan(),
        "invariants": dict(checks),
        "synthetic_tests": {
            "path": rel(TEST_PATH),
            "areas": [
                "one_key_diff",
                "next_open_fill_at_bar_open",
                "no_fills_ids_fill_rate_no_imputation",
                "snapshot_code_config_hashes",
            ],
            "command": (
                "PYTHONIOENCODING=utf-8 python -m pytest "
                "tests/test_forward_retr30_fase0.py -q"
            ),
            "executed_by_this_script": False,
        },
        "guards": guards(),
        "pending": [
            "Crear la captura forward post-742 que empiece en 2029-12-17.",
            "Verificar el preflight 2x y congelar el lock one-shot de ejecución.",
            "Ejecutar el forward solo tras una autorización explícita separada.",
        ],
        "limitations": [
            "El snapshot es estático de código/config, no un T0 de captura.",
            "next_open es una modelización, no un fill real de bróker.",
            "Los tests son sintéticos y no miden rentabilidad.",
            "La fase 0 no autoriza promoción: can_execute sigue en false.",
        ],
    }


def _render_md(manifest: Mapping[str, Any]) -> str:
    arms = manifest["arms"]
    lines: list[str] = []
    add = lines.append
    add("# Fase 0 — retr30 L/R")
    add("")
    add(f"**Estado:** `{manifest['status']}` · **can_execute:** `false`  ")
    add(f"**Lock:** `{manifest['source_lock']['path']}`  ")
    add(f"**Base congelada:** `{manifest['source_base']['path']}`  ")
    add(f"**Snapshot:** `{manifest['snapshot']['path']}`")
    add("")
    add("## 0. Respuesta corta")
    add("")
    add(
        "L y R están materializados como perfiles inmutables de fase 0. "
        "La única diferencia es `strategy.or_retracement_pct`: L `0,382`, "
        "R `0,30`. Ambos son `paper`, `live_enabled=false` y "
        "`execution.fill_model=next_open`. Hay tests de fill al open de la "
        "vela siguiente, contabilidad de no-fills y snapshot de código/config. "
        "**No se creó ventana, captura, feed, DB ni se ejecutó forward, replay, "
        "backtest o paper; el 8765 no se consultó ni se modificó.**"
    )
    add("")
    add("## 1. Perfiles")
    add("")
    add("| Brazo | Papel | `or_retracement_pct` | Cap | Fill | Perfil |")
    add("|---|---|---:|---:|---|---|")
    for arm in ARMS:
        item = arms[arm]
        add(
            f"| **{arm}** | {item['role']} | {item['or_retracement_pct']:.3f} | "
            f"{item['max_contracts']} | `{item['fill_model']}` | "
            f"`{item['config_path']}` |"
        )
    add("")
    add("## 2. Diferencia exacta")
    add("")
    diff = manifest["differences"]["L_to_R"]["actual"]
    add("```json")
    add(json.dumps(diff, indent=2, ensure_ascii=False))
    add("```")
    add("")
    add(
        "No hay ninguna otra diferencia de feed, coste, riesgo, señal o sizing. "
        "Los perfiles son payloads de fase 0; no son lanzables por `run.py`."
    )
    add("")
    add("## 3. Tests")
    add("")
    add(f"Archivo: `{manifest['synthetic_tests']['path']}`")
    add("")
    add("| Área | Qué fija |")
    add("|---|---|")
    add("| Perfiles | L/R, diff de una clave, paper/live=false, feed reservado. |")
    add("| `next_open` | El fill usa `bar.open` de la vela siguiente, no el precio de señal. |")
    add("| No-fills | IDs, fill rate, 0 imputados, 0 conversiones y reconciliación completa. |")
    add("| Snapshot | Hash de código, perfiles, configs y guardas de no ejecución. |")
    add("")
    add("```bash")
    add(manifest["synthetic_tests"]["command"])
    add("```")
    add("")
    add("## 4. Snapshot")
    add("")
    add(
        "El snapshot es **estático** (`static_code_config_snapshot`), no un T0 "
        "de captura. Liga el árbol `server/` + `tests/`, el preparador, los "
        "perfiles y sus hashes canónicos. La muestra planificada empieza el "
        "`2029-12-17`; el warm-up `2029-12-03..2029-12-14` no se incluye."
    )
    add("")
    add("| Brazo | `config_file_sha256` | `config_sha256` |")
    add("|---|---|---|")
    for arm in ARMS:
        item = arms[arm]
        add(
            f"| {arm} | `{item['config_file_sha256'][:16]}…` | "
            f"`{item['config_sha256'][:16]}…` |"
        )
    add("")
    add("## 5. Límites y pendientes")
    add("")
    for item in manifest["limitations"]:
        add(f"- {item}")
    add("")
    for item in manifest["pending"]:
        add(f"- {item}")
    add("")
    add("## 6. Verificación")
    add("")
    add("- `verification_retr30_fase0.json`: perfiles, hashes, diff y guardas.")
    add("- `tests_retr30_fase0.log`: salida literal de la suite L/R.")
    add("- `SHA256SUMS`: integridad de los artefactos de fase 0.")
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


def _write_artifacts(bundle: Mapping[str, Any], profiles: Mapping[str, lsrrs.LoadedArm]) -> None:
    _check_absence()
    for arm, loaded in profiles.items():
        atomic_write(OUT_DIR / "profiles" / arm / "config.json", json_bytes(loaded.payload))

    arm_meta = {arm: _profile_meta(arm, loaded) for arm, loaded in profiles.items()}
    differences = lsrrs.diff_configs(profiles["L"].payload, profiles["R"].payload)
    snapshot = _snapshot_payload(bundle, arm_meta)
    snapshot_raw = json_bytes(snapshot)
    atomic_write(SNAPSHOT_PATH, snapshot_raw)

    manifest = _manifest_payload(
        bundle,
        arm_meta,
        differences,
        sha256_bytes(snapshot_raw),
        invariants(arm_meta, differences),
    )
    atomic_write(MANIFEST_PATH, json_bytes(manifest))
    atomic_write(MD_PATH, _render_md(manifest).encode("utf-8"))


def _verify_artifacts() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    errors: list[str] = []

    def check(name: str, ok: bool, detail: Any = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            errors.append(f"{name}: {detail}")

    _expect(MANIFEST_PATH.exists(), f"falta el manifiesto: {MANIFEST_PATH}")
    _expect(SNAPSHOT_PATH.exists(), f"falta el snapshot: {SNAPSHOT_PATH}")
    manifest = load_json(MANIFEST_PATH)
    snapshot = load_json(SNAPSHOT_PATH)
    check(
        "snapshot top-level keys",
        set(snapshot) == set(SNAPSHOT_KEYS),
        {
            "faltan": sorted(set(SNAPSHOT_KEYS) - set(snapshot)),
            "sobran": sorted(set(snapshot) - set(SNAPSHOT_KEYS)),
        },
    )
    check(
        "manifest top-level keys",
        set(manifest) == set(MANIFEST_KEYS),
        {
            "faltan": sorted(set(MANIFEST_KEYS) - set(manifest)),
            "sobran": sorted(set(manifest) - set(MANIFEST_KEYS)),
        },
    )
    check("schema", manifest.get("schema") == SCHEMA, manifest.get("schema"))
    check(
        "snapshot schema",
        snapshot.get("schema") == SNAPSHOT_SCHEMA,
        snapshot.get("schema"),
    )
    check("status", manifest.get("status") == STATUS, manifest.get("status"))
    check(
        "snapshot status",
        snapshot.get("status") == STATUS,
        snapshot.get("status"),
    )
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
        "snapshot can_execute",
        snapshot.get("can_execute") is False,
        snapshot.get("can_execute"),
    )
    check(
        "snapshot no es T0",
        snapshot.get("is_t0_capture") is False
        and snapshot.get("kind") == "static_code_config_snapshot",
        {"kind": snapshot.get("kind"), "is_t0": snapshot.get("is_t0_capture")},
    )

    bundle = _source_bundle()
    lock = bundle["lock"]
    check(
        "lock sha256",
        manifest.get("source_lock", {}).get("sha256") == bundle["lock_sha256"]
        and snapshot.get("source_lock", {}).get("sha256") == bundle["lock_sha256"],
        bundle["lock_sha256"],
    )
    check(
        "protocol sha256",
        manifest.get("source_lock", {}).get("protocol_sha256")
        == bundle["protocol_sha256"]
        and snapshot.get("source_lock", {}).get("protocol_sha256")
        == bundle["protocol_sha256"],
        bundle["protocol_sha256"],
    )
    check(
        "base sha256",
        manifest.get("source_base", {}).get("sha256") == bundle["base_sha256"]
        and snapshot.get("source_base", {}).get("sha256") == bundle["base_sha256"],
        bundle["base_sha256"],
    )
    expected_source_lock = {
        "path": rel(LOCK_PATH),
        "sha256": bundle["lock_sha256"],
        "protocol": rel(PROTOCOL_PATH),
        "protocol_sha256": bundle["protocol_sha256"],
    }
    expected_source_base = {
        "path": rel(BASE_PATH),
        "sha256": bundle["base_sha256"],
        "kind": "snapshot_p1_frozen",
        "live_profile_read": False,
        "live_profile_written": False,
    }
    check(
        "source lock metadata",
        snapshot.get("source_lock") == expected_source_lock
        and manifest.get("source_lock")
        == {
            **expected_source_lock,
            "status": lock.get("status"),
            "can_execute": False,
        },
        {
            "snapshot": snapshot.get("source_lock"),
            "manifest": manifest.get("source_lock"),
        },
    )
    check(
        "source base metadata",
        snapshot.get("source_base") == expected_source_base
        and manifest.get("source_base") == expected_source_base,
        {
            "snapshot": snapshot.get("source_base"),
            "manifest": manifest.get("source_base"),
        },
    )
    check(
        "hypothesis",
        manifest.get("hypothesis_id") == lock.get("hypothesis_id")
        and snapshot.get("hypothesis_id") == lock.get("hypothesis_id"),
        lock.get("hypothesis_id"),
    )
    check(
        "snapshot sha256",
        sha256_file(SNAPSHOT_PATH) == manifest.get("snapshot", {}).get("sha256"),
        sha256_file(SNAPSHOT_PATH),
    )
    check(
        "snapshot metadata",
        manifest.get("snapshot")
        == {
            "path": rel(SNAPSHOT_PATH),
            "sha256": sha256_file(SNAPSHOT_PATH),
            "schema": SNAPSHOT_SCHEMA,
            "is_t0_capture": False,
        },
        manifest.get("snapshot"),
    )

    code = code_identity()
    check(
        "code identity",
        snapshot.get("code") == code,
        {"snapshot": snapshot.get("code"), "actual": code},
    )

    frozen = snapshot.get("frozen_source_files") or {}
    check(
        "frozen source keys",
        set(frozen) == set(FROZEN_SOURCE_FILES),
        {"expected": list(FROZEN_SOURCE_FILES), "actual": sorted(frozen)},
    )
    for path in FROZEN_SOURCE_FILES:
        actual = sha256_file(PROJECT_ROOT / path)
        check(f"source {path}", frozen.get(path) == actual, actual)

    profiles: dict[str, lsrrs.LoadedArm] = {}
    for arm in ARMS:
        path = OUT_DIR / "profiles" / arm / "config.json"
        check(f"{arm}: perfil existe", path.exists(), rel(path))
        if not path.exists():
            continue
        raw = path.read_bytes()
        payload = json.loads(raw)
        check(f"{arm}: bytes canónicos", raw == json_bytes(payload), rel(path))
        loaded = lsrrs.parse_arm_payload(payload, arm)
        profiles[arm] = loaded
        meta = _profile_meta(arm, loaded)
        check(
            f"{arm}: metadatos en manifiesto",
            manifest.get("arms", {}).get(arm) == meta,
            {"manifest": manifest.get("arms", {}).get(arm), "actual": meta},
        )
        check(
            f"{arm}: metadatos en snapshot",
            snapshot.get("configs", {}).get(arm) == meta,
            {"snapshot": snapshot.get("configs", {}).get(arm), "actual": meta},
        )
        check(
            f"{arm}: config_file_sha256",
            sha256_bytes(raw) == meta["config_file_sha256"],
            sha256_bytes(raw),
        )
        check(
            f"{arm}: config_sha256",
            config_sha256(loaded.settings) == meta["config_sha256"],
            config_sha256(loaded.settings),
        )

    check(
        "brazos exactos en manifiesto",
        set(manifest.get("arms") or {}) == set(ARMS),
        sorted(manifest.get("arms") or {}),
    )
    check(
        "brazos exactos en snapshot",
        set(snapshot.get("configs") or {}) == set(ARMS),
        sorted(snapshot.get("configs") or {}),
    )
    check(
        "snapshot y manifiesto coherentes",
        snapshot.get("configs") == manifest.get("arms")
        and snapshot.get("guards") == manifest.get("guards")
        and snapshot.get("source_base") == manifest.get("source_base"),
        {
            "configs_iguales": snapshot.get("configs") == manifest.get("arms"),
            "guards_iguales": snapshot.get("guards") == manifest.get("guards"),
            "source_base_igual": snapshot.get("source_base")
            == manifest.get("source_base"),
        },
    )

    expected_invariants: dict[str, bool] = {}
    if len(profiles) == len(ARMS):
        actual_diff = lsrrs.diff_configs(
            profiles["L"].payload, profiles["R"].payload
        )
        check(
            "diff L->R exacto",
            actual_diff
            == [
                {
                    "path": EXPECTED_DIFF["path"],
                    "left": EXPECTED_DIFF["left"],
                    "right": EXPECTED_DIFF["right"],
                }
            ],
            actual_diff,
        )
        arm_meta = {
            arm: _profile_meta(arm, loaded) for arm, loaded in profiles.items()
        }
        expected_invariants = invariants(arm_meta, actual_diff)
        check(
            "invariantes derivados",
            manifest.get("invariants") == expected_invariants
            and set(expected_invariants) == set(INVARIANT_KEYS),
            {
                "manifest": manifest.get("invariants"),
                "esperado": expected_invariants,
            },
        )
        check(
            "diferencias declaradas",
            manifest.get("differences")
            == {
                "L_to_R": {
                    "expected_paths": [EXPECTED_DIFF["path"]],
                    "actual": actual_diff,
                }
            },
            manifest.get("differences"),
        )
    else:
        check("invariantes derivados", False, "faltan perfiles para derivarlos")

    expected_guards = guards()
    check(
        "guardas de no ejecución",
        manifest.get("guards") == expected_guards,
        {"manifest": manifest.get("guards"), "esperado": expected_guards},
    )
    check(
        "guardas del snapshot",
        snapshot.get("guards") == expected_guards,
        {"snapshot": snapshot.get("guards"), "esperado": expected_guards},
    )
    check(
        "muestra planificada",
        snapshot.get("sample_plan") == sample_plan(),
        snapshot.get("sample_plan"),
    )
    check(
        "muestra del manifiesto",
        manifest.get("sample_plan") == manifest_sample_plan(),
        manifest.get("sample_plan"),
    )
    check(
        "alcance exacto",
        snapshot.get("scope")
        == {
            "candidate": "retr30",
            "contrast": "R - L",
            "single_change": {
                "key": EXPECTED_DIFF["path"],
                "L_control": EXPECTED_DIFF["left"],
                "R_candidate": EXPECTED_DIFF["right"],
                "other_changes": 0,
            },
            "execution_model": "next_open",
            "cost_regimes": ["1x", "2x"],
        },
        snapshot.get("scope"),
    )
    check(
        "tests sintéticos",
        manifest.get("synthetic_tests", {}).get("executed_by_this_script")
        is False
        and manifest.get("synthetic_tests", {}).get("path") == rel(TEST_PATH),
        manifest.get("synthetic_tests"),
    )
    check(
        "ventana ausente",
        not (PROJECT_ROOT / "data" / "forward" / RESERVED_WINDOW_ID).exists(),
        RESERVED_WINDOW_ID,
    )
    check(
        "feed ausente",
        not (PROJECT_ROOT / RESERVED_FEED_PATH).exists(),
        RESERVED_FEED_PATH,
    )
    check(
        "sin artefactos de ejecución",
        not (OUT_DIR / "window.json").exists()
        and not (OUT_DIR / "capture").exists()
        and not list(OUT_DIR.rglob("yedbot.db")),
        "sin window/capture/DB",
    )
    check(
        "markdown",
        MD_PATH.exists() and MD_PATH.stat().st_size > 0,
        rel(MD_PATH),
    )

    no_fills = (lock.get("no_fill_accounting") or {}).get("gate") or {}
    expected_gate = {
        "reconciled_pct": 100,
        "imputed": 0,
        "converted_to_trades": 0,
        "orphan_or_duplicate_ids": 0,
    }
    check(
        "no-fills congelados",
        {key: no_fills.get(key) for key in expected_gate} == expected_gate,
        no_fills,
    )
    check(
        "gate de no-fills completo",
        set(expected_gate) <= set(no_fills),
        {"faltan": sorted(set(expected_gate) - set(no_fills))},
    )

    report = {
        "schema": SCHEMA,
        "status": STATUS,
        "can_execute": False,
        "ok": not errors,
        "checks": checks,
        "errors": errors,
        "checks_total": len(checks),
        "checks_ok": sum(1 for item in checks if item["ok"]),
        "snapshot_sha256": sha256_file(SNAPSHOT_PATH),
        "code_sha256": code["sha256"],
        "profiles": {
            arm: manifest.get("arms", {}).get(arm, {}).get("config_file_sha256")
            for arm in ARMS
        },
        "differences": {
            "L_to_R": [EXPECTED_DIFF["path"]],
        },
        "guards": expected_guards,
    }
    return report


def _write_verification(report: Mapping[str, Any]) -> None:
    atomic_write(VERIFICATION_PATH, json_bytes(report))


def _prepare() -> dict[str, Any]:
    if OUT_DIR.exists():
        if MANIFEST_PATH.exists() and SNAPSHOT_PATH.exists():
            report = _verify_artifacts()
            _write_verification(report)
            if not report["ok"]:
                raise PreparationError(
                    "los artefactos existentes no verifican: "
                    + "; ".join(report["errors"])
                )
            return report
        raise PreparationError(
            f"{OUT_DIR} existe sin manifiesto/snapshot; no se sobrescribe"
        )
    bundle = _source_bundle()
    profiles = _build_profiles(bundle["base_payload"])
    _write_artifacts(bundle, profiles)
    report = _verify_artifacts()
    _write_verification(report)
    if not report["ok"]:
        raise PreparationError(
            "los artefactos se escribieron pero no verifican: "
            + "; ".join(report["errors"])
        )
    return report


def _check() -> dict[str, Any]:
    bundle = _source_bundle()
    profiles = _build_profiles(bundle["base_payload"])
    _check_absence()
    return {
        "ok": True,
        "write": False,
        "schema": SCHEMA,
        "status": "phase0_checked_not_written",
        "can_execute": False,
        "lock_sha256": bundle["lock_sha256"],
        "base_sha256": bundle["base_sha256"],
        "profiles": {arm: _profile_meta(arm, loaded) for arm, loaded in profiles.items()},
        "differences": {
            "L_to_R": lsrrs.diff_configs(
                profiles["L"].payload, profiles["R"].payload
            )
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fase 0 de retr30 (L/R, snapshot y tests; sin ejecutar)."
    )
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="Valida en memoria; no escribe.")
    action.add_argument("--verify", action="store_true", help="Verifica artefactos; no escribe.")
    action.add_argument("--prepare", action="store_true", help="Materializa perfiles y snapshot (por defecto).")
    args = parser.parse_args(argv)

    try:
        if args.check:
            report = _check()
        elif args.verify:
            report = _verify_artifacts()
        else:
            report = _prepare()
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ok"] else 2
    except PreparationError as exc:
        print(f"RETR30_FASE0_FAIL: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"RETR30_FASE0_FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
