import structlog
from sqlalchemy.orm import Session

from okta_agent.domain.entities.actor import Actor
from okta_agent.infrastructure.repositories.user_repository import user_repository
from okta_agent.models.user import User

logger = structlog.get_logger(__name__)


class UserService:
    """Just-in-time provisioning of local user records from a validated actor."""

    def provision_on_login(self, session: Session, actor: Actor) -> User:
        display_name = actor.email.split("@")[0] if actor.email else None
        existing = user_repository.get_by_okta_sub(session, actor.tenant_id, actor.sub)
        if existing is None:
            user = user_repository.create(
                session,
                tenant_id=actor.tenant_id,
                okta_sub=actor.sub,
                email=actor.email,
                display_name=display_name,
            )
            logger.info("user_provisioned", tenant_id=actor.tenant_id)
            return user

        return user_repository.touch_login(session, existing, actor.email, display_name)


user_service = UserService()
