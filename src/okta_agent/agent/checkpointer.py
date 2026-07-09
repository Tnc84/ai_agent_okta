import sys

import structlog
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg_pool import AsyncConnectionPool

from okta_agent.core.config import get_settings

logger = structlog.get_logger(__name__)


def _psycopg_dsn() -> str:
    """Normalize the SQLAlchemy DSN to a plain psycopg DSN for the checkpointer."""
    dsn = get_settings().postgres_dsn
    for prefix in ("postgresql+psycopg://", "postgresql+asyncpg://", "postgresql+psycopg2://"):
        if dsn.startswith(prefix):
            return "postgresql://" + dsn[len(prefix):]
    return dsn


class CheckpointerManager:
    """Owns the Postgres connection pool and the LangGraph AsyncPostgresSaver."""

    def __init__(self) -> None:
        self._pool: AsyncConnectionPool | None = None
        self._saver: AsyncPostgresSaver | None = None

    async def setup(self) -> AsyncPostgresSaver:
        if sys.platform.startswith("win"):
            raise RuntimeError("LangGraph AsyncPostgresSaver is disabled on Windows local run")
        self._pool = AsyncConnectionPool(
            conninfo=_psycopg_dsn(),
            open=False,
            kwargs={"autocommit": True, "prepare_threshold": 0},
        )
        await self._pool.open()
        self._saver = AsyncPostgresSaver(self._pool)  # type: ignore[arg-type]
        await self._saver.setup()
        logger.info("checkpointer_ready")
        return self._saver

    @property
    def saver(self) -> AsyncPostgresSaver | None:
        return self._saver

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None
            self._saver = None


checkpointer_manager = CheckpointerManager()
