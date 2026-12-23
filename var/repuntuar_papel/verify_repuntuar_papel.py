"""Verificador independiente de la re-puntuación del paper 8765.

Reconstruye los P&L y las métricas desde el snapshot y las barras. Solo lectura.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from server.market.csv_data import CsvDataset, REQUIRED_SYMBOLS  # noqa: E402
from server.timeutil import et_date  # noqa: E402

OUT = Path(__file__).resolve().parent
SNAPSHOT = OUT / "trades_papel_20261213.csv"
RESULT = OUT / "resultados.json"
CAPTURE = OUT / "capture.json"
REPORT = ROOT / "reports/auditoria/REPUNTUAR_PAPEL_NEXT_OPEN_20261213.md"
CONFIG = ROOT / "profiles/live_8765/config.json"
DATA = ROOT / "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
PATCH = ROOT / "var/arreglo_fill/next_open.patch"
README = ROOT / "var/arreglo_fill/README.md"
SHA_FILE = OUT / "SHA256SUMS_REPUNTUAR_PAPEL.txt"

EXPECTED_CONFIG = "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
SNAPSHOT_CONFIG = "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
EXPECTED_DATA = "871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87"
EXPECTED_PATCH = "6b27c45781ed4a24363bcad04d0ec2c871e9cf68a761b334c83eb35deffd4ee6"
TICK = 0.25
POINT = 2.0
SLIP = 1
BUDGET = 400.0


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_snapshot() -> list[dict[str, Any]]:
    rows = []
    with SNAPSHOT.open(newline="", encoding="utf-8") as fh:
        for raw in csv.DictReader(fh):
            row = dict(raw)
            for key in ("qty", "entry_ts", "exit_ts"):
                row[key] = int(float(row[key]))
            for key in ("entry_price", "exit_price", "stop", "target", "pnl",
                        "gross_pnl", "fees", "risk_amount"):
                row[key] = float(row[key])
            row["meta_obj"] = json.loads(row["meta"])
            rows.append(row)
    return rows


@lru_cache(maxsize=1)
def load_bars() -> tuple[dict[int, Any], dict[str, Any]]:
    ds = CsvDataset.load(
        DATA, REQUIRED_SYMBOLS, series_mode="adjusted",
        exclude_roll_sessions=True, allow_holdout=False,
    )
    bars = {int(t["MNQ"].ts): t["MNQ"] for t in ds.bars}
    by_day = {}
    prev = {}
    last = None
    for ts, bar in sorted(bars.items()):
        day = et_date(ts).isoformat()
        by_day.setdefault(day, []).append(ts)
        if last is not None and et_date(last.ts).isoformat() == day:
            prev[ts] = last
        last = bar
    meta = {
        "sessions": len(by_day),
        "first_by_day": {d: min(v) for d, v in by_day.items()},
        "early_close": len((ds.manifest.get("session_validation") or {}).get("early_close_sessions") or []),
        "scheduled_early_close": len((ds.manifest.get("session_validation") or {}).get("scheduled_early_close_sessions") or []),
        "prev": prev,
    }
    return bars, meta


def pf(values: list[float]) -> float | None:
    gp = sum(v for v in values if v > 0)
    gl = -sum(v for v in values if v < 0)
    return round(gp / gl, 4) if gl else None


def dd(rows: list[dict[str, Any]], key: str) -> tuple[float, float]:
    cum = peak = worst = 0.0
    for row in sorted(rows, key=lambda r: (r["exit_ts"], r["entry_ts"], r["signal_id"])):
        cum += float(row[key])
        peak = max(peak, cum)
        worst = max(worst, peak - cum)
    return round(cum, 4), round(worst, 4)


def metrics(rows: list[dict[str, Any]], pnl_key: str, r_key: str) -> dict[str, Any]:
    pnls = [float(r[pnl_key]) for r in rows]
    rs = [float(r[r_key]) for r in rows]
    net_r, dd_r = dd(rows, r_key)
    return {
        "ops": len(rows),
        "net": round(sum(pnls), 2),
        "pf_usd": pf(pnls),
        "net_r": net_r,
        "pf_r": pf(rs),
        "dd_r": dd_r,
        "avg_r": round(sum(rs) / len(rs), 4) if rs else None,
        "wins": sum(1 for v in pnls if v > 0),
        "losses": sum(1 for v in pnls if v < 0),
    }


def measure(rows: list[dict[str, Any]], bars: dict[int, Any], prev: dict[int, Any] | None = None) -> dict[str, Any]:
    prev = prev or {}
    enriched = []
    missing = 0
    cost_mismatch = 0
    cross_day = 0
    gaps = 0
    entry_delta = []
    for row in rows:
        bar = bars.get(row["entry_ts"])
        if bar is None:
            missing += 1
            continue
        sign = 1.0 if row["direction"] == "long" else -1.0
        qty = row["qty"]
        actual = row["entry_price"]
        next_fill = round((float(bar.open) + sign * SLIP * TICK) / TICK) * TICK
        pnl_next = round(row["pnl"] + sign * (actual - next_fill) * POINT * qty, 2)
        # Comprobación contable de la fila original: bruto menos fees.
        gross = sign * (row["exit_price"] - actual) * POINT * qty
        if abs(round(gross - row["fees"], 2) - row["pnl"]) > 0.02:
            cost_mismatch += 1
        risk = row["risk_amount"]
        item = dict(row)
        item["pnl_actual"] = row["pnl"]
        item["pnl_next"] = pnl_next
        item["r_actual"] = row["pnl"] / risk if risk else 0.0
        item["r_next"] = pnl_next / risk if risk else 0.0
        enriched.append(item)
        entry_delta.append(round(-sign * (actual - next_fill) * POINT * qty, 2))
        trigger = int(row["meta_obj"].get("trigger_ts") or 0)
        if trigger and et_date(trigger).isoformat() != et_date(row["entry_ts"]).isoformat():
            cross_day += 1
        # Hueco de barras en la entrada: se compara con la barra anterior del día.
        prior = prev.get(row["entry_ts"])
        if prior is not None and row["entry_ts"] - prior.ts > 60:
            gaps += 1
    actual = metrics(enriched, "pnl_actual", "r_actual")
    nxt = metrics(enriched, "pnl_next", "r_next")
    return {
        "ops": len(enriched),
        "missing_bars": missing,
        "cost_mismatch": cost_mismatch,
        "cross_day": cross_day,
        "gaps": gaps,
        "paper": actual,
        "next_open": nxt,
        "delta_net": round(actual["net"] - nxt["net"], 2),
        "delta_per_op": round((actual["net"] - nxt["net"]) / len(enriched), 2) if enriched else None,
        "net_1r_400": {
            "paper": round(actual["net_r"] * BUDGET, 2),
            "next_open": round(nxt["net_r"] * BUDGET, 2),
        },
        "entry_delta_total": round(sum(entry_delta), 2),
        "entry_delta_better": sum(1 for v in entry_delta if v > 0),
        "entry_delta_worse": sum(1 for v in entry_delta if v < 0),
        "entry_delta_equal": sum(1 for v in entry_delta if v == 0),
    }


def check_inputs() -> dict[str, str]:
    assert sha256(CONFIG) == EXPECTED_CONFIG
    assert sha256(DATA) == EXPECTED_DATA
    assert sha256(PATCH) == EXPECTED_PATCH
    assert json.loads(CONFIG.read_text(encoding="utf-8"))["execution"]["fill_model"] == "next_open"
    assert PATCH.read_text(encoding="utf-8").count("@@ -") == 1
    assert "-    \"fill_model\": \"signal_price\"" in PATCH.read_text(encoding="utf-8")
    assert "+    \"fill_model\": \"next_open\"" in PATCH.read_text(encoding="utf-8")
    check = subprocess.run(
        ["git", "apply", "-R", "--check", "--ignore-whitespace", str(PATCH.relative_to(ROOT))],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert check.returncode == 0, check.stderr
    return {"config": EXPECTED_CONFIG, "data": EXPECTED_DATA, "patch": EXPECTED_PATCH, "snapshot": sha256(SNAPSHOT)}


def check_saved(payload: dict[str, Any], got: dict[str, Any]) -> None:
    saved = payload["result"]
    for key in ("ops", "missing_bars", "paper", "next_open", "delta_net", "delta_per_op",
                "net_1r_400", "entry_delta_total", "entry_delta_better", "entry_delta_worse",
                "entry_delta_equal", "cross_day", "gaps"):
        assert saved[key] == got[key], f"{key}: {saved[key]} != {got[key]}"
    assert got["ops"] == 244
    assert got["missing_bars"] == 0
    assert got["cost_mismatch"] == 0
    assert got["paper"] == {"ops": 244, "net": 14621.78, "pf_usd": 1.219, "net_r": 28.2712,
                            "pf_r": 1.2078, "dd_r": 10.9868, "avg_r": 0.1159,
                            "wins": 104, "losses": 140}
    assert got["next_open"] == {"ops": 244, "net": -637.72, "pf_usd": 0.9912, "net_r": -2.6561,
                               "pf_r": 0.982, "dd_r": 20.3848, "avg_r": -0.0109,
                               "wins": 100, "losses": 144}
    assert got["delta_net"] == 15259.5
    assert got["delta_per_op"] == 62.54
    assert got["net_1r_400"] == {"paper": 11308.48, "next_open": -1062.44}
    assert got["entry_delta_total"] == 15259.5
    assert got["entry_delta_better"] == 167
    assert got["entry_delta_worse"] == 73
    assert got["entry_delta_equal"] == 4
    assert got["cross_day"] == 0
    assert got["gaps"] == 0


def check_report(payload: dict[str, Any]) -> None:
    text = REPORT.read_text(encoding="utf-8")
    assert text.splitlines()[0].startswith("**El papel tal cual registra 14.621,78 USD")
    for needle in ("244 operaciones", "14.621,78", "-637,72", "15.259,50", "1,2190",
                   "0,9912", "1,2078", "0,9820", "10,9868", "20,3848", "estas 244",
                   "no es seguro aplicarlo solo"):
        assert needle in text, needle
    assert "242" not in text
    assert "**Chequeo:** `pendiente`" not in text


def check_sha() -> int:
    if not SHA_FILE.exists():
        return 0
    count = 0
    for line in SHA_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        assert sha256(ROOT / rel.strip().lstrip("*")) == digest, rel
        count += 1
    return count


def main() -> int:
    inputs = check_inputs()
    rows = load_snapshot()
    assert len(rows) == 244
    assert all(r["mode"] == "paper" for r in rows)
    assert all(r["meta_obj"].get("config_sha256") == SNAPSHOT_CONFIG for r in rows)
    bars, meta = load_bars()
    got = measure(rows, bars, meta.get("prev"))
    payload = json.loads(RESULT.read_text(encoding="utf-8"))
    check_saved(payload, got)
    check_report(payload)
    print(json.dumps({
        "ok": True,
        "inputs": inputs,
        "result": got,
        "sessions": meta["sessions"],
        "early_close": meta["early_close"],
        "sha_entries": check_sha(),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
