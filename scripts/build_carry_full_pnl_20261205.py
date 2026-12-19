#!/usr/bin/env python3
"""Paso 2 de §7: descarga de los 59 meses, series canonicas, procedencia y manifiesto.

Solo Binance Vision. Mensual primario; si un mes mensual no existe (404), se
ensambla ese mes con TODOS sus diarios 8 h. Sin imputacion, sin otras fuentes.

No toca 8765, la config viva, la DB ni el holdout. No ejecuta el OOS.
"""

from __future__ import annotations

import calendar
import csv
import hashlib
import io
import json
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_full_pnl_20261205"
FUNDING = ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv"
FUNDING_PROV = ROOT / "reports" / "carry_delta_neutral_20261205" / "FUNDING_SOURCES_20261205.json"
FUNDING_MANIFEST = ROOT / "reports" / "carry_delta_neutral_20261205" / "MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json"

START = "2022-01-01T00:00:00Z"
END = "2026-11-30T16:00:00Z"
SLOT_MS = 28_800_000
EXPECTED = 5385
MONTHS = [(y, m) for y in range(2022, 2027) for m in range(1, 13)][:59]

SPOT = "https://data.binance.vision/data/spot/{kind}/klines/BTCUSDT/8h/BTCUSDT-8h-{tag}.zip"
PERP = "https://data.binance.vision/data/futures/um/{kind}/klines/BTCUSDT/8h/BTCUSDT-8h-{tag}.zip"
HEADER = "open_time_utc,open_time_ms,open,high,low,close,volume,close_time_ms,source_role,source_file"


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(url: str, cache: Path, prefix: str) -> bytes | None:
    """Descarga con curl. 404 -> None.

    El cache se indexa por mercado + nombre: los ZIP mensuales spot y perp
    comparten nombre y no deben reutilizarse entre si.
    """
    name = url.rsplit("/", 1)[1]
    path = cache / f"{prefix}_{name}"
    if path.exists() and path.stat().st_size > 0:
        return path.read_bytes()
    last = ""
    for attempt in range(3):
        proc = subprocess.run(
            ["curl", "-sS", "--max-time", "40", "-o", str(path), "-w", "%{http_code}", url],
            capture_output=True,
            text=True,
        )
        code = (proc.stdout or "").strip()
        if proc.returncode == 0 and code == "200" and path.exists():
            return path.read_bytes()
        if code == "404":
            path.unlink(missing_ok=True)
            return None
        last = f"curl rc={proc.returncode} http={code} err={proc.stderr.strip()[:160]}"
        path.unlink(missing_ok=True)
        if attempt < 2:
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"fallo de descarga {url}: {last}")


def parse_zip(data: bytes, source_file: str) -> list[dict]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        if len(names) != 1:
            raise ValueError(f"{source_file}: {len(names)} CSV dentro del ZIP")
        raw = archive.read(names[0]).decode("utf-8-sig")
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    if lines and lines[0].split(",")[0].strip() == "open_time":
        lines = lines[1:]
    rows: list[dict] = []
    for index, line in enumerate(lines, start=1):
        cols = [c.strip() for c in line.split(",")]
        if len(cols) != 12:
            raise ValueError(f"{source_file} linea {index}: {len(cols)} columnas")
        open_ms = int(cols[0])
        close_ms = int(cols[6])
        if open_ms >= 10**14:
            open_ms //= 1000
        if close_ms >= 10**14:
            close_ms //= 1000
        o, h, l, c, v = (float(cols[i]) for i in (1, 2, 3, 4, 5))
        if not (o > 0 and h > 0 and l > 0 and c > 0):
            raise ValueError(f"{source_file} linea {index}: precio no positivo")
        if h < max(o, c) or l > min(o, c):
            raise ValueError(f"{source_file} linea {index}: OHLC incoherente")
        if v < 0:
            raise ValueError(f"{source_file} linea {index}: volumen negativo")
        if not (open_ms < close_ms < open_ms + SLOT_MS):
            raise ValueError(f"{source_file} linea {index}: close_time fuera de la vela")
        rows.append(
            {
                "ms": open_ms,
                "iso": iso(open_ms),
                "open": cols[1],
                "high": cols[2],
                "low": cols[3],
                "close": cols[4],
                "volume": cols[5],
                "close_ms": close_ms,
                "source_file": source_file,
            }
        )
    return rows


def month_rows(market: str, year: int, month: int, cache: Path) -> tuple[list[dict], dict]:
    pattern = SPOT if market == "spot" else PERP
    tag = f"{year:04d}-{month:02d}"
    url = pattern.format(kind="monthly", tag=tag)
    data = fetch(url, cache, market)
    if data is not None:
        rows = parse_zip(data, f"BTCUSDT-8h-{tag}.zip")
        entry = {
            "month": tag,
            "mode": "monthly",
            "files": [
                {
                    "url": url,
                    "sha256": sha256_bytes(data),
                    "bytes": len(data),
                    "rows": len(rows),
                    "first_slot": rows[0]["iso"] if rows else None,
                    "last_slot": rows[-1]["iso"] if rows else None,
                }
            ],
        }
        return rows, entry

    days = calendar.monthrange(year, month)[1]
    rows: list[dict] = []
    files = []
    for day in range(1, days + 1):
        daytag = f"{tag}-{day:02d}"
        url = pattern.format(kind="daily", tag=daytag)
        data = fetch(url, cache, market)
        if data is None:
            raise RuntimeError(f"{market} {daytag}: diario ausente; no se imputa")
        part = parse_zip(data, f"BTCUSDT-8h-{daytag}.zip")
        rows.extend(part)
        files.append(
            {
                "url": url,
                "sha256": sha256_bytes(data),
                "bytes": len(data),
                "rows": len(part),
                "first_slot": part[0]["iso"] if part else None,
                "last_slot": part[-1]["iso"] if part else None,
            }
        )
    entry = {"month": tag, "mode": "daily", "files": files}
    return rows, entry


def build_market(market: str, cache: Path, funding_ms: set[int]) -> tuple[list[dict], dict]:
    by_ms: dict[int, dict] = {}
    months = []
    role = "spot_8h" if market == "spot" else "perp_8h"
    for year, month in MONTHS:
        rows, entry = month_rows(market, year, month, cache)
        entry["market"] = market
        months.append(entry)
        for row in rows:
            ms = row["ms"]
            if not row["iso"].startswith(entry["month"]):
                raise RuntimeError(f"{market}: fila {row['iso']} fuera del mes {entry['month']}")
            if ms in by_ms:
                raise RuntimeError(f"{market}: marca duplicada {row['iso']}")
            row["source_role"] = role
            by_ms[ms] = row
    ordered = [by_ms[ms] for ms in sorted(by_ms)]
    missing = sorted(funding_ms - set(by_ms))
    extra = sorted(set(by_ms) - funding_ms)
    if missing or extra:
        raise RuntimeError(
            f"{market}: {len(missing)} faltantes y {len(extra)} extras; "
            f"primeros faltantes={[iso(m) for m in missing[:5]]} "
            f"primeros extras={[iso(m) for m in extra[:5]]}"
        )
    if len(ordered) != EXPECTED:
        raise RuntimeError(f"{market}: {len(ordered)} filas != {EXPECTED}")
    return ordered, {
        "market": market,
        "months": months,
        "totals": {
            "months": len(months),
            "files": sum(len(m["files"]) for m in months),
            "rows": sum(f["rows"] for m in months for f in m["files"]),
            "duplicates_removed": 0,
            "gaps": [],
        },
    }


def write_series(path: Path, rows: list[dict]) -> None:
    lines = [HEADER]
    for row in rows:
        lines.append(
            ",".join(
                [
                    row["iso"],
                    str(row["ms"]),
                    row["open"],
                    row["high"],
                    row["low"],
                    row["close"],
                    row["volume"],
                    str(row["close_ms"]),
                    row["source_role"],
                    row["source_file"],
                ]
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cache = Path(mkdtemp(prefix="yed_carry_build_"))
    print(f"cache: {cache}", flush=True)

    with FUNDING.open(encoding="utf-8", newline="") as fh:
        funding_rows = list(csv.DictReader(fh))
    funding_ms = {int(r["funding_time_ms"]) for r in funding_rows}
    if len(funding_ms) != EXPECTED:
        raise RuntimeError(f"funding: {len(funding_ms)} marcas != {EXPECTED}")

    spot, spot_prov = build_market("spot", cache, funding_ms)
    print(f"spot: {len(spot)} filas, {spot_prov['totals']['files']} archivos", flush=True)
    perp, perp_prov = build_market("perp", cache, funding_ms)
    print(f"perp: {len(perp)} filas, {perp_prov['totals']['files']} archivos", flush=True)

    same_open = sum(1 for s, p in zip(spot, perp) if float(s["open"]) == float(p["open"]))
    if same_open > len(spot) * 0.5:
        raise RuntimeError(
            f"spot y perp comparten {same_open}/{len(spot)} opens; posible colision de fuente"
        )
    print(f"opens distintos: {len(spot) - same_open}/{len(spot)}", flush=True)

    spot_path = OUT / "SERIE_SPOT_8H_2022_2026.csv"
    perp_path = OUT / "SERIE_PERP_8H_2022_2026.csv"
    write_series(spot_path, spot)
    write_series(perp_path, perp)

    funding_manifest = json.loads(FUNDING_MANIFEST.read_text(encoding="utf-8"))
    funding_sha = sha256_path(FUNDING)
    funding_prov_sha = sha256_path(FUNDING_PROV)

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    provenance = {
        "schema_version": "klines-provenance-1",
        "generated_at": generated,
        "source": {
            "name": "Binance Vision",
            "spot_monthly": SPOT.format(kind="monthly", tag="{YYYY-MM}"),
            "spot_daily": SPOT.format(kind="daily", tag="{YYYY-MM-DD}"),
            "perp_monthly": PERP.format(kind="monthly", tag="{YYYY-MM}"),
            "perp_daily": PERP.format(kind="daily", tag="{YYYY-MM-DD}"),
        },
        "window": {"start": START, "end": END, "expected_slots": EXPECTED},
        "markets": {
            "spot": {
                "role": "spot_8h",
                "output": {
                    "path": str(spot_path.relative_to(ROOT)).replace("\\", "/"),
                    "sha256": sha256_path(spot_path),
                    "rows": len(spot),
                },
                "months": spot_prov["months"],
                "totals": spot_prov["totals"],
            },
            "perp": {
                "role": "perp_8h",
                "output": {
                    "path": str(perp_path.relative_to(ROOT)).replace("\\", "/"),
                    "sha256": sha256_path(perp_path),
                    "rows": len(perp),
                },
                "months": perp_prov["months"],
                "totals": perp_prov["totals"],
            },
        },
        "imputation": {
            "applied": False,
            "method": None,
            "note": "Cada marca proviene de un archivo de Binance Vision; ningun slot rellenado, movido o interpolado.",
        },
    }
    prov_path = OUT / "KLINES_SOURCES_20261205.json"
    prov_path.write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    costs = dict(funding_manifest["costs"])
    costs["round_trip_usd"] = 75.0
    costs["stress_2x_usd"] = 150.0
    costs["allocation_usd"] = {"spot": 37.5, "perp": 37.5, "perp_entry": 18.75, "perp_exit": 18.75}
    costs["provisioning"] = "los 75 USD se provisionan integros en t0: E_total(0-)=49925.00"

    criteria = {
        "D1": {"name": "funding_gate", "rule": "v1 C1-C4 sobre el manifiesto completo, exit 0"},
        "D2": {"name": "spot_klines", "rule": "cabecera, 5385 filas, espaciado, close_time, OHLC, sin duplicados"},
        "D3": {"name": "perp_klines", "rule": "identico a D2 con source_role=perp_8h"},
        "D4": {"name": "alignment", "rule": "5385/5385/5385 marcas exactas"},
        "D5": {"name": "basis_sanity", "rule": "S_t>0, P_t>0, |basis|<=0.20"},
        "D6": {"name": "hashes", "rule": "sha256, bytes y rows de todos los files"},
        "D7": {"name": "no_imputation", "rule": "cada fila trazable; un solo origen por mes"},
        "E1": {"name": "net_1x", "rule": "neto 1x > 0 sobre 50000"},
        "E2": {"name": "net_2x", "rule": "neto 2x > 0 sobre 50000"},
        "E3": {"name": "drawdown", "rule": "DD <= 10% de 50000 y sin truncacion"},
        "E4": {"name": "liquidation_distance", "rule": "x_t > 5% estricto en toda la ventana"},
        "E5": {"name": "shock_5pct", "rule": "sin liquidacion con +5% en ninguna marca viva"},
        "E6": {"name": "yearly", "rule": ">=3 de 5 anos positivos"},
        "E7": {"name": "funding_net", "rule": "F_corr - 75 > 0"},
        "E8": {"name": "funding_go", "rule": "neto 1x > 0 con F_GO_bruto"},
    }

    manifest = {
        "schema_version": "carry-full-pnl-manifest-1",
        "manifest_id": "CARRY-FULL-PNL-20261205-01",
        "created_at": generated,
        "instrument": {
            "symbol": "BTCUSDT",
            "venue_spot": "Binance Spot",
            "venue_perp": "Binance USD-M Futures",
            "funding_interval_hours": 8,
        },
        "window": {
            "start": START,
            "end": END,
            "expected_slots": EXPECTED,
            "expected_marks": EXPECTED,
            "spacing_ms": SLOT_MS,
        },
        "files": [
            {
                "role": "funding_series",
                "path": str(FUNDING.relative_to(ROOT)).replace("\\", "/"),
                "sha256": funding_sha,
                "bytes": FUNDING.stat().st_size,
                "rows": EXPECTED,
            },
            {
                "role": "funding_provenance",
                "path": str(FUNDING_PROV.relative_to(ROOT)).replace("\\", "/"),
                "sha256": funding_prov_sha,
                "bytes": FUNDING_PROV.stat().st_size,
            },
            {
                "role": "spot_klines_8h",
                "path": str(spot_path.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256_path(spot_path),
                "bytes": spot_path.stat().st_size,
                "rows": len(spot),
            },
            {
                "role": "perp_klines_8h",
                "path": str(perp_path.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256_path(perp_path),
                "bytes": perp_path.stat().st_size,
                "rows": len(perp),
            },
            {
                "role": "klines_provenance",
                "path": str(prov_path.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256_path(prov_path),
                "bytes": prov_path.stat().st_size,
            },
        ],
        "funding_stats": funding_manifest.get("funding_stats", {}),
        "gap_probe": funding_manifest["gap_probe"],
        "costs": costs,
        "strategy": {
            "type": "delta_neutral_carry_full_pnl",
            "spot_leg": "long",
            "perp_leg": "short",
            "notional_usd": 25000.0,
            "notional_per_leg_usd": 25000.0,
            "quantities": "q_spot=N/S0; q_perp=N/P0; fijas",
            "holding": "una entrada y una salida",
            "rebalance": "ninguno",
            "funding_base": "q_perp * P_t",
            "pnl_scope": "funding + residual de basis + costes",
        },
        "criteria": criteria,
        "alignment": {
            "expected_marks": EXPECTED,
            "spacing_ms": SLOT_MS,
            "marks_utc": ["00:00", "08:00", "16:00"],
            "rule": "igualdad exacta de conjuntos spot/perp/funding",
        },
        "margin": {
            "im_rate": 0.10,
            "mm_rate": 0.005,
            "wallet_usd": 25000.0,
            "shock_pcts": [5, 10, 20, 30],
            "liquidation_rule": "MM_t >= W_t",
        },
        "funding_model": {
            "increment": "rate_t * q_perp * P_t",
            "cumulative": "sum(rate_i * q_perp * P_i)",
            "price_proxy": "open de la vela 8h en la marca",
        },
    }
    manifest_path = OUT / "MANIFEST_CARRY_FULL_PNL_20261205.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "spot": {
            "rows": len(spot),
            "files": spot_prov["totals"]["files"],
            "sha256": sha256_path(spot_path),
            "bytes": spot_path.stat().st_size,
        },
        "perp": {
            "rows": len(perp),
            "files": perp_prov["totals"]["files"],
            "sha256": sha256_path(perp_path),
            "bytes": perp_path.stat().st_size,
        },
        "provenance": {"sha256": sha256_path(prov_path), "bytes": prov_path.stat().st_size},
        "manifest": {"sha256": sha256_path(manifest_path), "bytes": manifest_path.stat().st_size},
        "daily_spot_months": [m["month"] for m in spot_prov["months"] if m["mode"] == "daily"],
        "cache": str(cache),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
