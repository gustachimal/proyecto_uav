from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings
from app.services.telemetry_service import telemetry_service
from app.services.uav_service import uav_service
from app.services.video_service import video_service

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/system/status")
def system_status():
    return {
        "ok": True,
        "app": settings.app_name,
        "env": settings.app_env,
        "uav": uav_service.status(),
        "telemetry_provider": settings.telemetry_provider,
        "telemetry": telemetry_service.latest_payload,
        "video": video_service.status(),
        "db": "ok",
    }


@router.get("/health")
def health_alias():
    return {"ok": True, "status": "healthy"}
