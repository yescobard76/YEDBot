"""API para descargar y restaurar la copia de seguridad de la configuración."""

from __future__ import annotations

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response

from . import backup
from .api import require_auth, require_origin

router = APIRouter(dependencies=[Depends(require_origin), Depends(require_auth)])


@router.get("/backup/download")
async def backup_download() -> Response:
    filename, payload = await asyncio.to_thread(backup.build_backup)
    return Response(
        content=payload,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/backup/restore")
async def backup_restore(file: Annotated[UploadFile, File()]) -> dict:
    data = await file.read(backup.MAX_UPLOAD_BYTES + 1)
    await file.close()
    try:
        return await asyncio.to_thread(backup.restore_backup, data)
    except backup.BackupError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
