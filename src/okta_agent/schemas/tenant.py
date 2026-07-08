from datetime import datetime

from pydantic import BaseModel, Field


class TenantCreateRequest(BaseModel):
    key: str = Field(min_length=2, max_length=128)
    name: str = Field(min_length=2, max_length=255)
    feature_flags: dict[str, object] = Field(default_factory=dict)
    retention_policy: dict[str, object] = Field(default_factory=dict)


class TenantResponse(BaseModel):
    id: str
    key: str
    name: str
    status: str
    created_at: datetime


class OktaConfigRequest(BaseModel):
    issuer: str = Field(min_length=8, max_length=512)
    audience: str = Field(min_length=1, max_length=255)
    jwks_uri: str | None = Field(default=None, max_length=512)
    client_id: str | None = Field(default=None, max_length=255)
    client_secret: str | None = Field(default=None, max_length=1024)
    enabled: bool = True


class OktaConfigResponse(BaseModel):
    tenant_id: str
    issuer: str
    audience: str
    jwks_uri: str
    enabled: bool
    has_management_credentials: bool


class GroupMappingRequest(BaseModel):
    okta_group: str = Field(min_length=1, max_length=255)
    role_name: str = Field(min_length=1, max_length=128)
    permissions: list[str] = Field(default_factory=list)


class GroupMappingResponse(BaseModel):
    id: str
    tenant_id: str
    okta_group: str
    role_name: str
    permissions: list[str]
