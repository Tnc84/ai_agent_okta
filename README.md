# Okta Agent (Enterprise, Okta-Only)

Microserviciu FastAPI orientat enterprise pentru validare token Okta, tenant isolation si policy-driven orchestration.

## Ce este implementat acum

- Faza 0:
  - bootstrap FastAPI
  - configurare pe medii cu `pydantic-settings`
  - logging structurat
  - middleware correlation ID + security headers
  - endpointuri `GET /api/v1/health` si `GET /api/v1/ready`
- Faza 1 (nucleu):
  - autentificare Bearer token
  - validare JWT/JWKS Okta (issuer + aud + exp/nbf/iat)
  - rezolvare tenant (`issuer` sau `claim`)
  - endpoint `GET /api/v1/auth/whoami`
- Faza 2 (fundatie date):
  - modele SQLAlchemy pentru tenants, config Okta, RBAC, conversatii, audit
- Faza 3 (minim):
  - RBAC determinist bazat pe grupuri Okta
  - dependinta `require_permission(...)` pentru endpointuri sensibile
  - endpoint `GET /api/v1/admin/ping` protejat cu permisiune
- Faza 5 (schelet):
  - contracte `ToolRequest` / `ToolResult` / `ToolError`
  - gateway tool cu read-first si admin guardrails

## Setup rapid

1. Creeaza mediu virtual Python 3.11.
2. Instaleaza dependintele din `pyproject.toml`.
3. Copiaza `.env.example` in `.env` si ajusteaza valorile.
4. Ruleaza aplicatia cu uvicorn folosind `okta_agent.main:app`.

## Directii urmatoare

- onboarding tenant self-service si repository layer
- policy gate complet inainte de fiecare tool call
- supervisor LangGraph end-to-end si checkpointing in Postgres
- integrare MCP cu adaptoare reale
