from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.security import require_auth
from app.repositories import events

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("")
def latest(limit: int = 50, _claims: dict = Depends(require_auth)):
    return {"ok": True, "data": events.latest(limit)}
