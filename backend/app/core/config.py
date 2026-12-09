"""Runtime configuration.

Sources: ACOS-001 Part 3.1 (stack), Part 15 (security), Part 17 (environments).
Nothing secret is stored in the repository: every value below comes from the
environment or from ``.env``, which is git-ignored.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULT_SECRET = "dev-only-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    # --- runtime -----------------------------------------------------------
    environment: str = "development"  # development | staging | production
    redis_url: str | None = None
    api_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- database ----------------------------------------------------------
    # No defaults: a missing connection string is a configuration error, not a
    # silent connection to a guessed host.
    # Runtime role: not the table owner, no BYPASSRLS (ACOS-001 Part 7.3).
    database_url: str = ""
    # Owner role: migrations and seeding only, never used to serve requests.
    database_admin_url: str = ""

    # --- identity ----------------------------------------------------------
    # "local" = password + JWT issued by this service.
    # "oidc"  = bearer token issued by an external OIDC provider, verified here.
    auth_provider: str = "local"
    jwt_secret: str = INSECURE_DEFAULT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 60
    oidc_issuer: str = ""
    oidc_audience: str = ""
    oidc_jwks_url: str = ""
    oidc_algorithms: str = "RS256,ES256"

    # --- agent runtime (TIS-001 Parts 9, 11, 16) ---------------------------
    # The key is never stored here: it is read from the environment at run time.
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    agent_max_model_calls: int = 6
    agent_max_retries: int = 2
    agent_max_execution_seconds: int = 120
    agent_daily_budget_usd: float = 5.0
    agent_monthly_budget_usd: float = 50.0
    model_input_cost_per_million: float = 0.15
    model_output_cost_per_million: float = 0.60

    # --- emergency kill switch (TIS-001 Part 14.6) -------------------------
    # Each flag can only engage a control. Releasing one is a Founder action in
    # the application, recorded with an audit event.
    kill_switch_global_external_actions_disabled: bool = False
    kill_switch_financial_posting_disabled: bool = False
    kill_switch_client_operations_paused: bool = False
    kill_switch_agent_runtime_paused: bool = False
    kill_switch_integrations_disabled: bool = False

    # --- bootstrap founder -------------------------------------------------
    bootstrap_founder_email: str = ""
    bootstrap_founder_password: str = ""
    bootstrap_founder_name: str = "Founder"

    @field_validator("auth_provider")
    @classmethod
    def _known_provider(cls, value: str) -> str:
        normalised = value.strip().lower()
        if normalised not in {"local", "oidc"}:
            raise ValueError("auth_provider must be 'local' or 'oidc'")
        return normalised

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    def assert_runtime_safe(self) -> None:
        """Refuse to start in production with development credentials."""
        if not self.is_production:
            return
        if self.jwt_secret == INSECURE_DEFAULT_SECRET or len(self.jwt_secret) < 32:
            raise RuntimeError(
                "JWT_SECRET must be set to a strong value (32+ chars) when ENVIRONMENT=production"
            )
        if self.auth_provider == "oidc" and not (self.oidc_issuer and self.oidc_audience):
            raise RuntimeError("OIDC_ISSUER and OIDC_AUDIENCE are required when AUTH_PROVIDER=oidc")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
