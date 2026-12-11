from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.core.security import require_auth
from app.services.video_service import video_service

router = APIRouter(tags=["video"])


@router.get("/api/video/status")
def video_status():
    return {"ok": True, "video": video_service.status()}


async def _mjpeg_generator():
    while True:
        frame = video_service.get_jpeg()
        if frame:
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        await asyncio.sleep(0.05)


@router.get("/video_feed")
async def video_feed(_claims: dict = Depends(require_auth)):
    status_info = video_service.status()
    if not status_info.get("opened"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Fuente de video no disponible")
    return StreamingResponse(_mjpeg_generator(), media_type="multipart/x-mixed-replace; boundary=frame")
