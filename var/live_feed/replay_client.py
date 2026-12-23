"""Cliente de prueba: reenvía un día del CSV al puente, como haría NT8.

Sirve para validar el camino completo (HTTP -> diario -> sombra) sin datos en
vivo. Reintenta si el puente no responde y permite cortar y reanudar para
probar la reconexión. No escribe en la DB ni toca el motor.

Uso:
    python var/live_feed/replay_client.py --date 2026-06-17 --limit 400
    python var/live_feed/replay_client.py --date 2026-06-17 --skip 400
"""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
DEFAULT_CSV = "data/real/bars_mnq_nq_es_1m_2023_2026.csv"


def load_rows(csv_path: Path, day: str) -> list[dict]:
    rows: list[dict] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            symbol = (row.get("symbol") or "").upper()
            if symbol not in ("MNQ", "NQ", "ES"):
                continue
            ts = int(datetime.fromisoformat(row["timestamp"]).timestamp())
            if datetime.fromtimestamp(ts, ET).date().isoformat() != day:
                continue
            rows.append(
                {
                    "source": "csv-replay",
                    "symbol": symbol,
                    "contract": row["contract"],
                    "expiry": row.get("expiry") or "",
                    "ts_utc": ts,
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": float(row.get("volume") or 0),
                    "closed": True,
                }
            )
    rows.sort(key=lambda r: (r["ts_utc"], {"NQ": 0, "MNQ": 1, "ES": 2}[r["symbol"]]))
    return rows


def post(endpoint: str, payload: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        endpoint, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read())


def post_with_retry(endpoint: str, payload: dict, attempts: int = 5) -> dict:
    for attempt in range(attempts):
        try:
            return post(endpoint, payload)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == attempts - 1:
                raise
            time.sleep(min(2 ** attempt, 8))
    raise RuntimeError("sin respuesta del puente")


def main() -> int:
    parser = argparse.ArgumentParser(description="Reenvía un día del CSV al puente")
    parser.add_argument("--date", default="2026-06-17")
    parser.add_argument("--csv", default=DEFAULT_CSV)
    parser.add_argument("--endpoint", default="http://127.0.0.1:8781/v1/bars")
    parser.add_argument("--skip", type=int, default=0)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--sleep", type=float, default=0.0)
    args = parser.parse_args()

    rows = load_rows(Path(args.csv), args.date)
    rows = rows[args.skip:]
    if args.limit:
        rows = rows[: args.limit]
    sent = duplicates = rejected = 0
    for row in rows:
        result = post_with_retry(args.endpoint, row)
        sent += 1
        duplicates += int(result.get("duplicates") or 0)
        rejected += len(result.get("rejected") or [])
        if args.sleep:
            time.sleep(args.sleep)
    print(json.dumps({"sent": sent, "duplicates": duplicates, "rejected": rejected}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
