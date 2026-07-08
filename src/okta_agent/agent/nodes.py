from typing import Any

from okta_agent.agent.state import AgentState
from okta_agent.infrastructure.repositories.conversation_repository import conversation_repository
from okta_agent.services.guardrails import guardrails
from okta_agent.services.policy_service import policy_gate
from okta_agent.tools.base import ToolContext
from okta_agent.tools.contracts import ToolError, ToolResult
from okta_agent.tools.gateway import tool_gateway
from okta_agent.tools.registry import get_tool_spec


def _detect_intent(message: str) -> tuple[str, dict[str, Any]]:
    text = message.lower()
    if "who am i" in text or "cine sunt" in text or "whoami" in text:
        return "who_am_i", {}
    if "revoke" in text or "revoc" in text:
        return "revoke_group", {}
    if "assign" in text or "atribu" in text:
        return "assign_group", {}
    if ("list" in text or "lista" in text) and ("access" in text or "acces" in text):
        return "list_user_access", {}
    if "access" in text or "acces" in text:
        return "check_access", {}
    return "onboarding_help", {"question": message}


def intent_detection(state: AgentState) -> AgentState:
    message = state.get("message", "")
    # Guardrail: on suspected prompt injection, degrade to safe read-only Q&A.
    if guardrails.is_suspicious(message):
        return {
            **state,
            "requested_action": "onboarding_help",
            "tool_name": "onboarding_help",
            "arguments": {"question": message},
        }
    tool_name, arguments = _detect_intent(message)
    # Inline arguments provided by the caller take precedence over detected ones.
    arguments = {**arguments, **state.get("arguments", {})}
    return {**state, "requested_action": tool_name, "tool_name": tool_name, "arguments": arguments}


def tool_selection(state: AgentState) -> AgentState:
    # Fall back to knowledge Q&A if the detected tool is not a known contract.
    if get_tool_spec(state.get("tool_name", "")) is None:
        return {
            **state,
            "tool_name": "onboarding_help",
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
            "result": {"reason": decision.reason, "required_permission": decision.required_permission},
            "response": f"Action blocked by policy: {decision.reason}.",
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
        return {**state, "status": status, "result": {"code": outcome.code, "message": outcome.message}}

    if isinstance(outcome, ToolResult):
        return {**state, "status": "informational", "result": outcome.data}
    return state


def response_synthesis(state: AgentState) -> AgentState:
    if state.get("response"):
        return state
    status = state.get("status", "informational")
    if status == "requires_confirmation":
        text = "This action needs your explicit confirmation before it can run."
    elif status == "blocked_by_policy":
        text = "You are not allowed to perform this action."
    else:
        text = f"Completed '{state.get('tool_name')}'."
    return {**state, "response": text}


def audit_finalize(state: AgentState) -> AgentState:
    session = state["session"]
    thread_id = state.get("thread_id", "")
    if thread_id:
        conversation_repository.add_message(session, thread_id, "user", state.get("message", ""))
        conversation_repository.add_message(session, thread_id, "assistant", state.get("response", ""))
    return state
