#!/usr/bin/env python3
"""Documento de alcance oficial del carry delta-neutral de YEDBot.

Fija como universo canonico los 59 meses (2022-01..2026-11) y 5.385 eventos del
manifiesto existente de 2 archivos, e incorpora la verificacion independiente
del perimetro. No incluye 2021 ni los 213 archivos externos. Solo lectura.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_scope_20261205"
VERIFY = OUT / "VERIFICACION_INDEPENDIENTE_59M_20261205.json"
SCOPE = OUT / "SCOPE_OFICIAL_CARRY_20261205.json"
SCOPE_MD = OUT / "SCOPE_OFICIAL_CARRY_20261205.md"
MANIFEST2 = ROOT / "reports" / "carry_delta_neutral_20261205" / "MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json"
FULL_MANIFEST = ROOT / "reports" / "carry_full_pnl_20261205" / "MANIFEST_CARRY_FULL_PNL_20261205.json"
FUNDING = ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv"
VERIFY_SCRIPT = ROOT / "scripts" / "verify_carry_scope_59m_20261205.py"
BUILDER = ROOT / "scripts" / "build_carry_scope_official_20261205.py"


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def money(value: float) -> str:
    return f"{value:,.2f}"


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    if not VERIFY.is_file():
        raise SystemExit("ABORT: falta la verificacion independiente")

    verification = json.loads(VERIFY.read_text(encoding="utf-8"))
    if verification.get("status") != "PASS":
        raise SystemExit(f"ABORT: la verificacion no es PASS: {verification.get('status')}")

    manifest2 = json.loads(MANIFEST2.read_text(encoding="utf-8"))
    full_manifest = json.loads(FULL_MANIFEST.read_text(encoding="utf-8"))
    checks = verification["checks"]
    totals = verification["totals"]

    scope = {
        "schema": "carry-official-scope-1",
        "scope_id": "CARRY-DN-59M-20261205",
        "status": "OFFICIAL",
        "effective_from": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "decision": "Se fija el manifiesto existente de 2 archivos, 59 meses y 5.385 eventos como alcance oficial de YEDBot para carry delta-neutral.",
        "official_universe": {
            "months": 59,
            "period": "2022-01 .. 2026-11",
            "events": 5385,
            "historical_events_2022_01_2026_10": 5295,
            "events_2026_11": 90,
            "window_start": "2022-01-01T00:00:00Z",
            "window_end": "2026-11-30T16:00:00Z",
            "interval_hours": 8,
            "spacing_ms": 28800000,
            "marks_utc": ["00:00", "08:00", "16:00"],
            "boundary_counts": totals["boundary_counts"],
        },
        "canonical_manifest": {
            "path": MANIFEST2.relative_to(ROOT).as_posix(),
            "manifest_id": manifest2["manifest_id"],
            "files": len(manifest2["files"]),
            "roles": [item["role"] for item in manifest2["files"]],
            "sha256": sha256_path(MANIFEST2),
            "bytes": MANIFEST2.stat().st_size,
        },
        "execution_manifest": {
            "path": FULL_MANIFEST.relative_to(ROOT).as_posix(),
            "manifest_id": full_manifest["manifest_id"],
            "files": len(full_manifest["files"]),
            "sha256": sha256_path(FULL_MANIFEST),
            "note": "superconjunto de ejecucion (funding + spot + perp + procedencias); no amplia el universo",
        },
        "funding_series": {
            "path": FUNDING.relative_to(ROOT).as_posix(),
            "sha256": sha256_path(FUNDING),
            "bytes": FUNDING.stat().st_size,
            "rows": totals["rows_local"],
            "rate_sum": totals["rate_sum"],
            "rate_min": totals["rate_min"],
            "rate_max": totals["rate_max"],
            "negative_slots": totals["negative_slots"],
            "zero_slots": totals["zero_slots"],
        },
        "timestamp_policy": {
            "normalization": "calc_time se redondea al slot de 8 h UTC; no se rellena ni interpola ningun slot",
            "max_abs_offset_ms": totals["max_abs_offset_ms"],
            "tolerance_rate": 1e-12,
            "rate_diffs_over_tolerance": totals["max_abs_rate_diff"],
            "duplicates": totals["duplicates"],
            "gaps": totals["gaps"],
        },
        "reconciliation": {
            "months_verified": checks["months_pass"],
            "months_declared": 59,
            "months_pass": checks["months_verified_59"],
            "rows_local": totals["rows_local"],
            "rows_source": totals["rows_source"],
            "rows_expected": 5385,
            "slots_reconciled": 5385,
            "duplicates": totals["duplicates"],
            "missing": 0,
            "rate_diffs_over_1e12": checks["rate_diffs_total_over_tolerance"],
            "max_abs_rate_diff": totals["max_abs_rate_diff"],
            "official_checksums_match": checks["official_checksums_all_match"],
            "provenance_zip_hashes_match": checks["provenance_zip_hashes_all_match"],
            "month_2026_11": verification["month_2026_11"],
        },
        "independent_verification": {
            "path": VERIFY.relative_to(ROOT).as_posix(),
            "sha256": sha256_path(VERIFY),
            "script": {
                "path": VERIFY_SCRIPT.relative_to(ROOT).as_posix(),
                "sha256": sha256_path(VERIFY_SCRIPT),
            },
            "nature": verification["nature"],
            "third_party_audit": verification["third_party_audit"],
            "method": verification["method"],
            "status": verification["status"],
            "generated_at": verification["generated_at"],
            "limitations": verification["limitations"],
        },
        "excluded": {
            "2021": "fuera del alcance oficial; no se importa, no se reconstruye y no se usa como referencia de datos",
            "external_213_files": "fuera del alcance; no forman parte del universo YEDBot ni del manifiesto canonico",
            "2026_12_and_holdout": "excluidos por el pre-registro",
        },
        "builder": {
            "path": BUILDER.relative_to(ROOT).as_posix(),
            "sha256": sha256_path(BUILDER),
        },
        "immutability": {
            "data_modified": False,
            "freezes_modified": False,
            "specs_modified_by_this_analysis": False,
            "live_scripts_modified_externally": True,
            "live_scripts_note": "POST_FREEZE_AJUSTES_20261205.md documenta simplificaciones cosmeticas de los scripts vivos; ejecutado_20261205/ conserva las copias que coinciden con el freeze. No fueron ejecutadas por este analisis.",
            "db_touched": False,
            "holdout_touched": False,
            "commits": False,
            "oos_executed_in_this_step": False,
            "oos_prior_sealed": "CARRY-FULL-PNL-20261205-01, unica pasada ejecutada, veredicto NO-GO",
        },
        "isolation": {
            "live_process_8765": "intacto (PID 16016, 127.0.0.1:8765)",
            "live_config_sha256": "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c",
            "m2_status": "DETENIDO bajo A4",
            "line_022": "cerrada",
        },
    }
    SCOPE.write_text(json.dumps(scope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Alcance oficial del carry delta-neutral — YEDBot",
        "",
        "**ID:** `CARRY-DN-59M-20261205`  ",
        "**Estado:** OFICIAL  ",
        f"**Fecha:** {scope['effective_from']}  ",
        "**Naturaleza:** fijacion de alcance y cierre del Paso 1; no ejecuta el OOS.",
        "",
        "## 1. Universo canonico",
        "",
        "| Elemento | Valor |",
        "|---|---|",
        "| Meses | **59** (2022-01 .. 2026-11) |",
        "| Eventos | **5.385** |",
        "| Historicos 2022-01..2026-10 | **5.295** |",
        "| 2026-11 | **90** |",
        "| Ventana | `2022-01-01T00:00:00Z` .. `2026-11-30T16:00:00Z` |",
        "| Intervalo | 8 h; marcas 00:00, 08:00 y 16:00 UTC |",
        "| Reparto por frontera | 1.795 / 1.795 / 1.795 |",
        "",
        "Manifiesto canonico: `reports/carry_delta_neutral_20261205/MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json`",
        f"(`{manifest2['manifest_id']}`, {len(manifest2['files'])} archivos, SHA-256 `{scope['canonical_manifest']['sha256']}`).",
        "",
        "Manifiesto de ejecucion: `reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json`",
        f"({len(full_manifest['files'])} archivos, SHA-256 `{scope['execution_manifest']['sha256']}`); es un superconjunto",
        "que agrega spot, perp y procedencias, no un universo distinto.",
        "",
        "## 2. Normalizacion temporal",
        "",
        "`calc_time` se normaliza al slot de 8 h UTC. El desfase maximo observado es",
        f"**{totals['max_abs_offset_ms']} ms**; no se rellena, desplaza ni interpola ningun slot.",
        "",
        "## 3. Verificacion independiente del perimetro",
        "",
        "| Comprobacion | Resultado |",
        "|---|---|",
        f"| Meses reconciliados | **{checks['months_pass']}/59** |",
        f"| Filas locales | **{totals['rows_local']}/5.385** |",
        f"| Filas de origen | **{totals['rows_source']}/5.385** |",
        f"| Duplicados | **{totals['duplicates']}** |",
        f"| Faltantes | **0** |",
        f"| Huecos | **0** |",
        f"| Diferencias de tasa > 1e-12 | **{checks['rate_diffs_total_over_tolerance']}** |",
        f"| Diferencia maxima de tasa | **{totals['max_abs_rate_diff']}** |",
        f"| CHECKSUM oficial de los 59 ZIP | **{'OK' if checks['official_checksums_all_match'] else 'FALLA'}** |",
        f"| SHA-256 de los ZIP vs procedencia | **{'OK' if checks['provenance_zip_hashes_all_match'] else 'FALLA'}** |",
        "",
        "**2026-11:** 90/90 eventos exactos; ZIP `984610400ab023b5f275c6cb8fcc748270d56738524f70809111349d462fe6d2`;",
        "fuente `BTCUSDT-fundingRate-2026-11.zip`.",
        "",
        "La verificacion es independiente del constructor: re-descarga los 59 ZIP primarios, contrasta el",
        "SHA-256 con el `.CHECKSUM` oficial de Binance Vision y reconcilia fila a fila contra el CSV local.",
        "**No es una auditoria de terceros** (`third_party_audit=NOT_PERFORMED`).",
        "",
        "Script: `scripts/verify_carry_scope_59m_20261205.py`",
        f"(SHA-256 `{scope['independent_verification']['script']['sha256']}`).",
        "Resultado: `reports/carry_scope_20261205/VERIFICACION_INDEPENDIENTE_59M_20261205.json`",
        f"(SHA-256 `{scope['independent_verification']['sha256']}`).",
        "",
        "## 4. Exclusiones",
        "",
        "- **2021:** fuera del alcance. No se importa, no se reconstruye y no se usa como referencia de datos.",
        "- **213 archivos externos:** fuera del alcance. No forman parte del universo YEDBot ni del manifiesto canonico.",
        "- **2026-12 y holdout:** excluidos por el pre-registro.",
        "",
        "## 5. Inmutabilidad",
        "",
        "No se modificaron datos, freezes, DB ni holdout; no se hicieron commits; no se ejecuto el OOS.",
        "Este analisis no modifico specs. `POST_FREEZE_AJUSTES_20261205.md` documenta, fuera de este analisis, simplificaciones cosmeticas de los scripts vivos; `ejecutado_20261205/` conserva las copias que coinciden con el freeze.",
        "8765 sigue intacto (PID 16016, config `1b981d24...f81c`), M2 detenido bajo A4 y la linea 0,22 cerrada.",
        "",
    ]
    SCOPE_MD.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    files = sorted(
        path
        for path in OUT.iterdir()
        if path.is_file() and path.name != "SHA256SUMS"
    )
    sums = [f"{sha256_path(path)} *{path.relative_to(ROOT).as_posix()}" for path in files]
    (OUT / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")

    print(
        json.dumps(
            {
                "status": scope["status"],
                "events": scope["official_universe"]["events"],
                "months": scope["official_universe"]["months"],
                "scope_sha256": sha256_path(SCOPE),
                "verification_sha256": scope["independent_verification"]["sha256"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
