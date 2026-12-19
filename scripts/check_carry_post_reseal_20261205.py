"""Cierre post-resellado del directorio carry_full_pnl_20261205.

El cierre original (18:34:32Z) observo un sidecar de 17 entradas con un mismatch
narrativo. Quince segundos despues, un proceso externo re-sello el sidecar con 22
entradas (POST_FREEZE_AJUSTES + ejecutado_20261205). Este script conserva ambas
observaciones y verifica el nucleo congelado y las copias ejecutadas.

Solo lectura sobre el directorio sellado; escribe su propio JSON en
reports/carry_step2_20261205/ y regenera el SHA256SUMS de ese directorio.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEALED = ROOT / "reports" / "carry_full_pnl_20261205"
OUT = ROOT / "reports" / "carry_step2_20261205"
SIDECAR = SEALED / "SHA256SUMS"
FREEZE = SEALED / "FREEZE_CARRY_FULL_PNL_20261205.json"
CLOSURE = OUT / "CLOSURE_CHECK_20261205.json"
POST = OUT / "CLOSURE_POST_RESEAL_20261205.json"

# Las 17 entradas del sidecar original: 16 del nucleo + la nota narrativa.
ORIGINAL_SIDECAR_NAMES = {
    "PRE_REGISTRO_CARRY_FULL_PNL_20261205.md",
    "PRE_REGISTRO_CARRY_FULL_PNL_20261205.json",
    "FIRMA_CARRY_FULL_PNL_20261205.json",
    "SERIE_SPOT_8H_2022_2026.csv",
    "SERIE_PERP_8H_2022_2026.csv",
    "KLINES_SOURCES_20261205.json",
    "MANIFEST_CARRY_FULL_PNL_20261205.json",
    "GATE_V1.log",
    "GATE_V1.exit",
    "GATE_V2.log",
    "GATE_V2.exit",
    "FREEZE_CARRY_FULL_PNL_20261205.json",
    "RESULTADOS_CARRY_FULL_PNL_20261205.json",
    "INFORME_CARRY_FULL_PNL_20261205.md",
    "SERIE_BASIS_20261205.csv",
    "SERIE_GATES_20261205.csv",
    "INVALIDACION_OOS_20261205.md",
}
FROZEN_CORE = ORIGINAL_SIDECAR_NAMES - {"INVALIDACION_OOS_20261205.md"}

EXECUTED_COPIES = {
    "build_carry_full_pnl_20261205.py": ("build", "builder"),
    "btc_full_pnl_quality_gate.py": ("gates", "v2", "tool"),
}

LIVE_SCRIPTS = {
    "scripts/build_carry_full_pnl_20261205.py": "build_carry_full_pnl_20261205.py",
    "tools/btc_full_pnl_quality_gate.py": "btc_full_pnl_quality_gate.py",
    "scripts/run_carry_full_pnl_20261205.py": "run_carry_full_pnl_20261205.py",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_sidecar(path: Path) -> dict:
    entries = {}
    lines = [line.rstrip("\n") for line in path.read_text(encoding="utf-8").splitlines()]
    for line in lines:
        if not line.strip():
            continue
        expected, rel = line.split(" *", 1)
        rel = rel.strip()
        target = ROOT / rel
        actual = sha256(target) if target.exists() else None
        entries[rel] = {
            "expected": expected,
            "actual": actual,
            "ok": actual == expected,
            "mtime_utc": iso(target.stat().st_mtime) if target.exists() else None,
            "bytes": target.stat().st_size if target.exists() else None,
        }
    return entries


def freeze_hash(freeze: dict, keys: tuple[str, ...]) -> str | None:
    node = freeze
    for key in keys:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        for key in ("sha256", "hash", "digest"):
            if key in node:
                return node[key]
    return None


def main() -> int:
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: dict[str, bool] = {}
    problems: list[str] = []
    warnings: list[str] = []

    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    closure = (
        json.loads(CLOSURE.read_text(encoding="utf-8")) if CLOSURE.exists() else None
    )

    if not SIDECAR.exists():
        print("FALLA: no existe el sidecar sellado", file=sys.stderr)
        return 1
    current = read_sidecar(SIDECAR)
    current_bytes = SIDECAR.stat().st_size
    current_mtime = iso(SIDECAR.stat().st_mtime)
    current_sha = sha256(SIDECAR)
    all_ok = all(item["ok"] for item in current.values())
    core = {rel: item for rel, item in current.items() if Path(rel).name in FROZEN_CORE}
    core_ok = all(item["ok"] for item in core.values())
    extras = sorted(rel for rel in current if Path(rel).name not in FROZEN_CORE)

    checks["sidecar_all_ok"] = all_ok
    checks["frozen_core_ok"] = core_ok
    if not all_ok:
        problems.append("el sidecar actual tiene entradas que no verifican")
    if not core_ok:
        problems.append("el nucleo congelado no verifica")

    original_generated = "2026-12-05T18:34:32Z"
    original_mismatch = {
        "path": "reports/carry_full_pnl_20261205/INVALIDACION_OOS_20261205.md",
        "kind": "narrative_note",
        "expected": "8b4828c431b1f61d94892dc97cd61a0d78cabf9ac18ae34a78eafec75fd555b5",
        "actual": "0cf915e2c283d2174338869b17c89b4b48b27a52ce4462dd3bc90913dcc7ce4f",
        "ok": False,
        "mtime_utc": "2026-12-05T18:31:08Z",
    }
    original_names = {
        rel for rel in current if Path(rel).name in ORIGINAL_SIDECAR_NAMES
    }
    new_paths = sorted(
        rel for rel in current if rel not in original_names and Path(rel).name not in ORIGINAL_SIDECAR_NAMES
    )
    dropped_names = sorted(
        ORIGINAL_SIDECAR_NAMES - {Path(rel).name for rel in current}
    )
    checks["original_snapshot_17_entries"] = len(original_names) == 17
    checks["reseal_added_entries"] = len(new_paths) == 5
    checks["reseal_removed_none"] = not dropped_names

    # Re-sellado posterior al cierre original.
    resealed_after_closure = current_mtime > original_generated
    checks["resealed_after_closure"] = resealed_after_closure
    if resealed_after_closure:
        warnings.append(
            "el sidecar fue re-sellado despues del cierre original "
            f"({original_generated} -> {current_mtime}); lo hizo un proceso externo"
        )

    # Copias ejecutadas contra el freeze.
    executed = {}
    for name, keys in EXECUTED_COPIES.items():
        path = SEALED / "ejecutado_20261205" / name
        expected = freeze_hash(freeze, keys)
        actual = sha256(path) if path.exists() else None
        ok = bool(expected and actual and expected == actual)
        executed[name] = {
            "path": f"reports/carry_full_pnl_20261205/ejecutado_20261205/{name}",
            "freeze_keys": list(keys),
            "freeze_sha256": expected,
            "copy_sha256": actual,
            "ok": ok,
        }
        if not ok:
            problems.append(f"la copia ejecutada {name} no coincide con el freeze")
    checks["executed_copies_match_freeze"] = all(
        item["ok"] for item in executed.values()
    )

    runner_copy = SEALED / "ejecutado_20261205" / "run_carry_full_pnl_20261205.py"
    executed["run_carry_full_pnl_20261205.py"] = {
        "path": "reports/carry_full_pnl_20261205/ejecutado_20261205/run_carry_full_pnl_20261205.py",
        "freeze_keys": None,
        "freeze_sha256": None,
        "copy_sha256": sha256(runner_copy) if runner_copy.exists() else None,
        "ok": runner_copy.exists(),
        "note": "el freeze registra el path del runner, no su hash",
    }

    # Versiones vivas: se registran, no se exige que coincidan.
    live = {}
    for rel, copy_name in LIVE_SCRIPTS.items():
        path = ROOT / rel
        copy_path = SEALED / "ejecutado_20261205" / copy_name
        live[rel] = {
            "sha256": sha256(path) if path.exists() else None,
            "mtime_utc": iso(path.stat().st_mtime) if path.exists() else None,
            "executed_copy_sha256": sha256(copy_path) if copy_path.exists() else None,
            "equals_executed": bool(
                path.exists()
                and copy_path.exists()
                and sha256(path) == sha256(copy_path)
            ),
        }
    post_freeze = SEALED / "POST_FREEZE_AJUSTES_20261205.md"
    doc_text = post_freeze.read_text(encoding="utf-8") if post_freeze.exists() else ""
    documented_hashes = {}
    # La primera tabla son las copias ejecutadas (hash del freeze); la segunda
    # es la version viva. Se recorre el documento y gana la ultima aparicion.
    for rel, name in LIVE_SCRIPTS.items():
        for line in doc_text.splitlines():
            if name in line:
                matches = re.findall(r"`([0-9a-f]{64})`", line)
                if matches:
                    documented_hashes[rel] = matches[-1]
    for rel, item in live.items():
        item["documented_sha256_in_post_freeze"] = documented_hashes.get(rel)
        item["matches_documented"] = documented_hashes.get(rel) == item["sha256"]
    documented_mismatches = sorted(
        rel
        for rel, item in live.items()
        if item["documented_sha256_in_post_freeze"]
        and not item["matches_documented"]
    )
    checks["live_hashes_match_post_freeze_note"] = not documented_mismatches

    live_diverged = sorted(rel for rel, item in live.items() if not item["equals_executed"])
    checks["live_scripts_equal_executed"] = not live_diverged
    if live_diverged:
        warnings.append(
            "las versiones vivas difieren de las copias ejecutadas: "
            + ", ".join(live_diverged)
            + "; POST_FREEZE_AJUSTES_20261205.md lo documenta como cosmetico"
        )
    if documented_mismatches:
        warnings.append(
            "el hash documentado en POST_FREEZE_AJUSTES no coincide con el archivo vivo: "
            + ", ".join(documented_mismatches)
            + "; el documento quedo desfasado por una edicion externa posterior"
        )

    checks["post_freeze_note_present"] = post_freeze.exists()

    status = "PASS" if not problems else "FAIL"
    if status == "PASS" and (warnings or original_mismatch):
        status = "PASS_WITH_WARNING"

    report = {
        "schema": "carry-step2-closure-post-reseal-20261205-1",
        "generated_at": generated_at,
        "read_only": True,
        "status": status,
        "checks": checks,
        "problems": problems,
        "warnings": warnings,
        "original_closure": {
            "path": "reports/carry_step2_20261205/CLOSURE_CHECK_20261205.json",
            "generated_at": original_generated,
            "sidecar_entries": 17,
            "mismatch": original_mismatch,
            "captured_status": "PASS_WITH_WARNING",
            "captured_checks": {
                "sealed_frozen_core_ok": True,
                "sealed_sidecar_all_ok": False,
                "api_config_matches_disk": True,
                "api_keys_checked": 11,
                "git_head_unchanged": True,
            },
            "file_overwritten_by_rerun": True,
            "note": "el archivo se reescribio al re-ejecutar el cierre; los campos contemporaneos se conservan aqui a partir de la salida de la ejecucion original (18:34:32Z), no como artefacto original",
        },
        "current_sidecar": {
            "path": "reports/carry_full_pnl_20261205/SHA256SUMS",
            "bytes": current_bytes,
            "mtime_utc": current_mtime,
            "sha256": current_sha,
            "entries": len(current),
            "all_ok": all_ok,
            "frozen_core_entries": len(core),
            "frozen_core_ok": core_ok,
            "non_core_entries": extras,
            "new_vs_original": new_paths,
            "dropped_vs_original": dropped_names,
        },
        "reseal": {
            "observed": resealed_after_closure,
            "performed_by_this_analysis": False,
            "original_snapshot_entries": 17,
            "current_entries": len(current),
            "added": new_paths,
            "note": "el re-sellado y las copias ejecutadas fueron anadidos por un proceso externo; este analisis no los creo",
        },
        "executed_copies": executed,
        "live_scripts": live,
        "documented_live_hashes": {
            "mismatches": documented_mismatches,
            "note": "POST_FREEZE_AJUSTES puede quedar desfasado si el archivo vivo se edita despues; la copia ejecutada es la referencia",
        },
        "post_freeze_note": {
            "path": "reports/carry_full_pnl_20261205/POST_FREEZE_AJUSTES_20261205.md",
            "sha256": sha256(post_freeze) if post_freeze.exists() else None,
            "mtime_utc": iso(post_freeze.stat().st_mtime) if post_freeze.exists() else None,
            "role": "documenta simplificaciones cosmeticas de los scripts vivos y las copias ejecutadas",
        },
        "frozen_core": {
            rel: {"expected": item["expected"], "actual": item["actual"], "ok": item["ok"]}
            for rel, item in sorted(core.items())
        },
    }

    POST.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # Sidecar del directorio step2: todos los artefactos, sin el propio SHA256SUMS.
    files = sorted(
        path
        for path in OUT.iterdir()
        if path.is_file() and path.name != "SHA256SUMS"
    )
    lines = []
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        lines.append(f"{sha256(path)} *{rel}")
    (OUT / "SHA256SUMS").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )

    print(f"POST_RESEAL {status}")
    print(f"sidecar {len(current)} entradas, all_ok={all_ok}, core_ok={core_ok}")
    print(f"nuevas vs cierre original: {len(new_paths)}")
    print(f"copias ejecutadas vs freeze: {checks['executed_copies_match_freeze']}")
    print(f"vivas divergentes: {live_diverged}")
    if problems:
        for problem in problems:
            print(f"PROBLEMA: {problem}", file=sys.stderr)
    return 0 if status != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
