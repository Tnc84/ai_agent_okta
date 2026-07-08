from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = Field(default="okta-agent", alias="APP_NAME")
    env: str = Field(default="dev", alias="ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    api_prefix: str = Field(default="/api/v1", alias="API_PREFIX")
    allowed_origins: list[str] = Field(default_factory=list, alias="ALLOWED_ORIGINS")

    postgres_dsn: str = Field(alias="POSTGRES_DSN")
    redis_dsn: str = Field(alias="REDIS_DSN")

    okta_allowed_issuers: list[str] = Field(default_factory=list, alias="OKTA_ALLOWED_ISSUERS")
    okta_audiences: list[str] = Field(default_factory=list, alias="OKTA_AUDIENCES")
    tenant_resolution_mode: Literal["issuer", "claim"] = Field(
        default="issuer",
        alias="TENANT_RESOLUTION_MODE",
    )
    jwt_clock_skew_seconds: int = Field(default=60, alias="JWT_CLOCK_SKEW_SECONDS")
    jwks_cache_ttl_seconds: int = Field(default=300, alias="JWKS_CACHE_TTL_SECONDS")

    security_headers_enabled: bool = Field(default=True, alias="SECURITY_HEADERS_ENABLED")

    rate_limit_enabled: bool = Field(default=True, alias="RATE_LIMIT_ENABLED")
    rate_limit_requests: int = Field(default=60, alias="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(default=60, alias="RATE_LIMIT_WINDOW_SECONDS")

    secret_encryption_key: str = Field(default="", alias="SECRET_ENCRYPTION_KEY")
    platform_admin_api_key: str = Field(default="", alias="PLATFORM_ADMIN_API_KEY")

    okta_http_timeout_seconds: float = Field(default=5.0, alias="OKTA_HTTP_TIMEOUT_SECONDS")
    okta_max_retries: int = Field(default=3, alias="OKTA_MAX_RETRIES")
    okta_circuit_breaker_threshold: int = Field(default=5, alias="OKTA_CIRCUIT_BREAKER_THRESHOLD")
    okta_circuit_breaker_reset_seconds: int = Field(
        default=30,
        alias="OKTA_CIRCUIT_BREAKER_RESET_SECONDS",
    )

    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="mistral", alias="OLLAMA_MODEL")
    llm_temperature: float = Field(default=0.1, alias="LLM_TEMPERATURE")
    llm_max_tokens: int = Field(default=512, alias="LLM_MAX_TOKENS")
    llm_timeout_seconds: float = Field(default=30.0, alias="LLM_TIMEOUT_SECONDS")
    llm_max_retries: int = Field(default=2, alias="LLM_MAX_RETRIES")
    llm_circuit_breaker_threshold: int = Field(default=5, alias="LLM_CIRCUIT_BREAKER_THRESHOLD")
    llm_circuit_breaker_reset_seconds: int = Field(
        default=30,
        alias="LLM_CIRCUIT_BREAKER_RESET_SECONDS",
    )
    llm_max_concurrency: int = Field(default=4, alias="LLM_MAX_CONCURRENCY")
    llm_history_window: int = Field(default=10, alias="LLM_HISTORY_WINDOW")

    @field_validator(
        "allowed_origins",
        "okta_allowed_issuers",
        "okta_audiences",
        mode="before",
    )
    @classmethod
    def parse_csv_lists(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
