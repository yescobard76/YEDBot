"""Aplicación FastAPI: API + WebSocket + frontend compilado."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .api import protect_http, router
from .backup_api import router as backup_router
from .config import BASE_DIR, last_config_error, load_settings
from .db import Store
from .engine import TradingEngine
from .notify_api import router as notify_router
from .security import add_security_headers, allowed_origins, install_log_redaction

DIST = BASE_DIR / "frontend" / "dist"


def create_app() -> FastAPI:
    install_log_redaction()
    settings = load_settings()
    config_broken = last_config_error()
    store = Store()
    engine = TradingEngine(store, settings, config_broken=config_broken)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # El motor no arranca solo: el operador debe revisar el feed y pulsar Iniciar.
        engine._emit("INFO", "system", "Motor listo; inicio manual requerido")
        try:
            yield
        finally:
            await engine.stop()
            store.close()

    app = FastAPI(title="YEDTradingBot", version=__version__, lifespan=lifespan)
    app.state.engine = engine
    app.state.store = store
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins(),
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.middleware("http")(protect_http)
    app.middleware("http")(add_security_headers)
    app.include_router(router, prefix="/api")
    app.include_router(notify_router, prefix="/api")
    app.include_router(backup_router, prefix="/api")

    if DIST.exists():
        app.mount("/", StaticFiles(directory=str(DIST), html=True), name="dashboard")
    else:

        @app.get("/", response_class=HTMLResponse)
        async def build_missing() -> str:
            return (
                "<body style='background:#080b10;color:#e6ebf2;font-family:system-ui;padding:40px'>"
                "<h1>YEDTradingBot</h1><p>El frontend no está compilado.</p>"
                "<pre style='color:#3ddc97'>cd frontend\nnpm install\nnpm run build</pre>"
                "<p>La API está disponible en <a style='color:#4c9ffe' href='/api/status'>/api/status</a>.</p>"
                "</body>"
            )

    return app


app = create_app()
