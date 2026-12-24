"""Optional shared-key authentication for operational API routes."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from ...config import settings


class ApiKeyMiddleware(BaseHTTPMiddleware):
    """Protect API routes when an application API key is configured."""

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS" or not request.url.path.startswith("/api/"):
            return await call_next(request)
        # The externally specified evaluation contract authenticates its TMS
        # access with a request scoped key. Keep that contract unchanged.
        if request.url.path.startswith("/api/eval/"):
            return await call_next(request)
        if settings.api_key and request.headers.get("X-API-Key") != settings.api_key:
            return JSONResponse({"detail": "Unauthorized"}, status_code=401)
        return await call_next(request)
