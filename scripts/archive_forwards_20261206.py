#!/usr/bin/env python3
"""Archiva (copia, no mueve) los forwards cancelados el 2026-12-06.

Fuente de verdad: reports/forward_decision_20261206/INVENTORY.json.
- 22 locks forward (11 docs + 11 reports), con hash verificado contra el inventario.
- Protocolos/documentos referenciados por esos locks.
- Los 9 directorios de data/forward.
- Evidencia de la decision (memo, inventario, README, SHA256SUMS original).

No borra ni mueve nada; no toca 8765, v3, perfiles ni la tarea (la desregistra
scripts/archive_task_20261206.ps1).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "reports" / "forward_decision_20261206" / "INVENTORY.json"
ARCHIVE = ROOT / "archive" / "forwards_20261206"

EXPLICIT_DOCS = [
    # Familia R33 vs R30 de 5.002: se archiva como evidencia historica, no como plan.
    "docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_V1_1_2026-12-05.md",
    "docs/PRE_REGISTRO_FORWARD_FAMILIA_033_034_2026-12-04.md",
    "docs/MEMO_POTENCIA_FORWARD_5002_2026-12-05.md",
    "docs/BRIEF_DECISION_FAMILIA_033_034_2026-12-05.md",
    # Decision y evidencia de este archivo.
    "docs/DECISION_FORWARDS_2026-12-06.md",
    "docs/FORWARD_OPERACION.md",
    "reports/forward_decision_20261206/README.md",
    "reports/forward_decision_20261206/INVENTORY.json",
    "reports/forward_decision_20261206/SHA256SUMS",
    "reports/backtest/forward_validation.json",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def md_refs(obj) -> set[str]:
    found: set[str] = set()
    if isinstance(obj, dict):
        for value in obj.values():
            found |= md_refs(value)
    elif isinstance(obj, list):
        for value in obj:
            found |= md_refs(value)
    elif isinstance(obj, str):
        text = obj.strip()
        if text.endswith(".md") and (ROOT / text).is_file():
            found.add(text)
    return found


# Nombres planos que perderian su procedencia si se copiaran tal cual.
DEST_NAME_OVERRIDES = {
    "reports/forward_decision_20261206/README.md": "FORWARD_DECISION_README.md",
    "reports/forward_decision_20261206/SHA256SUMS": "FORWARD_DECISION_SHA256SUMS",
}


def copy_file(src_rel: str, dest_root: Path, used: dict[Path, str]) -> dict:
    src = ROOT / src_rel
    if not src.is_file():
        raise FileNotFoundError(src_rel)
    dest = dest_root / DEST_NAME_OVERRIDES.get(src_rel, Path(src_rel).name)
    previous = used.get(dest)
    if previous is not None and previous != src_rel:
        raise SystemExit(f"colision de nombre: {dest} <- {previous} y {src_rel}")
    used[dest] = src_rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)  # sobrescribe: hace el archivo reejecutable
    return {
        "source": src_rel,
        "archived": dest.relative_to(ARCHIVE).as_posix(),
        "sha256": sha256(dest),
        "bytes": dest.stat().st_size,
    }


def main() -> int:
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    locks = inventory["protocols"]
    if len(locks) != 22:
        raise SystemExit(f"esperaba 22 locks forward, el inventario tiene {len(locks)}")

    ARCHIVE.mkdir(parents=True, exist_ok=True)
    (ARCHIVE / "locks").mkdir(exist_ok=True)
    (ARCHIVE / "docs").mkdir(exist_ok=True)
    (ARCHIVE / "windows").mkdir(exist_ok=True)

    # 1) Locks, verificando hash y estado declarado.
    lock_entries = []
    for item in locks:
        src_rel = item["path"]
        src = ROOT / src_rel
        if not src.is_file():
            raise SystemExit(f"lock ausente: {src_rel}")
        actual = sha256(src)
        if actual != item["lock_sha256"]:
            raise SystemExit(f"hash de lock no coincide: {src_rel}")
        dest = ARCHIVE / "locks" / src_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        lock_entries.append({
            "source": src_rel,
            "archived": dest.relative_to(ARCHIVE).as_posix(),
            "sha256": actual,
            "bytes": dest.stat().st_size,
            "verdict": item["verdict"],
            "can_execute": item["can_execute"],
            "sessions_target": item["sessions_target"],
            "superseded_by": item["superseded_by"],
        })

    # 2) Documentos: referenciados por los 22 locks + evidencia explicita.
    missing_explicit = [rel for rel in EXPLICIT_DOCS if not (ROOT / rel).is_file()]
    if missing_explicit:
        raise SystemExit(f"documento explicito ausente: {missing_explicit}")
    docs: set[str] = set(EXPLICIT_DOCS)
    for item in locks:
        docs |= md_refs(json.loads((ROOT / item["path"]).read_text(encoding="utf-8")))
    docs = {d for d in docs if (ROOT / d).is_file()}

    used_docs: dict[Path, str] = {}
    doc_entries = [copy_file(rel, ARCHIVE / "docs", used_docs) for rel in sorted(docs)]

    # 3) Ventanas: los 9 directorios de data/forward, copiados completos.
    windows_src = ROOT / "data" / "forward"
    window_entries = []
    for entry in sorted(windows_src.iterdir()):
        if not entry.is_dir():
            continue
        dest = ARCHIVE / "windows" / entry.name
        if not dest.exists():
            shutil.copytree(entry, dest)
        files = [p for p in dest.rglob("*") if p.is_file()]
        window_entries.append({
            "window_id": entry.name,
            "archived": dest.relative_to(ARCHIVE).as_posix(),
            "files": len(files),
            "bytes": sum(p.stat().st_size for p in files),
        })

    # 4) Manifiesto y hashes.
    task_files = sorted(p for p in (ARCHIVE / "task").iterdir() if p.is_file())
    if not task_files:
        raise SystemExit("task/ esta vacio: falta el XML o el snapshot")
    manifest = {
        "schema": "forward-archive-v1",
        "archived_at_utc": os.environ.get("ARCHIVE_TS", ""),
        "reason": "Decision 2026-12-06: 0/22 forwards ejecutables; se archivan como planes de ejecucion.",
        "source_inventory": str(INVENTORY.relative_to(ROOT)).replace("\\", "/"),
        "source_inventory_sha256": sha256(INVENTORY),
        "counts": {
            "locks": len(lock_entries),
            "docs": len(doc_entries),
            "task_files": len(task_files),
            "windows": len(window_entries),
            "window_files": sum(w["files"] for w in window_entries),
            "window_bytes": sum(w["bytes"] for w in window_entries),
        },
        "task": {
            "files": [
                {
                    "archived": p.name,
                    "sha256": sha256(p),
                    "bytes": p.stat().st_size,
                }
                for p in task_files
            ]
        },
        "locks": lock_entries,
        "docs": doc_entries,
        "windows": window_entries,
        "preserved_not_archived": [
            "profiles/live_8765/config.json (config viva; no se toca)",
            "var/bot8765_dd_study/v3_20261206 (v3; no es forward)",
            "research-kit/estudios/8765_vs_original_20261206 (holdout)",
            "profiles/p1_forward_control, profiles/p1_forward_filter025, profiles/p2_freq",
            "YEDBot-8765, YEDBot-8766, YEDBot-8766-Watchdog (tareas no tocadas)",
        ],
    }
    manifest_path = ARCHIVE / "MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # SHA256SUMS con rutas relativas al archivo y separador de sha256sum.
    lines = []
    for path in sorted(ARCHIVE.rglob("*")):
        if not path.is_file():
            continue
        if path.parent == ARCHIVE and path.name in {"SHA256SUMS", "CANCELLED.md"}:
            continue
        rel = path.relative_to(ARCHIVE).as_posix()
        lines.append(f"{sha256(path)}  {rel}")
    sums = ARCHIVE / "SHA256SUMS"
    sums.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    print(json.dumps({
        "archive": str(ARCHIVE),
        "counts": manifest["counts"],
        "sums_lines": len(lines),
        "inventory_sha256": manifest["source_inventory_sha256"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
