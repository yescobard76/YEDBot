"""Trade journal: notes, tags, screenshot, R-multiple and weekly review."""

from __future__ import annotations

import csv
import shutil
from datetime import date
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.api import router
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.timeutil import timestamp_for

ROOT = Path(__file__).resolve().parents[1]
V1_FIXTURE = ROOT / "tests" / "fixtures" / "db" / "v1_real_yedbot.db"


def _trade(
    trade_id: str,
    *,
    exit_ts: int,
    pnl: float,
    r_multiple: float | None = 1.0,
    risk_amount: float = 75.0,
) -> dict:
    trade = {
        "id": trade_id,
        "mode": "paper",
        "signal_id": f"signal-{trade_id}",
        "symbol": "MNQ",
        "direction": "long",
        "qty": 1,
        "entry_ts": exit_ts - 3600,
        "entry_price": 20_000.0,
        "exit_ts": exit_ts,
        "exit_price": 20_050.0,
        "stop": 19_962.5,
        "target": 20_112.5,
        "pnl": pnl,
        "gross_pnl": pnl - 1.24,
        "fees": 1.24,
        "risk_amount": risk_amount,
        "signal_type": "ORB",
        "entry_reason": "journal test",
        "exit_reason": "take_profit" if pnl > 0 else "stop_loss",
        "duration_sec": 3600,
        "meta": {},
    }
    if r_multiple is not None:
        trade["r_multiple"] = r_multiple
    return trade


@pytest.fixture()
def store(tmp_path: Path):
    instance = Store(tmp_path / "journal.db")
    yield instance
    instance.close()


@pytest.fixture()
def engine(tmp_path: Path):
    instance_store = Store(tmp_path / "journal_api.db")
    instance_store.insert_trade(
        _trade(
            "t-loss",
            exit_ts=timestamp_for(date(2026, 12, 22), "10:00"),
            pnl=-75.0,
            r_multiple=-1.0,
        )
    )
    instance_store.insert_trade(
        _trade(
            "t-win",
            exit_ts=timestamp_for(date(2026, 12, 22), "11:00"),
            pnl=150.0,
            r_multiple=2.0,
        )
    )
    instance_store.insert_trade(
        _trade(
            "t-small",
            exit_ts=timestamp_for(date(2026, 12, 22), "12:00"),
            pnl=75.0,
            r_multiple=1.0,
        )
    )
    instance_store.insert_trade(
        _trade(
            "t-old",
            exit_ts=timestamp_for(date(2026, 12, 15), "10:00"),
            pnl=500.0,
            r_multiple=5.0,
        )
    )
    instance = TradingEngine(instance_store, Settings())
    yield instance
    instance_store.close()


@pytest.fixture()
def client(engine):
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    with TestClient(app) as instance:
        yield instance


def test_migration_adds_journal_columns_to_v1_database(tmp_path: Path) -> None:
    db_path = tmp_path / "v1.db"
    shutil.copy2(V1_FIXTURE, db_path)
    instance = Store(db_path)
    try:
        columns = {
            row[1] for row in instance._conn.execute("PRAGMA table_info(trades)")
        }
        assert {"notes", "tags", "screenshot"} <= columns
        versions = [
            row[0]
            for row in instance._conn.execute(
                "SELECT version FROM schema_migrations ORDER BY version"
            )
        ]
        assert versions == [1, 2, 3, 4, 5, 6, 7, 8]
        rows = instance.list_trades(limit=100)
        assert all(
            row["notes"] == "" and row["tags"] == [] and row["screenshot"] == ""
            for row in rows
        )
    finally:
        instance.close()


def test_store_updates_journal_and_normalises_tags(store: Store) -> None:
    store.insert_trade(_trade("t1", exit_ts=1000, pnl=150.0, r_multiple=2.0))

    updated = store.update_trade_journal(
        "t1",
        notes="  Entrada limpia  ",
        tags="error, Noticia, error,  ",
        screenshot="https://example.com/a.png",
    )
    assert updated is not None
    assert updated["notes"] == "Entrada limpia"
    assert updated["tags"] == ["error", "Noticia"]
    assert updated["screenshot"] == "https://example.com/a.png"
    assert store.get_trade("t1") == updated

    cleared = store.update_trade_journal("t1", tags=[], screenshot="")
    assert cleared is not None
    assert cleared["tags"] == []
    assert cleared["screenshot"] == ""
    assert cleared["notes"] == "Entrada limpia"

    assert store.update_trade_journal("missing", notes="x") is None
    with pytest.raises(ValueError):
        store.update_trade_journal("t1", screenshot="javascript:alert(1)")
    with pytest.raises(ValueError):
        store.update_trade_journal("t1", notes="x" * 5001)
    with pytest.raises(ValueError):
        store.update_trade_journal("t1", tags=[f"tag{i}" for i in range(21)])


def test_r_multiple_is_computed_when_missing(store: Store) -> None:
    store.insert_trade(
        _trade("computed", exit_ts=1000, pnl=150.0, r_multiple=None, risk_amount=75.0)
    )
    assert store.get_trade("computed")["r_multiple"] == 2.0

    store.insert_trade(
        _trade("zero", exit_ts=2000, pnl=-75.0, r_multiple=0.0, risk_amount=75.0)
    )
    assert store.get_trade("zero")["r_multiple"] == -1.0

    store.insert_trade(
        _trade("stored", exit_ts=3000, pnl=150.0, r_multiple=1.5, risk_amount=75.0)
    )
    assert store.get_trade("stored")["r_multiple"] == 1.5

    store._conn.execute("UPDATE trades SET r_multiple = 0 WHERE id = 'stored'")
    store._conn.commit()
    assert store.get_trade("stored")["r_multiple"] == 2.0


def test_api_reads_and_updates_journal(client) -> None:
    body = client.get("/api/trades/t-win").json()
    assert body["id"] == "t-win"
    assert body["notes"] == ""
    assert body["tags"] == []
    assert body["screenshot"] == ""
    assert body["r_multiple"] == 2.0

    response = client.patch(
        "/api/trades/t-win/journal",
        json={
            "notes": "Salida en objetivo",
            "tags": ["objetivo", "limpio"],
            "screenshot": "capturas/t-win.png",
        },
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["notes"] == "Salida en objetivo"
    assert updated["tags"] == ["objetivo", "limpio"]
    assert updated["screenshot"] == "capturas/t-win.png"

    partial = client.patch(
        "/api/trades/t-win/journal", json={"tags": "objetivo, error"}
    ).json()
    assert partial["tags"] == ["objetivo", "error"]
    assert partial["notes"] == "Salida en objetivo"
    assert partial["screenshot"] == "capturas/t-win.png"

    listed = client.get("/api/trades", params={"period": "all"}).json()
    item = next(row for row in listed["items"] if row["id"] == "t-win")
    assert item["notes"] == "Salida en objetivo"
    assert item["tags"] == ["objetivo", "error"]
    assert item["screenshot"] == "capturas/t-win.png"


def test_api_journal_errors(client) -> None:
    assert client.get("/api/trades/missing").status_code == 404
    assert (
        client.patch("/api/trades/missing/journal", json={"notes": "x"}).status_code
        == 404
    )
    assert (
        client.patch(
            "/api/trades/t-win/journal", json={"screenshot": "javascript:alert(1)"}
        ).status_code
        == 400
    )
    assert (
        client.patch(
            "/api/trades/t-win/journal", json={"notes": "x" * 5001}
        ).status_code
        == 400
    )


def test_csv_export_includes_journal(client) -> None:
    client.patch(
        "/api/trades/t-win/journal",
        json={
            "notes": "nota; con punto y coma",
            "tags": ["objetivo", "limpio"],
            "screenshot": "https://example.com/x.png",
        },
    )
    response = client.get("/api/trades/export.csv", params={"period": "all"})
    assert response.status_code == 200
    lines = response.content.decode("utf-8-sig").strip().splitlines()
    assert lines[0].split(";")[-3:] == ["Notas", "Etiquetas", "Captura"]
    rows = list(csv.reader(lines[1:], delimiter=";"))
    win = next(row for row in rows if row[9] == "150.00")
    assert win[-3:] == [
        "nota; con punto y coma",
        "objetivo, limpio",
        "https://example.com/x.png",
    ]


def test_tag_stats_endpoint_groups_by_tag_and_computes_metrics(client) -> None:
    client.patch("/api/trades/t-loss/journal", json={"tags": ["fomo", "error"]})
    client.patch("/api/trades/t-win/journal", json={"tags": "plan, fomo"})
    client.patch("/api/trades/t-small/journal", json={"tags": ["plan"]})
    client.patch("/api/trades/t-old/journal", json={"tags": ["plan", "news"]})

    response = client.get("/api/journal/tags")
    assert response.status_code == 200
    tags = response.json()["tags"]
    assert [item["tag"] for item in tags] == ["plan", "fomo", "error", "news"]
    by_tag = {item["tag"]: item for item in tags}
    assert by_tag["plan"] == {
        "tag": "plan",
        "trades": 3,
        "wins": 3,
        "losses": 0,
        "win_rate": 100.0,
        "net_pnl": 725.0,
        "profit_factor": None,
        "avg_r": 2.67,
    }
    assert by_tag["fomo"] == {
        "tag": "fomo",
        "trades": 2,
        "wins": 1,
        "losses": 1,
        "win_rate": 50.0,
        "net_pnl": 75.0,
        "profit_factor": 2.0,
        "avg_r": 0.5,
    }
    assert by_tag["error"] == {
        "tag": "error",
        "trades": 1,
        "wins": 0,
        "losses": 1,
        "win_rate": 0.0,
        "net_pnl": -75.0,
        "profit_factor": 0.0,
        "avg_r": -1.0,
    }
    assert by_tag["news"] == {
        "tag": "news",
        "trades": 1,
        "wins": 1,
        "losses": 0,
        "win_rate": 100.0,
        "net_pnl": 500.0,
        "profit_factor": None,
        "avg_r": 5.0,
    }


def test_tag_stats_groups_case_insensitively_and_follows_journal_edits(client) -> None:
    client.patch("/api/trades/t-win/journal", json={"tags": ["FOMO", "Plan"]})
    client.patch("/api/trades/t-loss/journal", json={"tags": ["fomo", "error"]})

    tags = {item["tag"].lower(): item for item in client.get("/api/journal/tags").json()["tags"]}
    assert tags["fomo"]["trades"] == 2
    assert tags["fomo"]["net_pnl"] == 75.0
    assert tags["plan"]["trades"] == 1

    client.patch("/api/trades/t-win/journal", json={"tags": []})
    tags = {item["tag"].lower(): item for item in client.get("/api/journal/tags").json()["tags"]}
    assert "plan" not in tags
    assert tags["fomo"]["trades"] == 1
    assert tags["fomo"]["net_pnl"] == -75.0


def test_tag_stats_empty_database(tmp_path: Path) -> None:
    empty_store = Store(tmp_path / "empty_journal.db")
    empty_engine = TradingEngine(empty_store, Settings())
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = empty_engine
    try:
        with TestClient(app) as empty_client:
            response = empty_client.get("/api/journal/tags")
        assert response.status_code == 200
        assert response.json() == {"tags": []}
    finally:
        empty_store.close()


def test_weekly_review_summary_and_histogram(client) -> None:
    body = client.get("/api/journal/weekly", params={"week_of": "2026-12-23"}).json()
    assert body["week_start"] == "2026-12-21"
    assert body["week_end"] == "2026-12-27"
    assert body["trades"] == 3
    assert body["wins"] == 2
    assert body["losses"] == 1
    assert body["breakeven"] == 0
    assert body["win_rate"] == 66.67
    assert body["expectancy"] == 50.0
    assert body["expectancy_r"] == 0.67
    assert body["profit_factor"] == 3.0
    assert body["net_profit"] == 150.0
    assert body["max_drawdown"] == 75.0
    assert body["max_drawdown_pct"] == 0.3
    histogram = {bucket["label"]: bucket["count"] for bucket in body["r_histogram"]}
    assert histogram == {
        "<=-1R": 1,
        "-1R..0": 0,
        "0..1R": 0,
        "1R..2R": 1,
        "2R..3R": 1,
        ">=3R": 0,
    }

    empty = client.get("/api/journal/weekly", params={"week_of": "2026-12-30"}).json()
    assert empty["week_start"] == "2026-12-28"
    assert empty["week_end"] == "2027-01-03"
    assert empty["trades"] == 0
    assert empty["profit_factor"] is None
    assert empty["expectancy"] == 0.0
    assert empty["expectancy_r"] == 0.0
    assert sum(bucket["count"] for bucket in empty["r_histogram"]) == 0

    assert (
        client.get("/api/journal/weekly", params={"week_of": "nope"}).status_code
        == 400
    )
