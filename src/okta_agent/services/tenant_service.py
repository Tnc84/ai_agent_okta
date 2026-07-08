from sqlalchemy.orm import Session

from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import AuthError, ForbiddenError
from okta_agent.infrastructure.repositories.tenant_repository import tenant_repository
from okta_agent.models.tenant import Tenant


class TenantContextService:
    """Resolves the onboarded tenant for a request (fail-closed)."""

    def __init__(self) -> None:
        self._settings = get_settings()

    def resolve(self, session: Session, claims: dict[str, object]) -> Tenant:
        if self._settings.tenant_resolution_mode == "claim":
            key = str(claims.get("tenant_id", "")).strip()
            if not key:
                raise AuthError("Missing tenant_id claim")
            tenant = tenant_repository.get_by_key(session, key)
        else:
            issuer = str(claims.get("iss", "")).strip()
            tenant = tenant_repository.get_by_issuer(session, issuer)

        if tenant is None:
            raise ForbiddenError("Tenant is not onboarded")
        if tenant.status != "active":
            raise ForbiddenError("Tenant is not active")
        return tenant


tenant_context_service = TenantContextService()
