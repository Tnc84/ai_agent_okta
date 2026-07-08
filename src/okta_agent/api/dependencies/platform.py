import secrets

from fastapi import Header

from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import ConfigurationError, ForbiddenError


async def require_platform_admin(
    x_platform_admin_key: str | None = Header(default=None),
) -> None:
    configured = get_settings().platform_admin_api_key
    if not configured:
        raise ConfigurationError("Platform admin key is not configured")
    if not x_platform_admin_key or not secrets.compare_digest(x_platform_admin_key, configured):
        raise ForbiddenError("Invalid platform admin credentials")
