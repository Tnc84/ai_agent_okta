from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from okta_agent.api.dependencies.auth import get_current_actor
from okta_agent.api.dependencies.context import get_correlation_id
from okta_agent.core.exceptions import ForbiddenError, NotFoundError
from okta_agent.domain.entities.actor import Actor
from okta_agent.infrastructure.db import get_db
from okta_agent.infrastructure.repositories.conversation_repository import conversation_repository
from okta_agent.schemas.chat import (
    ChatMessageRequest,
    ChatMessageResponse,
    MessageItem,
    ThreadResponse,
)
from okta_agent.services.agent_service import agent_service

router = APIRouter()


@router.post("/chat/messages", response_model=ChatMessageResponse)
async def post_message(
    payload: ChatMessageRequest,
    actor: Actor = Depends(get_current_actor),
    session: Session = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
) -> ChatMessageResponse:
    outcome = await agent_service.handle_message(
        session,
        actor=actor,
        message=payload.message,
        correlation_id=correlation_id,
        thread_id=payload.thread_id,
        confirmed=payload.confirmed,
    )
    return ChatMessageResponse(
        request_id=correlation_id,
        thread_id=outcome["thread_id"],
        status=outcome["status"],
        response=outcome["response"],
        result=outcome["result"],
        tool=outcome.get("tool"),
    )


@router.get("/chat/threads/{thread_id}", response_model=ThreadResponse)
async def get_thread(
    thread_id: str,
    actor: Actor = Depends(get_current_actor),
    session: Session = Depends(get_db),
) -> ThreadResponse:
    thread = conversation_repository.get_thread(session, thread_id)
    if thread is None:
        raise NotFoundError("Thread not found")
    if thread.tenant_id != actor.tenant_id or thread.actor_sub != actor.sub:
        raise ForbiddenError("Thread does not belong to the caller")

    messages = conversation_repository.list_messages(session, thread_id)
    return ThreadResponse(
        thread_id=thread_id,
        messages=[
            MessageItem(role=m.role, content=m.content, created_at=m.created_at) for m in messages
        ],
    )
