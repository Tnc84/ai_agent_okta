import base64
import json

from authlib.jose import JsonWebKey, JsonWebToken

from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import AuthError
from okta_agent.core.metrics import TOKEN_VALIDATION_FAILURES
from okta_agent.infrastructure.okta.jwks_client import JwksClient


class TokenValidator:
    def __init__(self, jwks_client: JwksClient) -> None:
        self._jwks_client = jwks_client
        self._jwt = JsonWebToken(["RS256"])
        self._settings = get_settings()

    async def validate(self, token: str) -> dict[str, object]:
        try:
            return await self._validate(token)
        except AuthError:
            TOKEN_VALIDATION_FAILURES.inc()
            raise

    async def _validate(self, token: str) -> dict[str, object]:
        unverified = self._decode_unverified_payload(token)
        issuer = str(unverified.get("iss", "")).strip()
        if issuer not in self._settings.okta_allowed_issuers:
            raise AuthError("Issuer is not allowed")

        jwks = await self._jwks_client.get_jwks(issuer)
        key_set = JsonWebKey.import_key_set(jwks)
        claims = self._jwt.decode(
            token,
            key_set,
            claims_options={
                "iss": {"essential": True, "values": self._settings.okta_allowed_issuers},
                "aud": {"essential": True, "values": self._settings.okta_audiences},
                "exp": {"essential": True},
                "nbf": {"essential": False},
                "iat": {"essential": False},
            },
        )
        try:
            claims.validate(leeway=self._settings.jwt_clock_skew_seconds)
        except Exception as exc:  # noqa: BLE001
            raise AuthError("Token claims validation failed") from exc
        return dict(claims)

    @staticmethod
    def _decode_unverified_payload(token: str) -> dict[str, object]:
        parts = token.split(".")
        if len(parts) != 3:
            raise AuthError("Invalid token format")
        payload_part = parts[1]
        padding = "=" * (-len(payload_part) % 4)
        try:
            decoded = base64.urlsafe_b64decode(payload_part + padding).decode("utf-8")
            payload = json.loads(decoded)
        except Exception as exc:  # noqa: BLE001
            raise AuthError("Invalid token payload") from exc
        if not isinstance(payload, dict):
            raise AuthError("Invalid token payload type")
        return payload
