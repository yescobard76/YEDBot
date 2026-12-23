"""API del broker simulado: estado, conexión, reconciliación y desconexión."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.api import router
from server.broker import SimulatedBroker
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.models import Position, Signal


@pytest.fixture
def engine(tmp_path):
    store = Store(tmp_path / "broker-api.db")
    instance = TradingEngine(store, Settings())
    yield instance
    store.close()


@pytest.fixture
def client(engine):
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.engine = engine
    with TestClient(app) as instance:
        yield instance


def _local_position() -> Position:
    return Position(
        id="pos-1",
        symbol="MNQ",
        direction="long",
        qty=1,
        entry_price=100.0,
        entry_ts=1,
        stop=98.0,
        target=104.0,
        initial_stop=98.0,
        risk_amount=4.0,
        signal_id="sig-1",
        signal_type="ORB",
        entry_reason="test",
    )


def _signal() -> Signal:
    return Signal(
        id="sig-1",
        ts=1,
        direction="long",
        entry_price=100.0,
        stop=98.0,
        target=104.0,
        qty=1,
        risk_amount=4.0,
        signal_type="ORB",
        entry_reason="test",
        reference_level=100.0,
        breakout_level=100.0,
    )


def test_broker_status_starts_disconnected(client) -> None:
    response = client.get("/api/broker/status")

    assert response.status_code == 200
    assert response.json() == {
        "connected": False,
        "kind": None,
        "last_reconcile": None,
    }


def test_status_snapshot_exposes_broker(client, engine) -> None:
    body = client.get("/api/status").json()

    assert body["broker"] == {
        "connected": False,
        "kind": None,
        "last_reconcile": None,
    }
    assert engine.broker is None


def test_connect_simulated_broker_returns_reconcile_report(client, engine) -> None:
    response = client.post("/api/broker/connect", json={"kind": "simulated"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is True
    assert "Broker simulado conectado" in body["message"]
    assert body["broker"]["connected"] is True
    assert body["broker"]["kind"] == "simulated"
    assert body["report"]["ok"] is True
    assert body["report"]["mismatches"] == []
    assert body["report"]["positions"] == []
    assert body["report"]["orders"] == []
    assert isinstance(body["report"]["ts"], int)
    assert body["broker"]["last_reconcile"] == body["report"]

    assert isinstance(engine.broker, SimulatedBroker)
    assert engine.broker.connected is True
    assert engine.settings.mode == "paper"
    assert engine.settings.live.live_enabled is False
    assert any("Broker connected" in e["message"] for e in engine.store.list_events(limit=20))

    status = client.get("/api/broker/status").json()
    assert status["connected"] is True
    assert status["kind"] == "simulated"
    assert status["last_reconcile"]["ok"] is True
    assert client.get("/api/status").json()["broker"] == status


def test_connect_defaults_to_simulated(client, engine) -> None:
    response = client.post("/api/broker/connect", json={})

    assert response.status_code == 200, response.text
    assert response.json()["broker"]["kind"] == "simulated"
    assert engine.broker is not None


@pytest.mark.parametrize("kind", ["topstepx", "tradovate", "ibkr", "rithmic", "live", "real"])
def test_connect_rejects_real_brokers(client, engine, kind: str) -> None:
    response = client.post("/api/broker/connect", json={"kind": kind})

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "simulado" in detail
    assert "bloqueados" in detail
    assert engine.broker is None
    assert client.get("/api/broker/status").json()["connected"] is False


def test_connect_blocked_in_live_mode(client, engine) -> None:
    engine.settings.mode = "live"

    response = client.post("/api/broker/connect", json={"kind": "simulated"})

    assert response.status_code == 400
    assert "LIVE bloqueado" in response.json()["detail"]
    assert engine.broker is None


def test_connect_twice_returns_conflict(client, engine) -> None:
    first = client.post("/api/broker/connect", json={"kind": "simulated"})
    assert first.status_code == 200
    broker = engine.broker

    second = client.post("/api/broker/connect", json={"kind": "simulated"})

    assert second.status_code == 409
    assert "Ya hay un broker conectado" in second.json()["detail"]
    assert engine.broker is broker


def test_connect_reconciles_local_position_and_reports_mismatch(client, engine) -> None:
    engine.execution.position = _local_position()

    response = client.post("/api/broker/connect", json={"kind": "simulated"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["report"]["ok"] is False
    assert [m["kind"] for m in body["report"]["mismatches"]] == ["position_missing_at_broker"]
    assert body["report"]["mismatches"][0]["symbol"] == "MNQ"
    assert body["report"]["mismatches"][0]["order_id"] == "sig-1"
    assert body["report"]["positions"] == []
    assert body["report"]["orders"] == []
    assert "1 diferencia(s) corregida(s)" in body["message"]
    assert engine.execution.position is not None
    assert engine.execution.closed_trades == []
    assert any(
        e["level"] == "ERROR" and "kept open" in e["message"]
        for e in engine.store.list_events(limit=20)
    )
    status = client.get("/api/broker/status").json()
    assert status["last_reconcile"]["mismatches"][0]["kind"] == "position_missing_at_broker"


def test_connect_reconciles_pending_order_and_reports_mismatch(client, engine) -> None:
    engine.execution.arm(_signal())

    response = client.post("/api/broker/connect", json={"kind": "simulated"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert [m["kind"] for m in body["report"]["mismatches"]] == ["order_missing_at_broker"]
    assert body["report"]["mismatches"][0]["order_id"] == "sig-1"
    assert engine.execution.pending_entry is None
    assert engine.execution.pending_orders == []


def test_disconnect_detaches_broker(client, engine) -> None:
    assert client.post("/api/broker/connect", json={"kind": "simulated"}).status_code == 200

    response = client.post("/api/broker/disconnect")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is True
    assert body["message"] == "Broker desconectado"
    assert body["broker"]["connected"] is False
    assert body["broker"]["kind"] is None
    assert body["broker"]["last_reconcile"]["ok"] is True
    assert engine.broker is None
    assert any("Broker desconectado" in e["message"] for e in engine.store.list_events(limit=20))
    assert client.get("/api/broker/status").json()["connected"] is False
    assert client.get("/api/status").json()["broker"]["connected"] is False


def test_disconnect_without_broker_returns_error(client, engine) -> None:
    response = client.post("/api/broker/disconnect")

    assert response.status_code == 400
    assert response.json()["detail"] == "No hay broker conectado"
    assert engine.broker is None


def test_connect_does_not_touch_live_settings(client, engine) -> None:
    before = engine.settings.model_dump()

    assert client.post("/api/broker/connect", json={"kind": "simulated"}).status_code == 200

    after = engine.settings.model_dump()
    assert after == before
    assert after["mode"] == "paper"
    assert after["live"]["broker"] == "none"
    assert after["live"]["live_enabled"] is False
