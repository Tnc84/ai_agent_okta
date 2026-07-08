from pydantic import BaseModel, Field


class ToolRequest(BaseModel):
    name: str
    tenant_id: str
    actor_sub: str
    arguments: dict[str, object] = Field(default_factory=dict)


class ToolResult(BaseModel):
    success: bool
    data: dict[str, object] = Field(default_factory=dict)


class ToolError(BaseModel):
    code: str
    message: str
