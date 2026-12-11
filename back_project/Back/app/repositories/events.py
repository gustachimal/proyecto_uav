from __future__ import annotations

from app import db


def log_event(event_type: str, message: str, metadata: dict | None = None) -> int:
    return db.execute(
        "INSERT INTO events(event_type, message, metadata_json, created_at) VALUES (?, ?, ?, ?)",
        (event_type, message, db.json_dumps(metadata or {}), db.utc_now()),
    )


def latest(limit: int = 50) -> list[dict]:
    limit = max(1, min(int(limit), 500))
    return db.fetch_all("SELECT * FROM events ORDER BY created_at DESC LIMIT ?", (limit,))
