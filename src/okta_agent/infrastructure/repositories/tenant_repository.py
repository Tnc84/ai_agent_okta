from sqlalchemy import select
from sqlalchemy.orm import Session

from okta_agent.models.tenant import Tenant, TenantOktaConfig


class TenantRepository:
    def get_by_key(self, session: Session, key: str) -> Tenant | None:
        return session.scalar(select(Tenant).where(Tenant.key == key))

    def get_by_id(self, session: Session, tenant_id: str) -> Tenant | None:
        return session.get(Tenant, tenant_id)

    def get_by_issuer(self, session: Session, issuer: str) -> Tenant | None:
        config = session.scalar(
            select(TenantOktaConfig).where(TenantOktaConfig.issuer == issuer)
        )
        if config is None:
            return None
        return session.get(Tenant, config.tenant_id)

    def create(self, session: Session, tenant: Tenant) -> Tenant:
        session.add(tenant)
        session.flush()
        return tenant

    def get_okta_config(self, session: Session, tenant_id: str) -> TenantOktaConfig | None:
        return session.scalar(
            select(TenantOktaConfig).where(TenantOktaConfig.tenant_id == tenant_id)
        )

    def upsert_okta_config(self, session: Session, config: TenantOktaConfig) -> TenantOktaConfig:
        existing = self.get_okta_config(session, config.tenant_id)
        if existing is None:
            session.add(config)
            session.flush()
            return config
        existing.issuer = config.issuer
        existing.audience = config.audience
        existing.jwks_uri = config.jwks_uri
        existing.encrypted_client_id = config.encrypted_client_id
        existing.encrypted_client_secret = config.encrypted_client_secret
        existing.enabled = config.enabled
        session.flush()
        return existing


tenant_repository = TenantRepository()
