from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import AuthError
from okta_agent.domain.entities.tenant import TenantContext


class TenantResolutionService:
    def __init__(self) -> None:
        self._settings = get_settings()

    def resolve(self, claims: dict[str, object]) -> TenantContext:
        issuer = str(claims.get("iss", "")).strip()
        if issuer not in self._settings.okta_allowed_issuers:
            raise AuthError("Invalid issuer")

        if self._settings.tenant_resolution_mode == "claim":
            tenant_id = str(claims.get("tenant_id", "")).strip()
            if not tenant_id:
                raise AuthError("Missing tenant_id claim")
        else:
            tenant_id = issuer

        audience = self._settings.okta_audiences[0] if self._settings.okta_audiences else ""
        return TenantContext(tenant_id=tenant_id, issuer=issuer, audience=audience)


tenant_resolution_service = TenantResolutionService()
