from __future__ import annotations

import base64
import hashlib
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin

from authlib.jose import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey
from fastapi import FastAPI, Header, HTTPException, Path, status
from pydantic import BaseModel, Field


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _public_numbers_to_jwk(public_key: RSAPublicKey, kid: str) -> dict[str, str]:
    numbers = public_key.public_numbers()
    n = numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, "big")
    e = numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, "big")
    return {
        "kty": "RSA",
        "use": "sig",
        "alg": "RS256",
        "kid": kid,
        "n": _b64url(n),
        "e": _b64url(e),
    }


def _create_keypair() -> tuple[RSAPrivateKey, dict[str, str], str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    der = public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    kid = _b64url(hashlib.sha256(der).digest()[:12])
    return private_key, _public_numbers_to_jwk(public_key, kid), kid


MOCK_BASE_URL = "http://127.0.0.1:10000"
MOCK_ISSUER = f"{MOCK_BASE_URL}/oauth2/default"
MOCK_AUDIENCE = "api://default"
MOCK_CLIENT_ID = "mock-m2m-client"
MOCK_CLIENT_SECRET = "mock-m2m-secret"
MOCK_TOKEN_SCOPE = "okta.users.read okta.users.manage okta.groups.read okta.groups.manage"
TOKEN_TTL_SECONDS = 3600


@dataclass
class Group:
    id: str
    profile_name: str
    description: str
    members: set[str] = field(default_factory=set)


@dataclass
class User:
    id: str
    sub: str
    email: str
    given_name: str
    family_name: str


private_key, jwk, kid = _create_keypair()
management_tokens: set[str] = set()

users: dict[str, User] = {
    "00u_admin001": User(
        id="00u_admin001",
        sub="00u_admin001",
        email="admin@example.local",
        given_name="Platform",
        family_name="Admin",
    ),
    "00u_user001": User(
        id="00u_user001",
        sub="00u_user001",
        email="analyst@example.local",
        given_name="Tenant",
        family_name="Analyst",
    ),
}

groups: dict[str, Group] = {
    "00g_admins": Group(
        id="00g_admins",
        profile_name="admins",
        description="Platform administrators",
        members={"00u_admin001"},
    ),
    "00g_readers": Group(
        id="00g_readers",
        profile_name="readers",
        description="Read-only operators",
        members={"00u_user001"},
    ),
}


class ClientCredentialsRequest(BaseModel):
    grant_type: str
    scope: str = ""


class MintTokenRequest(BaseModel):
    user_id: str = Field(default="00u_admin001")
    audience: str = Field(default=MOCK_AUDIENCE)
    expires_in: int = Field(default=TOKEN_TTL_SECONDS, ge=60, le=86400)
    groups: list[str] | None = None
    extra_claims: dict[str, Any] = Field(default_factory=dict)


app = FastAPI(title="Mock Okta Services", version="1.0.0")


def _issue_jwt(payload: dict[str, Any]) -> str:
    header = {"alg": "RS256", "typ": "JWT", "kid": kid}
    token = jwt.encode(header=header, payload=payload, key=private_key)
    return token.decode("ascii")


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization")
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization")
    return authorization.replace("Bearer ", "", 1).strip()


def _require_management_token(authorization: str | None) -> None:
    token = _extract_bearer_token(authorization)
    if token not in management_tokens:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid management token")


def _resolve_user_groups(user_id: str) -> list[str]:
    return [group.profile_name for group in groups.values() if user_id in group.members]


@app.get("/oauth2/default/.well-known/openid-configuration")
async def openid_configuration() -> dict[str, Any]:
    return {
        "issuer": MOCK_ISSUER,
        "jwks_uri": f"{MOCK_ISSUER}/v1/keys",
        "token_endpoint": f"{MOCK_ISSUER}/v1/token",
        "authorization_endpoint": f"{MOCK_ISSUER}/v1/authorize",
        "response_types_supported": ["token", "code"],
        "subject_types_supported": ["public"],
        "id_token_signing_alg_values_supported": ["RS256"],
        "token_endpoint_auth_methods_supported": ["client_secret_basic", "client_secret_post"],
        "claims_supported": ["sub", "iss", "aud", "exp", "iat", "nbf", "email", "groups"],
    }


@app.get("/oauth2/default/v1/keys")
async def default_keys() -> dict[str, list[dict[str, str]]]:
    return {"keys": [jwk]}


@app.get("/oauth2/default/v1/authorize")
async def default_authorize() -> dict[str, str]:
    return {"message": "Mock authorize endpoint. Use /mock/token for local testing."}


@app.post("/oauth2/default/v1/token")
async def default_token(body: ClientCredentialsRequest) -> dict[str, Any]:
    if body.grant_type != "client_credentials":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported grant_type")
    now = int(time.time())
    payload = {
        "iss": MOCK_ISSUER,
        "sub": "service-client",
        "aud": MOCK_AUDIENCE,
        "iat": now,
        "nbf": now,
        "exp": now + TOKEN_TTL_SECONDS,
        "scope": body.scope or MOCK_TOKEN_SCOPE,
    }
    return {
        "access_token": _issue_jwt(payload),
        "token_type": "Bearer",
        "expires_in": TOKEN_TTL_SECONDS,
        "scope": body.scope or MOCK_TOKEN_SCOPE,
    }


@app.post("/oauth2/v1/token")
async def management_token(body: ClientCredentialsRequest) -> dict[str, Any]:
    if body.grant_type != "client_credentials":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported grant_type")
    scope = body.scope or MOCK_TOKEN_SCOPE
    now = int(time.time())
    payload = {
        "iss": MOCK_ISSUER,
        "sub": MOCK_CLIENT_ID,
        "aud": "okta-management-api",
        "iat": now,
        "nbf": now,
        "exp": now + TOKEN_TTL_SECONDS,
        "scope": scope,
    }
    token = _issue_jwt(payload)
    management_tokens.add(token)
    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": TOKEN_TTL_SECONDS,
        "scope": scope,
    }


@app.post("/mock/token")
async def mint_user_token(body: MintTokenRequest) -> dict[str, Any]:
    user = users.get(body.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    now = int(time.time())
    payload = {
        "iss": MOCK_ISSUER,
        "sub": user.sub,
        "aud": body.audience,
        "iat": now,
        "nbf": now,
        "exp": now + body.expires_in,
        "email": user.email,
        "given_name": user.given_name,
        "family_name": user.family_name,
        "groups": body.groups if body.groups is not None else _resolve_user_groups(user.id),
    }
    payload.update(body.extra_claims)
    return {"access_token": _issue_jwt(payload), "token_type": "Bearer", "expires_in": body.expires_in}


@app.get("/mock/users")
async def list_mock_users() -> dict[str, list[dict[str, str]]]:
    return {
        "users": [
            {
                "id": user.id,
                "sub": user.sub,
                "email": user.email,
                "given_name": user.given_name,
                "family_name": user.family_name,
            }
            for user in users.values()
        ]
    }


@app.get("/mock/groups")
async def list_mock_groups() -> dict[str, list[dict[str, Any]]]:
    return {
        "groups": [
            {
                "id": group.id,
                "profile": {"name": group.profile_name, "description": group.description},
                "members": sorted(group.members),
            }
            for group in groups.values()
        ]
    }


@app.get("/api/v1/users/{user_id}/groups")
async def user_groups(
    user_id: str = Path(..., min_length=1),
    authorization: str | None = Header(default=None),
) -> list[dict[str, Any]]:
    _require_management_token(authorization)
    user = users.get(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    response: list[dict[str, Any]] = []
    for group in groups.values():
        if user_id in group.members:
            response.append(
                {
                    "id": group.id,
                    "type": "OKTA_GROUP",
                    "profile": {"name": group.profile_name, "description": group.description},
                    "_links": {
                        "self": {
                            "href": urljoin(MOCK_BASE_URL + "/", f"api/v1/groups/{group.id}"),
                        }
                    },
                }
            )
    return response


@app.put("/api/v1/groups/{group_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def assign_user_to_group(
    group_id: str = Path(..., min_length=1),
    user_id: str = Path(..., min_length=1),
    authorization: str | None = Header(default=None),
) -> None:
    _require_management_token(authorization)
    if group_id not in groups:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")
    if user_id not in users:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    groups[group_id].members.add(user_id)


@app.delete("/api/v1/groups/{group_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_user_from_group(
    group_id: str = Path(..., min_length=1),
    user_id: str = Path(..., min_length=1),
    authorization: str | None = Header(default=None),
) -> None:
    _require_management_token(authorization)
    if group_id not in groups:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")
    if user_id not in users:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    groups[group_id].members.discard(user_id)

