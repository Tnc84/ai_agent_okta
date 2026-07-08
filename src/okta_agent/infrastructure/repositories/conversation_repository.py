from sqlalchemy import select
from sqlalchemy.orm import Session

from okta_agent.models.conversation import ConversationMessage, ConversationThread


class ConversationRepository:
    def create_thread(self, session: Session, tenant_id: str, actor_sub: str) -> ConversationThread:
        thread = ConversationThread(tenant_id=tenant_id, actor_sub=actor_sub)
        session.add(thread)
        session.flush()
        return thread

    def get_thread(self, session: Session, thread_id: str) -> ConversationThread | None:
        return session.get(ConversationThread, thread_id)

    def add_message(
        self,
        session: Session,
        thread_id: str,
        role: str,
        content: str,
    ) -> ConversationMessage:
        message = ConversationMessage(thread_id=thread_id, role=role, content=content)
        session.add(message)
        session.flush()
        return message

    def list_messages(self, session: Session, thread_id: str) -> list[ConversationMessage]:
        stmt = (
            select(ConversationMessage)
            .where(ConversationMessage.thread_id == thread_id)
            .order_by(ConversationMessage.created_at.asc())
        )
        return list(session.scalars(stmt).all())


conversation_repository = ConversationRepository()
