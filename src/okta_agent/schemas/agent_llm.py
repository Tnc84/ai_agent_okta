from pydantic import BaseModel, Field


class IntentDecision(BaseModel):
    """Structured intent produced by the LLM.

    `tool_name` is validated against the tool registry downstream; anything
    unknown is coerced to the safe read-only `onboarding_help` path.
    """

    tool_name: str = Field(description="The tool that best matches the user's request.")
    arguments: dict[str, str] = Field(
        default_factory=dict,
        description="Arguments extracted from the message for the selected tool.",
    )
