from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Header, HTTPException, Query, status

from app.core.config import settings


def _b64_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")


def _b64_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + padding).encode("utf-8"))


def hash_password(password: str, iterations: int = 210_000) -> str:
    if not password:
        raise ValueError("password cannot be empty")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${_b64_encode(salt)}${_b64_encode(digest)}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt_b64, digest_b64 = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = _b64_decode(salt_b64)
        expected = _b64_decode(digest_b64)
        calculated = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
        return hmac.compare_digest(calculated, expected)
    except Exception:
        return False


def create_token(payload: dict[str, Any], expires_in: int | None = None) -> str:
    exp = int(time.time()) + int(expires_in or settings.token_expire_seconds)
    token_payload = {**payload, "exp": exp, "iat": int(time.time())}
    raw_payload = _b64_encode(json.dumps(token_payload, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(settings.secret_key.encode("utf-8"), raw_payload.encode("utf-8"), hashlib.sha256).digest()
    return f"uav.{raw_payload}.{_b64_encode(signature)}"


def decode_token(token: str) -> dict[str, Any]:
    try:
        prefix, raw_payload, signature = token.split(".", 2)
        if prefix != "uav":
            raise ValueError("bad token prefix")
        expected_signature = hmac.new(
            settings.secret_key.encode("utf-8"), raw_payload.encode("utf-8"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(_b64_encode(expected_signature), signature):
            raise ValueError("bad signature")
        payload = json.loads(_b64_decode(raw_payload).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise TimeoutError("token expired")
        return payload
    except TimeoutError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expirado")
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido")


def extract_token(authorization: str | None = None, access_token: str | None = None) -> str | None:
    if authorization and authorization.startswith("Bearer "):
        return authorization.split(" ", 1)[1].strip()
    if access_token:
        return access_token.strip()
    return None


def validate_token(token: str | None) -> dict[str, Any]:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token requerido")

    if settings.access_token and hmac.compare_digest(token, settings.access_token):
        return {"sub": "static-token", "username": "static-token", "role": "service"}

    return decode_token(token)


def require_auth(
    authorization: str | None = Header(default=None),
    access_token: str | None = Query(default=None),
) -> dict[str, Any]:
    return validate_token(extract_token(authorization, access_token))
