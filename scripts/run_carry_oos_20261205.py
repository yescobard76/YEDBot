"""OOS único de carry delta-neutral (pata de funding) contra C1–C8."""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "carry_delta_neutral_20261205"
MANIFEST = REPORT / "MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json"
PREREG = REPORT / "PRE_REGISTRO_CARRY_DELTA_NEUTRAL_20261205.json"
SIDECAR = REPORT / "PRE_REGISTRO_CARRY_DELTA_NEUTRAL_20261205.sha256"
GATE = ROOT / "tools" / "btc_data_quality_gate.py"
OUT_JSON = REPORT / "RUN_CARRY_OOS_20261205.json"
OUT_MD = REPORT / "RUN_CARRY_OOS_20261205.md"
NOTIONAL = 25_000.0
COST_1X = 0.0030
COST_2X = 0.0060
DD_LIMIT = 0.03


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(message: str) -> int:
    print(f"ABORT: {message}")
    payload = {
        "run_id": "CARRY-DN-OOS-20261205-01",
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "decision": "ABORTED",
        "reason": message,
    }
    OUT_JSON.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return 1


def main() -> int:
    if not PREREG.exists() or not SIDECAR.exists():
        return fail("falta el pre-registro congelado o su sello")
    expected_prereg = SIDECAR.read_text(encoding="utf-8").split()[0]
    actual_prereg = sha256(PREREG)
    if actual_prereg != expected_prereg:
        return fail("el pre-registro cambió después de congelarse")
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    if prereg.get("status") != "FROZEN":
        return fail("el pre-registro no está congelado")
    if prereg["manifest_sha256"] != sha256(MANIFEST):
        return fail("el manifiesto no coincide con el congelado")

    gate = subprocess.run(
        [sys.executable, str(GATE), "--manifest", str(MANIFEST)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if gate.returncode != 0:
        return fail("el Data-Quality Gate no devolvió PASS")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    funding = next(f for f in manifest["files"] if f["role"] == "funding_series")
    if funding["sha256"] != prereg["funding_sha256"]:
        return fail("el funding no coincide con el congelado")

    with (ROOT / funding["path"]).open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    rates = [float(row["funding_rate"]) for row in rows]
    if len(rows) != manifest["window"]["expected_slots"]:
        return fail("el número de slots no coincide con el manifiesto")

    rate_sum = sum(rates)
    gross = NOTIONAL * rate_sum
    cost_1x = NOTIONAL * COST_1X
    cost_2x = NOTIONAL * COST_2X
    net_1x = gross - cost_1x
    net_2x = gross - cost_2x

    cumulative = -cost_1x
    peak = 0.0
    max_dd = cost_1x
    for rate in rates:
        cumulative += NOTIONAL * rate
        peak = max(peak, cumulative)
        max_dd = max(max_dd, peak - cumulative)
    dd_pct = max_dd / NOTIONAL

    yearly: dict[str, dict] = defaultdict(lambda: {"slots": 0, "gross_usd": 0.0})
    for row, rate in zip(rows, rates):
        year = row["funding_time_utc"][:4]
        yearly[year]["slots"] += 1
        yearly[year]["gross_usd"] += NOTIONAL * rate
    years = []
    for year in sorted(yearly):
        item = yearly[year]
        net = item["gross_usd"] - (cost_1x if year == rows[0]["funding_time_utc"][:4] else 0.0)
        years.append(
            {
                "year": year,
                "slots": item["slots"],
                "gross_usd": round(item["gross_usd"], 2),
                "net_usd": round(net, 2),
            }
        )
    positive_years = sum(1 for item in years if item["gross_usd"] > 0)

    first = int(rows[0]["funding_time_ms"])
    last = int(rows[-1]["funding_time_ms"])
    span_years = (last - first) / (365.25 * 24 * 3600 * 1000)
    annualized_pct = (net_1x / NOTIONAL) / span_years * 100

    gate_checks = [line for line in gate.stdout.splitlines() if line.startswith("PASS")]
    results = [
        {
            "id": "C1",
            "name": "manifest_integrity",
            "status": "PASS",
            "detail": "gate: manifiesto y SHA-256 OK",
        },
        {
            "id": "C2",
            "name": "coverage",
            "status": "PASS",
            "detail": f"gate: {len(rows)}/{manifest['window']['expected_slots']} slots",
        },
        {
            "id": "C3",
            "name": "spacing",
            "status": "PASS",
            "detail": "gate: 8 h exactas, sin duplicados",
        },
        {
            "id": "C4",
            "name": "rate_sanity",
            "status": "PASS",
            "detail": f"gate: |rate| máximo {max(abs(r) for r in rates):.10f}",
        },
        {
            "id": "C5",
            "name": "net_positive",
            "status": "PASS" if net_1x > 0 else "FAIL",
            "detail": f"neto 1x {net_1x:,.2f} USD ({net_1x / NOTIONAL * 100:.2f} % del notional)",
        },
        {
            "id": "C6",
            "name": "drawdown",
            "status": "PASS" if dd_pct <= DD_LIMIT else "FAIL",
            "detail": f"DD máximo {max_dd:,.2f} USD ({dd_pct * 100:.2f} %); límite {DD_LIMIT * 100:.2f} %",
        },
        {
            "id": "C7",
            "name": "yearly_stability",
            "status": "PASS" if positive_years >= 3 else "FAIL",
            "detail": f"{positive_years}/5 años con funding bruto > 0; mínimo 3",
        },
        {
            "id": "C8",
            "name": "cost_stress",
            "status": "PASS" if net_2x > 0 else "FAIL",
            "detail": f"neto 2x {net_2x:,.2f} USD ({net_2x / NOTIONAL * 100:.2f} %)",
        },
    ]

    decision = "GO"
    stopped_at = None
    for index, item in enumerate(results):
        if item["status"] == "FAIL":
            decision = "NO-GO"
            stopped_at = item["id"]
            for later in results[index + 1 :]:
                later["status"] = "NOT_EVALUATED"
            break

    payload = {
        "run_id": "CARRY-DN-OOS-20261205-01",
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prereg_id": prereg["prereg_id"],
        "prereg_sha256": actual_prereg,
        "manifest_sha256": prereg["manifest_sha256"],
        "funding_sha256": funding["sha256"],
        "window": manifest["window"],
        "notional_usd": NOTIONAL,
        "metrics": {
            "slots": len(rows),
            "rate_sum": rate_sum,
            "rate_min": min(rates),
            "rate_max": max(rates),
            "negative_slots": sum(1 for rate in rates if rate < 0),
            "gross_usd": round(gross, 2),
            "gross_pct": round(gross / NOTIONAL * 100, 4),
            "cost_1x_usd": round(cost_1x, 2),
            "cost_2x_usd": round(cost_2x, 2),
            "net_1x_usd": round(net_1x, 2),
            "net_1x_pct": round(net_1x / NOTIONAL * 100, 4),
            "net_2x_usd": round(net_2x, 2),
            "max_drawdown_usd": round(max_dd, 2),
            "max_drawdown_pct": round(dd_pct * 100, 4),
            "span_years": round(span_years, 4),
            "annualized_net_1x_pct": round(annualized_pct, 4),
            "positive_years": positive_years,
            "yearly": years,
        },
        "gates": results,
        "decision": decision,
        "stopped_at": stopped_at,
        "gate_exit_code": gate.returncode,
        "gate_checks": gate_checks,
        "limitations": manifest["limitations"],
    }
    OUT_JSON.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    lines = [
        "# OOS de carry delta-neutral — resultado",
        "",
        f"**Run:** `{payload['run_id']}`  ",
        f"**Timestamp:** {payload['timestamp_utc']}  ",
        f"**Pre-registro:** `{payload['prereg_id']}` (`{actual_prereg[:16]}…`)  ",
        f"**Decisión:** **{decision}**"
        + (f" — detenido en `{stopped_at}`" if stopped_at else ""),
        "",
        "## 1. Entradas verificadas",
        "",
        f"- Manifiesto SHA-256: `{payload['manifest_sha256']}`",
        f"- Funding SHA-256: `{payload['funding_sha256']}`",
        f"- Ventana: {manifest['window']['start']} .. {manifest['window']['end']} "
        f"({manifest['window']['expected_slots']} slots)",
        f"- Gate: exit {gate.returncode} (PASS)",
        "",
        "## 2. Métricas reales",
        "",
        "| Métrica | Valor |",
        "|---|---:|",
        f"| Slots | {len(rows)} |",
        f"| Suma de rates | {rate_sum:.10f} |",
        f"| Funding bruto | {gross:,.2f} USD ({gross / NOTIONAL * 100:.2f} %) |",
        f"| Coste 1x | {cost_1x:,.2f} USD |",
        f"| Neto 1x | {net_1x:,.2f} USD ({net_1x / NOTIONAL * 100:.2f} %) |",
        f"| Neto 2x | {net_2x:,.2f} USD ({net_2x / NOTIONAL * 100:.2f} %) |",
        f"| Drawdown máximo | {max_dd:,.2f} USD ({dd_pct * 100:.2f} %) |",
        f"| Anualizado 1x | {annualized_pct:.2f} % |",
        f"| Años con funding > 0 | {positive_years}/5 |",
        f"| Slots negativos | {sum(1 for r in rates if r < 0)} |",
        "",
        "## 3. Gates",
        "",
        "| ID | Nombre | Estado | Detalle |",
        "|---|---|---|---|",
    ]
    for item in results:
        lines.append(
            f"| {item['id']} | `{item['name']}` | **{item['status']}** | {item['detail']} |"
        )
    lines += [
        "",
        "## 4. Desglose anual (funding bruto)",
        "",
        "| Año | Slots | Bruto USD | Neto USD |",
        "|---|---:|---:|---:|",
    ]
    for item in years:
        lines.append(
            f"| {item['year']} | {item['slots']} | {item['gross_usd']:,.2f} | {item['net_usd']:,.2f} |"
        )
    lines += [
        "",
        "## 5. Limitaciones",
        "",
    ]
    lines += [f"- {item}" for item in manifest["limitations"]]
    lines += [
        "",
        "## 6. Aislamiento",
        "",
        f"- 8765: {manifest['isolation']['live_process_8765']}.",
        f"- M2: {manifest['isolation']['m2_status']}.",
        f"- Línea 0,22: {manifest['isolation']['line_022']}.",
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    print(f"DECISION {decision}" + (f" stopped_at={stopped_at}" if stopped_at else ""))
    for item in results:
        print(f"{item['status']:>13} {item['id']} {item['name']} — {item['detail']}")
    print(f"net_1x={net_1x:.2f} USD dd={dd_pct*100:.2f}% years_pos={positive_years}/5")
    print(f"OUT {OUT_JSON.relative_to(ROOT)}")
    return 0 if decision == "GO" else 2


if __name__ == "__main__":
    raise SystemExit(main())
