from fastapi import APIRouter, Response

from okta_agent.core.metrics import render_metrics
from okta_agent.infrastructure.health import health_service
from okta_agent.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/ready", response_model=ReadinessResponse)
async def ready() -> ReadinessResponse:
    checks = await health_service.readiness_checks()
    overall = "ok" if all(checks.values()) else "degraded"
    return ReadinessResponse(status=overall, checks=checks)


@router.get("/metrics")
async def metrics() -> Response:
    payload, content_type = render_metrics()
    return Response(content=payload, media_type=content_type)
