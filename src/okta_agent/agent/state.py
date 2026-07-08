from typing import Any, Literal, TypedDict

from okta_agent.domain.entities.actor import Actor

ResponseStatus = Literal["informational", "requires_confirmation", "blocked_by_policy"]


class AgentState(TypedDict, total=False):
    # Inputs
    actor: Actor
    session: Any
    correlation_id: str
    thread_id: str
    message: str
    confirmed: bool
    history: list[dict[str, str]]

    # Derived during the run
    requested_action: str
    tool_name: str
    arguments: dict[str, Any]

    # Outputs
    status: ResponseStatus
    result: dict[str, Any]
    response: str
