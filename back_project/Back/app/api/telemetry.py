from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.security import require_auth
from app.repositories import telemetry
from app.schemas import TelemetryIn
from app.services.telemetry_service import telemetry_service

router = APIRouter(prefix="/api/telemetry", tags=["telemetry"])


@router.get("/latest")
def latest(limit: int = 20, mission_id: int | None = None):
    return {"ok": True, "data": telemetry.latest(limit=limit, mission_id=mission_id)}


@router.get("/current")
def current():
    return {"ok": True, "data": telemetry_service.latest_payload}


@router.get("/water-samples")
def water_samples(limit: int = 20, mission_id: int | None = None):
    return {"ok": True, "data": telemetry.latest_water_samples(limit=limit, mission_id=mission_id)}


@router.post("/ingest", status_code=201)
async def ingest(payload: TelemetryIn, _claims: dict = Depends(require_auth)):
    data = payload.model_dump(exclude_none=True)
    telemetry_id = telemetry_service.ingest_external(data)
    return {"ok": True, "telemetry_id": telemetry_id, "message": "Telemetría recibida"}
