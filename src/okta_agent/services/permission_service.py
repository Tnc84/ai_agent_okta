from okta_agent.core.exceptions import ForbiddenError
from okta_agent.domain.entities.actor import Actor

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "employee": {"read:self"},
    "manager": {"read:self", "read:team"},
    "tenant_admin": {"read:self", "read:team", "admin:tenant", "admin:access"},
}


class PermissionService:
    def derive_permissions(self, actor: Actor) -> list[str]:
        roles = self._extract_roles(actor.groups)
        permissions: set[str] = set()
        for role in roles:
            permissions.update(ROLE_PERMISSIONS.get(role, set()))
        return sorted(permissions)

    def require_permission(self, actor: Actor, permission: str) -> None:
        if permission not in set(actor.permissions):
            raise ForbiddenError("Insufficient permission")

    @staticmethod
    def _extract_roles(groups: list[str]) -> list[str]:
        roles: list[str] = []
        for group in groups:
            group_normalized = group.lower().strip()
            if group_normalized.endswith(":tenant_admin"):
                roles.append("tenant_admin")
            elif group_normalized.endswith(":manager"):
                roles.append("manager")
            elif group_normalized.endswith(":employee"):
                roles.append("employee")
        return roles


permission_service = PermissionService()
