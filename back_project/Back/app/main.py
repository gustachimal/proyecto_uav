from __future__ import annotations

import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app import db
from app.api import auth, control, events, missions, system, telemetry, video
from app.core.config import settings
from app.core.origin_guard import OriginGuardMiddleware
from app.core.security import validate_token
from app.repositories import users
from app.services.telemetry_service import telemetry_service
from app.services.video_service import video_service


sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=settings.frontend_origin_list,
    logger=False,
    engineio_logger=False,
)

api = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Backend Python para monitoreo, telemetría, control y video de UAV.",
)

api.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "Origin"],
)

if settings.allowed_host_list:
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_host_list)
api.add_middleware(OriginGuardMiddleware)

api.include_router(system.router)
api.include_router(auth.router)
api.include_router(missions.router)
api.include_router(telemetry.router)
api.include_router(control.router)
api.include_router(video.router)
api.include_router(events.router)


@api.get("/health")
def health():
    return {"ok": True, "status": "healthy"}


@api.on_event("startup")
async def on_startup():
    db.init_db()
    users.ensure_default_admin(settings.default_admin_username, settings.default_admin_password)
    video_service.start()
    telemetry_service.start(sio)


@api.on_event("shutdown")
async def on_shutdown():
    await telemetry_service.stop()
    video_service.stop()


@sio.on("connect", namespace="/telemetry")
async def telemetry_connect(sid, environ, auth):
    # Namespace público: el frontend solo escucha telemetría.
    await sio.emit("telemetry.update", telemetry_service.latest_payload or {}, to=sid, namespace="/telemetry")


@sio.on("disconnect", namespace="/telemetry")
async def telemetry_disconnect(sid):
    return None


@sio.on("connect", namespace="/control")
async def control_connect(sid, environ, auth):
    token = None
    if isinstance(auth, dict):
        token = auth.get("token")
    try:
        validate_token(token)
    except Exception:
        raise ConnectionRefusedError("unauthorized")


@sio.on("control.command", namespace="/control")
async def control_command(sid, data):
    from app.services.uav_service import uav_service

    action = (data or {}).get("action")
    params = (data or {}).get("params") or {}
    
    if action == "arm":
        result = uav_service.arm()
    elif action == "disarm":
        result = uav_service.disarm()
    elif action == "mode":
        result = uav_service.set_mode(params.get("mode", ""))
    elif action == "mission_start":
        # EXTRAER los waypoints de los parámetros que manda React
        waypoints = params.get("waypoints", [])
        # PASARLOS a la función del servicio
        result = uav_service.mission_start("Misión desde Mapa", waypoints)
    else:
        result = {"ok": False, "message": "Comando desconocido"}
        
    await sio.emit("control.ack", result, to=sid, namespace="/control")

# Uvicorn debe ejecutar este objeto ASGI: uvicorn app.main:app --host 0.0.0.0 --port 5000
app = socketio.ASGIApp(sio, other_asgi_app=api, socketio_path="socket.io")
