"""Verificador independiente del fill de papel 8765.

Reconstruye el emparejamiento desde el snapshot y las barras, sin importar el
medidor. Solo lectura.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import statistics
from functools import lru_cache
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from server.market.csv_data import CsvDataset, REQUIRED_SYMBOLS  # noqa: E402

OUT = Path(__file__).resolve().parent
SNAPSHOT = OUT / "trades_papel_20261213.csv"
RESULT = OUT / "resultados.json"
CAPTURE = OUT / "capture.json"
REPORT = ROOT / "reports/auditoria/FILL_PAPEL_VS_BACKTEST_20261213.md"
CONFIG = ROOT / "profiles/live_8765/config.json"
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
SHA_FILE = OUT / "SHA256SUMS_FILL_PAPEL.txt"

EXPECTED_CONFIG = "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
SNAPSHOT_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
TICK = 0.25
POINT = 2.0
SLIP = 1


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pf(values: list[float]) -> float | None:
    gp = sum(v for v in values if v > 0)
    gl = -sum(v for v in values if v < 0)
    return round(gp / gl, 4) if gl else None


def load_rows() -> list[dict[str, Any]]:
    rows = []
    with SNAPSHOT.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            row = dict(raw)
            for key in ("qty", "entry_ts", "exit_ts"):
                row[key] = int(float(row[key]))
            for key in ("entry_price", "exit_price", "stop", "target", "pnl", "gross_pnl", "fees", "risk_amount"):
                row[key] = float(row[key])
            row["meta_obj"] = json.loads(row["meta"])
            rows.append(row)
    return rows


@lru_cache(maxsize=1)
def load_bars() -> dict[int, Any]:
    ds = CsvDataset.load(
        DATA, REQUIRED_SYMBOLS, series_mode="adjusted",
        exclude_roll_sessions=True, allow_holdout=False,
    )
    return {int(tick["MNQ"].ts): tick["MNQ"] for tick in ds.bars}


def measure(rows: list[dict[str, Any]], bars: dict[int, Any]) -> dict[str, Any]:
    counts = {"signal": 0, "next": 0, "both": 0, "neither": 0}
    paper: list[float] = []
    nxt: list[float] = []
    paper_r: list[float] = []
    next_r: list[float] = []
    adv: list[float] = []
    ticks: list[float] = []
    missing = 0
    late = 0
    for row in rows:
        meta = row["meta_obj"]
        bar = bars.get(int(row["entry_ts"]))
        if bar is None:
            missing += 1
            continue
        sign = 1.0 if row["direction"] == "long" else -1.0
        actual = float(row["entry_price"])
        signal_fill = round((float(meta["signal_entry"]) + sign * SLIP * TICK) / TICK) * TICK
        next_fill = round((float(bar.open) + sign * SLIP * TICK) / TICK) * TICK
        sm = abs(actual - signal_fill) <= 1e-6
        nm = abs(actual - next_fill) <= 1e-6
        if sm and nm:
            counts["both"] += 1
        elif sm:
            counts["signal"] += 1
        elif nm:
            counts["next"] += 1
        else:
            counts["neither"] += 1
        if int(meta.get("trigger_ts") or 0) and int(row["entry_ts"]) > int(meta["trigger_ts"]):
            late += 1
        qty = int(row["qty"])
        advantage = round(-sign * (actual - next_fill) * POINT * qty, 2)
        adv.append(advantage)
        ticks.append(round(-sign * (actual - next_fill) / TICK, 4))
        paper.append(float(row["pnl"]))
        nxt.append(round(float(row["pnl"]) - advantage, 2))
        risk = float(row["risk_amount"])
        paper_r.append(float(row["pnl"]) / risk if risk else 0.0)
        next_r.append((float(row["pnl"]) - advantage) / risk if risk else 0.0)
    n = len(rows)
    delta = round(sum(paper) - sum(nxt), 2)
    return {
        "ops": n,
        "missing_bars": missing,
        "signal_matches": counts["signal"] + counts["both"],
        "next_matches": counts["next"] + counts["both"],
        "signal_only": counts["signal"],
        "next_only": counts["next"],
        "both": counts["both"],
        "neither": counts["neither"],
        "trigger_before_entry": late,
        "paper_net": round(sum(paper), 2),
        "next_net": round(sum(nxt), 2),
        "delta": delta,
        "per_op": round(delta / n, 2) if n else None,
        "paper_pf_usd": pf(paper),
        "next_pf_usd": pf(nxt),
        "paper_pf_r": pf(paper_r),
        "next_pf_r": pf(next_r),
        "entry_adv_mean": round(statistics.fmean(adv), 2) if adv else None,
        "ticks_mean": round(statistics.fmean(ticks), 2) if ticks else None,
        "ticks_median": round(statistics.median(ticks), 2) if ticks else None,
        "entry_adv_better": sum(1 for v in adv if v > 0),
        "entry_adv_worse": sum(1 for v in adv if v < 0),
        "entry_adv_equal": sum(1 for v in adv if v == 0),
    }


def check_inputs() -> dict[str, Any]:
    assert sha256(CONFIG) == EXPECTED_CONFIG
    assert sha256(DATA) == EXPECTED_DATA
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    assert cfg["execution"]["fill_model"] == "next_open"
    capture = json.loads(CAPTURE.read_text(encoding="utf-8"))
    assert len(capture["db_snapshot_sha"]) == 64
    assert capture["api"]["fill_model"] == "signal_price"
    return {"config": EXPECTED_CONFIG, "data": EXPECTED_DATA, "snapshot": sha256(SNAPSHOT)}


def check_saved(payload: dict[str, Any], got: dict[str, Any]) -> None:
    saved = payload["result"]
    for key in (
        "ops", "missing_bars", "signal_matches", "next_matches", "signal_only", "next_only",
        "both", "neither", "trigger_before_entry", "paper_net", "next_net", "delta",
        "per_op", "paper_pf_usd", "next_pf_usd", "paper_pf_r", "next_pf_r", "entry_adv_mean",
        "ticks_mean", "ticks_median", "entry_adv_better", "entry_adv_worse", "entry_adv_equal",
    ):
        assert saved[key] == got[key], f"{key}: {saved[key]} != {got[key]}"
    assert got["ops"] == 235
    assert got["signal_matches"] == 235
    assert got["next_matches"] == 4
    assert got["next_only"] == 0
    assert got["neither"] == 0
    assert got["missing_bars"] == 0
    assert got["trigger_before_entry"] == 235
    assert got["paper_net"] == 14445.62
    assert got["next_net"] == -284.88
    assert got["delta"] == 14730.5
    assert got["per_op"] == 62.68
    assert got["paper_pf_usd"] == 1.2277
    assert got["next_pf_usd"] == 0.9959
    assert got["paper_pf_r"] == 1.2159
    assert got["next_pf_r"] == 0.9866


def check_report(payload: dict[str, Any]) -> None:
    text = REPORT.read_text(encoding="utf-8")
    assert text.splitlines()[0] == "**El 8765 en papel llena con `signal_price`, no con `next_open`.**"
    for needle in ("235/235", "4/235", "14.730,50", "62,68", "1,2277", "0,9959", "0,9866",
                   "misma clase", "harness de investigación", "No se puede usar la evidencia forward"):
        assert needle in text, needle
    assert "234" not in text
    assert not re.search(r"\bpendiente\b", text)


def check_sha() -> int:
    if not SHA_FILE.exists():
        return 0
    entries = 0
    for line in SHA_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        assert sha256(ROOT / rel.strip().lstrip("*")) == digest, rel
        entries += 1
    return entries


def main() -> int:
    inputs = check_inputs()
    rows = load_rows()
    assert len(rows) == 235
    assert all(row["mode"] == "paper" for row in rows)
    assert all(row["meta_obj"].get("config_sha256") == SNAPSHOT_CONFIG for row in rows)
    got = measure(rows, load_bars())
    payload = json.loads(RESULT.read_text(encoding="utf-8"))
    check_saved(payload, got)
    check_report(payload)
    sha_entries = check_sha()
    print(json.dumps({
        "ok": True,
        "inputs": inputs,
        "result": got,
        "report_bytes": REPORT.stat().st_size,
        "sha_entries": sha_entries,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
