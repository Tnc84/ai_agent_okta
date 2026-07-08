from sqlalchemy import select
from sqlalchemy.orm import Session

from okta_agent.models.rbac import AgentRole, GroupRoleMapping, RolePermission


class RbacRepository:
    def permissions_for_groups(
        self,
        session: Session,
        tenant_id: str,
        groups: list[str],
    ) -> list[str]:
        if not groups:
            return []
        stmt = (
            select(RolePermission.permission)
            .join(AgentRole, AgentRole.id == RolePermission.role_id)
            .join(GroupRoleMapping, GroupRoleMapping.role_id == AgentRole.id)
            .where(
                GroupRoleMapping.tenant_id == tenant_id,
                GroupRoleMapping.okta_group.in_(groups),
            )
        )
        return list(session.scalars(stmt).all())

    def has_mappings(self, session: Session, tenant_id: str) -> bool:
        stmt = select(GroupRoleMapping.id).where(
            GroupRoleMapping.tenant_id == tenant_id
        ).limit(1)
        return session.scalar(stmt) is not None

    def get_or_create_role(self, session: Session, tenant_id: str, name: str) -> AgentRole:
        role = session.scalar(
            select(AgentRole).where(AgentRole.tenant_id == tenant_id, AgentRole.name == name)
        )
        if role is None:
            role = AgentRole(tenant_id=tenant_id, name=name)
            session.add(role)
            session.flush()
        return role

    def add_permission(self, session: Session, role_id: str, permission: str) -> None:
        exists = session.scalar(
            select(RolePermission.id).where(
                RolePermission.role_id == role_id,
                RolePermission.permission == permission,
            )
        )
        if exists is None:
            session.add(RolePermission(role_id=role_id, permission=permission))
            session.flush()

    def add_group_mapping(
        self,
        session: Session,
        tenant_id: str,
        okta_group: str,
        role_id: str,
    ) -> GroupRoleMapping:
        mapping = GroupRoleMapping(
            tenant_id=tenant_id,
            okta_group=okta_group,
            role_id=role_id,
        )
        session.add(mapping)
        session.flush()
        return mapping


rbac_repository = RbacRepository()
