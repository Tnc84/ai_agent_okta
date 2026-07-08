import json

import httpx
from redis.asyncio import Redis

from okta_agent.core.config import get_settings


class JwksClient:
    def __init__(self, redis_client: Redis) -> None:
        self._redis = redis_client
        self._settings = get_settings()

    async def get_jwks(self, issuer: str) -> dict[str, object]:
        cache_key = f"jwks:{issuer}"
        cached = await self._redis.get(cache_key)
        if cached:
            return json.loads(cached)

        jwks_url = issuer.rstrip("/") + "/v1/keys"
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(jwks_url)
            response.raise_for_status()
            jwks_payload = response.json()

        await self._redis.set(cache_key, json.dumps(jwks_payload), ex=self._settings.jwks_cache_ttl_seconds)
        return jwks_payload
