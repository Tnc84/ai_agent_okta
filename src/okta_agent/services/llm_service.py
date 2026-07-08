import structlog

from okta_agent.agent.prompts import (
    INTENT_SYSTEM_PROMPT,
    SYNTHESIS_SYSTEM_PROMPT,
    build_intent_user_prompt,
    build_synthesis_user_prompt,
    build_tool_catalog,
)
from okta_agent.core.exceptions import LLMUnavailableError
from okta_agent.infrastructure.llm.ollama_client import get_llm
from okta_agent.schemas.agent_llm import IntentDecision

logger = structlog.get_logger(__name__)

_FALLBACK_TOOL = "onboarding_help"


class LLMService:
    """LLM-backed natural-language orchestration (no authorization decisions)."""

    async def classify_intent(
        self,
        message: str,
        history: list[dict[str, str]] | None = None,
    ) -> IntentDecision:
        system = INTENT_SYSTEM_PROMPT.format(tool_catalog=build_tool_catalog())
        user = build_intent_user_prompt(message, history)
        try:
            decision = await get_llm().aclassify(
                system_prompt=system,
                user_prompt=user,
                schema=IntentDecision,
                operation="intent",
            )
        except LLMUnavailableError:
            raise
        except Exception as exc:  # noqa: BLE001
            # Parsing/validation issues degrade to safe read-only Q&A, not 503.
            logger.warning("intent_parse_failed", error=type(exc).__name__)
            return IntentDecision(tool_name=_FALLBACK_TOOL, arguments={"question": message})

        if not decision.tool_name:
            return IntentDecision(tool_name=_FALLBACK_TOOL, arguments={"question": message})
        return decision

    async def synthesize_response(
        self,
        message: str,
        tool_name: str,
        status: str,
        result: dict[str, object],
        history: list[dict[str, str]] | None = None,
    ) -> str:
        user = build_synthesis_user_prompt(message, tool_name, status, result, history)
        return await get_llm().agenerate(
            system_prompt=SYNTHESIS_SYSTEM_PROMPT,
            user_prompt=user,
            operation="synthesis",
        )


llm_service = LLMService()
