from okta_agent.infrastructure.okta.jwks_client import JwksClient
from okta_agent.infrastructure.redis_client import get_redis_client
from okta_agent.infrastructure.security.token_validator import TokenValidator


class AuthService:
    """Authentication only: validates the Okta token signature and claims."""

    def __init__(self) -> None:
        self._validator = TokenValidator(JwksClient(get_redis_client()))

    async def authenticate(self, token: str) -> dict[str, object]:
        return await self._validator.validate(token)


auth_service = AuthService()
