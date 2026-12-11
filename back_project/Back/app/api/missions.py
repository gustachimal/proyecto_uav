from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.core.security import require_auth
from app.repositories import missions
from app.schemas import MissionStartRequest, MissionStopRequest
from app.services.uav_service import uav_service

router = APIRouter(prefix="/api/missions", tags=["missions"])


@router.get("")
def list_missions(limit: int = 50):
    return {"ok": True, "data": missions.list_missions(limit)}


# app/api/missions.py
@router.post("/start", status_code=201)
def start_mission(payload: MissionStartRequest, _claims: dict = Depends(require_auth)):
    mission_id = missions.create_mission(payload.name)
    uav_service.active_mission_id = mission_id
    
    # Enviamos tanto el nombre como el arreglo de waypoints mapeado
    result = uav_service.mission_start(payload.name, payload.waypoints)
    
    if not result.get("ok"):
        raise HTTPException(status_code=500, detail=result.get("message"))
        
    return result

@router.post("/stop")
def stop_mission(payload: MissionStopRequest, _claims: dict = Depends(require_auth)):
    result = uav_service.mission_stop(payload.mission_id)
    if not result.get("ok"):
        raise HTTPException(status_code=404, detail=result.get("message", "Misión no encontrada"))
    return result
