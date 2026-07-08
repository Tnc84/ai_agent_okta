from typing import Any

from sqlalchemy.orm import Session

from okta_agent.infrastructure.repositories.knowledge_repository import knowledge_repository
from okta_agent.models.knowledge import KnowledgeDocument


class KnowledgeService:
    """Tenant-isolated knowledge ingestion and retrieval."""

    def ingest(
        self,
        session: Session,
        tenant_id: str,
        source: str,
        title: str,
        content: str,
    ) -> KnowledgeDocument:
        next_version = knowledge_repository.latest_version(session, tenant_id, source) + 1
        document = KnowledgeDocument(
            tenant_id=tenant_id,
            source=source,
            version=next_version,
            title=title,
            content=content,
        )
        return knowledge_repository.add(session, document)

    def search(
        self,
        session: Session,
        tenant_id: str,
        query: str,
    ) -> list[dict[str, Any]]:
        documents = knowledge_repository.search(session, tenant_id, query)
        return [
            {
                "source": doc.source,
                "version": doc.version,
                "title": doc.title,
                "snippet": doc.content[:500],
            }
            for doc in documents
        ]


knowledge_service = KnowledgeService()
