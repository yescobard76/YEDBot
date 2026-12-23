from __future__ import annotations

import hashlib
import importlib.util
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "var/forward_hora_filtro/tracker_forward_hora.py"
PREREG = ROOT / "reports/backtest/FORWARD_HORA_FILTRO_PREREG.md"
SEAL = ROOT / "var/forward_hora_filtro/PREREG_SHA256.txt"
CONFIG = ROOT / "profiles/live_8765/config.json"
ET = ZoneInfo("America/New_York")
CHICAGO = ZoneInfo("America/Chicago")
CONFIG_SHA = "bb8d00965d3bb847eeed156be832be2f0a77dfa951372b02b0ac5a11392a756c"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_tracker():
    spec = importlib.util.spec_from_file_location("tracker_forward_hora_test", TRACKER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def ts(year: int, month: int, day: int, hour: int, minute: int) -> int:
    return int(datetime(year, month, day, hour, minute, tzinfo=ET).timestamp())


def create_db(path: Path, rows: list[dict], *, config_sha: str) -> Path:
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE trades (id TEXT PRIMARY KEY, mode TEXT NOT NULL, signal_id TEXT NOT NULL, "
        "qty INTEGER NOT NULL, entry_ts INTEGER NOT NULL, entry_price REAL NOT NULL, "
        "exit_ts INTEGER NOT NULL, pnl REAL NOT NULL, gross_pnl REAL NOT NULL, fees REAL NOT NULL, "
        "risk_amount REAL NOT NULL, exit_reason TEXT NOT NULL, meta TEXT NOT NULL)"
    )
    for row in rows:
        base = {
            "mode": "paper", "qty": 1, "entry_price": 100.0, "pnl": 10.0,
            "gross_pnl": 10.0, "fees": 0.0, "risk_amount": 100.0,
            "exit_reason": "take_profit",
            "meta": json.dumps({"config_sha256": config_sha, "signal_entry": 99.75}),
        }
        base.update(row)
        conn.execute(
            "INSERT INTO trades (id,mode,signal_id,qty,entry_ts,entry_price,exit_ts,pnl,gross_pnl,"
            "fees,risk_amount,exit_reason,meta) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (base["id"], base["mode"], base["signal_id"], base["qty"], base["entry_ts"],
             base["entry_price"], base["exit_ts"], base["pnl"], base["gross_pnl"], base["fees"],
             base["risk_amount"], base["exit_reason"], base["meta"]),
        )
    conn.commit()
    conn.close()
    return path


def temp_config(tmp_path: Path, *, point_value: float = 2.0) -> tuple[Path, str]:
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"execution": {"point_value": point_value}}), encoding="utf-8")
    return path, sha(path)


def make_rows(count: int, *, start: int = 0, pnl: float = 10.0, hour: int = 13, prefix: str = "f") -> list[dict]:
    rows = []
    for i in range(count):
        entry = int((datetime(2026, 12, 15, hour, 30, tzinfo=ET) + timedelta(days=start + i)).timestamp())
        rows.append({
            "id": f"{prefix}{i:03d}",
            "signal_id": f"{prefix}-sig-{i:03d}",
            "entry_ts": entry,
            "exit_ts": entry + 900,
            "pnl": pnl,
            "gross_pnl": pnl,
        })
    return rows


def test_prereg_seal_and_config():
    assert SEAL.read_text(encoding="utf-8").strip().split()[0] == sha(PREREG)
    assert sha(CONFIG) == CONFIG_SHA
    module = load_tracker()
    assert module.CONFIG_SHA256 == "7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514"
    assert module.CUTOFF.isoformat() == "2026-12-14T00:00:00-05:00"
    assert module.DEADLINE.isoformat() == "2029-06-30T00:00:00-04:00"
    assert module.PF_GATE == 1.335
    assert module.MIN_FILTERED == 40
    assert module.FILTER_START_MINUTE == 780
    assert module.FILTER_END_MINUTE == 960


def test_filter_boundaries_and_timezones(tmp_path):
    module = load_tracker()
    cfg, cfg_sha = temp_config(tmp_path)
    db = tmp_path / "t.db"
    create_db(db, [
        {"id": "a", "signal_id": "a", "entry_ts": ts(2026, 12, 15, 12, 59), "exit_ts": ts(2026, 12, 15, 13, 30)},
        {"id": "b", "signal_id": "b", "entry_ts": ts(2026, 12, 15, 13, 0), "exit_ts": ts(2026, 12, 15, 13, 30)},
        {"id": "c", "signal_id": "c", "entry_ts": ts(2026, 12, 15, 15, 59), "exit_ts": ts(2026, 12, 15, 16, 30)},
        {"id": "d", "signal_id": "d", "entry_ts": ts(2026, 12, 15, 16, 0), "exit_ts": ts(2026, 12, 15, 16, 30)},
    ], config_sha=cfg_sha)
    rows, _ = module.read_source(db, cfg, now=datetime(2027, 1, 1, tzinfo=timezone.utc), config_sha=cfg_sha)
    assert [r["pasa_filtro"] for r in rows] == [False, True, True, False]
    assert rows[1]["entrada_et"] == "13:00:00"
    assert rows[1]["entrada_chicago"] == "12:00:00"


def test_cutoff_is_strict_and_open_trades_are_excluded(tmp_path):
    module = load_tracker()
    cfg, cfg_sha = temp_config(tmp_path)
    db = tmp_path / "t.db"
    cutoff = int(module.CUTOFF.timestamp())
    create_db(db, [
        {"id": "old", "signal_id": "old", "entry_ts": cutoff - 1, "exit_ts": cutoff + 600},
        {"id": "new", "signal_id": "new", "entry_ts": cutoff, "exit_ts": cutoff + 600},
        {"id": "open", "signal_id": "open", "entry_ts": cutoff + 60, "exit_ts": 0},
    ], config_sha=cfg_sha)
    rows, _ = module.read_source(db, cfg, now=datetime(2027, 1, 1, tzinfo=timezone.utc), config_sha=cfg_sha)
    assert [r["trade_id"] for r in rows] == ["new"]


def test_no_eligible_writes_header_only_and_is_idempotent(tmp_path):
    module = load_tracker()
    cfg, cfg_sha = temp_config(tmp_path)
    db = tmp_path / "t.db"
    create_db(db, [
        {"id": "historic", "signal_id": "hist", "entry_ts": ts(2023, 1, 10, 10, 0), "exit_ts": ts(2023, 1, 10, 11, 0)},
    ], config_sha=cfg_sha)
    db_hash = sha(db)
    out = tmp_path / "out"
    status = module.run(db_path=db, config_path=cfg, out_dir=out, status_md=tmp_path / "status.md",
                        now=datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc), config_sha=cfg_sha)
    assert status["status"] == "source_not_forward"
    assert status["source_forward"] is False
    csv = module.csv_bytes([])
    assert (out / "trades_forward.csv").read_bytes() == csv
    before = (out / "trades_forward.csv").read_bytes()
    status2 = module.run(db_path=db, config_path=cfg, out_dir=out, status_md=tmp_path / "status.md",
                         now=datetime(2026, 12, 15, 12, 5, tzinfo=timezone.utc), config_sha=cfg_sha)
    assert (out / "trades_forward.csv").read_bytes() == before
    assert status2["eligible_ops"] == 0
    assert sha(db) == db_hash


def test_forty_filtered_pass_and_csv_fields(tmp_path):
    module = load_tracker()
    cfg, cfg_sha = temp_config(tmp_path)
    db = tmp_path / "t.db"
    filtered = make_rows(40, pnl=10.0)
    filtered[0]["pnl"] = -1.0
    filtered[0]["gross_pnl"] = -1.0
    discarded = make_rows(10, start=0, pnl=-5.0, hour=10, prefix="d")
    discard_win = make_rows(5, start=10, pnl=5.0, hour=10, prefix="w")
    create_db(db, filtered + discarded + discard_win, config_sha=cfg_sha)
    out = tmp_path / "out"
    status = module.run(db_path=db, config_path=cfg, out_dir=out, status_md=tmp_path / "status.md",
                        now=datetime(2029, 7, 1, 6, 0, tzinfo=timezone.utc), config_sha=cfg_sha)
    assert status["status"] == "approved"
    assert status["filtered"]["ops"] == 40
    assert status["score"]["passed"] is True
    with (out / "trades_forward.csv").open(encoding="utf-8") as handle:
        rows = list(__import__("csv").DictReader(handle))
    assert len(rows) == 55
    first = next(r for r in rows if r["trade_id"] == "f000")
    assert first["slippage_usd"] == "0.50"
    assert first["pasa_filtro"] == "true"


def test_forty_filtered_fail_closes(tmp_path):
    module = load_tracker()
    cfg, cfg_sha = temp_config(tmp_path)
    db = tmp_path / "t.db"
    rows = make_rows(40, pnl=10.0)
    for r in rows[::2]:
        r["pnl"] = -10.0
        r["gross_pnl"] = -10.0
    create_db(db, rows, config_sha=cfg_sha)
    status = module.run(db_path=db, config_path=cfg, out_dir=tmp_path / "out", status_md=tmp_path / "status.md",
                        now=datetime(2029, 7, 1, 6, 0, tzinfo=timezone.utc), config_sha=cfg_sha)
    assert status["filtered"]["pf_net"] == 1.0
    assert status["status"] == "closed"
    assert status["score"]["passed"] is False


def test_pf_exactly_at_gate_passes_and_post_deadline_rows_do_not_change_it(tmp_path):
    module = load_tracker()
    cfg, cfg_sha = temp_config(tmp_path)
    db = tmp_path / "t.db"
    filtered = make_rows(40, pnl=13.35)
    for r in filtered[::2]:
        r["pnl"] = -10.0
        r["gross_pnl"] = -10.0
    discarded = make_rows(10, start=0, pnl=-10.0, hour=10, prefix="d")
    discard_win = make_rows(5, start=10, pnl=5.0, hour=10, prefix="w")
    after = make_rows(5, start=1000, pnl=-100.0, prefix="z")
    create_db(db, filtered + discarded + discard_win + after, config_sha=cfg_sha)
    status = module.run(db_path=db, config_path=cfg, out_dir=tmp_path / "out", status_md=tmp_path / "status.md",
                        now=datetime(2029, 12, 1, 6, 0, tzinfo=timezone.utc), config_sha=cfg_sha)
    assert status["filtered"]["pf_net"] == 1.335
    assert status["status"] == "approved"
    assert status["filtered"]["ops"] == 40
    assert status["eligible_ops"] == 60
    assert status["eligible_at_deadline"] == 55


def test_forty_before_deadline_does_not_score_early(tmp_path):
    module = load_tracker()
    cfg, cfg_sha = temp_config(tmp_path)
    db = tmp_path / "t.db"
    create_db(db, make_rows(40), config_sha=cfg_sha)
    status = module.run(db_path=db, config_path=cfg, out_dir=tmp_path / "out", status_md=tmp_path / "status.md",
                        now=datetime(2027, 6, 1, tzinfo=timezone.utc), config_sha=cfg_sha)
    assert status["status"] == "accumulating"
    assert status["score"] is None
    assert status["missing_filtered"] == 0


def test_less_than_forty_at_deadline_is_insufficient_sample(tmp_path):
    module = load_tracker()
    cfg, cfg_sha = temp_config(tmp_path)
    db = tmp_path / "t.db"
    create_db(db, make_rows(39), config_sha=cfg_sha)
    status = module.run(db_path=db, config_path=cfg, out_dir=tmp_path / "out", status_md=tmp_path / "status.md",
                        now=datetime(2029, 7, 1, 6, 0, tzinfo=timezone.utc), config_sha=cfg_sha)
    assert status["status"] == "insufficient_sample"
    assert status["missing_filtered"] == 1


def test_default_config_identity_rejects_current_config_without_writing(tmp_path):
    module = load_tracker()
    out = tmp_path / "out"
    try:
        module.run(
            db_path=tmp_path / "missing.db",
            config_path=CONFIG,
            out_dir=out,
            status_md=tmp_path / "status.md",
            now=datetime(2027, 1, 1, tzinfo=timezone.utc),
        )
    except module.TrackerError as exc:
        assert "SHA de config" in str(exc)
    else:
        raise AssertionError("current config should be rejected")
    assert not (out / "trades_forward.csv").exists()


def test_config_mismatch_fails_without_writing(tmp_path):
    module = load_tracker()
    cfg, _ = temp_config(tmp_path)
    db = tmp_path / "t.db"
    create_db(db, make_rows(1), config_sha="0" * 64)
    out = tmp_path / "out"
    try:
        module.run(db_path=db, config_path=cfg, out_dir=out, status_md=tmp_path / "status.md",
                   now=datetime(2027, 1, 1, tzinfo=timezone.utc), config_sha="0" * 64)
    except module.TrackerError:
        pass
    else:
        raise AssertionError("config mismatch no falló")
    assert not (out / "trades_forward.csv").exists()
