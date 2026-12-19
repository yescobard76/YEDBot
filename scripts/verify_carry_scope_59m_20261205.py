#!/usr/bin/env python3
"""Verificacion independiente del perimetro oficial 59 meses / 5.385 eventos.

Re-descarga los 59 ZIP mensuales de fundingRate de Binance Vision, compara el
SHA-256 con el CHECKSUM oficial publicado por la fuente y reconcilia fila a fila
contra ``data/carry/funding_btcusdt_8h_2022_2026.csv``.

Es una verificacion independiente del *perimetro*: script distinto del builder,
descarga nueva y checksum oficial. No es una auditoria de terceros.

Solo lectura sobre el proyecto: escribe unicamente JSON/MD bajo
``reports/carry_scope_20261205``. No toca 8765, DB, holdout, freezes ni commits.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "carry_scope_20261205"
FUNDING = ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv"
PROV = ROOT / "reports" / "carry_delta_neutral_20261205" / "FUNDING_SOURCES_20261205.json"
MANIFEST2 = ROOT / "reports" / "carry_delta_neutral_20261205" / "MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json"
FULL_MANIFEST = ROOT / "reports" / "carry_full_pnl_20261205" / "MANIFEST_CARRY_FULL_PNL_20261205.json"

SLOT_MS = 28_800_000
START_MS = 1_640_995_200_000
END_MS = 1_796_054_400_000
EXPECTED_SLOTS = 5385
EXPECTED_MONTHS = 59
TOLERANCE = 1e-12
EXPECTED_ZIP_202611 = "984610400ab023b5f275c6cb8fcc748270d56738524f70809111349d462fe6d2"
URL = "https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{month}.zip"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch(url: str, timeout: int = 60) -> bytes:
    last: Exception | None = None
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code == 404:
                break
        except Exception as exc:  # noqa: BLE001
            last = exc
        time.sleep(1.2 * (attempt + 1))
    raise RuntimeError(f"no se pudo descargar {url}: {last}")


def month_label(index: int) -> str:
    year = 2022 + index // 12
    month = 1 + index % 12
    return f"{year:04d}-{month:02d}"


def load_local() -> tuple[list[dict], dict[int, dict]]:
    with FUNDING.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    by_ms = {int(row["funding_time_ms"]): row for row in rows}
    return rows, by_ms


def parse_month(blob: bytes, month: str) -> list[dict]:
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if len(names) != 1:
            raise RuntimeError(f"{month}: {len(names)} CSV dentro del ZIP")
        text = archive.read(names[0]).decode("utf-8-sig")
    lines = [line for line in text.splitlines() if line.strip()]
    header = lines[0].split(",")
    if header != ["calc_time", "funding_interval_hours", "last_funding_rate"]:
        raise RuntimeError(f"{month}: cabecera inesperada {header}")
    out: list[dict] = []
    for line in lines[1:]:
        cols = [cell.strip() for cell in line.split(",")]
        if len(cols) != 3:
            raise RuntimeError(f"{month}: linea con {len(cols)} columnas")
        calc = int(cols[0])
        interval = int(cols[1])
        rate = float(cols[2])
        slot = round(calc / SLOT_MS) * SLOT_MS
        out.append(
            {
                "month": month,
                "calc_time": calc,
                "slot": slot,
                "interval": interval,
                "rate": rate,
                "rate_text": cols[2],
                "offset_ms": abs(calc - slot),
            }
        )
    return out


def verify_month(month: str, declared: dict, local_by_ms: dict[int, dict]) -> dict:
    url = URL.format(month=month)
    record: dict = {
        "month": month,
        "url": url,
        "checksum_url": url + ".CHECKSUM",
        "status": "FAIL",
        "checks": {},
        "errors": [],
    }
    try:
        blob = fetch(url)
        digest = sha256_bytes(blob)
        record["zip_sha256"] = digest
        record["zip_bytes"] = len(blob)
        record["checks"]["zip_sha_matches_provenance"] = digest == declared.get("zip_sha256")
        record["checks"]["zip_bytes_matches_provenance"] = len(blob) == int(declared.get("zip_bytes", -1))

        checksum_error = None
        try:
            checksum_text = fetch(url + ".CHECKSUM").decode("utf-8", errors="replace").strip()
            parts = checksum_text.replace("*", " ").split()
            official = parts[0].lower() if parts else ""
            record["official_checksum"] = official
            record["checks"]["official_checksum_matches"] = official == digest
            if official != digest:
                checksum_error = f"CHECKSUM oficial {official} != {digest}"
        except Exception as exc:  # noqa: BLE001
            record["checks"]["official_checksum_matches"] = None
            checksum_error = f"CHECKSUM no disponible: {exc}"
        if checksum_error:
            record["errors"].append(checksum_error)

        rows = parse_month(blob, month)
        record["rows"] = len(rows)
        record["checks"]["rows_match_provenance"] = len(rows) == int(declared.get("rows", -1))
        record["checks"]["interval_all_8h"] = all(row["interval"] == 8 for row in rows)
        record["max_offset_ms"] = max((row["offset_ms"] for row in rows), default=0)
        record["checks"]["offset_within_31ms"] = record["max_offset_ms"] <= 31
        record["first_slot"] = iso(rows[0]["slot"]) if rows else None
        record["last_slot"] = iso(rows[-1]["slot"]) if rows else None
        record["checks"]["month_window_matches_provenance"] = (
            record["first_slot"] == declared.get("first_slot")
            and record["last_slot"] == declared.get("last_slot")
        )

        slots = [row["slot"] for row in rows]
        record["checks"]["no_duplicate_slots"] = len(slots) == len(set(slots))
        record["checks"]["slots_inside_month"] = all(iso(slot)[:7] == month for slot in slots)
        record["checks"]["slots_on_8h_boundary"] = all(slot % SLOT_MS == 0 for slot in slots)

        missing = [slot for slot in slots if slot not in local_by_ms]
        record["missing_in_local"] = len(missing)
        record["checks"]["all_slots_present_locally"] = not missing

        diffs: list[dict] = []
        max_abs_diff = 0.0
        for row in rows:
            local = local_by_ms.get(row["slot"])
            if local is None:
                continue
            local_rate = float(local["funding_rate"])
            diff = abs(local_rate - row["rate"])
            max_abs_diff = max(max_abs_diff, diff)
            if diff > TOLERANCE:
                diffs.append(
                    {
                        "slot": iso(row["slot"]),
                        "local": local_rate,
                        "source": row["rate"],
                        "abs_diff": diff,
                    }
                )
        record["max_abs_rate_diff"] = max_abs_diff
        record["rate_diffs_over_tolerance"] = len(diffs)
        record["rate_diff_examples"] = diffs[:5]
        record["checks"]["rates_exact_within_1e12"] = not diffs

        local_source_names = {
            local_by_ms[row["slot"]]["source_file"] for row in rows if row["slot"] in local_by_ms
        }
        expected_name = f"BTCUSDT-fundingRate-{month}.zip"
        record["checks"]["local_source_file_matches_month"] = local_source_names == {expected_name}
        record["local_source_files"] = sorted(local_source_names)

        record["status"] = "PASS" if all(
            value is not False for value in record["checks"].values()
        ) and not record["errors"] else "FAIL"
    except Exception as exc:  # noqa: BLE001
        record["errors"].append(str(exc))
        record["status"] = "FAIL"
    return record


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    if not FUNDING.is_file() or not PROV.is_file():
        raise SystemExit("ABORT: faltan funding o procedencia")

    provenance = json.loads(PROV.read_text(encoding="utf-8"))
    declared_months = {item["month"]: item for item in provenance["months"]}
    funding_local, local_by_ms = load_local()

    if len(declared_months) != EXPECTED_MONTHS:
        raise SystemExit(f"ABORT: {len(declared_months)} meses declarados != {EXPECTED_MONTHS}")

    cache = Path(mkdtemp(prefix="yed_carry_verify_"))
    print(f"cache temporal: {cache}", flush=True)

    months = [month_label(index) for index in range(EXPECTED_MONTHS)]
    results: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(verify_month, month, declared_months[month], local_by_ms): month
            for month in months
            if month in declared_months
        }
        for future in as_completed(futures):
            month = futures[future]
            try:
                results[month] = future.result()
            except Exception as exc:  # noqa: BLE001
                results[month] = {"month": month, "status": "FAIL", "errors": [str(exc)]}
            print(f"{month}: {results[month]['status']}", flush=True)

    ordered = [results[month] for month in months]

    slots = [int(row["funding_time_ms"]) for row in funding_local]
    duplicates = len(slots) - len(set(slots))
    gaps = [
        {"from": iso(a), "to": iso(b), "delta_ms": b - a}
        for a, b in zip(slots, slots[1:])
        if b - a != SLOT_MS
    ]
    boundary_counts = {"00": 0, "08": 0, "16": 0}
    off_boundary: list[str] = []
    for slot in slots:
        stamp = iso(slot)
        hour = stamp[11:13]
        if hour in boundary_counts:
            boundary_counts[hour] += 1
        else:
            off_boundary.append(stamp)

    rates = [float(row["funding_rate"]) for row in funding_local]
    max_offset = max((item.get("max_offset_ms", 0) for item in ordered), default=0)
    local_source_files = sorted({row["source_file"] for row in funding_local})
    checks = {
        "months_verified_59": len(ordered) == EXPECTED_MONTHS and all(item["status"] == "PASS" for item in ordered),
        "months_pass": sum(1 for item in ordered if item["status"] == "PASS"),
        "months_fail": [item["month"] for item in ordered if item["status"] != "PASS"],
        "local_rows_5385": len(funding_local) == EXPECTED_SLOTS,
        "local_unique_slots_5385": len(set(slots)) == EXPECTED_SLOTS,
        "local_duplicates_zero": duplicates == 0,
        "local_gaps_zero": not gaps,
        "window_start_exact": slots[0] == START_MS,
        "window_end_exact": slots[-1] == END_MS,
        "all_on_8h_boundary": not off_boundary,
        "all_months_present_locally": {iso(slot)[:7] for slot in slots}
        == {month_label(index) for index in range(EXPECTED_MONTHS)},
        "source_files_59": len(local_source_files) == EXPECTED_MONTHS,
        "source_files_all_monthly": all(
            name.startswith("BTCUSDT-fundingRate-") and len(name) == len("BTCUSDT-fundingRate-2022-01.zip")
            for name in local_source_files
        ),
        "zip_202611_hash_exact": any(
            item.get("zip_sha256") == EXPECTED_ZIP_202611 for item in ordered if item["month"] == "2026-11"
        ),
        "rate_diffs_total_over_tolerance": sum(
            item.get("rate_diffs_over_tolerance", 0) for item in ordered
        ),
        "max_offset_within_31ms": max_offset <= 31,
        "official_checksums_all_match": all(
            item.get("checks", {}).get("official_checksum_matches") is True for item in ordered
        ),
        "provenance_zip_hashes_all_match": all(
            item.get("checks", {}).get("zip_sha_matches_provenance") is True for item in ordered
        ),
        "imputation_declared_false": provenance.get("imputation", {}).get("applied") is False,
        "funding_csv_hash_intact": sha256_path(FUNDING)
        == "11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3",
    }

    rows_202611 = [row for row in funding_local if row["funding_time_utc"].startswith("2026-11")]
    check_202611 = {
        "rows": len(rows_202611),
        "first": rows_202611[0]["funding_time_utc"] if rows_202611 else None,
        "last": rows_202611[-1]["funding_time_utc"] if rows_202611 else None,
        "zip_sha256": next(
            (item.get("zip_sha256") for item in ordered if item["month"] == "2026-11"), None
        ),
        "source_file": sorted({row["source_file"] for row in rows_202611}),
        "exact_90_90": len(rows_202611) == 90,
    }

    totals = {
        "months": EXPECTED_MONTHS,
        "rows_local": len(funding_local),
        "rows_source": sum(item.get("rows", 0) for item in ordered),
        "historical_rows_2022_01_2026_10": len(
            [row for row in funding_local if row["funding_time_utc"][:7] != "2026-11"]
        ),
        "rows_2026_11": len(rows_202611),
        "duplicates": duplicates,
        "gaps": gaps,
        "max_abs_offset_ms": max_offset,
        "rate_min": min(rates),
        "rate_max": max(rates),
        "rate_sum": sum(rates),
        "negative_slots": sum(1 for rate in rates if rate < 0),
        "zero_slots": sum(1 for rate in rates if rate == 0),
        "max_abs_rate_diff": max((item.get("max_abs_rate_diff", 0.0) for item in ordered), default=0.0),
        "boundary_counts": boundary_counts,
        "off_boundary": off_boundary[:5],
    }

    status = "PASS" if all(
        value is True for key, value in checks.items() if isinstance(value, bool)
    ) and checks["months_pass"] == EXPECTED_MONTHS and not checks["months_fail"] else "FAIL"

    payload = {
        "schema": "carry-scope-independent-verification-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope_id": "CARRY-DN-59M-20261205",
        "nature": "verificacion independiente del perimetro (re-descarga primaria + CHECKSUM oficial, script separado); no es auditoria de terceros",
        "third_party_audit": "NOT_PERFORMED",
        "source": {
            "name": "Binance Vision - USD-M Futures fundingRate mensual",
            "url_pattern": URL,
            "checksum": "archivo .CHECKSUM oficial por ZIP",
            "network": True,
        },
        "window": {"start": iso(START_MS), "end": iso(END_MS), "expected_slots": EXPECTED_SLOTS},
        "inputs": {
            "funding_csv": {
                "path": str(FUNDING.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256_path(FUNDING),
                "bytes": FUNDING.stat().st_size,
            },
            "provenance": {
                "path": str(PROV.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256_path(PROV),
            },
            "manifest_2_files": {
                "path": str(MANIFEST2.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256_path(MANIFEST2),
            },
            "full_pnl_manifest": {
                "path": str(FULL_MANIFEST.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256_path(FULL_MANIFEST),
            },
        },
        "checks": checks,
        "totals": totals,
        "month_2026_11": check_202611,
        "months": ordered,
        "status": status,
        "method": [
            "descarga nueva de los 59 ZIP mensuales desde data.binance.vision",
            "SHA-256 del ZIP comparado con el .CHECKSUM oficial y con la procedencia sellada",
            "parseo de calc_time/funding_interval_hours/last_funding_rate y redondeo al slot de 8 h",
            "reconciliacion fila a fila contra el CSV local con tolerancia <= 1e-12",
            "comprobacion de 59/59 meses, 5.385/5.385 slots, 0 duplicados, 0 faltantes, 0 huecos",
        ],
        "limitations": [
            "La verificacion la ejecuta el mismo operador con un script distinto; no sustituye una auditoria externa.",
            "Solo cubre procedencia y reconciliacion de la serie de funding; no valida el OOS.",
            "La comparacion de rates usa el valor decimal publicado; no reconstruye el mark price.",
        ],
    }

    json_path = OUT / "VERIFICACION_INDEPENDIENTE_59M_20261205.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"status": status, "checks": checks, "totals": totals}, ensure_ascii=False, indent=2))
    print(f"OUT {json_path.relative_to(ROOT)}")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
