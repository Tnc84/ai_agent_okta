from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from okta_agent.models.user import User


class UserRepository:
    def get_by_okta_sub(self, session: Session, tenant_id: str, okta_sub: str) -> User | None:
        stmt = select(User).where(
            User.tenant_id == tenant_id,
            User.okta_sub == okta_sub,
        )
        return session.scalars(stmt).first()

    def create(
        self,
        session: Session,
        tenant_id: str,
        okta_sub: str,
        email: str | None,
        display_name: str | None,
    ) -> User:
        user = User(
            tenant_id=tenant_id,
            okta_sub=okta_sub,
            email=email,
            display_name=display_name,
            last_login_at=datetime.utcnow(),
        )
        session.add(user)
        session.flush()
        return user

    def touch_login(
        self,
        session: Session,
        user: User,
        email: str | None,
        display_name: str | None,
    ) -> User:
        user.last_login_at = datetime.utcnow()
        if email is not None:
            user.email = email
        if display_name is not None:
            user.display_name = display_name
        session.flush()
        return user


user_repository = UserRepository()
