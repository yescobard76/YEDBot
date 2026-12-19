#!/usr/bin/env python3
"""Archiva los 3 locks no-forward cerrados/dormidos y registra los 6 veredictos.

Copia (no mueve) los locks de E-ATR-1, continuacion selectiva 2024 y puertas 1-2,
sus protocolos y la evidencia de la Puerta 1. Los 3 locks que siguen vigentes
(protocolo de backtest, EXEC-V2 y COST-1X2X) solo se registran con su hash.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "archive" / "locks_revision_20261206"
REVIEW = "docs/REVISION_LOCKS_NO_FORWARD_2026-12-06.md"

ARCHIVED_LOCKS = [
    "docs/experimento_stop_atr.lock.json",
    "docs/hipotesis_continuacion_selectiva.lock.json",
    "docs/pre_registro_puertas_1_2_20261204.lock.json",
]

DOCS = [
    "docs/EXPERIMENTO_STOP_ATR.md",
    "docs/HIPOTESIS_CONTINUACION_SELECTIVA.md",
    "docs/PRE_REGISTRO_PUERTAS_1_2_2026-12-04.md",
    REVIEW,
]

GATE1_EVIDENCE = [
    "reports/rentabilidad_8765_vs_original_20261204/INFORME.md",
    "reports/rentabilidad_8765_vs_original_20261204/resultados.json",
    "reports/rentabilidad_8765_vs_original_20261204/reconciliation.csv",
]

# Gate 2 se ejecuto el 2026-12-06 en var/: se archivan los cierres y el audit,
# no los 4,0 GB de ticks MBP1.
GATE2_EVIDENCE = [
    "var/bot8765_dd_study/gate2_v3prep_20261206/CIERRE_GATE2_V3PREP_20261206.md",
    "var/bot8765_dd_study/gate2_v3prep_20261206/INFORME_GATE2_TICK_AUDIT_20261206.md",
    "var/bot8765_dd_study/gate2_v3prep_20261206/GATE2_TICK_AUDIT.json",
    "var/bot8765_dd_study/gate2_v3prep_20261206/GATE2_V3PREP_REPORT.json",
    "var/bot8765_dd_study/gate2_v3prep_20261206/MANIFEST_GATE2_V3PREP_20261206.json",
]

EVIDENCE = GATE1_EVIDENCE + GATE2_EVIDENCE

KEPT_LOCKS = [
    "docs/protocolo_backtest.lock.json",
    "reports/autoloop/modelo_ejecucion_v2_20261128.lock.json",
    "reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json",
]

REASONS = {
    "docs/experimento_stop_atr.lock.json": (
        "Pre-registrado 2026-11-21 (v1.4), no ejecutado; muestra externa pendiente, "
        "sin lock de ejecucion y con can_execute=false. Se archiva inactivo."
    ),
    "docs/hipotesis_continuacion_selectiva.lock.json": (
        "Pre-registrado 2026-11-21 (v1.1), no ejecutado; la muestra 2024 no existe en el "
        "workspace y la opcion hermana se retiro tras W1-W6. Se archiva inactivo."
    ),
    "docs/pre_registro_puertas_1_2_20261204.lock.json": (
        "Puerta 1 ejecutada como diagnostico (PASS 38/38); Puerta 2 ejecutada el 2026-12-06 "
        "con MBP1 (65/65 fills, neto ejecutable 2.224,24 < 4.406,18, decision NO_CHANGE) y su "
        "familia 0,33/5.002 fue rechazada. Se archiva cerrado."
    ),
    "docs/protocolo_backtest.lock.json": (
        "Vigente: autoridad de settings del baseline (5/200/150/12, TP3, next_open), "
        "ventanas W1-W6/H1 y criterios de aceptacion."
    ),
    "reports/autoloop/modelo_ejecucion_v2_20261128.lock.json": (
        "Vigente como especificacion de referencia: modelos de fill, ledger de no-fills y "
        "descomposicion; next_open es el benchmark y COST-1X2X lo cita."
    ),
    "reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json": (
        "Vigente: modelo de costes congelado y adoptado (0,62/1,24 por lado, MOC 1/2, "
        "qty_2x=qty_1x, next_open)."
    ),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_file(src_rel: str, dest_dir: Path, used: dict[Path, str]) -> dict:
    src = ROOT / src_rel
    if not src.is_file():
        raise SystemExit(f"fuente ausente: {src_rel}")
    dest = dest_dir / Path(src_rel).name
    previous = used.get(dest)
    if previous is not None and previous != src_rel:
        raise SystemExit(f"colision de nombre: {dest} <- {previous} y {src_rel}")
    used[dest] = src_rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)  # sobrescribe: el archivo es reejecutable
    return {
        "source": src_rel,
        "archived": dest.relative_to(ARCHIVE).as_posix(),
        "sha256": sha256(dest),
        "bytes": dest.stat().st_size,
    }


def main() -> int:
    if not (ROOT / REVIEW).is_file():
        raise SystemExit(f"falta la revision: {REVIEW}")

    for sub in ("locks", "docs", "evidence"):
        (ARCHIVE / sub).mkdir(parents=True, exist_ok=True)

    used_locks: dict[Path, str] = {}
    used_docs: dict[Path, str] = {}
    used_evidence: dict[Path, str] = {}
    locks = [
        copy_file(rel, ARCHIVE / "locks" / Path(rel).parent, used_locks)
        for rel in ARCHIVED_LOCKS
    ]
    docs = [copy_file(rel, ARCHIVE / "docs", used_docs) for rel in DOCS]
    evidence = [copy_file(rel, ARCHIVE / "evidence", used_evidence) for rel in EVIDENCE]

    decisions = []
    archived_set = set(ARCHIVED_LOCKS)
    for rel in ARCHIVED_LOCKS + KEPT_LOCKS:
        if not (ROOT / rel).is_file():
            raise SystemExit(f"lock ausente: {rel}")
        decisions.append({
            "path": rel,
            "verdict": "archive" if rel in archived_set else "keep",
            "sha256": sha256(ROOT / rel),
            "reason": REASONS[rel],
        })

    gate2_path = ROOT / "var/bot8765_dd_study/gate2_v3prep_20261206/GATE2_TICK_AUDIT.json"
    gate2 = json.loads(gate2_path.read_text(encoding="utf-8"))

    manifest = {
        "schema": "nonforward-lock-review-v1",
        "generated_at_utc": os.environ.get("ARCHIVE_TS") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "review": {"path": REVIEW, "sha256": sha256(ROOT / REVIEW)},
        "counts": {
            "reviewed": len(decisions),
            "archived_locks": len(locks),
            "kept_locks": len(KEPT_LOCKS),
            "docs": len(docs),
            "evidence": len(evidence),
        },
        "gate2": {
            "source": "var/bot8765_dd_study/gate2_v3prep_20261206/GATE2_TICK_AUDIT.json",
            "status": gate2.get("status"),
            "decision": gate2.get("decision"),
            "ledger_ops": gate2.get("ledger_ops"),
            "audited_ops": gate2.get("audited_ops"),
            "real_fills": gate2.get("real_fills"),
            "net_executable": gate2.get("net_executable"),
            "threshold_net_1x": 4406.18,
            "net_passes": bool((gate2.get("net_executable") or 0) >= 4406.18),
        },
        "decisions": decisions,
        "archived": {"locks": locks, "docs": docs, "evidence": evidence},
        "note": (
            "Copia, no movimiento: research/ y tests/ cargan los locks archivados por ruta; "
            "los originales siguen en su sitio. No se toco 8765, config, DB, v3 ni el holdout."
        ),
    }
    (ARCHIVE / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    lines = []
    for path in sorted(ARCHIVE.rglob("*")):
        if not path.is_file():
            continue
        if path.parent == ARCHIVE and path.name in {"SHA256SUMS", "ACTA.md"}:
            continue
        lines.append(f"{sha256(path)}  {path.relative_to(ARCHIVE).as_posix()}")
    (ARCHIVE / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    print(json.dumps({
        "archive": str(ARCHIVE),
        "counts": manifest["counts"],
        "sums_lines": len(lines),
        "review_sha256": manifest["review"]["sha256"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
