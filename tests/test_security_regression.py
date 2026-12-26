"""Regresión de seguridad: login en todas las rutas /api, secretos y copia de seguridad."""

from __future__ import annotations

import io
import json
import zipfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Callable

import pytest
from fastapi import FastAPI, WebSocketDisconnect
from fastapi.testclient import TestClient

from server import config as config_module, lab_jobs, notify, update
from server.api import protect_http, router as api_router
from server.backup_api import router as backup_router
from server.broker import SimulatedBroker
from server.config import Settings
from server.db import Store
from server.engine import TradingEngine
from server.notify_api import router as notify_router
from server.security import add_security_headers
from server.timeutil import timestamp_for

TOKEN = "secret-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
TELEGRAM_SECRET = "123456:SECRET-TELEGRAM-ABCD"
NTFY_SECRET = "tk_secret_ntfy_1234"
ENV_NAMES = (
    "YED_AUTH_TOKEN",
    "YED_AUTH_USER",
    "YED_AUTH_PASSWORD",
    "YED_ALLOWED_HOSTS",
    "YED_ALLOWED_ORIGINS",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "NTFY_URL",
    "NTFY_TOKEN",
)
FIXTURE_CSV = (
    Path(__file__).resolve().parents[1]
    / "tests"
    / "fixtures"
    / "bars_mnq_nq_es_1m_3sessions.csv"
)
SESSIONS = (
    date(2025, 6, 2),
    date(2025, 6, 3),
    date(2025, 6, 4),
    date(2025, 6, 5),
    date(2025, 6, 6),
)
MONTE_CARLO_PAYLOAD = {
    "risk_per_trade": 100.0,
    "max_loss": 300.0,
    "profit_target": 600.0,
    "horizon_sessions": 5,
    "simulations": 10,
    "block_sessions": 1,
}


def _update_status() -> dict[str, Any]:
    return {
        "ok": True,
        "available": False,
        "current_commit": "aaaaaaa",
        "current_commit_full": "a" * 40,
        "latest_commit": "aaaaaaa",
        "latest_commit_full": "a" * 40,
        "behind": 0,
        "ahead": 0,
        "changes": [],
        "change_count": 0,
        "branch": "main",
        "dirty": False,
        "can_apply": False,
        "reason": None,
        "checked_at": 1766450000,
        "cached": False,
        "error": None,
    }


def _apply_result() -> dict[str, Any]:
    return {
        "ok": True,
        "updated": False,
        "previous_commit": "aaaaaaa",
        "current_commit": "aaaaaaa",
        "changes": [],
        "change_count": 0,
        "message": "Ya tienes la última versión.",
    }


@pytest.fixture(autouse=True)
def _isolated_env(tmp_path, monkeypatch):
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("YED_AUTH_TOKEN", TOKEN)
    monkeypatch.setenv("YED_HEALTH_MIN_FREE_MB", "1")
    monkeypatch.setattr(config_module, "CONFIG_PATH", tmp_path / "data" / "config.json")
    monkeypatch.setattr(notify, "NOTIFY_PATH", tmp_path / "data" / "notify.json")
    monkeypatch.setattr(update, "check_for_update", lambda **kwargs: _update_status())
    monkeypatch.setattr(update, "apply_update", lambda **kwargs: _apply_result())
    monkeypatch.setattr(update, "local_commit", lambda *args, **kwargs: "aaaaaaa")
    monkeypatch.setattr(update, "cached_status", lambda *args, **kwargs: None)
    notify.reset()
    update.clear_cache()
    lab_jobs.reset_runner()
    yield
    notify.reset()
    update.clear_cache()
    lab_jobs.reset_runner()


@pytest.fixture
def engine(tmp_path):
    store = Store(tmp_path / "security.db")
    instance = TradingEngine(store, Settings())
    yield instance
    store.close()


@pytest.fixture
def client(engine):
    app = FastAPI()
    app.middleware("http")(protect_http)
    app.middleware("http")(add_security_headers)
    app.include_router(api_router, prefix="/api")
    app.include_router(notify_router, prefix="/api")
    app.include_router(backup_router, prefix="/api")
    app.state.engine = engine
    with TestClient(app) as instance:
        yield instance


def _settings_payload(*, initial_capital: float = 25_000.0) -> dict[str, Any]:
    data = Settings().model_dump(mode="json")
    data["risk"]["initial_capital"] = initial_capital
    return data


def _make_zip(entries: dict[str, str | bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            data = content.encode("utf-8") if isinstance(content, str) else content
            archive.writestr(name, data)
    return buffer.getvalue()


def _upload(client: TestClient, payload: bytes):
    return client.post(
        "/api/backup/restore",
        headers=AUTH,
        files={"file": ("copia.zip", payload, "application/zip")},
    )


def _seed_trades(engine: TradingEngine) -> None:
    for index, day in enumerate(SESSIONS):
        exit_ts = timestamp_for(day, "10:30")
        engine.store.insert_trade(
            {
                "id": f"t{index}",
                "mode": "paper",
                "signal_id": f"signal-{index}",
                "symbol": "MNQ",
                "direction": "long",
                "qty": 1,
                "entry_ts": exit_ts - 600,
                "entry_price": 20_000.0,
                "exit_ts": exit_ts,
                "exit_price": 20_010.0,
                "stop": 19_990.0,
                "target": 20_030.0,
                "pnl": 100.0,
                "gross_pnl": 101.24,
                "fees": 1.24,
                "r_multiple": 1.0,
                "risk_amount": 100.0,
                "signal_type": "ORB",
                "entry_reason": "prueba",
                "exit_reason": "take_profit",
                "duration_sec": 600,
                "mfe_r": 1.0,
                "mae_r": -0.5,
                "mfe_usd": 100.0,
                "mae_usd": -50.0,
                "open_drawdown": 0.0,
                "contract": "MNQZ5",
                "expiry": "2025-12-19",
                "meta": {},
            }
        )


def _attach_broker(engine: TradingEngine) -> None:
    engine.attach_broker(SimulatedBroker())


BACKUP_ZIP = _make_zip({"config.json": json.dumps(_settings_payload())})


@dataclass(frozen=True)
class RouteCase:
    method: str
    path: str
    url: str
    expected: tuple[int, ...] = (200,)
    kwargs: dict[str, Any] = field(default_factory=dict)
    setup: Callable[[TradingEngine], None] | None = None


def _case(
    method: str,
    path: str,
    *,
    url: str | None = None,
    expected: int | tuple[int, ...] = 200,
    setup: Callable[[TradingEngine], None] | None = None,
    **kwargs: Any,
) -> RouteCase:
    expected_tuple = (expected,) if isinstance(expected, int) else expected
    return RouteCase(
        method=method,
        path=path,
        url=url or f"/api{path}",
        expected=expected_tuple,
        kwargs=kwargs,
        setup=setup,
    )


ROUTE_CASES = [
    _case("GET", "/health"),
    _case("GET", "/system/status"),
    _case("GET", "/market/status"),
    _case("GET", "/validation/forward"),
    _case("GET", "/status"),
    _case("GET", "/update/status"),
    _case("POST", "/update/apply"),
    _case("GET", "/config"),
    _case("PUT", "/config", json={"patch": {}}),
    _case("POST", "/config/reset"),
    _case("POST", "/bot/{action}", url="/api/bot/stop"),
    _case("POST", "/position/close", expected=400),
    _case("POST", "/orders/cancel"),
    _case("GET", "/broker/status"),
    _case("POST", "/broker/connect", json={"kind": "simulated"}),
    _case("POST", "/broker/disconnect", setup=_attach_broker),
    _case("POST", "/emergency", json={"reason": "test", "close_positions": False}),
    _case("DELETE", "/emergency"),
    _case("GET", "/trades"),
    _case("GET", "/trades/export.csv"),
    _case("GET", "/trades/{trade_id}", url="/api/trades/t0", setup=_seed_trades),
    _case(
        "GET",
        "/trades/{trade_id}/bars",
        url="/api/trades/t0/bars",
        setup=_seed_trades,
    ),
    _case(
        "PATCH",
        "/trades/{trade_id}/journal",
        url="/api/trades/t0/journal",
        setup=_seed_trades,
        json={"notes": "nota"},
    ),
    _case("GET", "/journal/tags"),
    _case("GET", "/journal/weekly"),
    _case("GET", "/paper-goal"),
    _case("GET", "/stats"),
    _case("GET", "/stats/analytics"),
    _case("POST", "/stats/montecarlo", setup=_seed_trades, json=MONTE_CARLO_PAYLOAD),
    _case("GET", "/stats/reset/preview"),
    _case("POST", "/stats/reset", json={}),
    _case("GET", "/events"),
    _case("GET", "/orders"),
    _case("GET", "/chart/history"),
    _case("POST", "/backtest/ledger/retry"),
    _case("POST", "/backtest/ledger/reconcile"),
    _case(
        "GET",
        "/backtest/ledger/{run_id}",
        url="/api/backtest/ledger/missing",
        expected=404,
    ),
    _case("POST", "/backtest/run", json={"days": 3, "persist": False}),
    _case("GET", "/backtest/presets"),
    _case(
        "POST",
        "/backtest/presets",
        json={"days": 3, "presets": ["baseline"], "persist": False},
    ),
    _case("GET", "/backtest/runs"),
    _case("GET", "/backtest/runs/legacy-diagnostics"),
    _case("GET", "/backtest/runs/legacy-repair"),
    _case("POST", "/backtest/runs/legacy-repair", json={"dry_run": True}),
    _case(
        "GET",
        "/backtest/runs/compare",
        params={"result_ids": ["a", "b"]},
        expected=404,
    ),
    _case(
        "POST",
        "/backtest/compare",
        json={"result_ids": ["a", "b"]},
        expected=404,
    ),
    _case(
        "GET",
        "/backtest/runs/{run_id}",
        url="/api/backtest/runs/missing",
        expected=404,
    ),
    _case(
        "GET",
        "/backtest/results/{result_id}",
        url="/api/backtest/results/missing",
        expected=404,
    ),
    _case("GET", "/backtest/latest"),
    _case("GET", "/datasets"),
    _case("GET", "/dataset/status"),
    _case("POST", "/data/validate", json={"path": str(FIXTURE_CSV)}),
    _case("GET", "/lab/slices"),
    _case("GET", "/lab/ideas"),
    _case("POST", "/lab/run"),
    _case("GET", "/lab/run/status", expected=(200, 404)),
    _case(
        "POST",
        "/lab/ideas/{idea_id}/test",
        url="/api/lab/ideas/999/test",
        expected=404,
    ),
    _case("GET", "/notify/status"),
    _case("PUT", "/notify/config", json={"provider": "off"}),
    _case("POST", "/notify/test"),
    _case("GET", "/backup/download"),
    _case(
        "POST",
        "/backup/restore",
        files={"file": ("copia.zip", BACKUP_ZIP, "application/zip")},
    ),
]


def test_auth_matrix_covers_every_api_route(client) -> None:
    schema = client.app.openapi()
    actual = {
        (method.upper(), path)
        for path, operations in schema["paths"].items()
        if path.startswith("/api")
        for method in operations
        if method.upper() not in {"HEAD", "OPTIONS"}
    }
    expected = {(case.method, f"/api{case.path}") for case in ROUTE_CASES}
    assert actual == expected


@pytest.mark.parametrize(
    "case",
    ROUTE_CASES,
    ids=lambda case: f"{case.method} {case.path}",
)
def test_api_route_requires_auth_and_accepts_token(client, engine, case) -> None:
    if case.setup is not None:
        case.setup(engine)

    unauth = client.request(case.method, case.url, **case.kwargs)
    assert unauth.status_code == 401, f"{case.method} {case.path}"
    assert unauth.headers.get("www-authenticate") == "Bearer"

    auth = client.request(case.method, case.url, headers=AUTH, **case.kwargs)
    assert auth.status_code in case.expected, (
        f"{case.method} {case.path}: {auth.status_code} {auth.text[:200]}"
    )
    assert auth.status_code not in (401, 403)


def test_websocket_requires_auth_and_accepts_token(client) -> None:
    with pytest.raises(WebSocketDisconnect), client.websocket_connect("/api/ws"):
        pass

    with client.websocket_connect(f"/api/ws?token={TOKEN}") as ws:
        message = ws.receive_json()
    assert message["type"] == "snapshot"


def test_notify_status_masks_saved_telegram_and_ntfy_tokens(client) -> None:
    saved = client.put(
        "/api/notify/config",
        headers=AUTH,
        json={
            "provider": "telegram",
            "telegram_bot_token": TELEGRAM_SECRET,
            "telegram_chat_id": "999",
            "ntfy_url": "https://ntfy.sh/mi-tema",
            "ntfy_token": NTFY_SECRET,
        },
    )
    assert saved.status_code == 200, saved.text
    assert TELEGRAM_SECRET not in saved.text
    assert NTFY_SECRET not in saved.text

    response = client.get("/api/notify/status", headers=AUTH)

    assert response.status_code == 200
    assert TELEGRAM_SECRET not in response.text
    assert NTFY_SECRET not in response.text
    body = response.json()
    assert body["telegram"]["token_set"] is True
    assert body["telegram"]["token_masked"] == "••••ABCD"
    assert body["ntfy"]["token_set"] is True
    assert body["ntfy"]["token_masked"] == "••••1234"


def test_notify_status_masks_env_tokens(client, monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TELEGRAM_SECRET)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "777")
    monkeypatch.setenv("NTFY_URL", "https://ntfy.sh/mi-tema")
    monkeypatch.setenv("NTFY_TOKEN", NTFY_SECRET)

    response = client.get("/api/notify/status", headers=AUTH)

    assert response.status_code == 200
    assert TELEGRAM_SECRET not in response.text
    assert NTFY_SECRET not in response.text
    body = response.json()
    assert body["telegram"]["token_masked"] == "••••ABCD"
    assert body["ntfy"]["token_masked"] == "••••1234"


def test_system_status_never_returns_notify_tokens(client, monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TELEGRAM_SECRET)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "777")
    monkeypatch.setenv("NTFY_URL", "https://ntfy.sh/mi-tema")
    monkeypatch.setenv("NTFY_TOKEN", NTFY_SECRET)

    response = client.get("/api/system/status", headers=AUTH)

    assert response.status_code == 200
    assert TELEGRAM_SECRET not in response.text
    assert NTFY_SECRET not in response.text
    assert "telegram_bot_token" not in response.text
    assert "ntfy_token" not in response.text
    assert "token" not in response.text.lower()


def test_backup_manifest_has_no_secrets_outside_config_files(client) -> None:
    config_path = config_module.CONFIG_PATH
    notify_path = notify.NOTIFY_PATH
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(_settings_payload(initial_capital=31_000.0)),
        encoding="utf-8",
    )
    notify_path.write_text(
        json.dumps(
            {
                "provider": "telegram",
                "telegram_bot_token": TELEGRAM_SECRET,
                "telegram_chat_id": "999",
                "ntfy_url": "https://ntfy.sh/mi-tema",
                "ntfy_token": NTFY_SECRET,
            }
        ),
        encoding="utf-8",
    )

    response = client.get("/api/backup/download", headers=AUTH)

    assert response.status_code == 200
    assert TELEGRAM_SECRET not in response.headers.get("content-disposition", "")
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = archive.namelist()
        assert names == ["config.json", "notify.json", "manifest.json"]
        config_text = archive.read("config.json").decode("utf-8")
        notify_text = archive.read("notify.json").decode("utf-8")
        manifest_text = archive.read("manifest.json").decode("utf-8")

    assert TELEGRAM_SECRET not in manifest_text
    assert NTFY_SECRET not in manifest_text
    assert TELEGRAM_SECRET not in config_text
    assert NTFY_SECRET not in config_text
    assert TELEGRAM_SECRET in notify_text
    assert NTFY_SECRET in notify_text
    manifest = json.loads(manifest_text)
    assert manifest["files"] == ["config.json", "notify.json"]


@pytest.mark.parametrize(
    "entry",
    [
        "../evil.json",
        "..\\evil.json",
        "/abs/evil.json",
        "sub/../evil.json",
        "C:\\evil.json",
    ],
)
def test_restore_rejects_path_traversal_entries(client, entry, tmp_path) -> None:
    config_path = config_module.CONFIG_PATH
    config_path.parent.mkdir(parents=True, exist_ok=True)
    old_config = json.dumps(_settings_payload())
    config_path.write_text(old_config, encoding="utf-8")
    payload = _make_zip(
        {
            "config.json": json.dumps(_settings_payload(initial_capital=42_000.0)),
            entry: "{}",
        }
    )

    response = _upload(client, payload)

    assert response.status_code == 400
    assert "rutas no permitidas" in response.json()["detail"]
    assert config_path.read_text(encoding="utf-8") == old_config
    assert not list(config_path.parent.glob("config.json.bak-*"))
    assert not (tmp_path / "evil.json").exists()
    assert not (config_path.parent.parent / "evil.json").exists()


@pytest.mark.parametrize(
    ("config_content", "expected_detail"),
    [
        ("{no es json", "JSON"),
        ("[]", "objeto JSON"),
        (json.dumps({"risk": {"initial_capital": -5}}), "config.json no es válido"),
    ],
)
def test_restore_rejects_invalid_config_json(
    client, config_content, expected_detail
) -> None:
    config_path = config_module.CONFIG_PATH
    config_path.parent.mkdir(parents=True, exist_ok=True)
    old_config = json.dumps(_settings_payload())
    config_path.write_text(old_config, encoding="utf-8")

    response = _upload(client, _make_zip({"config.json": config_content}))

    assert response.status_code == 400
    assert expected_detail in response.json()["detail"]
    assert config_path.read_text(encoding="utf-8") == old_config
    assert not list(config_path.parent.glob("config.json.bak-*"))


def test_restore_rejects_zip_without_config_json(client) -> None:
    config_path = config_module.CONFIG_PATH
    config_path.parent.mkdir(parents=True, exist_ok=True)
    old_config = json.dumps(_settings_payload())
    config_path.write_text(old_config, encoding="utf-8")

    response = _upload(client, _make_zip({"manifest.json": "{}"}))

    assert response.status_code == 400
    assert "no contiene config.json" in response.json()["detail"]
    assert config_path.read_text(encoding="utf-8") == old_config
    assert not list(config_path.parent.glob("config.json.bak-*"))


def test_restore_keeps_bak_of_previous_config(client) -> None:
    config_path = config_module.CONFIG_PATH
    config_path.parent.mkdir(parents=True, exist_ok=True)
    old_config = json.dumps(_settings_payload(initial_capital=25_000.0), indent=2)
    config_path.write_text(old_config, encoding="utf-8")

    response = _upload(
        client,
        _make_zip(
            {"config.json": json.dumps(_settings_payload(initial_capital=42_000.0))}
        ),
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is True
    assert body["backup_path"].startswith("config.json.bak-")
    backups = list(config_path.parent.glob("config.json.bak-*"))
    assert len(backups) == 1
    assert backups[0].name == Path(body["backup_path"]).name
    assert backups[0].read_text(encoding="utf-8") == old_config
    saved = json.loads(config_path.read_text(encoding="utf-8"))
    assert saved["risk"]["initial_capital"] == 42_000.0

    second = _upload(
        client,
        _make_zip(
            {"config.json": json.dumps(_settings_payload(initial_capital=43_000.0))}
        ),
    )
    assert second.status_code == 200, second.text
    assert len(list(config_path.parent.glob("config.json.bak-*"))) == 2
