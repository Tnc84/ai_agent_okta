from fastapi import APIRouter

from okta_agent.api.v1.admin import router as admin_router
from okta_agent.api.v1.health import router as health_router
from okta_agent.api.v1.whoami import router as whoami_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(whoami_router, tags=["auth"])
api_router.include_router(admin_router, tags=["admin"])
