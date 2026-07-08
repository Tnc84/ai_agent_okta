import structlog
from sqlalchemy.orm import Session

from okta_agent.infrastructure.repositories.audit_repository import audit_repository
from okta_agent.models.audit import AuditEvent

logger = structlog.get_logger(__name__)


class AuditService:
    """Persists security-relevant events and mirrors them to structured logs."""

    def record(
        self,
        session: Session,
        tenant_id: str,
        actor_sub: str,
        action: str,
        result: str,
        correlation_id: str,
        details: dict[str, object] | None = None,
    ) -> None:
        event = AuditEvent(
            tenant_id=tenant_id,
            actor_sub=actor_sub,
            action=action,
            result=result,
            correlation_id=correlation_id,
            details=details or {},
        )
        audit_repository.record(session, event)
        logger.info(
            "audit_event",
            tenant_id=tenant_id,
            actor_sub=actor_sub,
            action=action,
            result=result,
            correlation_id=correlation_id,
        )


audit_service = AuditService()
