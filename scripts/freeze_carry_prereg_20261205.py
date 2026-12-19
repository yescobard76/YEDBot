"""Congela el pre-registro del OOS de carry delta-neutral después del PASS."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "carry_delta_neutral_20261205"
MANIFEST = REPORT / "MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json"
GATE = ROOT / "tools" / "btc_data_quality_gate.py"
PREREG = REPORT / "PRE_REGISTRO_CARRY_DELTA_NEUTRAL_20261205.json"
PREREG_MD = REPORT / "PRE_REGISTRO_CARRY_DELTA_NEUTRAL_20261205.md"
SIDECAR = REPORT / "PRE_REGISTRO_CARRY_DELTA_NEUTRAL_20261205.sha256"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    gate = subprocess.run(
        [sys.executable, str(GATE), "--manifest", str(MANIFEST)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if gate.returncode != 0:
        print(gate.stdout)
        print(gate.stderr)
        print("ABORT: el gate no devolvió PASS; no se congela el pre-registro.")
        return 1

    funding = next(f for f in manifest["files"] if f["role"] == "funding_series")
    prereg = {
        "prereg_id": "CARRY-DN-OOS-20261205-01",
        "status": "FROZEN",
        "frozen_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "manifest_path": str(MANIFEST.relative_to(ROOT)),
        "manifest_sha256": sha256(MANIFEST),
        "funding_path": funding["path"],
        "funding_sha256": funding["sha256"],
        "window": manifest["window"],
        "strategy": manifest["strategy"],
        "costs": manifest["costs"],
        "criteria": manifest["criteria"],
        "execution": {
            "single_pass": True,
            "full_window": True,
            "stop_on_first_failure": True,
            "no_tuning": True,
            "no_rerun_after_failure": True,
        },
        "gate": {
            "command": "python tools/btc_data_quality_gate.py --manifest "
            + str(MANIFEST.relative_to(ROOT)),
            "exit_code": gate.returncode,
            "result": "PASS",
            "output": gate.stdout.strip().splitlines(),
        },
        "limitations": manifest["limitations"],
        "isolation": manifest["isolation"],
    }
    PREREG.write_text(
        json.dumps(prereg, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    digest = sha256(PREREG)
    SIDECAR.write_text(
        f"{digest} *{PREREG.relative_to(ROOT)}\n", encoding="utf-8", newline="\n"
    )

    lines = [
        "# Pre-registro de ejecución — carry delta-neutral",
        "",
        f"**ID:** `{prereg['prereg_id']}`  ",
        "**Estado:** CONGELADO  ",
        f"**Congelado:** {prereg['frozen_at']}  ",
        f"**SHA-256:** `{digest}`",
        "",
        "## 1. Gate de datos",
        "",
        "El pre-registro se congeló **después** de que el gate devolviera PASS. "
        "No se calcularon métricas económicas antes de este punto.",
        "",
        "```",
        gate.stdout.strip(),
        "```",
        "",
        "## 2. Entradas",
        "",
        f"- Manifiesto: `{prereg['manifest_path']}`",
        f"  - SHA-256: `{prereg['manifest_sha256']}`",
        f"- Funding: `{prereg['funding_path']}`",
        f"  - SHA-256: `{prereg['funding_sha256']}`",
        f"- Ventana: `{manifest['window']['start']}` .. `{manifest['window']['end']}` "
        f"({manifest['window']['expected_slots']} slots de 8 h)",
        "",
        "## 3. Estrategia congelada",
        "",
        "- Long spot BTCUSDT + short perp BTCUSDT, notional 25.000 USD por pata.",
        "- Una entrada y una salida; sin rebalanceo.",
        "- El corto recibe funding positivo y paga el negativo.",
        "- Solo se evalúa la pata de funding; no hay basis, margen ni liquidación.",
        "",
        "## 4. Costes",
        "",
        f"- Round-trip: **{manifest['costs']['round_trip_bps']} bps** "
        f"({manifest['costs']['components_bps']}).",
        f"- Estrés: **{manifest['costs']['stress_multiplier']}x** "
        f"({manifest['costs']['round_trip_bps'] * manifest['costs']['stress_multiplier']} bps).",
        "- Coste único al entrar; no hay coste por periodo.",
        "",
        "## 5. Criterios C1–C8",
        "",
        "| ID | Nombre | Regla |",
        "|---|---|---|",
    ]
    for cid, item in manifest["criteria"].items():
        lines.append(f"| {cid} | `{item['name']}` | {item['rule']} |")
    lines += [
        "",
        "## 6. Orden de ejecución",
        "",
        "Pasada única sobre 2022-01 a 2026-11. C1–C4 los revalida el gate; "
        "C5–C8 se evalúan en orden. La primera falla detiene la corrida, "
        "marca el resto como no evaluado y produce NO-GO. Sin re-ejecución ni "
        "ajuste de umbrales.",
        "",
        "## 7. Limitaciones",
        "",
    ]
    lines += [f"- {item}" for item in manifest["limitations"]]
    lines += [
        "",
        "## 8. Aislamiento",
        "",
        f"- 8765: {manifest['isolation']['live_process_8765']}.",
        f"- M2: {manifest['isolation']['m2_status']}.",
        f"- Línea 0,22: {manifest['isolation']['line_022']}.",
        "",
    ]
    PREREG_MD.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    print(f"FROZEN {PREREG.relative_to(ROOT)}")
    print(f"prereg sha256 {digest}")
    print(f"manifest sha256 {prereg['manifest_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
