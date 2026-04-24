"""请求 ID + 访问日志中间件"""
from __future__ import annotations

import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        req_id = request.headers.get("x-request-id") or f"req_{uuid.uuid4().hex[:16]}"
        structlog.contextvars.bind_contextvars(request_id=req_id, path=request.url.path)
        start = time.perf_counter()
        try:
            response: Response = await call_next(request)
        finally:
            dur_ms = int((time.perf_counter() - start) * 1000)
            structlog.get_logger("access").info(
                "request",
                method=request.method,
                path=request.url.path,
                duration_ms=dur_ms,
            )
            structlog.contextvars.clear_contextvars()
        response.headers["X-Request-ID"] = req_id
        return response
