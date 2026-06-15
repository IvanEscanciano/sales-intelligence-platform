# ============================================================
# CAPA SEGURIDAD - MIDDLEWARE
# ============================================================

from __future__ import annotations

from collections import defaultdict, deque
from time import monotonic

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from backend.CapaSeguridad.config import CONFIG


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Cache-Control", "no-store")
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")

        if content_length and int(content_length) > CONFIG.max_request_bytes:
            return JSONResponse(
                status_code=413,
                content={
                    "success": False,
                    "response": "La petición es demasiado grande.",
                },
            )

        return await call_next(request)


class OriginGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = request.headers.get("origin")

            if origin and origin not in CONFIG.allowed_origins:
                return JSONResponse(
                    status_code=403,
                    content={
                        "success": False,
                        "response": "Origen no permitido.",
                    },
                )

        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.requests = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        client = request.client.host if request.client else "unknown"
        path = request.url.path
        key = (client, path)
        now = monotonic()
        window = CONFIG.rate_limit_window_seconds
        limit = CONFIG.rate_limit_chat if path.endswith("/chat") else CONFIG.rate_limit_default
        bucket = self.requests[key]

        while bucket and now - bucket[0] > window:
            bucket.popleft()

        if len(bucket) >= limit:
            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "response": "Demasiadas peticiones. Inténtalo de nuevo en unos segundos.",
                },
            )

        bucket.append(now)
        return await call_next(request)


def add_security_layer(app: FastAPI) -> None:
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(OriginGuardMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware)
