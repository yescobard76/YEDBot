"""Control del motor: reanudar exige una tarea de replay viva."""

from __future__ import annotations

import asyncio

import pytest

from server.config import Settings
from server.db import Store
from server.engine import TradingEngine


class _TaskStub:
    def __init__(self, done: bool) -> None:
        self._done = done

    def done(self) -> bool:
        return self._done


class _ExhaustedFeed:
    """Feed que devuelve `None` a la primera: replay terminado."""

    async def next_tick(self):
        return None


@pytest.fixture
def engine(tmp_path):
    store = Store(tmp_path / "control.db")
    instance = TradingEngine(store, Settings())
    yield instance
    store.close()


def test_resume_rejects_without_loop_task(engine: TradingEngine) -> None:
    engine.status = "paused"
    engine._task = None

    ok, message = engine.resume()

    assert ok is False
    assert "Iniciar" in message
    assert engine.status == "stopped"
    assert not any("Motor reanudado" in e["message"] for e in engine.store.list_events(limit=20))


def test_resume_rejects_when_loop_task_finished(engine: TradingEngine) -> None:
    engine.status = "paused"
    engine._task = _TaskStub(done=True)

    ok, message = engine.resume()

    assert ok is False
    assert "Iniciar" in message
    assert engine.status == "stopped"
    assert not any("Motor reanudado" in e["message"] for e in engine.store.list_events(limit=20))


def test_resume_accepts_live_loop_task(engine: TradingEngine) -> None:
    engine.status = "paused"
    engine._task = _TaskStub(done=False)

    ok, message = engine.resume()

    assert ok is True
    assert message == "Motor reanudado"
    assert engine.status == "running"
    assert any("Motor reanudado" in e["message"] for e in engine.store.list_events(limit=20))


def _broadcast_spy(monkeypatch, engine: TradingEngine) -> dict:
    """Captura el kv tal como está en el instante del broadcast."""
    seen: dict = {}
    original = engine._broadcast

    def spy() -> None:
        seen["kv"] = engine.store.get_kv("engine_state")
        original()

    monkeypatch.setattr(engine, "_broadcast", spy)
    return seen


def _snapshot_from(queue) -> dict:
    # La cola recibe también los eventos de `_emit`; se busca el snapshot.
    snapshots: list[dict] = []
    while not queue.empty():
        payload = queue.get_nowait()
        if payload.get("type") == "snapshot":
            snapshots.append(payload["data"])
    assert snapshots, "no se recibió ningún snapshot"
    return snapshots[-1]


def test_stop_persists_stopped_before_broadcast(monkeypatch, engine: TradingEngine) -> None:
    engine.store.set_kv("engine_state", {"status": "running"})
    engine.status = "running"
    seen = _broadcast_spy(monkeypatch, engine)
    queue = engine.subscribe()

    ok, message = asyncio.run(engine.stop())

    assert ok is True
    assert message == "Motor detenido"
    assert engine.status == "stopped"
    assert engine.store.get_kv("engine_state")["status"] == "stopped"
    assert seen["kv"]["status"] == "stopped"
    assert _snapshot_from(queue)["status"] == "stopped"


def test_resume_without_task_persists_stopped_before_broadcast(monkeypatch, engine: TradingEngine) -> None:
    engine.store.set_kv("engine_state", {"status": "running"})
    engine.status = "paused"
    engine._task = None
    seen = _broadcast_spy(monkeypatch, engine)
    queue = engine.subscribe()

    ok, message = engine.resume()

    assert ok is False
    assert "Iniciar" in message
    assert engine.status == "stopped"
    assert engine.store.get_kv("engine_state")["status"] == "stopped"
    assert seen["kv"]["status"] == "stopped"
    assert _snapshot_from(queue)["status"] == "stopped"


def test_startup_persists_stopped_state(tmp_path) -> None:
    """Al arrancar, un kv `running` viejo no puede sobrevivir al motor detenido."""
    store = Store(tmp_path / "startup.db")
    try:
        store.set_kv("engine_state", {"status": "running", "session_date": "2026-11-26"})

        engine = TradingEngine(store, Settings())

        assert engine.status == "stopped"
        state = store.get_kv("engine_state")
        assert state is not None
        assert state["status"] == "stopped", f"kv.engine_state quedó en {state['status']!r}"
    finally:
        store.close()


def test_end_of_data_persists_stopped_state(engine: TradingEngine) -> None:
    """Al agotarse el replay, el kv no puede quedarse en `running`."""
    engine.store.set_kv("engine_state", {"status": "running"})
    engine.status = "running"
    engine.feed = _ExhaustedFeed()

    asyncio.run(engine._loop())

    state = engine.store.get_kv("engine_state")
    assert engine.status == "stopped"
    assert state is not None
    assert state["status"] == "stopped"
    assert any("Fin de los datos" in e["message"] for e in engine.store.list_events(limit=20))
