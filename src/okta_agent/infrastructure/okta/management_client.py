from typing import Any, cast
from urllib.parse import urlparse

import httpx
import structlog

from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import UpstreamError
from okta_agent.infrastructure.okta.http import okta_http_client

logger = structlog.get_logger(__name__)


def _org_base_url(issuer: str) -> str:
    parsed = urlparse(issuer)
    return f"{parsed.scheme}://{parsed.netloc}"


class OktaManagementClient:
    """Okta Management API client using per-tenant M2M client credentials."""

    def __init__(self) -> None:
        self._timeout = get_settings().okta_http_timeout_seconds

    async def _get_token(self, issuer: str, client_id: str, client_secret: str) -> str:
        token_url = _org_base_url(issuer) + "/oauth2/v1/token"
        data = {
            "grant_type": "client_credentials",
            "scope": "okta.users.read okta.users.manage okta.groups.read okta.groups.manage",
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(token_url, data=data, auth=(client_id, client_secret))
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise UpstreamError("Failed to obtain Okta management token") from exc

        token = payload.get("access_token")
        if not isinstance(token, str):
            raise UpstreamError("Invalid Okta management token response")
        return token

    async def list_user_groups(
        self,
        issuer: str,
        client_id: str,
        client_secret: str,
        user_id: str,
    ) -> list[dict[str, Any]]:
        token = await self._get_token(issuer, client_id, client_secret)
        url = f"{_org_base_url(issuer)}/api/v1/users/{user_id}/groups"
        payload = await okta_http_client.request_json(
            "GET",
            url,
            upstream="okta_management",
            headers={"Authorization": f"Bearer {token}"},
        )
        return cast(list[dict[str, Any]], payload)

    async def assign_group(
        self,
        issuer: str,
        client_id: str,
        client_secret: str,
        group_id: str,
        user_id: str,
    ) -> None:
        token = await self._get_token(issuer, client_id, client_secret)
        url = f"{_org_base_url(issuer)}/api/v1/groups/{group_id}/users/{user_id}"
        await okta_http_client.request_json(
            "PUT",
            url,
            upstream="okta_management",
            headers={"Authorization": f"Bearer {token}"},
        )

    async def revoke_group(
        self,
        issuer: str,
        client_id: str,
        client_secret: str,
        group_id: str,
        user_id: str,
    ) -> None:
        token = await self._get_token(issuer, client_id, client_secret)
        url = f"{_org_base_url(issuer)}/api/v1/groups/{group_id}/users/{user_id}"
        await okta_http_client.request_json(
            "DELETE",
            url,
            upstream="okta_management",
            headers={"Authorization": f"Bearer {token}"},
        )


okta_management_client = OktaManagementClient()
