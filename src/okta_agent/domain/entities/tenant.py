from pydantic import BaseModel, ConfigDict


class TenantContext(BaseModel):
    model_config = ConfigDict(frozen=True)

    tenant_id: str
    issuer: str
    audience: str
