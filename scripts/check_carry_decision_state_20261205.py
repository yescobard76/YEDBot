#!/usr/bin/env python
"""Verificacion de solo lectura del estado que sostiene el decision record NO-GO.

Comprueba: listener y PID del 8765, hash de la config viva, DB (hash, sin abrir),
HEAD de git, pre-registro en DRAFT_UNSIGNED, hashes del nucleo sellado y que no
se haya ejecutado un OOS nuevo. No llama a la API, no abre SQLite y no escribe
fuera de reports/carry_decision_20261205/STATE_CHECK_20261205.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports" / "carry_decision_20261205"
OUT_PATH = OUT_DIR / "STATE_CHECK_20261205.json"

EXPECTED_PID = 16016
EXPECTED_CONFIG = "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c"
EXPECTED_HEAD = "58beff9"
EXPECTED_DB_LIVE = "4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a"
EXPECTED_DB_DATA = "af5bce151fcace45367afa2351ebed9cf89c2fd0ddf75d3439d0f9d7a2a7fd7d"

CORE = {
    "funding_series": (
        "data/carry/funding_btcusdt_8h_2022_2026.csv",
        "11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3",
    ),
    "spot_series": (
        "reports/carry_full_pnl_20261205/SERIE_SPOT_8H_2022_2026.csv",
        "b03b9a687f13468be8eaea5c57109887f14b98d4cad5f69550c3c696b587c796",
    ),
    "perp_series": (
        "reports/carry_full_pnl_20261205/SERIE_PERP_8H_2022_2026.csv",
        "f68330a3aeda75fb98af2b2fe2e311b5a18f9d75b867978dcbbb1d5347fbb8e7",
    ),
    "basis_series": (
        "reports/carry_full_pnl_20261205/SERIE_BASIS_20261205.csv",
        "cc46f750ae3cba2b8c729a20fd766068074575e23d244779cb50fc01f46c1590",
    ),
    "execution_manifest": (
        "reports/carry_full_pnl_20261205/MANIFEST_CARRY_FULL_PNL_20261205.json",
        "3e9e49695fd98db4474d993417de9ccc98a26078cb4bb48acfd1d6a921490cf8",
    ),
    "freeze": (
        "reports/carry_full_pnl_20261205/FREEZE_CARRY_FULL_PNL_20261205.json",
        "c0b29ddf6bc7cda6926bfb9c163427a67c3e282c81f0d9c465db385c8d4824db",
    ),
    "oos_results": (
        "reports/carry_full_pnl_20261205/RESULTADOS_CARRY_FULL_PNL_20261205.json",
        "f5a8ba5924b4821063c17cc0edf051a9325d47235bab8f55023225421a2abc76",
    ),
    "economic": (
        "reports/carry_step2_20261205/STEP2_ECONOMIC_VALIDITY_20261205.json",
        "5d16db78a05400c8ed9e3dc788b0b9f45b651cee64e4ca59a6aaacdf2d8f3b78",
    ),
    "redteam": (
        "reports/carry_step2_20261205/REDTEAM_CAUSAL_20261205.json",
        "9401f5ed8827315207433df99af18fa4bea90b2bd3f1b3ce290efadbb44af357",
    ),
    "signed_prereg_json": (
        "reports/carry_full_pnl_20261205/PRE_REGISTRO_CARRY_FULL_PNL_20261205.json",
        "46d46db8ebb322c42e56d538b2617af2692c8967de7908cb2709493ba44cc8a7",
    ),
    "signed_prereg_md": (
        "reports/carry_full_pnl_20261205/PRE_REGISTRO_CARRY_FULL_PNL_20261205.md",
        "8be4a9a0df4c958f683922ea39f78f3d9f6234c99aeede9cadf952c9358ee3d7",
    ),
}

SEALED_SIDECAR = ROOT / "reports/carry_full_pnl_20261205/SHA256SUMS"

DOCS = {
    "decision_record": "docs/DECISION_RECORD_CARRY_DN_NO_GO_2026-12-05.md",
    "followups": "docs/FOLLOWUPS_CARRY_DN_POST_NOGO_2026-12-05.md",
    "decision_index": "reports/carry_decision_20261205/DECISION_AND_FOLLOWUPS_20261205.json",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list[str]) -> str:
    return subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True, errors="ignore", check=False
    ).stdout


def listener() -> dict:
    out = run(["netstat", "-ano"])
    hits = []
    for line in out.splitlines():
        if ":8765" not in line:
            continue
        parts = line.split()
        if len(parts) >= 5 and parts[-1].isdigit():
            hits.append(
                {
                    "proto": parts[0],
                    "local": parts[1],
                    "remote": parts[2],
                    "state": parts[3],
                    "pid": int(parts[4]),
                }
            )
    listening = [h for h in hits if h["state"].upper() == "LISTENING"]
    return {
        "listening": listening,
        "connections": len(hits),
        "pid": listening[0]["pid"] if listening else None,
        "address": listening[0]["local"] if listening else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica el estado del decision record")
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="(por defecto) no regenera STATE_CHECK_20261205.json",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="regenera STATE_CHECK_20261205.json (opt-in)",
    )
    args = parser.parse_args()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: dict[str, bool] = {}
    warnings: list[str] = []
    detail: dict = {}

    net = listener()
    detail["listener"] = net
    checks["listener_on_loopback"] = bool(net["listening"]) and net["address"] == "127.0.0.1:8765"
    checks["pid_is_16016"] = net["pid"] == EXPECTED_PID

    config = ROOT / "profiles/live_8765/config.json"
    config_hash = sha256(config)
    detail["config"] = {"path": "profiles/live_8765/config.json", "sha256": config_hash, "matches": config_hash == EXPECTED_CONFIG}
    checks["config_unchanged"] = config_hash == EXPECTED_CONFIG

    db = {}
    for key, rel, expected in (
        ("live", "profiles/live_8765/yedbot.db", EXPECTED_DB_LIVE),
        ("data", "data/yedbot.db", EXPECTED_DB_DATA),
    ):
        p = ROOT / rel
        h = sha256(p)
        db[key] = {
            "path": rel,
            "sha256": h,
            "expected": expected,
            "matches": h == expected,
            "mtime_utc": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        if h != expected:
            warnings.append(f"{rel} cambio de hash: el proceso vivo puede escribir; no es insumo del carry")
    detail["db"] = db

    head = run(["git", "rev-parse", "--short", "HEAD"]).strip()
    detail["git"] = {
        "head": head,
        "expected": EXPECTED_HEAD,
        "dirty_paths": len([p for p in run(["git", "status", "--porcelain"]).splitlines() if p.strip()]),
    }
    checks["head_unchanged"] = head == EXPECTED_HEAD

    prereg_path = ROOT / "reports/carry_step2_20261205/PRE_REGISTRO_CARRY_EXECUTION_V1_DRAFT.json"
    prereg = json.loads(prereg_path.read_text(encoding="utf-8"))
    detail["prereg"] = {
        "status": prereg["status"],
        "execution_authorized": prereg["execution_authorized"],
        "oos_authorized_now": prereg["oos_authorized_now"],
    }
    checks["prereg_draft_unsigned"] = prereg["status"] == "DRAFT_UNSIGNED"
    checks["execution_not_authorized"] = prereg["execution_authorized"] is False
    checks["oos_not_authorized"] = prereg["oos_authorized_now"] is False

    core = {}
    for key, (rel, expected) in CORE.items():
        p = ROOT / rel
        actual = sha256(p)
        core[key] = {"path": rel, "sha256": actual, "matches": actual == expected}
    detail["core"] = core
    checks["sealed_core_unchanged"] = all(v["matches"] for v in core.values())
    checks["no_new_oos_executed"] = core["oos_results"]["matches"]

    docs = {}
    for key, rel in DOCS.items():
        p = ROOT / rel
        docs[key] = {"path": rel, "exists": p.exists(), "sha256": sha256(p) if p.exists() else None}
    detail["docs"] = docs
    checks["decision_record_present"] = docs["decision_record"]["exists"]
    checks["followups_present"] = docs["followups"]["exists"]
    checks["decision_index_present"] = docs["decision_index"]["exists"]

    step2_files = sorted(p.name for p in (ROOT / "reports/carry_step2_20261205").iterdir() if p.is_file())
    detail["step2_dir"] = {"files": step2_files, "count": len(step2_files)}
    if len(step2_files) != 10:
        warnings.append(f"reports/carry_step2_20261205 tiene {len(step2_files)} archivos (esperados 10)")

    # Sello del directorio congelado: se verifica entrada a entrada, sin escribir.
    sidecar = {"path": "reports/carry_full_pnl_20261205/SHA256SUMS", "entries": 0, "ok": 0,
               "failed": [], "sha256": None}
    if SEALED_SIDECAR.exists():
        sidecar["sha256"] = sha256(SEALED_SIDECAR)
        for line in SEALED_SIDECAR.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            expected, rel = parts[0], parts[1].lstrip("*")
            target = ROOT / rel
            sidecar["entries"] += 1
            if target.exists() and sha256(target) == expected:
                sidecar["ok"] += 1
            else:
                sidecar["failed"].append(rel)
        if sidecar["failed"]:
            warnings.append(f"sello congelado: {len(sidecar['failed'])} entradas no verifican (R3); el nucleo sigue OK")
        if sidecar["entries"] != 22:
            warnings.append(f"sello congelado con {sidecar['entries']} entradas (observadas 22)")
    else:
        warnings.append("no existe el sidecar del directorio congelado")
    detail["sealed_sidecar"] = sidecar

    failed = [k for k, v in checks.items() if not v]
    status = "PASS" if not failed and not warnings else ("PASS_WITH_WARNING" if not failed else "FAIL")

    payload = {
        "schema": "carry-decision-state-check-20261205-1",
        "generated_at": now,
        "read_only": True,
        "api_called": False,
        "db_opened": False,
        "oos_executed": False,
        "status": status,
        "checks": checks,
        "warnings": warnings,
        "detail": detail,
    }
    if not args.write:
        print("json: no escrito (por defecto; usa --write)")
    else:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"json: {OUT_PATH.relative_to(ROOT)}")

    print(f"estado: {status}")
    for k, v in checks.items():
        print(f"  {'OK  ' if v else 'FAIL'} {k}")
    for w in warnings:
        print(f"  WARN {w}")
    return 0 if status != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
