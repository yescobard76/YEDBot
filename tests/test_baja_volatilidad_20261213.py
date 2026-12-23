from __future__ import annotations

import hashlib
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "var/baja_volatilidad/baja_volatilidad.py"
PRE = ROOT / "var/baja_volatilidad/PREREGISTRO_BAJA_VOLATILIDAD_20261213.md"
CONFIG = ROOT / "profiles/live_8765/config.json"
TRADES_MNQ = ROOT / "var/mes_micro/trades_MNQ.csv"
TRADES_NQ = ROOT / "var/mes_micro/trades_NQ.csv"
TRADES_MES = ROOT / "var/mes_micro/trades_MES.csv"
ET = ZoneInfo("America/New_York")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module():
    spec = importlib.util.spec_from_file_location("baja_volatilidad", MODULE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def row(ts: int, net: float, hour: int, vol: float | None, sid: str) -> dict:
    entry = datetime.fromtimestamp(ts, ET).replace(hour=hour, minute=0, second=0, microsecond=0)
    return {
        "instrument": "MNQ", "signal_id": sid, "entry_ts": ts, "exit_ts": ts + 60,
        "entry_dt": entry, "exit_dt": entry.replace(minute=1), "entry_hour": hour, "signal_hour": hour,
        "year": 2024, "qty": 1, "gross": net + 2.0, "slip": 1.0, "fees": 1.0,
        "net": net, "risk": 400.0, "r": net / 400.0, "duration_min": 1.0,
        "filtered": hour in {13, 14, 15}, "vol_60m": vol,
    }


def test_prereg_and_inputs_hashes():
    assert sha(PRE) == "f37de2c36533fa10ef1a13f72c5769b361ac5401aa62cd58923077fb623563d2"
    assert sha(CONFIG) == "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"
    assert sha(TRADES_MNQ) == "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"
    assert sha(TRADES_NQ) == "7d9773afa4364b2f07922e3e7a1ff9e7d983bbe0bb5a6897bb69001547bb4da6"
    assert sha(TRADES_MES) == "320bc3aa3a006a579ae58bf8fd8d6b7670cd1ca3e9aa0ddef6631386a998b0d1"


def test_variant_is_strictly_below_frozen_threshold():
    module = load_module()
    assert module.THRESHOLD == 0.0365940473251325
    rows = [
        row(0, 10.0, 10, 0.03, "a"),
        row(100, 10.0, 10, 0.0365940473251325, "b"),
        row(200, 10.0, 10, 0.05, "c"),
    ]
    for r in rows:
        r["in_variant"] = r["vol_60m"] < module.THRESHOLD
    assert [r["signal_id"] for r in rows if r["in_variant"]] == ["a"]


def test_terciles_and_direction():
    module = load_module()
    rows = [row(i * 100, 10.0 if i < 3 else -10.0, 10, float(i + 1), f"s{i}") for i in range(9)]
    buckets = module.terciles(rows)
    assert [b["label"] for b in buckets] == ["bajo", "medio", "alto"]
    assert [len(b["rows"]) for b in buckets] == [3, 3, 3]
    assert module.direction(1.2, 0.8) == "low_better"
    assert module.direction(0.8, 1.2) == "high_better"


def test_metrics_and_final_table_order():
    module = load_module()
    rows = [row(300, -10.0, 10, 0.03, "l"), row(100, 20.0, 14, 0.03, "w1"), row(200, 30.0, 13, 0.03, "w2")]
    m = module.metrics(rows)
    assert m["ops"] == 3 and m["wins"] == 2
    assert m["net"] == 40.0
    got = module.final_table(rows)
    assert [r["block"] for r in got] == ["Ganadoras", "Ganadoras", "Perdedoras"]
    assert [r["entry"] for r in got[:2]] == ["13:00", "14:00"]
    assert got[-1]["net"] == -10.0


def test_results_lock_variant_counts_direction_and_status():
    payload = json.loads((ROOT / "var/baja_volatilidad/resultados.json").read_text(encoding="utf-8"))
    assert payload["threshold"] == 0.0365940473251325
    assert payload["mnq"]["variant"]["ops"] == 148
    assert payload["validation"]["NQ"]["variant"]["ops"] == 20
    assert payload["validation"]["MES"]["variant"]["ops"] == 319
    assert payload["validation"]["NQ"]["direction"] == "high_better"
    assert payload["validation"]["MES"]["direction"] == "high_better"
    assert payload["validation"]["NQ"]["monotonic"] == "no"
    assert payload["validation"]["MES"]["monotonic"] == "high"
    assert payload["status"] == "cerrar"


def test_vol_window_excludes_entry_and_future_bars():
    module = load_module()
    base = int(datetime(2024, 1, 2, 10, 0, tzinfo=ET).timestamp())
    bars = []
    for i in range(30):
        ts = base - (30 - i) * 60
        bars.append(module.Bar(ts, datetime.fromtimestamp(ts, ET), 100.0, 100.2, 99.8, 100.0 + (i % 2) * 0.1, 1.0))
    r = row(base, 10.0, 10, None, "x")
    r["entry_dt"] = datetime.fromtimestamp(base, ET)
    module.enrich([r], bars)
    first = r["vol_60m"]
    bars.append(module.Bar(base, datetime.fromtimestamp(base, ET), 100.0, 9999.0, 0.0, 9999.0, 1.0))
    module.enrich([r], bars)
    assert first == r["vol_60m"]
    assert first is not None
