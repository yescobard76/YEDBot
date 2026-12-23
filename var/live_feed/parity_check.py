"""Paridad sombra contra el replay del mismo día.

Reejecuta un día del CSV por el mismo camino que usará la sombra (velas NQ/ES
cerradas -> ORBStrategy) y compara los ``signal_id`` con las operaciones que el
motor guardó ese día para la config sellada. Solo lee el CSV y la DB (mode=ro).

Uso:
    python var/live_feed/parity_check.py --date 2026-06-17
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from var.live_feed.shadow_core import ShadowCore, load_settings, write_json  # noqa: E402

ET = ZoneInfo("America/New_York")
DEFAULT_CSV = "data/real/bars_mnq_nq_es_1m_2023_2026.csv"
DEFAULT_DB = "profiles/live_8765/yedbot.db"
DEFAULT_CONFIG = "profiles/live_8765/config.json"
TARGET_HASH = "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"


def load_day(csv_path: Path, day: str) -> list[dict]:
    """Velas NQ y ES del día ET, ordenadas por hora."""
    rows: list[dict] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            symbol = (row.get("symbol") or "").upper()
            if symbol not in ("NQ", "ES"):
                continue
            ts = int(datetime.fromisoformat(row["timestamp"]).timestamp())
            if datetime.fromtimestamp(ts, ET).date().isoformat() != day:
                continue
            rows.append(
                {
                    "symbol": symbol,
                    "ts": ts,
                    "ts_et": datetime.fromtimestamp(ts, ET).strftime("%Y-%m-%d %H:%M:%S"),
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": float(row.get("volume") or 0),
                }
            )
    rows.sort(key=lambda r: (r["ts"], 0 if r["symbol"] == "NQ" else 1))
    return rows


def db_signals(db_path: Path, day: str, cfg_hash: str) -> list[dict]:
    start = int(datetime.fromisoformat(f"{day}T00:00:00").replace(tzinfo=ET).timestamp())
    end = start + 86400
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            "select signal_id, entry_ts, direction, entry_price from trades "
            "where entry_ts >= ? and entry_ts < ? "
            "and json_extract(meta,'$.config_sha256') = ? order by entry_ts",
            (start, end, cfg_hash),
        ).fetchall()
    finally:
        con.close()
    return [dict(r) for r in rows]


def main() -> int:
    parser = argparse.ArgumentParser(description="Paridad sombra vs replay")
    parser.add_argument("--date", default="2026-06-17")
    parser.add_argument("--csv", default=DEFAULT_CSV)
    parser.add_argument("--db", default=DEFAULT_DB)
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--hash", default=TARGET_HASH)
    parser.add_argument("--report", default=str(HERE / "state" / "parity_report.json"))
    args = parser.parse_args()

    config_path = Path(args.config)
    settings = load_settings(config_path)
    core = ShadowCore(settings, config_path)
    bars = load_day(Path(args.csv), args.date)
    for bar in bars:
        core.feed(bar)
    shadow = list(core.signals.values())
    expected = db_signals(Path(args.db), args.date, args.hash)

    shadow_ids = {s["id"] for s in shadow}
    expected_ids = {r["signal_id"] for r in expected}
    matched = sorted(shadow_ids & expected_ids)
    missing = sorted(expected_ids - shadow_ids)
    extra = sorted(shadow_ids - expected_ids)
    report = {
        "date": args.date,
        "csv_bars": len(bars),
        "shadow_signals": len(shadow),
        "db_signals": len(expected),
        "matched": matched,
        "missing_in_shadow": missing,
        "extra_in_shadow": extra,
        "ok": bool(expected) and not missing,
        "note": "Solo lectura: la DB se abre en mode=ro y no se escribe nada.",
    }
    write_json(Path(args.report), report)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
