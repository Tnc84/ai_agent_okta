from typing import Literal, TypedDict


class AgentState(TypedDict):
    actor_sub: str
    tenant_id: str
    requested_action: str
    approved_tools: list[str]
    thread_id: str
    status: Literal["informational", "requires_confirmation", "blocked_by_policy"]
