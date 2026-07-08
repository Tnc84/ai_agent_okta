from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from okta_agent.core.exceptions import AuthError
from okta_agent.domain.entities.actor import Actor
from okta_agent.services.auth_service import auth_service
from okta_agent.services.permission_service import permission_service

bearer = HTTPBearer(auto_error=False)


async def get_current_actor(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> Actor:
    if credentials is None or not credentials.credentials:
        raise AuthError("Missing bearer token")
    return await auth_service.authenticate_token(credentials.credentials)


def require_permission(permission: str):
    async def dependency(actor: Actor = Depends(get_current_actor)) -> Actor:
        permission_service.require_permission(actor, permission)
        return actor

    return dependency
