from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from okta_agent.api.dependencies.auth import get_current_actor, require_permission
from okta_agent.domain.entities.actor import Actor
from okta_agent.infrastructure.db import get_db
from okta_agent.schemas.knowledge import (
    KnowledgeDocumentResponse,
    KnowledgeIngestRequest,
    KnowledgeSearchResponse,
)
from okta_agent.services.knowledge_service import knowledge_service

router = APIRouter()


@router.post("/knowledge", response_model=KnowledgeDocumentResponse, status_code=201)
async def ingest_document(
    payload: KnowledgeIngestRequest,
    actor: Actor = Depends(require_permission("admin:tenant")),
    session: Session = Depends(get_db),
) -> KnowledgeDocumentResponse:
    document = knowledge_service.ingest(
        session,
        tenant_id=actor.tenant_id,
        source=payload.source,
        title=payload.title,
        content=payload.content,
    )
    return KnowledgeDocumentResponse(
        id=document.id,
        source=document.source,
        version=document.version,
        title=document.title,
    )


@router.get("/knowledge/search", response_model=KnowledgeSearchResponse)
async def search_documents(
    q: str = Query(default="", max_length=512),
    actor: Actor = Depends(get_current_actor),
    session: Session = Depends(get_db),
) -> KnowledgeSearchResponse:
    matches = knowledge_service.search(session, tenant_id=actor.tenant_id, query=q)
    return KnowledgeSearchResponse(query=q, matches=matches)
