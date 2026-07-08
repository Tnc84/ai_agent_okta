# Okta Agent (Enterprise, Okta-Only)

Microserviciu FastAPI livrabil ca produs pentru companii care folosesc Okta ca IdP.
Validează direct token-urile Okta, izolează strict pe tenant, aplică autorizare
deterministă (RBAC + policy gate) și orchestrează tool-uri prin LangGraph, cu audit complet.

## Arhitectură (layere)

- `api/` — routere FastAPI, dependențe (`get_current_actor`, `require_permission`, `require_platform_admin`).
- `core/` — config, logging (cu redaction), security (cifrare secrete), metrics, middleware, excepții.
- `domain/` — entități (`Actor`, `TenantContext`).
- `mappers/` — conversii claims Okta -> domeniu.
- `services/` — use-case-uri (auth, tenant, rbac, policy, onboarding, audit, knowledge, agent, guardrails).
- `agent/` — graph LangGraph (noduri + stare + prompturi LLM).
- `tools/` — registry, contracte, gateway și tool-uri read/admin.
- `infrastructure/` — DB, Redis, rate limiter, client Okta rezilient, JWKS, Management API, client LLM (Ollama), repositories.
- `models/` — modele SQLAlchemy; `alembic/` — migrații.

## Flux request

1. Bearer token Okta -> validare JWT/JWKS (issuer, aud, exp, nbf; `alg=none` respins).
2. Rezolvare tenant (DB) după issuer sau claim `tenant_id` (fail-closed dacă nu e onboarded/activ).
3. Îmbogățire `Actor` cu permisiuni (RBAC DB-driven, fallback determinist).
4. Chat -> LangGraph: `intent_detection -> tool_selection -> policy_precheck -> tool_execution -> response_synthesis -> audit_finalize`.
5. Orice tool trece prin policy gate + validare argumente + confirmare (pentru scriere) + audit.

`intent_detection` și `response_synthesis` folosesc un LLM local (Mistral via Ollama).
Autorizarea rămâne deterministă: LLM-ul nu ia decizii de securitate și e constrâns la
tool-urile din registry (orice necunoscut -> `onboarding_help`).

## LLM local (Mistral / Ollama)

- Provider unic, fără fallback: dacă Ollama/Mistral e indisponibil, `POST /chat/messages` întoarce `503`.
- Reziliență: retry cu backoff, circuit breaker (fail-fast), concurrency guard, plus check în `GET /ready`.
- Config în `.env`: `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`,
  `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_CIRCUIT_BREAKER_THRESHOLD`,
  `LLM_CIRCUIT_BREAKER_RESET_SECONDS`, `LLM_MAX_CONCURRENCY`.

Setup rapid Ollama:

```bash
ollama serve
ollama pull mistral
```

Cu Docker Compose, modelul se descarcă în containerul `ollama`:

```bash
docker compose up -d ollama
docker compose exec ollama ollama pull mistral
```

## API principal (prefix `/api/v1`)

- `GET /health`, `GET /ready`, `GET /metrics`
- `GET /auth/whoami`
- `POST /chat/messages`, `GET /chat/threads/{id}`
- `POST /knowledge`, `GET /knowledge/search`
- Provisioning (platform admin, header `X-Platform-Admin-Key`):
  - `POST /admin/tenants`
  - `POST /admin/tenants/{id}/okta-config`
  - `POST /admin/tenants/{id}/group-mappings`
  - `GET /admin/tenants/{id}`

## Rulare locală

1. Creează venv Python 3.11 și instalează pachetul (`pip install ".[dev]"`).
2. Copiază `.env.example` în `.env` și completează valorile (inclusiv `SECRET_ENCRYPTION_KEY` Fernet și `PLATFORM_ADMIN_API_KEY`).
3. Pornește Postgres și Redis (sau `docker compose up postgres redis`).
4. Pornește Ollama și descarcă modelul (`ollama serve` + `ollama pull mistral`).
5. Aplică migrațiile cu Alembic (`alembic upgrade head`).
6. Rulează serviciul cu uvicorn (`okta_agent.main:app`).

Alternativ, tot stack-ul: `docker compose up --build`.

## Onboarding client (checklist)

1. În Okta: creează OIDC app + Authorization Server; expune claims `groups` (și opțional `tenant_id`).
2. Pentru tool-uri admin: creează app M2M cu scopes minime (`okta.users.*`, `okta.groups.*`).
3. `POST /admin/tenants` -> creează tenantul.
4. `POST /admin/tenants/{id}/okta-config` -> issuer, audience, jwks_uri, credențiale M2M (se criptează at-rest).
5. `POST /admin/tenants/{id}/group-mappings` -> mapează grupurile Okta la roluri/permisiuni.
6. Testează `GET /auth/whoami`, apoi `POST /chat/messages`.

## Securitate

- HTTPS-only în producție, CORS pe allowlist, security headers (HSTS/CSP/X-Frame-Options).
- Rate limiting per identitate (Redis).
- Secrete tenant criptate cu Fernet; niciun token/secret în loguri (redaction).
- Guardrails anti prompt-injection + policy gate determinist (LLM nu poate escalada).
- Audit pentru toate tool call-urile și acțiunile de provisioning.
