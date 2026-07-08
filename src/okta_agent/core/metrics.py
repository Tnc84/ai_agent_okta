from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

TOKEN_VALIDATION_FAILURES = Counter(
    "okta_agent_token_validation_failures_total",
    "Number of rejected/invalid tokens.",
)

POLICY_DECISIONS = Counter(
    "okta_agent_policy_decisions_total",
    "Policy gate decisions.",
    labelnames=("decision",),
)

TOOL_EXECUTIONS = Counter(
    "okta_agent_tool_executions_total",
    "Tool executions by result.",
    labelnames=("tool", "result"),
)

OKTA_LATENCY = Histogram(
    "okta_agent_okta_request_seconds",
    "Latency of Okta upstream calls.",
    labelnames=("upstream",),
)

JWKS_CACHE = Counter(
    "okta_agent_jwks_cache_total",
    "JWKS cache hits and misses.",
    labelnames=("result",),
)

LLM_REQUESTS = Counter(
    "okta_agent_llm_requests_total",
    "LLM requests by operation and result.",
    labelnames=("operation", "result"),
)

LLM_LATENCY = Histogram(
    "okta_agent_llm_request_seconds",
    "Latency of LLM calls.",
    labelnames=("operation",),
)


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
