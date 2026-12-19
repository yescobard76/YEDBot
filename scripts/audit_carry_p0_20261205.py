from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import socket
import subprocess
import sys
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Freebuff\projects\YEDBot")
CARRY = ROOT / "reports" / "carry_delta_neutral_20261205"
MANIFEST = CARRY / "MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json"
PROVENANCE = CARRY / "FUNDING_SOURCES_20261205.json"
FUNDING = ROOT / "data" / "carry" / "funding_btcusdt_8h_2022_2026.csv"
OUT = Path(r"C:\Users\<user>\AppData\Local\Temp\yedbot_carry_p0_audit.json")

SLOT_MS = 28_800_000
TOL = 1e-12
BASE = "https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{month}.zip"
EXPECTED_CONFIG = "1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c"


def sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str) -> bytes:
    last = None
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"download failed {url}: {last}")


def parse_official(blob: bytes, month: str) -> list[dict]:
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        names = zf.namelist()
        if not names:
            raise RuntimeError(f"{month}: zip empty")
        text = zf.read(names[0]).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    required = ["calc_time", "funding_interval_hours", "last_funding_rate"]
    if reader.fieldnames is None or any(x not in reader.fieldnames for x in required):
        raise RuntimeError(f"{month}: header {reader.fieldnames}")
    rows = []
    for row in reader:
        calc = int(row["calc_time"])
        interval = int(row["funding_interval_hours"])
        rate_text = row["last_funding_rate"].strip()
        rate = float(rate_text)
        if interval != 8:
            raise RuntimeError(f"{month}: interval {interval} at {calc}")
        if not math.isfinite(rate):
            raise RuntimeError(f"{month}: non-finite rate at {calc}")
        slot = round(calc / SLOT_MS) * SLOT_MS
        offset = abs(calc - slot)
        if offset > 60_000:
            raise RuntimeError(f"{month}: offset {offset} at {calc}")
        if datetime.fromtimestamp(slot / 1000, tz=timezone.utc).strftime("%Y-%m") != month:
            raise RuntimeError(f"{month}: slot {slot} falls outside month")
        rows.append({"slot": slot, "rate": rate, "rate_text": rate_text, "offset": offset})
    return rows


def port_open(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.0)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def pid_alive(pid: int) -> bool:
    # os.kill(pid, 0) da falsos negativos en Windows para procesos vivos.
    probe = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).Id"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )
    return str(pid) in probe.stdout


def month_range(start: tuple[int, int], end: tuple[int, int]) -> list[str]:
    out = []
    y, m = start
    while (y, m) <= end:
        out.append(f"{y}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def main() -> int:
    result: dict = {
        "schema_version": "carry-p0-audit-1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "root": str(ROOT),
        "requested_scope": {
            "manifest_files": 213,
            "months": 71,
            "funding_events": 6480,
            "historical_events": 6390,
            "nov_2026_events": 90,
            "nov_2026_common": 21,
            "nov_2026_added": 69,
        },
        "actual_scope": {},
        "step1a": {},
        "step1b": {},
        "step2": {"status": "NOT_EXECUTED_BLOCKED_BY_STEP1"},
        "oos": {"executed_by_this_audit": False, "preexisting_run_detected": (CARRY / "RUN_CARRY_OOS_20261205.json").exists()},
        "live": {},
    }

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    prov = json.loads(PROVENANCE.read_text(encoding="utf-8"))
    local_rows = list(csv.DictReader(FUNDING.open(encoding="utf-8", newline="")))
    local_by_month: dict[str, list[dict]] = {}
    for row in local_rows:
        local_by_month.setdefault(row["funding_time_utc"][:7], []).append(row)
    actual_months = sorted(local_by_month)
    local_stamps = [int(r["funding_time_ms"]) for r in local_rows]
    local_rates = [float(r["funding_rate"]) for r in local_rows]

    result["actual_scope"] = {
        "manifest_path": str(MANIFEST.relative_to(ROOT)),
        "manifest_sha256": sha256_file(MANIFEST),
        "funding_path": str(FUNDING.relative_to(ROOT)),
        "funding_sha256": sha256_file(FUNDING),
        "funding_bytes": FUNDING.stat().st_size,
        "funding_rows": len(local_rows),
        "months": len(actual_months),
        "first": local_rows[0]["funding_time_utc"],
        "last": local_rows[-1]["funding_time_utc"],
        "manifest_declared_files": len(manifest.get("files", [])),
        "manifest_roles": [f.get("role") for f in manifest.get("files", [])],
        "provenance_months": len(prov.get("months", [])),
        "provenance_imputation": prov.get("imputation", {}),
        "local_2021_rows": sum(1 for r in local_rows if r["funding_time_utc"].startswith("2021")),
    }

    # 1a: actual manifest hashes, window, gaps, gate, 2026-11.
    step1a: dict = {}
    hash_checks = []
    for item in manifest.get("files", []):
        path = ROOT / item["path"]
        actual = sha256_file(path)
        hash_checks.append({
            "role": item.get("role"),
            "path": item.get("path"),
            "declared": item.get("sha256"),
            "actual": actual,
            "bytes_declared": item.get("bytes"),
            "bytes_actual": path.stat().st_size,
            "pass": actual == item.get("sha256") and (item.get("bytes") is None or path.stat().st_size == int(item["bytes"])),
        })
    step1a["hash_checks"] = hash_checks
    step1a["all_declared_hashes_pass"] = all(x["pass"] for x in hash_checks)
    step1a["requested_213_hashes_possible"] = len(manifest.get("files", [])) == 213
    step1a["manifest_file_count"] = len(manifest.get("files", []))
    step1a["no_imputation_declared"] = prov.get("imputation", {}).get("applied") is False
    step1a["window_declared"] = manifest.get("window")
    step1a["window_actual"] = {"start": local_rows[0]["funding_time_utc"], "end": local_rows[-1]["funding_time_utc"]}
    step1a["duplicates"] = len(local_stamps) - len(set(local_stamps))
    step1a["expected_slots"] = (local_stamps[-1] - local_stamps[0]) // SLOT_MS + 1
    step1a["slots"] = len(local_rows)
    gaps = []
    for a, b in zip(local_stamps, local_stamps[1:]):
        if b - a != SLOT_MS:
            gaps.append({"from": a, "to": b, "hours": (b - a) / 3_600_000})
    step1a["gaps"] = gaps
    step1a["window_gaps_pass"] = not gaps and len(local_rows) == step1a["expected_slots"] and step1a["duplicates"] == 0
    step1a["gate_command"] = [sys.executable, "tools/btc_data_quality_gate.py", "--manifest", str(MANIFEST)]
    gate = subprocess.run(
        step1a["gate_command"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    step1a["gate_exit_code"] = gate.returncode
    step1a["gate_stdout"] = gate.stdout
    step1a["gate_stderr"] = gate.stderr
    step1a["gate_pass"] = gate.returncode == 0

    # 1b: independent official reconciliation, all actual 59 months, plus 2021 coverage.
    step1b: dict = {
        "rates_only": True,
        "tolerance": TOL,
        "actual_months": [],
        "missing_2021_months": [],
        "official_2021": [],
        "mismatches": [],
        "duplicates_official": 0,
    }
    official_by_month: dict[str, list[dict]] = {}
    months_actual = month_range((2022, 1), (2026, 11))
    months_2021 = month_range((2021, 1), (2021, 12))
    declared = {m["month"]: m for m in prov.get("months", [])}

    for month in months_2021 + months_actual:
        url = BASE.format(month=month)
        blob = fetch(url)
        rows = parse_official(blob, month)
        official_by_month[month] = rows
        rec = {
            "month": month,
            "url": url,
            "zip_sha256": sha256_bytes(blob),
            "zip_bytes": len(blob),
            "rows": len(rows),
            "duplicates": len(rows) - len({r["slot"] for r in rows}),
            "first_slot": rows[0]["slot"] if rows else None,
            "last_slot": rows[-1]["slot"] if rows else None,
            "max_offset_ms": max((r["offset"] for r in rows), default=0),
        }
        if month in months_2021:
            step1b["official_2021"].append(rec)
        else:
            d = declared.get(month)
            rec["declared_zip_sha256"] = d.get("zip_sha256") if d else None
            rec["declared_zip_bytes"] = d.get("zip_bytes") if d else None
            rec["zip_declared_match"] = bool(d and d.get("zip_sha256") == rec["zip_sha256"] and d.get("zip_bytes") == rec["zip_bytes"] and d.get("rows") == rec["rows"])
            local = local_by_month.get(month, [])
            local_by_slot = {int(r["funding_time_ms"]): r for r in local}
            off_by_slot = {r["slot"]: r for r in rows}
            missing = sorted(set(local_by_slot) - set(off_by_slot))
            extra = sorted(set(off_by_slot) - set(local_by_slot))
            diffs = []
            for slot in sorted(set(local_by_slot) & set(off_by_slot)):
                lr = float(local_by_slot[slot]["funding_rate"])
                orr = off_by_slot[slot]["rate"]
                if abs(lr - orr) > TOL:
                    diffs.append({"slot": slot, "local": lr, "official": orr, "diff": abs(lr - orr)})
            rec.update({
                "local_rows": len(local),
                "official_rows": len(rows),
                "missing_local": len(missing),
                "extra_local": len(extra),
                "rate_mismatches": len(diffs),
                "rate_mismatch_examples": diffs[:5],
                "exact_set_match": len(missing) == 0 and len(extra) == 0 and len(diffs) == 0,
            })
            if not rec["exact_set_match"] or not rec["zip_declared_match"]:
                step1b["mismatches"].append(rec)
            step1b["actual_months"].append(rec)
        time.sleep(0.03)

    step1b["official_2021_rows"] = sum(r["rows"] for r in step1b["official_2021"])
    step1b["official_2021_months"] = len(step1b["official_2021"])
    step1b["duplicates_official"] = sum(
        r.get("duplicates", 0) for r in step1b["actual_months"] + step1b["official_2021"]
    )
    step1b["potential_total_events"] = len(local_rows) + step1b["official_2021_rows"]
    step1b["actual_59_months_pass"] = (
        len(step1b["actual_months"]) == 59
        and not step1b["mismatches"]
        and all(r["exact_set_match"] and r["zip_declared_match"] for r in step1b["actual_months"])
    )
    step1b["requested_71_months_present"] = len(actual_months) == 71 and step1b["official_2021_months"] == 12 and step1b["official_2021_rows"] == 1095
    step1b["requested_6480_events_present"] = len(local_rows) == 6480
    step1b["requested_6390_historical_present"] = False
    step1b["nov_2026"] = None
    nov_local = local_by_month.get("2026-11", [])
    nov_off = official_by_month.get("2026-11", [])
    nov_by_slot = {r["slot"]: r for r in nov_off}
    nov_diffs = []
    for r in nov_local:
        slot = int(r["funding_time_ms"])
        if slot not in nov_by_slot:
            nov_diffs.append({"slot": slot, "error": "missing_official"})
        elif abs(float(r["funding_rate"]) - nov_by_slot[slot]["rate"]) > TOL:
            nov_diffs.append({"slot": slot, "error": "rate_mismatch"})
    step1b["nov_2026"] = {
        "local_rows": len(nov_local),
        "official_rows": len(nov_off),
        "exact_90": len(nov_local) == 90 and len(nov_off) == 90 and not nov_diffs,
        "mismatches": nov_diffs,
        "common_21_added_69": "UNVERIFIABLE_NO_BASELINE",
    }

    # Requested 1a checks that cannot be true with the actual manifest.
    step1a["nov_2026"] = step1b["nov_2026"]
    step1a["required_90_events_available"] = step1b["nov_2026"]["exact_90"]
    step1a["required_21_common_69_added_verifiable"] = False
    step1a["required_213_hashes_verifiable"] = step1a["requested_213_hashes_possible"]
    step1a["overall"] = "FAIL" if not (step1a["all_declared_hashes_pass"] and step1a["window_gaps_pass"] and step1a["gate_pass"] and step1a["required_90_events_available"] and step1a["required_21_common_69_added_verifiable"] and step1a["required_213_hashes_verifiable"]) else "PASS"

    step1b["overall"] = "PASS" if (
        step1b["actual_59_months_pass"]
        and step1b["requested_71_months_present"]
        and step1b["requested_6480_events_present"]
        and step1b["requested_6390_historical_present"]
        and step1b["nov_2026"]["exact_90"]
        and step1b["duplicates_official"] == 0
    ) else "FAIL"

    result["step1a"] = step1a
    result["step1b"] = step1b

    # Live/isolation snapshot; no writes.
    config_path = ROOT / "profiles" / "live_8765" / "config.json"
    inventory = []
    for pattern in [
        "data/yedbot.db",
        "profiles/live_8765/yedbot.db",
        "profiles/live_8765/config.json",
        "data/config.json",
    ]:
        p = ROOT / pattern
        if p.exists():
            inventory.append({"path": pattern, "sha256": sha256_file(p), "bytes": p.stat().st_size})
    for p in sorted((ROOT / "docs").glob("*.lock.json")):
        inventory.append({"path": str(p.relative_to(ROOT)), "sha256": sha256_file(p), "bytes": p.stat().st_size})
    inv_blob = json.dumps(inventory, sort_keys=True).encode("utf-8")
    live = {
        "pid_16016_alive": pid_alive(16016),
        "port_8765_open": port_open(8765),
        "port_8775_open": port_open(8775),
        "port_8776_open": port_open(8776),
        "config_path": str(config_path.relative_to(ROOT)),
        "config_sha256": sha256_file(config_path),
        "config_expected": EXPECTED_CONFIG,
        "config_match": sha256_file(config_path) == EXPECTED_CONFIG,
        "inventory_count": len(inventory),
        "inventory_sha256": hashlib.sha256(inv_blob).hexdigest(),
        "inventory": inventory,
        "m2_a4_artifact_found": False,
        "line_022_artifact_found": False,
        "holdout_artifact_found": any("holdout" in p.name.lower() for p in (ROOT / "reports").rglob("*") if p.is_file()),
        "db_files_present": [x["path"] for x in inventory if x["path"].endswith(".db")],
        "notes": [
            "M2/A4 and 0.22 were not found as explicit artifacts in docs/reports/profiles; no claim of intactness is made.",
            "8775/8776 are not listening at audit time; no process was started or stopped.",
            "No OOS was run by this audit; a preexisting OOS JSON is reported only as detected.",
        ],
    }
    result["live"] = live
    result["overall"] = "PASS" if (step1a["overall"] == "PASS" and step1b["overall"] == "PASS" and live["config_match"] and live["pid_16016_alive"] and live["port_8765_open"]) else "FAIL"
    result["stop_reason"] = None
    if result["overall"] == "FAIL":
        reasons = []
        if step1a["overall"] != "PASS":
            reasons.append("1a FAIL: el manifiesto real no tiene 213 archivos ni base para verificar 21 comunes/69 añadidos")
        if step1b["overall"] != "PASS":
            reasons.append("1b FAIL: el dataset real no tiene 71 meses/6.480 eventos; faltan 2021 (1.095 eventos)")
        if not live["pid_16016_alive"] or not live["port_8765_open"] or not live["config_match"]:
            reasons.append("estado vivo 8765/config no coincide")
        if not live["port_8775_open"] or not live["port_8776_open"]:
            reasons.append("forward paper 8775/8776 no está escuchando")
        result["stop_reason"] = reasons

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "overall": result["overall"],
        "step1a": step1a["overall"],
        "step1b": step1b["overall"],
        "actual_scope": result["actual_scope"],
        "official_2021_rows": step1b["official_2021_rows"],
        "potential_total_events": step1b["potential_total_events"],
        "actual_59_pass": step1b["actual_59_months_pass"],
        "nov_2026": step1b["nov_2026"],
        "live": live,
        "out": str(OUT),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
