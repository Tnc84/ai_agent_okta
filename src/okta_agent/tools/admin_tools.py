from typing import Any

from sqlalchemy.orm import Session

from okta_agent.core.exceptions import ConfigurationError
from okta_agent.core.security import get_secret_cipher
from okta_agent.infrastructure.okta.management_client import okta_management_client
from okta_agent.infrastructure.repositories.tenant_repository import tenant_repository
from okta_agent.tools.base import ToolContext


def _management_credentials(session: Session, tenant_id: str) -> tuple[str, str, str]:
    config = tenant_repository.get_okta_config(session, tenant_id)
    if config is None or not config.enabled:
        raise ConfigurationError("Tenant Okta configuration missing or disabled")
    if not config.encrypted_client_id or not config.encrypted_client_secret:
        raise ConfigurationError("Tenant has no management credentials configured")
    cipher = get_secret_cipher()
    client_id = cipher.decrypt(config.encrypted_client_id)
    client_secret = cipher.decrypt(config.encrypted_client_secret)
    return config.issuer, client_id, client_secret


class ListUserAccessTool:
    name = "list_user_access"

    async def execute(self, context: ToolContext) -> dict[str, Any]:
        issuer, client_id, client_secret = _management_credentials(
            context.session, context.actor.tenant_id
        )
        user_id = str(context.arguments.get("user_id", "")).strip()
        groups = await okta_management_client.list_user_groups(
            issuer, client_id, client_secret, user_id
        )
        return {
            "user_id": user_id,
            "groups": [
                {"id": g.get("id"), "name": g.get("profile", {}).get("name")} for g in groups
            ],
        }


class AssignGroupTool:
    name = "assign_group"

    async def execute(self, context: ToolContext) -> dict[str, Any]:
        issuer, client_id, client_secret = _management_credentials(
            context.session, context.actor.tenant_id
        )
        user_id = str(context.arguments.get("user_id", "")).strip()
        group_id = str(context.arguments.get("group_id", "")).strip()
        await okta_management_client.assign_group(
            issuer, client_id, client_secret, group_id, user_id
        )
        return {"user_id": user_id, "group_id": group_id, "assigned": True}


class RevokeGroupTool:
    name = "revoke_group"

    async def execute(self, context: ToolContext) -> dict[str, Any]:
        issuer, client_id, client_secret = _management_credentials(
            context.session, context.actor.tenant_id
        )
        user_id = str(context.arguments.get("user_id", "")).strip()
        group_id = str(context.arguments.get("group_id", "")).strip()
        await okta_management_client.revoke_group(
            issuer, client_id, client_secret, group_id, user_id
        )
        return {"user_id": user_id, "group_id": group_id, "revoked": True}
