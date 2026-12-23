"""API para configurar y probar las notificaciones externas."""

from __future__ import annotations

import asyncio
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from . import notify
from .api import require_auth, require_origin

router = APIRouter(dependencies=[Depends(require_origin), Depends(require_auth)])


class NotifyConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["off", "telegram", "ntfy"]
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    ntfy_url: str = ""
    ntfy_token: str = ""
    events: list[str] | None = None


@router.get("/notify/status")
async def notify_status() -> dict:
    return notify.status()


@router.put("/notify/config")
async def notify_config(payload: NotifyConfigUpdate) -> dict:
    try:
        notify.save_provider_config(
            payload.provider,
            telegram_bot_token=payload.telegram_bot_token,
            telegram_chat_id=payload.telegram_chat_id,
            ntfy_url=payload.ntfy_url,
            ntfy_token=payload.ntfy_token,
            events=payload.events,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "ok": True,
        "message": "Notificaciones guardadas.",
        "status": notify.status(),
    }


@router.post("/notify/test")
async def notify_test() -> dict:
    ok, error = await asyncio.to_thread(notify.send_test)
    if ok:
        return {
            "ok": True,
            "message": "Mensaje de prueba enviado. Revisa tu Telegram o ntfy.",
            "error": None,
        }
    return {
        "ok": False,
        "message": "No se pudo enviar el mensaje de prueba.",
        "error": error or "Error desconocido.",
    }
