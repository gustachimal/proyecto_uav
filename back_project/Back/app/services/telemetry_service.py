from __future__ import annotations

import asyncio
import math
import random
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings
from app.repositories import missions, telemetry
from app.services.uav_service import uav_service


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class TelemetryService:
    def __init__(self):
        self.lat = settings.start_lat
        self.lon = settings.start_lon
        self.alt = 2.0
        self.heading = 0.0
        self.voltage = 12.6
        self.current = 0.0
        self.speed = 0.0
        self.latest_payload: dict[str, Any] | None = None
        self._task: asyncio.Task | None = None
        self._running = False

    def _active_mission_id(self) -> int | None:
        active = missions.get_active_mission()
        return int(active["id"]) if active else None

    def get_telemetry_payload(self) -> dict[str, Any]:
        # --- NUEVA LÓGICA: REAL vs SIMULADA ---
        if uav_service.vehicle:
            # LEER DATOS REALES DE DRONEKIT
            v = uav_service.vehicle
            # Actualizamos las variables internas con datos del dron real
            self.lat = v.location.global_relative_frame.lat
            self.lon = v.location.global_relative_frame.lon
            self.alt = v.location.global_relative_frame.alt
            self.heading = v.heading or 0.0
            self.speed = v.airspeed or 0.0
            # Battery level in DroneKit is usually a percentage (0-100)
            self.voltage = v.battery.voltage if v.battery else 0.0
        else:
            # MANTENER LÓGICA SIMULADA SI NO HAY CONEXIÓN
            dlat = random.uniform(-0.00006, 0.00006)
            dlon = random.uniform(-0.00006, 0.00006)
            self.lat += dlat
            self.lon += dlon
            self.speed = math.hypot(dlat, dlon) * 111_320
            self.heading = (self.heading + random.uniform(-10, 10)) % 360
            self.voltage = max(10.0, self.voltage - random.uniform(0.0005, 0.002))

        # --- CONSTRUIR EL PAYLOAD (ESTO YA LO TENÍAS BIEN) ---
        state = uav_service.status()
        payload = {
            "timestamp": iso_now(),
            "mission_id": state.get("active_mission_id") or self._active_mission_id(),
            "mission": state.get("mission", "INACTIVA"),
            "lat": round(self.lat, 6),
            "lon": round(self.lon, 6),
            "alt": round(self.alt, 2),
            "mode": state.get("mode") or "SIMULATED",
            "voltage": round(self.voltage, 2),
            "current": round(self.current, 2),
            "speed": round(self.speed, 2),
            "heading": round(self.heading, 2),
            "armed": state.get("armed", False),
            "connection_state": state.get("connection_state", "connected" if uav_service.vehicle else "simulated"),
            "source": settings.telemetry_provider,
        }
        self.latest_payload = payload
        return payload

    def ingest_external(self, payload: dict[str, Any]) -> int:
        clean_payload = {**payload}
        clean_payload["timestamp"] = clean_payload.get("timestamp") or iso_now()
        clean_payload["mission_id"] = clean_payload.get("mission_id") or self._active_mission_id()
        clean_payload["mission"] = clean_payload.get("mission") or ("ACTIVA" if clean_payload.get("mission_id") else "INACTIVA")
        telemetry_id = telemetry.insert_telemetry(clean_payload)
        sample = clean_payload.get("water_sample")
        if isinstance(sample, dict):
            telemetry.insert_water_sample(telemetry_id, clean_payload.get("mission_id"), sample)
        self.latest_payload = {**clean_payload, "id": telemetry_id}
        return telemetry_id

    async def _loop(self, sio):
        self._running = True
        while self._running:
            payload = self.get_telemetry_payload()
            
            # --- RADAR AXOMETRIC: Comprobación en tiempo real ---
            if hasattr(uav_service, 'current_waypoints') and uav_service.current_waypoints:
                THRESHOLD = 0.00005 # Tolerancia de ~5 metros
                
                # Asegurar que exista el set de visitas
                if not hasattr(uav_service, 'visited_waypoints'):
                    uav_service.visited_waypoints = set()
                    
                for idx, wp in enumerate(uav_service.current_waypoints):
                    if idx not in uav_service.visited_waypoints:
                        wp_lat = float(wp.lat if hasattr(wp, 'lat') else wp['lat'])
                        wp_lon = float(wp.lon if hasattr(wp, 'lon') else wp['lon'])
                        
                        # Si el dron entra al radio de la coordenada
                        if abs(wp_lat - payload["lat"]) < THRESHOLD and abs(wp_lon - payload["lon"]) < THRESHOLD:
                            import random
                            colores = ['#ef4444', '#eab308', '#22c55e']
                            color = random.choice(colores)
                            
                            # Generación de métricas de calidad del agua congruentes al color
                            if color == '#22c55e': # Óptimo
                                sensores = {"ph": round(random.uniform(6.5, 8.5), 2), "turbidez": round(random.uniform(0, 5), 2), "oxigeno": round(random.uniform(7.0, 10.0), 2), "conductividad": round(random.uniform(50, 500), 2)}
                            elif color == '#eab308': # Precaución
                                sensores = {"ph": round(random.uniform(5.5, 6.4), 2), "turbidez": round(random.uniform(5.1, 50), 2), "oxigeno": round(random.uniform(4.0, 6.9), 2), "conductividad": round(random.uniform(501, 1000), 2)}
                            else: # Peligro
                                sensores = {"ph": round(random.uniform(2.0, 5.4), 2), "turbidez": round(random.uniform(51, 100), 2), "oxigeno": round(random.uniform(0.1, 3.9), 2), "conductividad": round(random.uniform(1001, 2000), 2)}
                            
                            # Marcamos el punto como procesado
                            uav_service.visited_waypoints.add(idx)
                            
                            # Disparamos el evento a React
                            if sio:
                                await sio.emit('sensor.reading', {
                                    "wp_index": idx,
                                    "color": color,
                                    "sensorData": sensores
                                }, namespace="/telemetry")
            # -----------------------------------------------------

            try:
                telemetry_id = telemetry.insert_telemetry(payload)
                payload["id"] = telemetry_id
            except Exception:
                pass
            
            self.latest_payload = payload
            if sio:
                await sio.emit("telemetry.update", payload, namespace="/telemetry")
            await asyncio.sleep(settings.telemetry_interval_seconds)

    def start(self, sio=None):
        if self._task and not self._task.done():
            return
        self._task = asyncio.create_task(self._loop(sio))

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass


telemetry_service = TelemetryService()
