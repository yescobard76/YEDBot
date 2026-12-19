"""Genera el manifiesto de carry delta-neutral a partir de los archivos reales."""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "carry_delta_neutral_20261205"
FUNDING = ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv"
PROVENANCE = REPORT_DIR / "FUNDING_SOURCES_20261205.json"
OUT = REPORT_DIR / "MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json"
SLOT_MS = 28_800_000


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def main() -> int:
    rows = list(csv.DictReader(FUNDING.open(encoding="utf-8", newline="")))
    rates = [float(row["funding_rate"]) for row in rows]
    first = int(rows[0]["funding_time_ms"])
    last = int(rows[-1]["funding_time_ms"])
    expected = (last - first) // SLOT_MS + 1
    if len(rows) != expected:
        raise SystemExit(f"slots {len(rows)} != esperados {expected}")
    prov = json.loads(PROVENANCE.read_text(encoding="utf-8"))

    manifest = {
        "schema_version": "carry-dn-manifest-1",
        "manifest_id": "CARRY-DN-20261205-01",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "instrument": {
            "symbol": "BTCUSDT",
            "venue": "Binance USDⓈ-M Futures",
            "spot_leg": "BTCUSDT spot (long)",
            "perp_leg": "BTCUSDT perpetual (short)",
            "funding_interval_hours": 8,
        },
        "window": {
            "start": iso(first),
            "end": iso(last),
            "expected_slots": expected,
        },
        "files": [
            {
                "role": "funding_series",
                "path": str(FUNDING.relative_to(ROOT)),
                "sha256": sha256(FUNDING),
                "bytes": FUNDING.stat().st_size,
                "rows": len(rows),
            },
            {
                "role": "funding_provenance",
                "path": str(PROVENANCE.relative_to(ROOT)),
                "sha256": sha256(PROVENANCE),
                "bytes": PROVENANCE.stat().st_size,
            },
        ],
        "funding_stats": {
            "rows": len(rows),
            "first": iso(first),
            "last": iso(last),
            "rate_min": min(rates),
            "rate_max": max(rates),
            "negative_slots": sum(1 for rate in rates if rate < 0),
            "zero_slots": sum(1 for rate in rates if rate == 0),
            "max_abs_offset_ms": prov["totals"]["max_abs_offset_ms"],
            "duplicates_removed": prov["totals"]["duplicates_removed"],
            "imputation_applied": prov["imputation"]["applied"],
        },
        "gap_probe": {
            "start": "2026-10-31T16:00:00Z",
            "end": "2026-11-24T00:00:00Z",
            "expected_slots": 71,
        },
        "costs": {
            "notional_usd": 25_000.0,
            "round_trip_bps": 30,
            "stress_multiplier": 2,
            "components_bps": {
                "spot_taker_entry": 5,
                "perp_taker_entry": 5,
                "spot_taker_exit": 5,
                "perp_taker_exit": 5,
                "slippage_per_leg": 2,
                "legs": 4,
            },
            "note": "28 bps teóricos; se aplican 30 bps redondeados. Coste único de entrada+salida, sin rebalanceo.",
        },
        "strategy": {
            "type": "delta_neutral_carry",
            "spot_leg": "long",
            "perp_leg": "short",
            "notional_usd": 25_000.0,
            "holding": "ventana completa, una entrada y una salida",
            "rebalance": "ninguno",
            "funding_capture": "el corto recibe funding positivo y paga el negativo",
            "pnl_scope": "pata de funding; no incluye basis, margen ni liquidación",
        },
        "criteria": {
            "C1": {
                "name": "manifest_integrity",
                "rule": "Manifiesto válido; cada archivo existe y su SHA-256 coincide.",
            },
            "C2": {
                "name": "coverage",
                "rule": f"{expected}/{expected} slots de 8 h; primera y última marca exactas.",
            },
            "C3": {
                "name": "spacing",
                "rule": "Diferencia entre marcas = 28.800.000 ms; sin duplicados.",
            },
            "C4": {
                "name": "rate_sanity",
                "rule": "rate finito y |rate| <= 0,02 por 8 h; intervalo 8 h.",
            },
            "C5": {
                "name": "net_positive",
                "rule": "notional * (suma_rate - 0,0030) > 0.",
            },
            "C6": {
                "name": "drawdown",
                "rule": "Drawdown máximo de la curva neta <= 3,00 % del notional.",
            },
            "C7": {
                "name": "yearly_stability",
                "rule": "Al menos 3 de 5 años calendario con funding bruto > 0.",
            },
            "C8": {
                "name": "cost_stress",
                "rule": "Neto > 0 con coste 2x (0,0060).",
            },
        },
        "oos": {
            "start": "2022-01-01",
            "end": "2026-11-30",
            "single_pass": True,
            "no_tuning": True,
        },
        "limitations": [
            "Solo se modela la pata de funding; no hay precios spot/perp ni P&L de basis.",
            "No se modelan margen, colateral, liquidación ni riesgo de contraparte.",
            "Una única entrada y salida; sin rebalanceo ni reinversión.",
            "El resultado es carry de funding neto de costes, no el retorno total de la estrategia.",
        ],
        "isolation": {
            "live_process_8765": "intacto (PID 16016)",
            "live_config_sha256": "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c",
            "m2_status": "DETENIDO bajo A4",
            "line_022": "cerrada (15m y 1h)",
        },
    }
    with OUT.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"OK {OUT.relative_to(ROOT)}")
    print(f"funding sha256 {manifest['files'][0]['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
