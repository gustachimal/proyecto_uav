from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import create_token, require_auth, verify_password
from app.repositories import users
from app.schemas import LoginRequest, RegisterRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(payload: RegisterRequest):
    if users.get_user_by_username(payload.username):
        raise HTTPException(status_code=400, detail="El usuario ya existe")
    user_id = users.create_user(payload.username, payload.password, payload.role)
    return {"ok": True, "user_id": user_id, "role": payload.role}


@router.post("/login")
def login(payload: LoginRequest):
    user = users.get_user_by_username(payload.username)
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas")
    token = create_token({"sub": user["id"], "username": user["username"], "role": user["role"]})
    return {
        "ok": True,
        "token": token,
        "user": {"id": user["id"], "username": user["username"], "role": user["role"]},
    }


@router.get("/me")
def me(claims: dict = Depends(require_auth)):
    if claims.get("sub") == "static-token":
        return {"ok": True, "user": claims}
    user = users.get_user_by_id(int(claims["sub"]))
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {"ok": True, "user": user}
