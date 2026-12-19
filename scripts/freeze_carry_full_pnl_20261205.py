#!/usr/bin/env python3
"""Freeze pre-ejecucion del pre-registro full-P&L.

Se ejecuta SOLO despues de v1 y v2 en exit 0. No ejecuta el OOS.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_full_pnl_20261205"
MANIFEST = OUT / "MANIFEST_CARRY_FULL_PNL_20261205.json"
FREEZE = OUT / "FREEZE_CARRY_FULL_PNL_20261205.json"
PREREG_MD = OUT / "PRE_REGISTRO_CARRY_FULL_PNL_20261205.md"
PREREG_JSON = OUT / "PRE_REGISTRO_CARRY_FULL_PNL_20261205.json"
FIRMA = OUT / "FIRMA_CARRY_FULL_PNL_20261205.json"
V1 = ROOT / "tools" / "btc_data_quality_gate.py"
V2 = ROOT / "tools" / "btc_full_pnl_quality_gate.py"
BUILDER = ROOT / "scripts" / "build_carry_full_pnl_20261205.py"
V1_SIGNED = "cbd1286cdb25ba056cf999718d3166d4a4886a234624901e38e33b2b4644c99a"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def item(path: Path, **extra) -> dict:
    return {
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "sha256": sha256(path),
        "bytes": path.stat().st_size,
        **extra,
    }


def main() -> int:
    if FREEZE.exists():
        print(f"ABORT: el freeze ya existe: {FREEZE}")
        return 2
    if (OUT / "RESULTADOS_CARRY_FULL_PNL_20261205.json").exists():
        print("ABORT: hay resultados; el freeze debe preceder al OOS")
        return 2
    v1_exit = int((OUT / "GATE_V1.exit").read_text(encoding="utf-8").strip())
    v2_exit = int((OUT / "GATE_V2.exit").read_text(encoding="utf-8").strip())
    if v1_exit != 0 or v2_exit != 0:
        print(f"ABORT: gates no verdes v1={v1_exit} v2={v2_exit}")
        return 2
    if sha256(V1) != V1_SIGNED:
        print("ABORT: el gate v1 no es byte-identico al firmado")
        return 2

    payload = {
        "freeze_id": "CARRY-FULL-PNL-20261205-01-FREEZE",
        "frozen_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prereg": {
            "md": item(PREREG_MD),
            "json": item(PREREG_JSON),
            "firma": item(FIRMA),
            "revision": 4,
            "amendment": "AMEND-01",
            "status": "SIGNED_AWAITING_DATA",
        },
        "manifest": item(MANIFEST),
        "inputs": {
            "spot_series": item(OUT / "SERIE_SPOT_8H_2022_2026.csv", rows=5385),
            "perp_series": item(OUT / "SERIE_PERP_8H_2022_2026.csv", rows=5385),
            "klines_provenance": item(OUT / "KLINES_SOURCES_20261205.json"),
            "funding_series": item(
                ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv", rows=5385
            ),
            "funding_provenance": item(
                ROOT / "reports" / "carry_delta_neutral_20261205" / "FUNDING_SOURCES_20261205.json"
            ),
        },
        "gates": {
            "v1": {
                "tool": item(V1),
                "log": item(OUT / "GATE_V1.log"),
                "exit_code": v1_exit,
                "result": "PASS",
                "checks": "C1-C4 sobre el manifiesto completo",
            },
            "v2": {
                "tool": item(V2),
                "log": item(OUT / "GATE_V2.log"),
                "exit_code": v2_exit,
                "result": "PASS",
                "checks": "D2-D7 klines/alignment/basis/provenance",
            },
        },
        "build": {"builder": item(BUILDER)},
        "oos": {
            "authorized": True,
            "condition_met": "v1 y v2 en exit 0 sobre el manifiesto completo",
            "single_pass": True,
            "executed": False,
            "runner": "scripts/run_carry_full_pnl_20261205.py",
        },
        "isolation": {
            "live_process_8765": "intacto; no se toca",
            "live_config_sha256": "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c",
            "db": "no se abre",
            "holdout": "intacto",
            "m2": "detenido bajo A4",
            "line_022": "cerrada",
        },
    }
    FREEZE.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("freeze_id", "frozen_at")}, ensure_ascii=False))
    print(f"OUT {FREEZE.relative_to(ROOT)} sha256={sha256(FREEZE)} bytes={FREEZE.stat().st_size}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
