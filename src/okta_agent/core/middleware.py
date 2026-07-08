from uuid import uuid4

import structlog
from fastapi import FastAPI, Request

from okta_agent.core.config import get_settings

logger = structlog.get_logger(__name__)


def register_middlewares(app: FastAPI) -> None:
    settings = get_settings()

    @app.middleware("http")
    async def correlation_id_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        request_id = request.headers.get("x-correlation-id", str(uuid4()))
        request.state.correlation_id = request_id
        response = await call_next(request)
        response.headers["x-correlation-id"] = request_id
        return response

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        if settings.security_headers_enabled:
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            if settings.env != "dev":
                response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            correlation_id=getattr(request.state, "correlation_id", None),
        )
        return response
