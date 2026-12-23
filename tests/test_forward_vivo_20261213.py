"""Monitor de la compuerta forward. Usa una DB sintética, nunca la muestra 244."""

from __future__ import annotations

import importlib.util
import json
import sqlite3
from datetime import date
from pathlib import Path

from server.timeutil import timestamp_for

ROOT = Path(__file__).resolve().parents[1]
MONITOR = ROOT / "var/forward_vivo/monitor_forward.py"
PREREG = ROOT / "var/forward_vivo/preregistro.json"
SEAL = ROOT / "var/forward_vivo/preregistro.sha256"

SCHEMA = """
CREATE TABLE trades (
 id TEXT, mode TEXT, signal_id TEXT, symbol TEXT, direction TEXT,
 qty INTEGER, entry_ts INTEGER, entry_price REAL, exit_ts INTEGER,
 exit_price REAL, stop REAL, target REAL, pnl REAL, gross_pnl REAL,
 fees REAL, r_multiple REAL, risk_amount REAL, signal_type TEXT,
 entry_reason TEXT, exit_reason TEXT, duration_sec INTEGER,
 mfe_r REAL, mae_r REAL, mfe_usd REAL, mae_usd REAL,
 open_drawdown REAL, contract TEXT, expiry TEXT, meta TEXT
)
"""


def load_monitor():
    spec = importlib.util.spec_from_file_location("monitor_forward_test", MONITOR)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def insert(
    con,
    rowid: int,
    entry: int,
    trigger: int,
    pnl: float,
    fees: float,
    config: str,
    r: float,
    entry_price: float = 100.0,
    signal_entry: float | None = None,
    qty: int = 1,
) -> None:
    extra = {"signal_entry": signal_entry} if signal_entry is not None else {}
    meta = json.dumps({"trigger_ts": trigger, "config_sha256": config, **extra})
    con.execute(
        "INSERT INTO trades (rowid,id,mode,signal_id,symbol,direction,qty,entry_ts,entry_price,exit_ts,exit_price,"
        "stop,target,pnl,gross_pnl,fees,r_multiple,risk_amount,signal_type,entry_reason,exit_reason,"
        "duration_sec,mfe_r,mae_r,mfe_usd,mae_usd,open_drawdown,contract,expiry,meta) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            rowid, f"id-{rowid}", "paper", f"sig-{rowid}", "MNQ", "long", qty,
            entry, entry_price, entry + 60, 101.0, 99.0, 120.0, pnl, pnl + fees, fees,
            r, 400.0, "ORB", "test", "take_profit", 60, 1.0, 0.0, 100.0, 0.0,
            0.0, "MNQ", "2026-03", meta,
        ),
    )


def test_monitor_separa_antiguas_y_avisa():
    monitor = load_monitor()
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    d1 = date(2026, 1, 2)
    d2 = date(2026, 1, 5)
    # 1 y 300: config vieja. 301-303: nuevas.
    insert(con, 1, timestamp_for(d1, "09:31"), timestamp_for(d1, "09:30"), 100.0, 2.0, monitor.LEGACY_CONFIG, 1.0)
    insert(con, 300, timestamp_for(d1, "09:31"), timestamp_for(d1, "09:30"), 100.0, 2.0, monitor.LEGACY_CONFIG, 1.0)
    insert(con, 301, timestamp_for(d1, "09:31"), timestamp_for(d1, "09:30"), 100.0, 2.0, monitor.NEW_CONFIG, 1.0)
    insert(con, 302, timestamp_for(d1, "09:45"), timestamp_for(d1, "09:30"), -50.0, 2.0, monitor.NEW_CONFIG, -0.5)
    insert(con, 303, timestamp_for(d2, "09:30"), timestamp_for(d1, "15:50"), 50.0, 2.0, monitor.NEW_CONFIG, 0.25)

    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    result = monitor.analyse(con, prereg, [])
    assert len(result["new"]) == 3
    assert result["old_counts"]["total"] == 2
    assert result["old_counts"]["config_7061"] == 2
    assert result["state"] == "ROJO"
    assert any(">5 min" in warning for warning in result["warnings"])
    assert any("cruce de día" in warning for warning in result["warnings"])
    assert result["metrics"]["n"] == 3
    assert result["metrics"]["net_usd"] == 100.0
    assert result["metrics"]["delayed_gt_5m"] == 2
    assert result["metrics"]["cross_day"] == 1


def test_monitor_es_idempotente_y_no_mezcla(tmp_path):
    monitor = load_monitor()
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    d1 = date(2026, 1, 2)
    insert(con, 1, timestamp_for(d1, "09:31"), timestamp_for(d1, "09:30"), 100.0, 2.0, monitor.LEGACY_CONFIG, 1.0)
    insert(con, 301, timestamp_for(d1, "09:31"), timestamp_for(d1, "09:30"), 100.0, 2.0, monitor.NEW_CONFIG, 1.0)
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    result = monitor.analyse(con, prereg, [])
    monitor.write_outputs(result, tmp_path)
    first_csv = (tmp_path / "estado.csv").read_bytes()
    first_summary = (tmp_path / "resumen.txt").read_bytes()
    monitor.write_outputs(result, tmp_path)
    assert (tmp_path / "estado.csv").read_bytes() == first_csv
    assert (tmp_path / "resumen.txt").read_bytes() == first_summary
    assert result["metrics"]["n"] == 1
    assert result["metrics"]["net_usd"] == 100.0
    assert result["old_counts"]["total"] == 1


def test_panel_solo_lectura(tmp_path):
    import importlib.util

    from fastapi.testclient import TestClient

    panel_path = ROOT / "var/forward_vivo/panel_readonly.py"
    spec = importlib.util.spec_from_file_location("panel_readonly_test", panel_path)
    panel = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(panel)

    db = tmp_path / "panel.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    d1 = date(2026, 1, 2)
    insert(con, 1, timestamp_for(d1, "09:31"), timestamp_for(d1, "09:30"), 100.0, 2.0, panel.monitor.LEGACY_CONFIG, 1.0)
    insert(
        con, 300, timestamp_for(d1, "09:31"), timestamp_for(d1, "09:30"),
        100.0, 2.0, panel.monitor.NEW_CONFIG, 1.0,
        entry_price=102.0, signal_entry=100.0, qty=2,
    )
    con.commit()
    con.close()

    app = panel.build_app(PREREG, SEAL, db, tmp_path / "sin_activacion.json")
    client = TestClient(app)
    page = client.get("/")
    assert page.status_code == 200
    assert "SOLO LECTURA" in page.text
    assert "/ 40" in page.text
    assert "disabled" in page.text
    assert "onclick" not in page.text.lower()
    assert client.post("/").status_code == 405
    assert client.post("/api/bot/start").status_code == 405
    assert client.get("/api/bot/start").status_code in (404, 405)
    methods = set()
    for route in app.routes:
        route_methods = getattr(route, "methods", None)
        if route_methods:
            methods |= set(route_methods)
    assert methods <= {"GET", "HEAD"}
    data = client.get("/api/forward")
    assert data.status_code == 200
    assert data.json()["read_only"] is True
    assert data.json()["metrics"]["n"] == 1
    payload = data.json()["new"][0]
    # long: (102.0 - 100.0) / 0.25 = 8 ticks; 8 * 0.5 $/tick * 2 contratos = 8.0 $
    assert payload["slippage_ticks"] == 8.0
    assert payload["slippage_usd"] == 8.0
    assert payload["duration_sec"] == 60
    assert payload["gross_pnl"] == 102.0
    assert "+8.00 tk / +8.00 $" in page.text


def test_panel_error_page_when_db_missing(tmp_path):
    import importlib.util

    from fastapi.testclient import TestClient

    panel_path = ROOT / "var/forward_vivo/panel_readonly.py"
    spec = importlib.util.spec_from_file_location("panel_readonly_error_test", panel_path)
    panel = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(panel)

    app = panel.build_app(PREREG, SEAL, tmp_path / "missing.db", tmp_path / "sin_activacion.json")
    client = TestClient(app)
    page = client.get("/")
    assert page.status_code == 200
    assert "SOLO LECTURA" in page.text
    assert "No se pudo leer el estado" in page.text
    assert "ROJO" in page.text
    assert client.get("/api/forward").status_code == 503


def test_sello_preregistro():
    monitor = load_monitor()
    assert monitor.sha256(PREREG) == SEAL.read_text(encoding="utf-8").split()[0]
    data = json.loads(PREREG.read_text(encoding="utf-8"))
    assert data["sample"]["minimum_new_ops"] == 40
    assert data["outcomes"]["PASS"].startswith("n >= 40")
    assert data["sealed_at_utc"] == "2026-12-14T02:15:00Z"
