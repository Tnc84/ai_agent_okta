from sqlalchemy.orm import Session

from okta_agent.core.exceptions import ForbiddenError
from okta_agent.domain.entities.actor import Actor
from okta_agent.infrastructure.repositories.rbac_repository import rbac_repository

# Deterministic fallback used only when a tenant has no DB-defined RBAC mappings.
DEFAULT_ROLE_PERMISSIONS: dict[str, set[str]] = {
    "employee": {"read:self"},
    "manager": {"read:self", "read:team"},
    "tenant_admin": {"read:self", "read:team", "admin:tenant", "admin:access"},
}


class RbacService:
    """Authorization: derives and enforces permissions for an actor."""

    def derive_permissions(
        self,
        session: Session,
        tenant_id: str,
        groups: list[str],
    ) -> list[str]:
        if rbac_repository.has_mappings(session, tenant_id):
            permissions = rbac_repository.permissions_for_groups(session, tenant_id, groups)
            return sorted(set(permissions))
        return self._fallback_permissions(groups)

    def enrich_actor(self, session: Session, actor: Actor) -> Actor:
        permissions = self.derive_permissions(session, actor.tenant_id, actor.groups)
        return actor.model_copy(update={"permissions": permissions})

    def require_permission(self, actor: Actor, permission: str) -> None:
        if permission not in set(actor.permissions):
            raise ForbiddenError("Insufficient permission")

    def _fallback_permissions(self, groups: list[str]) -> list[str]:
        permissions: set[str] = set()
        for role in self._extract_roles(groups):
            permissions.update(DEFAULT_ROLE_PERMISSIONS.get(role, set()))
        return sorted(permissions)

    @staticmethod
    def _extract_roles(groups: list[str]) -> list[str]:
        roles: list[str] = []
        for group in groups:
            normalized = group.lower().strip()
            if normalized.endswith(":tenant_admin"):
                roles.append("tenant_admin")
            elif normalized.endswith(":manager"):
                roles.append("manager")
            elif normalized.endswith(":employee"):
                roles.append("employee")
        return roles


rbac_service = RbacService()
