from typing import Protocol, TypeVar

from pydantic import BaseModel

TModel = TypeVar("TModel", bound=BaseModel)


class ChatLLM(Protocol):
    """Port for a chat language model used only for natural-language orchestration.

    Implementations must not make authorization decisions; those remain
    deterministic in the service layer (policy_gate + rbac_service).
    """

    async def agenerate(self, system_prompt: str, user_prompt: str, operation: str) -> str:
        """Return a free-form text completion."""
        ...

    async def aclassify(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[TModel],
        operation: str,
    ) -> TModel:
        """Return a structured completion validated against `schema`."""
        ...
