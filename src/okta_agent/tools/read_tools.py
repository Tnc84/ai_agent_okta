from typing import Any

from okta_agent.services.knowledge_service import knowledge_service
from okta_agent.tools.base import ToolContext


class WhoAmITool:
    name = "who_am_i"

    async def execute(self, context: ToolContext) -> dict[str, Any]:
        actor = context.actor
        return {
            "sub": actor.sub,
            "email": actor.email,
            "groups": actor.groups,
            "tenant_id": actor.tenant_id,
            "permissions": actor.permissions,
        }


class CheckAccessTool:
    name = "check_access"

    async def execute(self, context: ToolContext) -> dict[str, Any]:
        resource = str(context.arguments.get("resource", "")).strip()
        required_group = str(context.arguments.get("group", "")).strip()
        has_access = bool(required_group) and required_group in set(context.actor.groups)
        return {
            "resource": resource,
            "required_group": required_group,
            "has_access": has_access,
        }


class OnboardingHelpTool:
    name = "onboarding_help"

    async def execute(self, context: ToolContext) -> dict[str, Any]:
        question = str(context.arguments.get("question", "")).strip()
        snippets = knowledge_service.search(
            context.session,
            tenant_id=context.actor.tenant_id,
            query=question,
        )
        return {"question": question, "matches": snippets}
