from typing import Any

from sqlalchemy.orm import Session

from okta_agent.agent.graph import get_agent_graph
from okta_agent.agent.state import AgentState
from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import ForbiddenError, NotFoundError
from okta_agent.domain.entities.actor import Actor
from okta_agent.infrastructure.repositories.conversation_repository import conversation_repository
from okta_agent.services.guardrails import guardrails


class AgentService:
    """Runs the LangGraph supervisor for a single conversation turn."""

    async def handle_message(
        self,
        session: Session,
        actor: Actor,
        message: str,
        correlation_id: str,
        thread_id: str | None = None,
        confirmed: bool = False,
    ) -> dict[str, Any]:
        thread = self._resolve_thread(session, actor, thread_id)
        sanitized = guardrails.sanitize(message)
        history = self._load_history(session, thread.id)

        initial: AgentState = {
            "actor": actor,
            "session": session,
            "correlation_id": correlation_id,
            "thread_id": thread.id,
            "message": sanitized,
            "confirmed": confirmed,
            "arguments": {},
            "history": history,
        }

        graph = get_agent_graph()
        config = {"configurable": {"thread_id": thread.id}}
        final_state: AgentState = await graph.ainvoke(initial, config=config)

        return {
            "thread_id": thread.id,
            "status": final_state.get("status", "informational"),
            "response": final_state.get("response", ""),
            "result": final_state.get("result", {}),
            "tool": final_state.get("tool_name"),
        }

    def _load_history(self, session: Session, thread_id: str) -> list[dict[str, str]]:
        window = get_settings().llm_history_window
        if window <= 0:
            return []
        messages = conversation_repository.list_messages(session, thread_id)
        recent = messages[-window:]
        return [{"role": m.role, "content": m.content} for m in recent]

    def _resolve_thread(self, session: Session, actor: Actor, thread_id: str | None):  # type: ignore[no-untyped-def]
        if thread_id is None:
            return conversation_repository.create_thread(session, actor.tenant_id, actor.sub)

        thread = conversation_repository.get_thread(session, thread_id)
        if thread is None:
            raise NotFoundError("Thread not found")
        if thread.tenant_id != actor.tenant_id or thread.actor_sub != actor.sub:
            raise ForbiddenError("Thread does not belong to the caller")
        return thread


agent_service = AgentService()
