AI Engineering Standards (Okta-Only Enterprise)

Purpose

Build an enterprise AI Agent microservice dedicated to Okta-based organizations.

Okta is the single source of truth for identity.

Do not depend on user_management.

Architecture Principles

Use layered and hexagonal architecture:

Router -> Service -> Repository

Keep domain ports and infrastructure adapters explicit.

Fail closed on all authentication and authorization errors (401/403).

Keep LLM behavior non-authoritative for security decisions.

Enforce deterministic policy checks before any tool execution.

Preferred Stack

FastAPI + Pydantic v2

LangGraph for orchestration

SQLAlchemy + Alembic + PostgreSQL

Redis for JWKS cache, rate limiting, optional short-lived session artifacts

MCP tool gateway for controlled tool access

structlog + OpenTelemetry for observability

Identity and Access (Okta First)

Validate every JWT using Okta JWKS:

signature, iss, aud, exp, nbf, iat

reject alg=none

Support multi-tenant and multi-Okta-org from day one.

Resolve tenant deterministically (issuer mapping or explicit claim).

Use okta sub as stable identity key.

Do not use email as identity key.

Authorization

Distinguish authentication from authorization.

Use deterministic RBAC and policy gate in service layer.

Map Okta groups/claims to tenant-scoped internal roles.

Check tenant boundary on every endpoint, query, and tool call.

For write or destructive actions require explicit human confirmation.

LangGraph Standards

Graph must keep explicit typed state.

State should include at minimum:

actor, tenant, requested_action, approved_tools, thread_id

No hidden mutable state.

Each node has one responsibility.

Required node flow:

intent_detection -> policy_precheck -> tool_selection -> tool_execution -> response_synthesis -> audit_finalize

Separate policy logic from LLM prompts.

Tooling and MCP

Use a standard tool contract:

ToolRequest, ToolResult, ToolError

Default to read-first tools.

Admin tools must be guarded by permission checks and confirmation.

Never execute a tool without policy gate pass.

Validate all tool arguments before execution.

Data and Persistence

Persist only enterprise-required data:

tenants, tenant_okta_config, role mappings, conversations, audit events

Never store passwords or raw long-lived tokens.

Encrypt tenant secrets at rest.

Use retention policies for conversations and audit data.

Knowledge and Retrieval (tenant scoped)

Ingestion, indexing, retrieval, and generation must remain separated.

All retrieval must be tenant-isolated.

Store metadata and source references for traceability.

Prefer grounded responses and cite sources when available.

When retrieval has no relevant context, respond conservatively.

Security and Compliance

HTTPS only in production.

Strict CORS allowlist (never wildcard in production).

Apply security headers (HSTS, CSP, X-Frame-Options where applicable).

Sanitize and validate all user inputs.

Never log API keys, tokens, authorization headers, cookies, or secrets.

Apply prompt-injection guardrails with deny-list and explicit policy checks.

Observability and Operations

Always emit structured logs with correlation_id.

Track metrics:

token validation failures

policy deny rate

tool success and failure

Okta API latency

JWKS cache hit ratio

LangGraph node latency

Define SLOs and alerts per tenant where applicable.

Reliability and Scale

Keep request path stateless for horizontal scaling.

Use retry with backoff and circuit breaker for Okta API dependencies.

Support graceful shutdown, readiness, and liveness probes.

Maintain zero-downtime deployment posture.

Engineering Discipline

Follow SOLID, DRY, KISS, YAGNI.

Use strict typing and clear DTO boundaries.

Keep comments minimal and only for non-obvious security or business logic.

Do not introduce functionality outside agreed scope.