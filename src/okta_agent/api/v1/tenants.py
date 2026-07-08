from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from okta_agent.api.dependencies.context import get_correlation_id
from okta_agent.api.dependencies.platform import require_platform_admin
from okta_agent.core.exceptions import NotFoundError
from okta_agent.infrastructure.db import get_db
from okta_agent.infrastructure.repositories.tenant_repository import tenant_repository
from okta_agent.schemas.tenant import (
    GroupMappingRequest,
    GroupMappingResponse,
    OktaConfigRequest,
    OktaConfigResponse,
    TenantCreateRequest,
    TenantResponse,
)
from okta_agent.services.audit_service import audit_service
from okta_agent.services.onboarding_service import onboarding_service

router = APIRouter(dependencies=[Depends(require_platform_admin)])


@router.post("/admin/tenants", response_model=TenantResponse, status_code=201)
async def create_tenant(
    payload: TenantCreateRequest,
    session: Session = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
) -> TenantResponse:
    tenant = onboarding_service.create_tenant(
        session,
        key=payload.key,
        name=payload.name,
        feature_flags=payload.feature_flags,
        retention_policy=payload.retention_policy,
    )
    audit_service.record(
        session,
        tenant_id=tenant.id,
        actor_sub="platform-admin",
        action="tenant.create",
        result="success",
        correlation_id=correlation_id,
        details={"key": tenant.key},
    )
    return TenantResponse.model_validate(tenant, from_attributes=True)


@router.post("/admin/tenants/{tenant_id}/okta-config", response_model=OktaConfigResponse)
async def configure_okta(
    tenant_id: str,
    payload: OktaConfigRequest,
    session: Session = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
) -> OktaConfigResponse:
    config = onboarding_service.configure_okta(
        session,
        tenant_id=tenant_id,
        issuer=payload.issuer,
        audience=payload.audience,
        jwks_uri=payload.jwks_uri,
        client_id=payload.client_id,
        client_secret=payload.client_secret,
        enabled=payload.enabled,
    )
    await onboarding_service.verify_connectivity(config.jwks_uri)
    audit_service.record(
        session,
        tenant_id=tenant_id,
        actor_sub="platform-admin",
        action="tenant.okta_config",
        result="success",
        correlation_id=correlation_id,
        details={"issuer": config.issuer},
    )
    return OktaConfigResponse(
        tenant_id=config.tenant_id,
        issuer=config.issuer,
        audience=config.audience,
        jwks_uri=config.jwks_uri,
        enabled=config.enabled,
        has_management_credentials=config.encrypted_client_secret is not None,
    )


@router.post("/admin/tenants/{tenant_id}/group-mappings", response_model=GroupMappingResponse, status_code=201)
async def add_group_mapping(
    tenant_id: str,
    payload: GroupMappingRequest,
    session: Session = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
) -> GroupMappingResponse:
    mapping = onboarding_service.add_group_mapping(
        session,
        tenant_id=tenant_id,
        okta_group=payload.okta_group,
        role_name=payload.role_name,
        permissions=payload.permissions,
    )
    audit_service.record(
        session,
        tenant_id=tenant_id,
        actor_sub="platform-admin",
        action="tenant.group_mapping",
        result="success",
        correlation_id=correlation_id,
        details={"okta_group": payload.okta_group, "role": payload.role_name},
    )
    return GroupMappingResponse(
        id=mapping.id,
        tenant_id=tenant_id,
        okta_group=mapping.okta_group,
        role_name=payload.role_name,
        permissions=payload.permissions,
    )


@router.get("/admin/tenants/{tenant_id}", response_model=TenantResponse)
async def get_tenant(
    tenant_id: str,
    session: Session = Depends(get_db),
) -> TenantResponse:
    tenant = tenant_repository.get_by_id(session, tenant_id)
    if tenant is None:
        raise NotFoundError("Tenant not found")
    return TenantResponse.model_validate(tenant, from_attributes=True)
