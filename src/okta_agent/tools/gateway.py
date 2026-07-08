from okta_agent.core.exceptions import ForbiddenError
from okta_agent.tools.contracts import ToolError, ToolRequest, ToolResult


class ToolGateway:
    def __init__(self) -> None:
        self._read_tools = {"who_am_i", "check_access", "onboarding_help"}
        self._admin_tools = {"assign_group", "revoke_group", "list_user_access"}

    def execute(self, request: ToolRequest, has_permission: bool, confirmed: bool) -> ToolResult | ToolError:
        if request.name in self._admin_tools and not has_permission:
            raise ForbiddenError("Admin tool requires explicit permission")
        if request.name in self._admin_tools and not confirmed:
            return ToolError(code="CONFIRMATION_REQUIRED", message="Action requires human confirmation")
        if request.name not in self._read_tools | self._admin_tools:
            return ToolError(code="TOOL_NOT_ALLOWED", message="Tool is not in allow-list")
        return ToolResult(success=True, data={"tool": request.name, "tenant_id": request.tenant_id})


tool_gateway = ToolGateway()
