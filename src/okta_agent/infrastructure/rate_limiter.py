import hashlib

from redis.exceptions import RedisError

from okta_agent.core.config import get_settings
from okta_agent.infrastructure.redis_client import get_redis_client


class RateLimiter:
    """Fixed-window rate limiter backed by Redis.

    Fails open on Redis errors to avoid turning a cache outage into an outage
    of the whole API, while still logging is handled upstream.
    """

    def __init__(self) -> None:
        self._settings = get_settings()

    async def allow(self, identity: str) -> bool:
        limit = self._settings.rate_limit_requests
        window = self._settings.rate_limit_window_seconds
        key = "ratelimit:" + hashlib.sha256(identity.encode("utf-8")).hexdigest()

        redis_client = get_redis_client()
        try:
            current = await redis_client.incr(key)
            if current == 1:
                await redis_client.expire(key, window)
            return current <= limit
        except RedisError:
            return True


rate_limiter = RateLimiter()
