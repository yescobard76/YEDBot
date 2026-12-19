"""Construye la serie de funding de BTCUSDT (8 h) desde Binance Vision.

Fuente: archivos públicos mensuales de Binance USDⓈ-M Futures
(``data.binance.vision``), que exponen el histórico oficial de funding sin la
geobloqueo de la API de futuros. No se imputa ningún valor: si falta un slot,
el script falla y lo reporta.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "carry"
REPORT_DIR = ROOT / "reports" / "carry_delta_neutral_20261205"
CSV_PATH = DATA_DIR / "funding_btcusdt_8h_2022_2026.csv"
PROV_PATH = REPORT_DIR / "FUNDING_SOURCES_20261205.json"

URL = (
    "https://data.binance.vision/data/futures/um/monthly/fundingRate/"
    "BTCUSDT/BTCUSDT-fundingRate-{month}.zip"
)
SLOT_MS = 8 * 60 * 60 * 1000
START_MS = 1640995200000  # 2022-01-01T00:00:00Z
END_MS = 1796054400000  # 2026-11-30T16:00:00Z
MAX_OFFSET_MS = 60_000


def months() -> list[str]:
    out = []
    year, month = 2022, 1
    while (year, month) <= (2026, 11):
        out.append(f"{year}-{month:02d}")
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return out


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def fetch(url: str) -> bytes:
    last: Exception | None = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"no se pudo descargar {url}: {last}")


def parse_month(blob: bytes, month: str) -> list[tuple[int, str, int]]:
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        name = zf.namelist()[0]
        text = zf.read(name).decode("utf-8")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != [
        "calc_time",
        "funding_interval_hours",
        "last_funding_rate",
    ]:
        raise RuntimeError(f"{month}: cabecera inesperada {reader.fieldnames}")
    rows: list[tuple[int, str, int]] = []
    for row in reader:
        calc = int(row["calc_time"])
        interval = int(row["funding_interval_hours"])
        rate_text = row["last_funding_rate"].strip()
        rate = float(rate_text)
        if interval != 8:
            raise RuntimeError(f"{month}: intervalo {interval} h en {calc}")
        slot = round(calc / SLOT_MS) * SLOT_MS
        if abs(calc - slot) > MAX_OFFSET_MS:
            raise RuntimeError(f"{month}: calc_time {calc} fuera de slot ({slot})")
        if iso(slot)[:7] != month:
            raise RuntimeError(f"{month}: slot {iso(slot)} cae fuera del mes")
        if rate != rate or rate in (float("inf"), float("-inf")):
            raise RuntimeError(f"{month}: rate no finito en {calc}")
        rows.append((slot, rate_text, abs(calc - slot)))
    return rows


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    all_rows: list[tuple[int, str, str, str]] = []
    months_meta: list[dict] = []
    max_offset = 0
    for month in months():
        url = URL.format(month=month)
        blob = fetch(url)
        rows = parse_month(blob, month)
        for slot, rate_text, offset in rows:
            max_offset = max(max_offset, offset)
            all_rows.append((slot, rate_text, "binance_vision_um_monthly", url.rsplit("/", 1)[-1]))
        months_meta.append(
            {
                "month": month,
                "url": url,
                "zip_sha256": hashlib.sha256(blob).hexdigest(),
                "zip_bytes": len(blob),
                "rows": len(rows),
                "first_slot": iso(rows[0][0]) if rows else None,
                "last_slot": iso(rows[-1][0]) if rows else None,
            }
        )
        print(f"{month}: {len(rows)} filas", flush=True)
        time.sleep(0.05)

    all_rows.sort(key=lambda row: row[0])

    # Duplicados: mismo slot. Si el rate difiere, el dato es ambiguo y se aborta.
    deduped: list[tuple[int, str, str, str]] = []
    duplicates = 0
    for row in all_rows:
        if deduped and row[0] == deduped[-1][0]:
            duplicates += 1
            if float(row[1]) != float(deduped[-1][1]):
                raise RuntimeError(
                    f"slot {iso(row[0])} duplicado con rates distintos: "
                    f"{deduped[-1][1]} vs {row[1]}"
                )
            continue
        deduped.append(row)

    selected = [row for row in deduped if START_MS <= row[0] <= END_MS]
    expected = (END_MS - START_MS) // SLOT_MS + 1
    gaps = [
        (iso(a[0]), iso(b[0]), (b[0] - a[0]) // 3_600_000)
        for a, b in zip(selected, selected[1:])
        if b[0] - a[0] != SLOT_MS
    ]
    if selected[0][0] != START_MS or selected[-1][0] != END_MS:
        raise RuntimeError("la serie no cubre exactamente la ventana pedida")
    if len(selected) != expected:
        raise RuntimeError(f"slots {len(selected)} != esperados {expected}; huecos={gaps[:5]}")
    if gaps:
        raise RuntimeError(f"huecos de 8 h: {gaps[:5]}")
    if len({row[0] for row in selected}) != len(selected):
        raise RuntimeError("timestamps duplicados tras deduplicar")

    with CSV_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            [
                "funding_time_utc",
                "funding_time_ms",
                "funding_interval_hours",
                "funding_rate",
                "source",
                "source_file",
            ]
        )
        for slot, rate_text, source, source_file in selected:
            writer.writerow([iso(slot), slot, 8, rate_text, source, source_file])

    csv_sha = hashlib.sha256(CSV_PATH.read_bytes()).hexdigest()
    rates = [float(row[1]) for row in selected]
    provenance = {
        "schema_version": "funding-provenance-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": {
            "name": "Binance Vision — USDⓈ-M Futures fundingRate mensual",
            "url_pattern": URL,
            "venue": "Binance USDⓈ-M Futures",
            "symbol": "BTCUSDT",
        },
        "normalization": (
            "calc_time se redondea al slot de 8 h UTC (00:00, 08:00, 16:00); "
            "el desfase máximo observado se reporta abajo. No se rellena ni "
            "interpola ningún slot."
        ),
        "window": {
            "start": iso(START_MS),
            "end": iso(END_MS),
            "expected_slots": expected,
        },
        "totals": {
            "rows": len(selected),
            "months": len(months_meta),
            "duplicates_removed": duplicates,
            "max_abs_offset_ms": max_offset,
            "gaps": gaps,
            "rate_min": min(rates),
            "rate_max": max(rates),
            "rate_sum": sum(rates),
            "negative_slots": sum(1 for rate in rates if rate < 0),
            "zero_slots": sum(1 for rate in rates if rate == 0),
        },
        "output": {"path": str(CSV_PATH.relative_to(ROOT)), "sha256": csv_sha},
        "months": months_meta,
        "imputation": {
            "applied": False,
            "method": None,
            "note": "Todos los slots esperados provienen de archivos mensuales de la fuente; no hubo imputación.",
        },
    }
    with PROV_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(provenance, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(f"OK {len(selected)} filas -> {CSV_PATH.relative_to(ROOT)}")
    print(f"sha256 {csv_sha}")
    print(f"rango {iso(selected[0][0])} .. {iso(selected[-1][0])}")
    print(f"suma rates {sum(rates):.10f} | negativos {provenance['totals']['negative_slots']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
