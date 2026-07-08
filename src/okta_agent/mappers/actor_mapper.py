from okta_agent.core.exceptions import AuthError
from okta_agent.domain.entities.actor import Actor


def _as_str_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if isinstance(value, str) and value.strip():
        return [item for item in value.split() if item]
    return []


def claims_to_actor(claims: dict[str, object], tenant_id: str) -> Actor:
    """Map validated Okta claims to an authenticated Actor (without permissions)."""
    sub = str(claims.get("sub", "")).strip()
    if not sub:
        raise AuthError("Missing subject")

    email_value = claims.get("email")
    email = str(email_value) if email_value is not None else None

    return Actor(
        sub=sub,
        email=email,
        groups=_as_str_list(claims.get("groups", [])),
        tenant_id=tenant_id,
        permissions=[],
        scopes=_as_str_list(claims.get("scp", [])),
    )
