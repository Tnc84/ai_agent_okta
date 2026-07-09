# Mock Okta Services (Local)

This folder provides a local mock for Okta-like OIDC and Management APIs so you can run and test `okta-agent` without a real Okta tenant.

## What is included

- OIDC discovery endpoint:
  - `GET /oauth2/default/.well-known/openid-configuration`
- JWKS endpoint used by token validation:
  - `GET /oauth2/default/v1/keys`
- OAuth token endpoints:
  - `POST /oauth2/default/v1/token` (generic client credentials token)
  - `POST /oauth2/v1/token` (management token used by admin tools)
- Management endpoints used by the app:
  - `GET /api/v1/users/{user_id}/groups`
  - `PUT /api/v1/groups/{group_id}/users/{user_id}`
  - `DELETE /api/v1/groups/{group_id}/users/{user_id}`
- Helper endpoints for local testing:
  - `POST /mock/token` (mint user JWT accepted by your app)
  - `GET /mock/users`
  - `GET /mock/groups`

## Seed identities and groups

- Users:
  - `00u_admin001` (`admin@example.local`)
  - `00u_user001` (`analyst@example.local`)
- Groups:
  - `admins` (`00g_admins`) -> contains `00u_admin001`
  - `readers` (`00g_readers`) -> contains `00u_user001`
- M2M credentials for management token endpoint:
  - `client_id`: `mock-m2m-client`
  - `client_secret`: `mock-m2m-secret`

## Run

Use your project virtual environment:

```bash
uvicorn mock.mock_okta_server:app --host 127.0.0.1 --port 10000
```

Or on Windows:

```bash
mock\start_mock_okta.cmd
```

## App `.env` values for local mock

Set:

- `OKTA_ALLOWED_ISSUERS=http://127.0.0.1:10000/oauth2/default`
- `OKTA_AUDIENCES=api://default`

Keep your own:

- `SECRET_ENCRYPTION_KEY`
- `PLATFORM_ADMIN_API_KEY`

For tenant onboarding in your API:

- `issuer`: `http://127.0.0.1:10000/oauth2/default`
- `audience`: `api://default`
- `jwks_uri`: `http://127.0.0.1:10000/oauth2/default/v1/keys`
- `client_id`: `mock-m2m-client`
- `client_secret`: `mock-m2m-secret`

## Mint a user token for `GET /auth/whoami`

Request:

```bash
curl -X POST "http://127.0.0.1:10000/mock/token" -H "Content-Type: application/json" -d "{\"user_id\":\"00u_admin001\"}"
```

The response contains `access_token`. Use it as bearer token in your app calls.

## Notes

- The mock signs JWTs with an in-memory RSA key and serves the matching JWKS.
- Restarting the mock rotates keys and invalidates previously minted tokens.
- This is intentionally fail-closed for management APIs: missing/invalid bearer token returns `401`.
