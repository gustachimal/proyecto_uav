from __future__ import annotations

from app import db


def create_mission(name: str) -> int:
    now = db.utc_now()
    return db.execute(
        "INSERT INTO missions(name, status, start_ts, created_at) VALUES (?, 'active', ?, ?)",
        (name, now, now),
    )


def stop_mission(mission_id: int) -> bool:
    with db.get_connection() as conn:
        cur = conn.execute(
            "UPDATE missions SET status = 'finished', end_ts = ? WHERE id = ? AND status = 'active'",
            (db.utc_now(), mission_id),
        )
        return cur.rowcount > 0


def get_mission(mission_id: int) -> dict | None:
    return db.fetch_one("SELECT * FROM missions WHERE id = ?", (mission_id,))


def get_active_mission() -> dict | None:
    return db.fetch_one("SELECT * FROM missions WHERE status = 'active' ORDER BY id DESC LIMIT 1")


def list_missions(limit: int = 50) -> list[dict]:
    limit = max(1, min(int(limit), 500))
    return db.fetch_all("SELECT * FROM missions ORDER BY created_at DESC LIMIT ?", (limit,))
