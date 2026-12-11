from __future__ import annotations
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import require_auth
from app.schemas import ModeRequest
from app.services.uav_service import uav_service

router = APIRouter(prefix="/api/uav", tags=["uav-control"])

class HomeRequest(BaseModel):
    lat: float
    lon: float
    alt: float = 0.0

@router.get("/status")
def status():
    return {"ok": True, "uav": uav_service.status()}


@router.post("/arm")
def arm(_claims: dict = Depends(require_auth)):
    return uav_service.arm()


@router.post("/disarm")
def disarm(_claims: dict = Depends(require_auth)):
    return uav_service.disarm()


@router.post("/mode")
def set_mode(payload: ModeRequest, _claims: dict = Depends(require_auth)):
    result = uav_service.set_mode(payload.mode)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("message", "Error de modo"))
    return result


@router.post("/mission_start")
def mission_start(_claims: dict = Depends(require_auth)):
    return uav_service.mission_start()

@router.post("/set_home")
def set_home(payload: HomeRequest, _claims: dict = Depends(require_auth)):
    return uav_service.set_home(payload.lat, payload.lon, payload.alt)

@router.post("/rtl")
def go_home(_claims: dict = Depends(require_auth)):
    return uav_service.return_to_launch()