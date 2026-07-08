from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from okta_agent.core.exceptions import AuthError
from okta_agent.domain.entities.actor import Actor
from okta_agent.infrastructure.db import get_db
from okta_agent.mappers.actor_mapper import claims_to_actor
from okta_agent.services.auth_service import auth_service
from okta_agent.services.rbac_service import rbac_service
from okta_agent.services.tenant_service import tenant_context_service
from okta_agent.services.user_service import user_service

bearer = HTTPBearer(auto_error=False)


async def get_current_actor(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(get_db),
) -> Actor:
    if credentials is None or not credentials.credentials:
        raise AuthError("Missing bearer token")

    claims = await auth_service.authenticate(credentials.credentials)
    tenant = tenant_context_service.resolve(session, claims)
    actor = claims_to_actor(claims, tenant.id)
    enriched = rbac_service.enrich_actor(session, actor)
    user_service.provision_on_login(session, enriched)
    return enriched


def require_permission(
    permission: str,
) -> Callable[[Actor], Coroutine[Any, Any, Actor]]:
    async def dependency(actor: Actor = Depends(get_current_actor)) -> Actor:
        rbac_service.require_permission(actor, permission)
        return actor

    return dependency
