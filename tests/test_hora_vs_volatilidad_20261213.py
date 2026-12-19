from __future__ import annotations

import hashlib
import importlib.util
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "var/hora_vs_volatilidad/hora_vs_volatilidad.py"
PRE = ROOT / "var/hora_vs_volatilidad/PREREGISTRO_HORA_VS_VOLATILIDAD_20261213.md"
CONFIG = ROOT / "profiles/live_8765/config.json"
TRADES = ROOT / "var/mes_micro/trades_MNQ.csv"
ET = ZoneInfo("America/New_York")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module():
    spec = importlib.util.spec_from_file_location("hora_vs_volatilidad", MODULE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def row(ts: int, net: float, hour: int, vol: float | None, sid: str | None = None) -> dict:
    entry = datetime.fromtimestamp(ts, ET).replace(hour=hour, minute=0, second=0, microsecond=0)
    return {
        "signal_id": sid or f"s{ts}", "signal_hour": hour, "entry_hour": hour,
        "filtered": hour in {13, 14, 15},
        "entry_ts": ts, "exit_ts": ts + 60, "entry_dt": entry,
        "exit_dt": entry.replace(minute=1), "duration_min": 1.0,
        "qty": 1, "gross": net + 2.0, "slip": 1.0, "fees": 1.0, "net": net,
        "risk": 400.0, "r": net / 400.0, "vol_60m": vol,
    }


def test_prereg_inputs_hashes():
    assert sha(PRE) == "4298cdba0674ac4417bb039d6c627371d1361de9a41d7b531ed6b16df6d873ad"
    assert sha(CONFIG) == "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
    assert sha(TRADES) == "996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440"


def test_metrics_keeps_r_and_usd():
    module = load_module()
    rows = [row(0, 100.0, 13, 1.0), row(100, -50.0, 10, 1.0, "s2")]
    m = module.metrics(rows)
    assert m["ops"] == 2
    assert m["wins"] == 1
    assert m["net"] == 50.0
    assert m["net_r"] == 0.125
    assert m["pf_r"] == round(0.25 / 0.125, 4)
    assert m["pf_usd"] == 2.0


def test_terciles_are_equal_count_and_sorted():
    module = load_module()
    rows = [row(i * 100, 0.0, 10 + (i % 3), float(i + 1), f"s{i:02d}") for i in range(9)]
    buckets = module.split_terciles(rows)
    assert [b["label"] for b in buckets] == ["bajo", "medio", "alto"]
    assert [len(b["rows"]) for b in buckets] == [3, 3, 3]
    assert max(r["vol_60m"] for r in buckets[0]["rows"]) <= min(r["vol_60m"] for r in buckets[1]["rows"])


def test_variant_is_strictly_above_frozen_median():
    module = load_module()
    rows = [row(0, 0.0, 13, 1.0, "a"), row(100, 0.0, 13, 2.0, "b"), row(200, 0.0, 13, 3.0, "c")]
    threshold, chosen = module.make_variant(rows)
    assert threshold == 2.0
    assert [r["signal_id"] for r in chosen] == ["c"]


def test_hour_control_fails_when_one_bucket_reverses():
    module = load_module()
    early = [row(i * 100, 100.0, 10, 1.0, f"e{i}") for i in range(2)]
    filt = [row(1000 + i * 100, -100.0, 13, 1.0, f"f{i}") for i in range(2)]
    assert module.hour_test(early + filt)["survives"] is False


def test_prev_window_excludes_entry_bar_and_future():
    module = load_module()
    day = datetime(2024, 1, 2, 9, 30, tzinfo=ET).date()
    base = int(datetime(2024, 1, 2, 9, 30, tzinfo=ET).timestamp())
    bars = []
    for i in range(4):
        ts = base + i * 60
        bars.append(module.Bar(ts, datetime.fromtimestamp(ts, ET), 100.0, 101.0, 99.0, 100.0, 10.0))
    got = module.prev_bars_for(bars, base + 120, day)
    assert [b.ts for b in got] == [base, base + 60]
    assert all(b.ts < base + 120 for b in got)


def test_atr_ignores_current_session():
    module = load_module()
    daily = {}
    from datetime import date as date_cls
    for i in range(16):
        d = date_cls(2024, 1, 1)
        daily[date_cls.fromordinal(d.toordinal() + i)] = {"high": 100.0, "low": 90.0, "close": 95.0}
    current = date_cls.fromordinal(date_cls(2024, 1, 1).toordinal() + 16)
    first = module.atr_before(daily, current)
    daily[current] = {"high": 9999.0, "low": 0.0, "close": 1.0}
    second = module.atr_before(daily, current)
    assert first == second


def test_final_table_winners_first_then_losers():
    module = load_module()
    rows = [
        row(300, -10.0, 10, 1.0, "l1"),
        row(100, 20.0, 14, 1.0, "w1"),
        row(200, 30.0, 13, 1.0, "w2"),
    ]
    got = module.final_table(rows)
    assert [r["block"] for r in got] == ["Ganadoras", "Ganadoras", "Perdedoras"]
    assert [r["entry"] for r in got[:2]] == ["13:00", "14:00"]
    assert got[-1]["net"] == -10.0
