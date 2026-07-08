from pydantic import BaseModel, ConfigDict, Field


class Actor(BaseModel):
    model_config = ConfigDict(frozen=True)

    sub: str
    email: str | None = None
    groups: list[str] = Field(default_factory=list)
    tenant_id: str
    permissions: list[str] = Field(default_factory=list)
    scopes: list[str] = Field(default_factory=list)
