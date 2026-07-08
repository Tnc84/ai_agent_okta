import json
from typing import Any, cast

from redis.asyncio import Redis
from redis.exceptions import RedisError

from okta_agent.core.config import get_settings
from okta_agent.core.metrics import JWKS_CACHE
from okta_agent.infrastructure.okta.http import okta_http_client


class JwksClient:
    """Fetches and caches JWKS per issuer (Redis-backed, short TTL)."""

    def __init__(self, redis_client: Redis) -> None:
        self._redis = redis_client
        self._settings = get_settings()

    async def get_jwks(self, issuer: str) -> dict[str, Any]:
        cache_key = f"jwks:{issuer}"
        try:
            cached = await self._redis.get(cache_key)
        except RedisError:
            cached = None
        if cached:
            JWKS_CACHE.labels(result="hit").inc()
            return cast(dict[str, Any], json.loads(cached))

        JWKS_CACHE.labels(result="miss").inc()
        jwks_url = issuer.rstrip("/") + "/v1/keys"
        payload = cast(
            dict[str, Any],
            await okta_http_client.request_json("GET", jwks_url, upstream="jwks"),
        )

        try:
            await self._redis.set(
                cache_key,
                json.dumps(payload),
                ex=self._settings.jwks_cache_ttl_seconds,
            )
        except RedisError:
            pass
        return payload
