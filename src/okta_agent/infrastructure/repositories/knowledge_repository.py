from sqlalchemy import func, select
from sqlalchemy.orm import Session

from okta_agent.models.knowledge import KnowledgeDocument


class KnowledgeRepository:
    def add(self, session: Session, document: KnowledgeDocument) -> KnowledgeDocument:
        session.add(document)
        session.flush()
        return document

    def latest_version(self, session: Session, tenant_id: str, source: str) -> int:
        stmt = select(func.max(KnowledgeDocument.version)).where(
            KnowledgeDocument.tenant_id == tenant_id,
            KnowledgeDocument.source == source,
        )
        return session.scalar(stmt) or 0

    def search(
        self,
        session: Session,
        tenant_id: str,
        query: str,
        limit: int = 5,
    ) -> list[KnowledgeDocument]:
        stmt = select(KnowledgeDocument).where(KnowledgeDocument.tenant_id == tenant_id)
        if query:
            pattern = f"%{query.lower()}%"
            stmt = stmt.where(
                func.lower(KnowledgeDocument.content).like(pattern)
                | func.lower(KnowledgeDocument.title).like(pattern)
            )
        stmt = stmt.order_by(KnowledgeDocument.created_at.desc()).limit(limit)
        return list(session.scalars(stmt).all())


knowledge_repository = KnowledgeRepository()
