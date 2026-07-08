from sqlalchemy import select
from sqlalchemy.orm import Session

from okta_agent.models.audit import AuditEvent


class AuditRepository:
    def record(self, session: Session, event: AuditEvent) -> AuditEvent:
        session.add(event)
        session.flush()
        return event

    def list_for_tenant(
        self,
        session: Session,
        tenant_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AuditEvent]:
        stmt = (
            select(AuditEvent)
            .where(AuditEvent.tenant_id == tenant_id)
            .order_by(AuditEvent.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(session.scalars(stmt).all())


audit_repository = AuditRepository()
