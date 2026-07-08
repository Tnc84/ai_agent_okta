from pydantic import BaseModel

from okta_agent.core.metrics import POLICY_DECISIONS
from okta_agent.domain.entities.actor import Actor
from okta_agent.tools.registry import get_tool_spec


class PolicyDecision(BaseModel):
    allowed: bool
    requires_confirmation: bool
    reason: str
    required_permission: str | None = None


class PolicyGate:
    """Deterministic authorization gate evaluated before any tool execution.

    Contains no LLM logic: decisions depend only on the actor, the tool
    contract, and the tenant boundary.
    """

    def evaluate(self, actor: Actor, tool_name: str, target_tenant_id: str) -> PolicyDecision:
        decision = self._decide(actor, tool_name, target_tenant_id)
        POLICY_DECISIONS.labels(decision=decision.reason).inc()
        return decision

    def _decide(self, actor: Actor, tool_name: str, target_tenant_id: str) -> PolicyDecision:
        spec = get_tool_spec(tool_name)
        if spec is None:
            return PolicyDecision(
                allowed=False,
                requires_confirmation=False,
                reason="tool_not_in_allow_list",
            )

        if target_tenant_id != actor.tenant_id:
            return PolicyDecision(
                allowed=False,
                requires_confirmation=False,
                reason="tenant_boundary_violation",
                required_permission=spec.required_permission,
            )

        if spec.required_permission not in set(actor.permissions):
            return PolicyDecision(
                allowed=False,
                requires_confirmation=False,
                reason="insufficient_permission",
                required_permission=spec.required_permission,
            )

        return PolicyDecision(
            allowed=True,
            requires_confirmation=spec.requires_confirmation,
            reason="allowed",
            required_permission=spec.required_permission,
        )


policy_gate = PolicyGate()
