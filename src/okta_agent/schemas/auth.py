from pydantic import BaseModel, Field


class ActorResponse(BaseModel):
    sub: str
    email: str | None = None
    groups: list[str] = Field(default_factory=list)
    tenant_id: str
    permissions: list[str] = Field(default_factory=list)
    scopes: list[str] = Field(default_factory=list)
