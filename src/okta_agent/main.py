import asyncio
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from okta_agent.agent.checkpointer import checkpointer_manager
from okta_agent.agent.graph import init_agent_graph
from okta_agent.api.router import api_router
from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import register_exception_handlers
from okta_agent.core.logging import configure_logging
from okta_agent.core.middleware import register_middlewares
from okta_agent.infrastructure.db import get_engine
from okta_agent.infrastructure.redis_client import get_redis_client

logger = structlog.get_logger(__name__)

# psycopg async pools require selector loop on Windows.
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    logger.info("service_startup")
    try:
        saver = await checkpointer_manager.setup()
        init_agent_graph(saver)
    except Exception:  # noqa: BLE001
        logger.warning("checkpointer_setup_failed", exc_info=True)
        init_agent_graph(None)
    try:
        yield
    finally:
        logger.info("service_shutdown")
        try:
            await get_redis_client().aclose()
        except Exception:  # noqa: BLE001
            pass
        try:
            await checkpointer_manager.close()
        except Exception:  # noqa: BLE001
            pass
        get_engine().dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
    register_middlewares(app)
    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)
    return app


app = create_app()
