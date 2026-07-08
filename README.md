# Okta Agent (Enterprise, Okta-Only)

A FastAPI microservice deliverable for companies that use Okta as their IdP.
It validates Okta tokens directly, enforces strict tenant isolation, applies deterministic authorization (RBAC + policy gate), and orchestrates tools through LangGraph with full auditing.

## Architecture (Layers)

- `api/` — FastAPI routers and dependencies (`get_current_actor`, `require_permission`, `require_platform_admin`).
- `core/` — config, logging (with redaction), security (secret encryption), metrics, middleware, exceptions.
- `domain/` — entities (`Actor`, `TenantContext`).
- `mappers/` — Okta claim-to-domain mappings.
- `services/` — use cases (auth, tenant, rbac, policy, onboarding, audit, knowledge, agent, guardrails).
- `agent/` — LangGraph graph (nodes + state + LLM prompts).
- `tools/` — registry, contracts, gateway, and read/admin tools.
- `infrastructure/` — DB, Redis, rate limiter, resilient Okta client, JWKS, Management API, LLM client (Ollama), repositories.
- `models/` — SQLAlchemy models; `alembic/` — migrations.

## Request Flow

1. Okta bearer token -> JWT/JWKS validation (issuer, aud, exp, nbf; `alg=none` rejected).
2. Tenant resolution (DB) by issuer or `tenant_id` claim (fail-closed if not onboarded/active).
3. `Actor` enrichment with permissions (DB-driven RBAC, deterministic fallback).
4. Chat -> LangGraph: `intent_detection -> tool_selection -> policy_precheck -> tool_execution -> response_synthesis -> audit_finalize`.
5. Every tool call goes through policy gate + argument validation + confirmation (for write actions) + audit.

`intent_detection` and `response_synthesis` use a local LLM (Mistral via Ollama).
Authorization remains deterministic: the LLM does not make security decisions and is constrained to tools in the registry (unknown tool -> `onboarding_help`).

## Local LLM (Mistral / Ollama)

- Single provider, no fallback: if Ollama/Mistral is unavailable, `POST /chat/messages` returns `503`.
- Resilience: retry with backoff, circuit breaker (fail-fast), concurrency guard, and health check integration in `GET /ready`.
- `.env` config: `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`,
  `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_CIRCUIT_BREAKER_THRESHOLD`,
  `LLM_CIRCUIT_BREAKER_RESET_SECONDS`, `LLM_MAX_CONCURRENCY`, `LLM_HISTORY_WINDOW`.
- LLM retries are applied only to transient failures (timeout/transport/5xx/429), not deterministic errors.
- Conversation checkpointing is persisted in PostgreSQL (`AsyncPostgresSaver`) using `thread_id`.

## Conversations and Persistence

- Multi-turn context: the latest messages from the thread are loaded and injected into prompts (window controlled by `LLM_HISTORY_WINDOW`).
- LangGraph uses PostgreSQL checkpointing so per-thread state remains recoverable across requests.
- JIT user provisioning: on the first valid request from an Okta actor, a minimal local user record (`users`) is created, then `last_login_at` is updated on subsequent logins.

Quick Ollama setup:

```bash
ollama serve
ollama pull mistral
```

With Docker Compose, pull the model in the `ollama` container:

```bash
docker compose up -d ollama
docker compose exec ollama ollama pull mistral
```

## Main API (prefix `/api/v1`)

- `GET /health`, `GET /ready` (returns `503` if at least one dependency check fails), `GET /metrics`
- `GET /auth/whoami`
- `POST /chat/messages`, `GET /chat/threads/{id}`
- `POST /knowledge`, `GET /knowledge/search`
- Provisioning (platform admin, `X-Platform-Admin-Key` header):
  - `POST /admin/tenants`
  - `POST /admin/tenants/{id}/okta-config`
  - `POST /admin/tenants/{id}/group-mappings`
  - `GET /admin/tenants/{id}`

## Local Run

1. Create a Python 3.11 virtual environment and install the package (`pip install ".[dev]"`).
2. Copy `.env.example` to `.env` and fill values (including Fernet `SECRET_ENCRYPTION_KEY` and `PLATFORM_ADMIN_API_KEY`).
3. Start PostgreSQL and Redis (or `docker compose up postgres redis`).
4. Start Ollama and pull the model (`ollama serve` + `ollama pull mistral`).
5. Apply Alembic migrations (`alembic upgrade head`) — includes the `users` table for JIT provisioning.
6. Run the service with uvicorn (`okta_agent.main:app`).

Alternatively, run the full stack: `docker compose up --build`.

## Client Onboarding (Checklist)

1. In Okta: create an OIDC app + Authorization Server; expose `groups` claim (and optionally `tenant_id`).
2. For admin tools: create an M2M app with minimum scopes (`okta.users.*`, `okta.groups.*`).
3. `POST /admin/tenants` -> create tenant.
4. `POST /admin/tenants/{id}/okta-config` -> issuer, audience, jwks_uri, M2M credentials (encrypted at rest).
5. `POST /admin/tenants/{id}/group-mappings` -> map Okta groups to internal roles/permissions.
6. Test `GET /auth/whoami`, then `POST /chat/messages`.

## Security

- HTTPS-only in production, allowlisted CORS, security headers (HSTS/CSP/X-Frame-Options).
- Per-identity rate limiting (Redis).
- Tenant secrets encrypted with Fernet; no tokens/secrets in logs (redaction).
- Prompt-injection guardrails + deterministic policy gate (LLM cannot escalate privileges).
- Auditing for all tool calls and provisioning actions.
