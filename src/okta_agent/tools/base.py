from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from okta_agent.domain.entities.actor import Actor


class ToolContext(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    actor: Actor
    session: Session
    correlation_id: str
    arguments: dict[str, Any] = {}


class Tool(Protocol):
    name: str

    async def execute(self, context: ToolContext) -> dict[str, Any]: ...
