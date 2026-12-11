from __future__ import annotations

from app import db
from app.core.security import hash_password


def create_user(username: str, password: str, role: str = "operator") -> int:
    return db.execute(
        "INSERT INTO users(username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
        (username, hash_password(password), role, db.utc_now()),
    )


def get_user_by_username(username: str) -> dict | None:
    return db.fetch_one("SELECT * FROM users WHERE username = ?", (username,))


def get_user_by_id(user_id: int) -> dict | None:
    return db.fetch_one("SELECT id, username, role, created_at FROM users WHERE id = ?", (user_id,))


def ensure_default_admin(username: str | None, password: str | None) -> int | None:
    if not username or not password:
        return None
    existing = get_user_by_username(username)
    if existing:
        return int(existing["id"])
    return create_user(username=username, password=password, role="admin")
