import structlog

from okta_agent.core.metrics import TOOL_EXECUTIONS
from okta_agent.services.audit_service import audit_service
from okta_agent.services.policy_service import policy_gate
from okta_agent.tools.admin_tools import AssignGroupTool, ListUserAccessTool, RevokeGroupTool
from okta_agent.tools.base import Tool, ToolContext
from okta_agent.tools.contracts import ToolError, ToolResult
from okta_agent.tools.read_tools import CheckAccessTool, OnboardingHelpTool, WhoAmITool
from okta_agent.tools.registry import get_tool_spec

logger = structlog.get_logger(__name__)


class ToolGateway:
    """Single controlled execution point for all tools (MCP-style gateway)."""

    def __init__(self) -> None:
        tools: list[Tool] = [
            WhoAmITool(),
            CheckAccessTool(),
            OnboardingHelpTool(),
            ListUserAccessTool(),
            AssignGroupTool(),
            RevokeGroupTool(),
        ]
        self._tools: dict[str, Tool] = {tool.name: tool for tool in tools}

    async def execute(
        self,
        tool_name: str,
        context: ToolContext,
        confirmed: bool = False,
    ) -> ToolResult | ToolError:
        spec = get_tool_spec(tool_name)
        tool = self._tools.get(tool_name)
        if spec is None or tool is None:
            return ToolError(code="TOOL_NOT_ALLOWED", message="Tool is not in allow-list")

        decision = policy_gate.evaluate(context.actor, tool_name, context.actor.tenant_id)
        if not decision.allowed:
            self._audit(context, tool_name, "denied", {"reason": decision.reason})
            return ToolError(code="POLICY_DENIED", message=decision.reason)

        missing = [arg for arg in spec.required_args if not str(context.arguments.get(arg, "")).strip()]
        if missing:
            return ToolError(code="INVALID_ARGUMENTS", message=f"Missing arguments: {', '.join(missing)}")

        if decision.requires_confirmation and not confirmed:
            self._audit(context, tool_name, "pending_confirmation", {})
            return ToolError(
                code="CONFIRMATION_REQUIRED",
                message="Action requires human confirmation",
            )

        try:
            data = await tool.execute(context)
        except Exception as exc:  # noqa: BLE001
            self._audit(context, tool_name, "failure", {"error": type(exc).__name__})
            raise

        self._audit(context, tool_name, "success", {})
        return ToolResult(success=True, data=data)

    def _audit(
        self,
        context: ToolContext,
        tool_name: str,
        result: str,
        details: dict[str, object],
    ) -> None:
        TOOL_EXECUTIONS.labels(tool=tool_name, result=result).inc()
        audit_service.record(
            context.session,
            tenant_id=context.actor.tenant_id,
            actor_sub=context.actor.sub,
            action=f"tool.{tool_name}",
            result=result,
            correlation_id=context.correlation_id,
            details=details,
        )


tool_gateway = ToolGateway()
