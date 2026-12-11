from __future__ import annotations

from urllib.parse import urlparse

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import settings


def _origin_from_referer(referer: str | None) -> str | None:
    if not referer:
        return None
    parsed = urlparse(referer)
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}"


class OriginGuardMiddleware(BaseHTTPMiddleware):
    """
    Bloquea peticiones HTTP de navegador cuyo Origin/Referer no pertenezca al frontend permitido.

    Nota importante: CORS y Origin/Referer son controles del lado del navegador. Para endpoints
    críticos también se exige token Bearer, porque clientes no navegador podrían omitir esos headers.
    """

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        if not settings.strict_origin_check:
            return await call_next(request)

        path = request.url.path
        if path in {"/health", "/openapi.json"} or path.startswith("/docs") or path.startswith("/redoc"):
            return await call_next(request)

        origin = request.headers.get("origin") or _origin_from_referer(request.headers.get("referer"))
        if origin and origin in settings.frontend_origin_list:
            return await call_next(request)

        # Permite llamadas internas/proxy local sin Origin si el Host coincide con hosts permitidos.
        # Si deseas bloquear incluso curl/Postman sin Origin, pon ALLOWED_HOSTS vacío y usa API Gateway.
        if not origin:
            host = request.headers.get("host", "").split(":", 1)[0]
            if host in settings.allowed_host_list:
                return await call_next(request)

        return JSONResponse(
            status_code=403,
            content={"ok": False, "error": "Origen no permitido para esta API"},
        )
