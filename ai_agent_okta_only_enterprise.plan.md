---
name: AI Agent Okta-Only Enterprise
overview: Plan pentru un microserviciu AI Agent enterprise-ready dedicat exclusiv clienților care folosesc Okta. Agentul validează direct token-urile Okta (OIDC/OAuth2, JWT/JWKS), suportă multi-tenant multi-Okta-org, autorizare deterministă (RBAC pe grupuri/claims Okta), orchestrare LangGraph, tool-uri prin MCP și administrare via Okta Management API. Nu depinde de user_management.
todos:
  - id: bootstrap-service
    content: Bootstrap FastAPI (config pe medii, logging structurat, middleware, health/ready).
    status: pending
  - id: okta-auth-core
    content: Implementeaza validarea JWT/JWKS multi-issuer cu tenant resolution si cache.
    status: pending
  - id: tenant-onboarding-model
    content: Model de date multi-tenant si onboarding self-service pentru Okta org-uri.
    status: pending
  - id: rbac-policy-engine
    content: RBAC determinist si policy gate pe grupuri/claims Okta, inainte de tool calls.
    status: pending
  - id: langgraph-supervisor
    content: Graph LangGraph (intent/policy/tool/response/audit) cu human confirmation.
    status: pending
  - id: mcp-tools
    content: MCP tool gateway + tool-uri read-first si admin (Okta Management API).
    status: pending
  - id: security-compliance
    content: Hardening securitate, redaction, rate limiting, guardrails prompt-injection.
    status: pending
  - id: observability-ops
    content: Metrici, tracing, alerting, dashboards si SLO-uri operationale.
    status: pending
  - id: ha-scaling
    content: High availability, scaling, resilienta Okta API (retry/circuit breaker).
    status: pending
  - id: packaging-delivery
    content: Containerizare, IaC, CI/CD si onboarding client documentat.
    status: pending
isProject: false
---

# Plan Enterprise AI Agent (Okta-Only)

## Obiectiv
Microserviciu AI Agent standalone, livrabil ca produs, destinat exclusiv companiilor care folosesc Okta ca IdP. Oferă onboarding, verificare acces și administrare Okta pentru angajați, cu izolare strictă pe tenant, autorizare deterministă și audit complet. Okta este singura sursă de identitate; agentul validează direct token-urile emise de Okta.

## Principii de arhitectură
- Single-provider Okta, dar multi-tenant / multi-Okta-org de la început (fiecare client = un tenant cu propriul issuer).
- Layered / hexagonal: Router -> Service -> Repository, cu porturi și adaptoare.
- Fail-closed pe orice eroare de auth (401/403); niciun bypass de validare.
- LLM doar orchestrează; RBAC, policy și audit rămân deterministe în service layer.
- Least privilege: scopes/grupuri Okta minime; tool-uri sensibile în spatele policy gate + confirmare umană.
- Stateless la nivel de request (scalare orizontală); state doar în Postgres/Redis.

## Arhitectură țintă
```mermaid
flowchart TD
    endUser[EndUser] --> uiPortal[AgentUIPortal]
    uiPortal -->|"Bearer Okta token"| agentApi[AgentAPI]
    agentApi --> authLayer[OktaAuthLayerMultiTenant]
    authLayer -->|"JWKS validate"| oktaOrg[ClientOktaOrg]
    authLayer -->|"JWKS + principal cache"| redis[Redis]
    authLayer --> tenantCtx[TenantContextResolver]
    tenantCtx --> policyGate[PolicyGateDeterministic]
    policyGate --> supervisor[SupervisorAgentLangGraph]
    supervisor --> mcpGateway[MCPToolGateway]
    mcpGateway --> whoami[WhoAmITool]
    mcpGateway --> access[AccessCheckTool]
    mcpGateway --> docs[DocsSearchTool]
    mcpGateway --> admin[OktaAdminTool]
    admin --> oktaMgmt[OktaManagementAPI]
    docs --> knowledge[TenantKnowledgeStore]
    agentApi --> audit[AuditLogStore]
    supervisor --> pg[Postgres]
```

## Structură proiect propusă (repo nou)
- `okta_agent/app/main.py` — bootstrap FastAPI, routere, middleware.
- `okta_agent/app/core/` — config (BaseSettings), logging, security, exceptions, middleware.
- `okta_agent/app/api/` — endpointuri `chat`, `admin`, `health`, dependențe (`get_current_actor`, `require_permission`).
- `okta_agent/app/services/` — use-case-uri (auth context, RBAC, audit, onboarding tenant).
- `okta_agent/app/agent/` — graph LangGraph, noduri, policy gate.
- `okta_agent/app/tools/` — adaptoare MCP și contracte tool.
- `okta_agent/app/infrastructure/okta/` — JWKS fetcher, JWT validator, Okta Management API client.
- `okta_agent/app/infrastructure/` — Redis, Postgres, vector store.
- `okta_agent/app/domain/` — entități și porturi (`Tenant`, `Actor`, `Permission`, `ToolCall`).
- `okta_agent/app/schemas/` — DTO-uri request/response.
- `okta_agent/app/models/` — modele SQLAlchemy.
- `okta_agent/alembic/` — migrații DB.
- `okta_agent/README.md` — onboarding client + operare.

## Faza 0 - Foundation și bootstrap
- Inițializează proiectul nou (FastAPI, `.env` per mediu, `.gitignore`, venv, dependency management).
- Config pe medii cu Pydantic BaseSettings; secrete doar din env/secret manager.
- Middleware: correlation ID, security headers, request tracing, error handlers globali.
- Logging structurat (structlog), fără PII/token în loguri.
- Endpointuri `GET /health`, `GET /ready` (ready verifică Postgres, Redis, reachability Okta JWKS).

## Faza 1 - Okta Auth core (multi-tenant, multi-org)
- Validare JWT direct din Okta:
  - verifică `iss` (din lista tenant), `aud`, `exp`, `nbf`, semnătură; reject `alg=none`.
  - JWKS fetch per issuer, cache în Redis per `issuer`+`kid`, refresh la `kid` necunoscut.
- Tenant resolution:
  - mod `TENANT_RESOLUTION_MODE` = `claim` (din `tenant_id`) sau `issuer` (mapping issuer -> tenant).
  - fiecare request este legat obligatoriu de un tenant valid și activ.
- `Actor` normalizat: `sub`, `email`, `groups`, `tenant_id`, `permissions`, `scopes`.
- Dependency `get_current_actor()` (fail-closed la orice eroare 401/403).
- Cache principal opțional în Redis (cheie = hash token) cu TTL = min(config, `exp` rămas).

## Faza 2 - Model de date multi-tenant și onboarding
- Tabele:
  - `tenants` (key, name, status, feature flags, retention policy)
  - `tenant_okta_config` (issuer, audience, jwks_uri; secrete Management API criptate)
  - `agent_roles` + `role_permissions` (RBAC local când nu e complet în Okta)
  - `group_role_mappings` (mapare grupuri Okta -> roluri interne per tenant)
  - `conversation_threads` + `messages`
  - `audit_events` (tenant_id, actor_sub, action, result, correlation_id, details)
- JIT: creează context minim la primul login valid; nu duplica profile complete.
- Onboarding self-service pentru admin tenant (înregistrare issuer + validare conectivitate).
- Politici de retenție configurabile pentru conversații/audit.

## Faza 3 - RBAC determinist și policy engine
- Roluri logice: `employee`, `manager`, `tenant_admin`.
- Mapare grupuri/claims Okta -> roluri interne per tenant (`group_role_mappings`).
- `PermissionService` determinist (fără decizie LLM) pe baza `Actor`-ului.
- `policy_gate` înaintea oricărui tool call, cu verificare explicită de tenant boundary.
- Dependency `require_permission(action)` pentru endpointuri sensibile.

## Faza 4 - Orchestrare LangGraph
- Graph unic cu noduri:
  - `intent_detection`
  - `policy_precheck`
  - `tool_selection`
  - `tool_execution`
  - `response_synthesis`
  - `audit_finalize`
- `human_confirmation` pentru acțiuni de scriere/destructive.
- State minim: `actor`, `tenant`, `requested_action`, `approved_tools`, `thread_id`.
- Checkpointing conversație în Postgres pentru continuitate.

## Faza 5 - MCP tool gateway și tool-uri
- Contract standard de invocare: `ToolRequest`, `ToolResult`, `ToolError`.
- Tool-uri read-first:
  - `who_am_i` (profil + grupuri din `Actor`)
  - `check_access` (verifică acces la aplicație/resursă)
  - `onboarding_help` (Q&A din knowledge tenant)
- Tool-uri admin (scriere, controlat, prin Okta Management API):
  - `assign_group`, `revoke_group`, `list_user_access`
  - credențiale M2M per tenant (secrete criptate în `tenant_okta_config`).
- Fiecare tool verifică explicit permisiunea și tenant boundary înainte de execuție.

## Faza 6 - API contract și UX operațional
- Endpointuri:
  - `POST /api/v1/chat/messages`
  - `GET /api/v1/chat/threads/{id}`
  - `POST /api/v1/admin/tenants`
  - `POST /api/v1/admin/tenants/{id}/okta-config`
  - `POST /api/v1/admin/tenants/{id}/group-mappings`
- Răspunsuri standardizate cu `request_id`, `thread_id`, `action_log_id`.
- Moduri de răspuns: `informational`, `requires_confirmation`, `blocked_by_policy`.
- OpenAPI docs cu cerințe de auth per endpoint.

## Faza 7 - Securitate și compliance
- HTTPS-only în producție; CORS strict (whitelist origins).
- Criptare at-rest pentru secrete tenant (KMS/secret manager).
- Redaction pentru câmpuri sensibile în loguri (`Authorization`, cookies, tokens, PII).
- Rate limiting per `tenant_id` + `actor_sub` pe endpointurile de chat/admin.
- Audit complet pentru toate tool calls (start/success/failure/denied).
- Guardrails anti prompt-injection:
  - separare strictă instrucțiuni sistem vs input utilizator.
  - deny-list pentru acțiuni neautorizate; validare argument tool.
- Security headers (HSTS, CSP, X-Frame-Options).

## Faza 8 - Knowledge per tenant și onboarding
- Pipeline de ingestie docs per tenant (upload + indexing).
- Retrieval contextual limitat strict la tenant.
- Endpoint admin pentru actualizare knowledge base.
- Versionare surse de knowledge pentru trasabilitate.

## Faza 9 - Observabilitate și operare
- Metrici: latency per node LangGraph, policy deny rate, tool success/failure, token validation failures, Okta API latency, JWKS cache hit ratio.
- Tracing distribuit (OpenTelemetry) cu correlation ID end-to-end.
- Dashboards operaționale pe tenant; SLO-uri (disponibilitate, latență p95).
- Alerting: spike `403`, erori Okta API, retry loops, expirare secrete.

## Faza 10 - High availability, scaling și reziliență
- Serviciu stateless -> scalare orizontală în spatele load balancer.
- Postgres cu connection pooling; Redis pentru cache/rate limit/sessions.
- Reziliență Okta: timeout, retry cu backoff, circuit breaker, fallback messaging.
- Graceful shutdown, readiness/liveness probes, zero-downtime deploy.

## Faza 11 - Packaging și livrare către clienți
- Containerizare (`Dockerfile`) + `docker-compose` demo (API + Postgres + Redis).
- IaC (ex: Helm/Terraform) pentru medii client; separare configuri per mediu.
- CI/CD: lint, type-check, build, scan securitate, deploy.
- Template onboarding client:
  - checklist Okta app setup (OIDC app, claims, grupuri, scopes)
  - configurare issuer/audience per tenant
  - scopes minime pentru Management API (doar dacă se activează tool-uri admin)
- Documentare model de integrare (widget/API).

## Plan incremental de rollout
1. Pilot intern cu un tenant demo (tool-uri read-only).
2. Pilot client real: onboarding tenant + access check + onboarding help.
3. Activare graduală a tool-urilor admin cu confirmare umană.
4. Scalare multi-tenant + hardening operațional (SLO, alerting, HA).

## Riscuri și mitigări
- Risc: escaladare privilegii prin prompt injection.
  - Mitigare: policy gate determinist, tool allow-list, confirmare umană, validare argumente.
- Risc: confuzie între tenants.
  - Mitigare: tenant context obligatoriu în fiecare request + query filter strict + izolare knowledge.
- Risc: dependență Okta API și rate limits.
  - Mitigare: retry cu backoff, caching JWKS, circuit breaker, fallback messaging.
- Risc: management secrete Management API per tenant.
  - Mitigare: criptare at-rest, rotire, least privilege, monitorizare expirare.
- Risc: vendor lock-in Okta.
  - Mitigare: izolează logica de identitate în spatele unui port intern (`IdentityProvider`) pentru extensibilitate ulterioară fără refactor major.

## Criterii de acceptanță MVP
- Utilizator autentificat Okta primește răspuns corect pentru onboarding și access check.
- Token invalid/expirat => request blocat (fail-closed), niciodată răspuns permisiv.
- Zero acces cross-tenant demonstrabil în fluxurile principale.
- Toate tool call-urile apar în audit cu `tenant_id`, `actor_sub`, `action`, `result`.
- Acțiunile de administrare sunt blocate fără permisiune explicită.
- Onboarding self-service al unui nou tenant Okta funcțional end-to-end.
- Deploy reproducibil (API + Postgres + Redis) și documentat.

## Decizie tehnică recomandată
- Start cu un singur `SupervisorAgent` + LangGraph + MCP tools.
- Multi-tenant Okta de la început, dar cu un port intern `IdentityProvider` pentru a permite adăugarea altor IdP fără rescriere.
- Evită design `agent-per-service` până când apar motive clare (SLA diferit, echipe separate, context prea mare).
