import httpx
from sqlalchemy.orm import Session

from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import ConflictError, NotFoundError, UpstreamError
from okta_agent.core.security import get_secret_cipher
from okta_agent.infrastructure.repositories.rbac_repository import rbac_repository
from okta_agent.infrastructure.repositories.tenant_repository import tenant_repository
from okta_agent.models.rbac import GroupRoleMapping
from okta_agent.models.tenant import Tenant, TenantOktaConfig


class OnboardingService:
    """Self-service onboarding for Okta tenants (org registration)."""

    def __init__(self) -> None:
        self._settings = get_settings()

    def create_tenant(
        self,
        session: Session,
        key: str,
        name: str,
        feature_flags: dict[str, object],
        retention_policy: dict[str, object],
    ) -> Tenant:
        if tenant_repository.get_by_key(session, key) is not None:
            raise ConflictError("Tenant key already exists")
        tenant = Tenant(
            key=key,
            name=name,
            status="active",
            feature_flags=feature_flags,
            retention_policy=retention_policy,
        )
        return tenant_repository.create(session, tenant)

    def configure_okta(
        self,
        session: Session,
        tenant_id: str,
        issuer: str,
        audience: str,
        jwks_uri: str | None,
        client_id: str | None,
        client_secret: str | None,
        enabled: bool,
    ) -> TenantOktaConfig:
        tenant = tenant_repository.get_by_id(session, tenant_id)
        if tenant is None:
            raise NotFoundError("Tenant not found")

        cipher = get_secret_cipher()
        resolved_jwks = jwks_uri or issuer.rstrip("/") + "/v1/keys"
        config = TenantOktaConfig(
            tenant_id=tenant_id,
            issuer=issuer.strip(),
            audience=audience.strip(),
            jwks_uri=resolved_jwks,
            encrypted_client_id=cipher.encrypt(client_id) if client_id else None,
            encrypted_client_secret=cipher.encrypt(client_secret) if client_secret else None,
            enabled=enabled,
        )
        return tenant_repository.upsert_okta_config(session, config)

    async def verify_connectivity(self, jwks_uri: str) -> bool:
        try:
            async with httpx.AsyncClient(timeout=self._settings.okta_http_timeout_seconds) as client:
                response = await client.get(jwks_uri)
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise UpstreamError("Unable to reach tenant JWKS endpoint") from exc
        return isinstance(payload, dict) and "keys" in payload

    def add_group_mapping(
        self,
        session: Session,
        tenant_id: str,
        okta_group: str,
        role_name: str,
        permissions: list[str],
    ) -> GroupRoleMapping:
        tenant = tenant_repository.get_by_id(session, tenant_id)
        if tenant is None:
            raise NotFoundError("Tenant not found")

        role = rbac_repository.get_or_create_role(session, tenant_id, role_name)
        for permission in permissions:
            rbac_repository.add_permission(session, role.id, permission)
        return rbac_repository.add_group_mapping(session, tenant_id, okta_group, role.id)


onboarding_service = OnboardingService()
