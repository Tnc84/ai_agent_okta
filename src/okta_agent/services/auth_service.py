from okta_agent.core.exceptions import AuthError
from okta_agent.domain.entities.actor import Actor
from okta_agent.infrastructure.redis_client import get_redis_client
from okta_agent.infrastructure.okta.jwks_client import JwksClient
from okta_agent.infrastructure.security.token_validator import TokenValidator
from okta_agent.services.permission_service import permission_service
from okta_agent.services.tenant_service import tenant_resolution_service


class AuthService:
    def __init__(self) -> None:
        redis_client = get_redis_client()
        self._validator = TokenValidator(JwksClient(redis_client))

    async def authenticate_token(self, token: str) -> Actor:
        claims = await self._validator.validate(token)
        tenant_ctx = tenant_resolution_service.resolve(claims)

        sub = str(claims.get("sub", "")).strip()
        if not sub:
            raise AuthError("Missing subject")

        groups = claims.get("groups", [])
        if not isinstance(groups, list):
            groups = []
        scopes_claim = claims.get("scp", [])
        if isinstance(scopes_claim, list):
            scopes = [str(item) for item in scopes_claim]
        elif isinstance(scopes_claim, str):
            scopes = [item for item in scopes_claim.split() if item]
        else:
            scopes = []

        permissions = permission_service.derive_permissions(
            Actor(
                sub=sub,
                email=str(claims["email"]) if "email" in claims else None,
                groups=[str(item) for item in groups],
                tenant_id=tenant_ctx.tenant_id,
                permissions=[],
                scopes=scopes,
            )
        )

        return Actor(
            sub=sub,
            email=str(claims["email"]) if "email" in claims else None,
            groups=[str(item) for item in groups],
            tenant_id=tenant_ctx.tenant_id,
            permissions=permissions,
            scopes=scopes,
        )


auth_service = AuthService()
