from functools import lru_cache

from redis.asyncio import Redis

from okta_agent.core.config import get_settings


@lru_cache
def get_redis_client() -> Redis:
    settings = get_settings()
    return Redis.from_url(settings.redis_dsn, decode_responses=True)
