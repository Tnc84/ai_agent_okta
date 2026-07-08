from fastapi import FastAPI

from okta_agent.api.router import api_router
from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import register_exception_handlers
from okta_agent.core.logging import configure_logging
from okta_agent.core.middleware import register_middlewares


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(title=settings.app_name, version="0.1.0")
    register_middlewares(app)
    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)
    return app


app = create_app()
