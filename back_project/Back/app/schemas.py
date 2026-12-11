from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)


class RegisterRequest(LoginRequest):
    role: str = Field(default="operator", max_length=30)


class ModeRequest(BaseModel):
    mode: str = Field(min_length=1, max_length=30)


class MissionStartRequest(BaseModel):
    name: str = Field(default="Misión UAV", max_length=120)


class MissionStopRequest(BaseModel):
    mission_id: int


class WaterSampleRequest(BaseModel):
    ph: float | None = None
    temperature_c: float | None = None
    turbidity_ntu: float | None = None
    dissolved_oxygen_mg_l: float | None = None
    tds_ppm: float | None = None
    raw: dict | None = None


class TelemetryIn(BaseModel):
    mission_id: int | None = None
    timestamp: str | None = None
    lat: float | None = None
    lon: float | None = None
    alt: float | None = None
    mode: str | None = None
    voltage: float | None = None
    current: float | None = None
    speed: float | None = None
    heading: float | None = None
    connection_state: str | None = None
    source: str | None = "external"
    mission: str | None = None
    water_sample: WaterSampleRequest | None = None
    raw: dict | None = None

# app/schemas.py

class WaypointSchema(BaseModel):
    lat: float
    lon: float
    alt: float = 10.0  # Altitud por defecto de 10 metros si no se especifica

class MissionStartRequest(BaseModel):
    name: str = Field(default="Misión UAV Personalizada", max_length=120)
    waypoints: list[WaypointSchema] = []  # Añadimos la lista de puntos