from typing import Any

from okta_agent.agent.state import AgentState
from okta_agent.infrastructure.repositories.conversation_repository import conversation_repository
from okta_agent.services.guardrails import guardrails
from okta_agent.services.llm_service import llm_service
from okta_agent.services.policy_service import policy_gate
from okta_agent.tools.base import ToolContext
from okta_agent.tools.contracts import ToolError, ToolResult
from okta_agent.tools.gateway import tool_gateway
from okta_agent.tools.registry import get_tool_spec

_FALLBACK_TOOL = "onboarding_help"


async def intent_detection(state: AgentState) -> AgentState:
    message = state.get("message", "")
    # Guardrail: on suspected prompt injection, degrade to safe read-only Q&A
    # without consulting the LLM for routing.
    if guardrails.is_suspicious(message):
        return {
            **state,
            "requested_action": _FALLBACK_TOOL,
            "tool_name": _FALLBACK_TOOL,
            "arguments": {"question": message},
        }

    decision = await llm_service.classify_intent(message, state.get("history"))
    # Inline arguments provided by the caller take precedence over LLM-extracted ones.
    arguments = {**decision.arguments, **state.get("arguments", {})}
    return {
        **state,
        "requested_action": decision.tool_name,
        "tool_name": decision.tool_name,
        "arguments": arguments,
    }


def tool_selection(state: AgentState) -> AgentState:
    # Constrain the LLM output to the allow-list: unknown tools fall back to
    # the safe knowledge Q&A path. The LLM can never invent a tool.
    if get_tool_spec(state.get("tool_name", "")) is None:
        return {
            **state,
            "tool_name": _FALLBACK_TOOL,
            "arguments": {"question": state.get("message", "")},
        }
    return state


def policy_precheck(state: AgentState) -> AgentState:
    actor = state["actor"]
    decision = policy_gate.evaluate(actor, state["tool_name"], actor.tenant_id)
    if not decision.allowed:
        return {
            **state,
            "status": "blocked_by_policy",
            "result": {
                "reason": decision.reason,
                "required_permission": decision.required_permission,
            },
        }
    return state


async def tool_execution(state: AgentState) -> AgentState:
    if state.get("status") == "blocked_by_policy":
        return state

    context = ToolContext(
        actor=state["actor"],
        session=state["session"],
        correlation_id=state["correlation_id"],
        arguments=state.get("arguments", {}),
    )
    outcome = await tool_gateway.execute(
        state["tool_name"],
        context,
        confirmed=state.get("confirmed", False),
    )

    if isinstance(outcome, ToolError):
        status: Any = (
            "requires_confirmation"
            if outcome.code == "CONFIRMATION_REQUIRED"
            else "blocked_by_policy"
        )
        return {
            **state,
            "status": status,
            "result": {"code": outcome.code, "message": outcome.message},
        }

    if isinstance(outcome, ToolResult):
        return {**state, "status": "informational", "result": outcome.data}
    return state


async def response_synthesis(state: AgentState) -> AgentState:
    # Natural-language phrasing is delegated to the LLM for every outcome.
    # The status is already decided deterministically upstream and is not
    # changed here. If the LLM is unavailable, LLMUnavailableError -> 503.
    status = state.get("status", "informational")
    response = await llm_service.synthesize_response(
        message=state.get("message", ""),
        tool_name=state.get("tool_name", ""),
        status=status,
        result=state.get("result", {}),
        history=state.get("history"),
    )
    return {**state, "response": response}


def audit_finalize(state: AgentState) -> AgentState:
    session = state["session"]
    thread_id = state.get("thread_id", "")
    if thread_id:
        conversation_repository.add_message(session, thread_id, "user", state.get("message", ""))
        conversation_repository.add_message(
            session, thread_id, "assistant", state.get("response", "")
        )
    return state
