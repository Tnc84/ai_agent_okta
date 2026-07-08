import asyncio
from collections.abc import Awaitable, Callable
from functools import lru_cache
from typing import TypeVar

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from pydantic import BaseModel
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import LLMUnavailableError, UpstreamError
from okta_agent.core.metrics import LLM_LATENCY, LLM_REQUESTS
from okta_agent.infrastructure.okta.circuit_breaker import CircuitBreaker

logger = structlog.get_logger(__name__)

TModel = TypeVar("TModel", bound=BaseModel)

_CIRCUIT_KEY = "llm"

T = TypeVar("T")


class OllamaChatLLM:
    """Resilient ChatOllama adapter (retry + circuit breaker + concurrency guard).

    There is no secondary provider: when the local model is unavailable the
    caller receives LLMUnavailableError, which the API maps to HTTP 503.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._chat = ChatOllama(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            temperature=settings.llm_temperature,
            num_predict=settings.llm_max_tokens,
            client_kwargs={"timeout": settings.llm_timeout_seconds},
        )
        self._max_retries = settings.llm_max_retries
        self._breaker = CircuitBreaker(
            threshold=settings.llm_circuit_breaker_threshold,
            reset_seconds=settings.llm_circuit_breaker_reset_seconds,
        )
        self._semaphore = asyncio.Semaphore(settings.llm_max_concurrency)

    async def agenerate(self, system_prompt: str, user_prompt: str, operation: str) -> str:
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]

        async def _call() -> str:
            result = await self._chat.ainvoke(messages)
            return str(result.content)

        return await self._guarded(_call, operation)

    async def aclassify(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[TModel],
        operation: str,
    ) -> TModel:
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        structured = self._chat.with_structured_output(schema)

        async def _call() -> TModel:
            result = await structured.ainvoke(messages)
            if not isinstance(result, schema):
                raise ValueError("Structured output did not match schema")
            return result

        return await self._guarded(_call, operation)

    async def _guarded(self, call: Callable[[], Awaitable[T]], operation: str) -> T:
        try:
            self._breaker.before_call(_CIRCUIT_KEY)
        except UpstreamError as exc:
            LLM_REQUESTS.labels(operation=operation, result="circuit_open").inc()
            raise LLMUnavailableError("LLM circuit is open") from exc

        @retry(
            reraise=True,
            stop=stop_after_attempt(self._max_retries),
            wait=wait_exponential(multiplier=0.3, max=3.0),
            retry=retry_if_exception_type(Exception),
        )
        async def _do() -> T:
            async with self._semaphore:
                return await call()

        try:
            with LLM_LATENCY.labels(operation=operation).time():
                value = await _do()
        except Exception as exc:  # noqa: BLE001
            self._breaker.record_failure(_CIRCUIT_KEY)
            LLM_REQUESTS.labels(operation=operation, result="error").inc()
            logger.warning("llm_call_failed", operation=operation, error=type(exc).__name__)
            raise LLMUnavailableError("LLM call failed") from exc

        self._breaker.record_success(_CIRCUIT_KEY)
        LLM_REQUESTS.labels(operation=operation, result="success").inc()
        return value


@lru_cache
def get_llm() -> OllamaChatLLM:
    return OllamaChatLLM()
