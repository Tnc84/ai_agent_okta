from fastapi import APIRouter, Response, status
from fastapi.responses import JSONResponse

from okta_agent.core.metrics import render_metrics
from okta_agent.infrastructure.health import health_service
from okta_agent.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/ready", response_model=ReadinessResponse)
async def ready() -> Response:
    checks = await health_service.readiness_checks()
    healthy = all(checks.values())
    body = ReadinessResponse(status="ok" if healthy else "degraded", checks=checks)
    status_code = status.HTTP_200_OK if healthy else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=status_code, content=body.model_dump())


@router.get("/metrics")
async def metrics() -> Response:
    payload, content_type = render_metrics()
    return Response(content=payload, media_type=content_type)
