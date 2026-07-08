import httpx
from redis.exceptions import RedisError

from okta_agent.core.config import get_settings
from okta_agent.infrastructure.db import get_engine, ping_db
from okta_agent.infrastructure.redis_client import get_redis_client


class HealthService:
    async def readiness_checks(self) -> dict[str, bool]:
        checks = {
            "postgres": ping_db(get_engine()),
            "redis": False,
            "ollama": await self._ping_ollama(),
        }
        redis_client = get_redis_client()
        try:
            checks["redis"] = bool(await redis_client.ping())
        except RedisError:
            checks["redis"] = False
        return checks

    async def _ping_ollama(self) -> bool:
        settings = get_settings()
        url = settings.ollama_base_url.rstrip("/") + "/api/tags"
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                response = await client.get(url)
                response.raise_for_status()
            return True
        except (httpx.HTTPError, ValueError):
            return False


health_service = HealthService()
