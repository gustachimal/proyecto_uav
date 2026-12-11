from __future__ import annotations

import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterable

from app.core.config import settings

_DB_LOCK = threading.Lock()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _ensure_parent_dir():
    parent = os.path.dirname(os.path.abspath(settings.database_path))
    if parent:
        os.makedirs(parent, exist_ok=True)


@contextmanager
def get_connection():
    _ensure_parent_dir()
    conn = sqlite3.connect(settings.database_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def execute(query: str, params: Iterable[Any] = ()) -> int:
    with _DB_LOCK:
        with get_connection() as conn:
            cur = conn.execute(query, tuple(params))
            return int(cur.lastrowid or 0)


def execute_many(query: str, rows: list[Iterable[Any]]) -> None:
    with _DB_LOCK:
        with get_connection() as conn:
            conn.executemany(query, rows)


def fetch_one(query: str, params: Iterable[Any] = ()) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(query, tuple(params)).fetchone()
        return dict(row) if row else None


def fetch_all(query: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(query, tuple(params)).fetchall()
        return [dict(row) for row in rows]


def init_db() -> None:
    with _DB_LOCK:
        with get_connection() as conn:
            conn.executescript(
                """
                PRAGMA journal_mode=WAL;

                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'operator',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS missions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'active',
                    start_ts TEXT NOT NULL,
                    end_ts TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mission_id INTEGER,
                    timestamp TEXT NOT NULL,
                    lat REAL,
                    lon REAL,
                    alt REAL,
                    mode TEXT,
                    voltage REAL,
                    current REAL,
                    speed REAL,
                    heading REAL,
                    connection_state TEXT,
                    source TEXT,
                    mission TEXT,
                    raw_json TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(mission_id) REFERENCES missions(id)
                );

                CREATE TABLE IF NOT EXISTS water_samples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telemetry_id INTEGER,
                    mission_id INTEGER,
                    ph REAL,
                    temperature_c REAL,
                    turbidity_ntu REAL,
                    dissolved_oxygen_mg_l REAL,
                    tds_ppm REAL,
                    raw_json TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(telemetry_id) REFERENCES telemetry(id),
                    FOREIGN KEY(mission_id) REFERENCES missions(id)
                );

                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    metadata_json TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_telemetry_created_at ON telemetry(created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_telemetry_mission_id ON telemetry(mission_id);
                CREATE INDEX IF NOT EXISTS idx_missions_status ON missions(status);
                """
            )


def json_dumps(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))
