from __future__ import annotations

from typing import Any

from app import db


def insert_telemetry(payload: dict[str, Any]) -> int:
    now = db.utc_now()
    return db.execute(
        """
        INSERT INTO telemetry(
            mission_id, timestamp, lat, lon, alt, mode, voltage, current, speed, heading,
            connection_state, source, mission, raw_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload.get("mission_id"),
            payload.get("timestamp") or now,
            payload.get("lat"),
            payload.get("lon"),
            payload.get("alt"),
            payload.get("mode"),
            payload.get("voltage"),
            payload.get("current"),
            payload.get("speed"),
            payload.get("heading"),
            payload.get("connection_state"),
            payload.get("source"),
            payload.get("mission"),
            db.json_dumps(payload.get("raw") or payload),
            now,
        ),
    )


def insert_water_sample(telemetry_id: int | None, mission_id: int | None, sample: dict[str, Any]) -> int:
    return db.execute(
        """
        INSERT INTO water_samples(
            telemetry_id, mission_id, ph, temperature_c, turbidity_ntu,
            dissolved_oxygen_mg_l, tds_ppm, raw_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            telemetry_id,
            mission_id,
            sample.get("ph"),
            sample.get("temperature_c"),
            sample.get("turbidity_ntu"),
            sample.get("dissolved_oxygen_mg_l"),
            sample.get("tds_ppm"),
            db.json_dumps(sample.get("raw") or sample),
            db.utc_now(),
        ),
    )


def latest(limit: int = 20, mission_id: int | None = None) -> list[dict]:
    limit = max(1, min(int(limit), 500))
    if mission_id:
        return db.fetch_all(
            "SELECT * FROM telemetry WHERE mission_id = ? ORDER BY created_at DESC LIMIT ?",
            (mission_id, limit),
        )
    return db.fetch_all("SELECT * FROM telemetry ORDER BY created_at DESC LIMIT ?", (limit,))


def latest_water_samples(limit: int = 20, mission_id: int | None = None) -> list[dict]:
    limit = max(1, min(int(limit), 500))
    if mission_id:
        return db.fetch_all(
            "SELECT * FROM water_samples WHERE mission_id = ? ORDER BY created_at DESC LIMIT ?",
            (mission_id, limit),
        )
    return db.fetch_all("SELECT * FROM water_samples ORDER BY created_at DESC LIMIT ?", (limit,))
