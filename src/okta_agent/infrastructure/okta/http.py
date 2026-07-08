from typing import Any

import httpx
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import UpstreamError
from okta_agent.core.metrics import OKTA_LATENCY
from okta_agent.infrastructure.okta.circuit_breaker import CircuitBreaker

logger = structlog.get_logger(__name__)

_RETRIABLE = (httpx.TransportError, httpx.HTTPStatusError)


class OktaHttpClient:
    """Resilient async HTTP client for Okta endpoints (retry + circuit breaker)."""

    def __init__(self) -> None:
        settings = get_settings()
        self._timeout = settings.okta_http_timeout_seconds
        self._max_retries = settings.okta_max_retries
        self._breaker = CircuitBreaker(
            threshold=settings.okta_circuit_breaker_threshold,
            reset_seconds=settings.okta_circuit_breaker_reset_seconds,
        )

    async def request_json(
        self,
        method: str,
        url: str,
        upstream: str,
        headers: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any] | list[Any]:
        self._breaker.before_call(upstream)

        @retry(
            reraise=True,
            stop=stop_after_attempt(self._max_retries),
            wait=wait_exponential(multiplier=0.2, max=2.0),
            retry=retry_if_exception_type(_RETRIABLE),
        )
        async def _do() -> dict[str, Any] | list[Any]:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.request(method, url, headers=headers, json=json_body)
                response.raise_for_status()
                return response.json()

        try:
            with OKTA_LATENCY.labels(upstream=upstream).time():
                payload = await _do()
        except _RETRIABLE as exc:
            self._breaker.record_failure(upstream)
            logger.warning("okta_upstream_error", upstream=upstream, error=type(exc).__name__)
            raise UpstreamError(f"Okta upstream call failed: {upstream}") from exc

        self._breaker.record_success(upstream)
        return payload


okta_http_client = OktaHttpClient()
