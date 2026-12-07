from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Env = Literal["local", "dev", "staging", "prod"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: Env = "local"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://medilens:medilens_dev@localhost:5432/medilens"
    # analytics.product_events belongs to the analytics job; DSR erase needs a role that may DELETE
    analytics_database_url: str = ""  # empty = database_url
    marts_pseudo_salt: str = ""  # same secret as the mart job (data/marts/run.py)
    redis_url: str = "redis://localhost:6379/0"
    # Same env vars the identity module reads; declared here so non-local starts fail fast.
    oidc_issuer: str = Field("", validation_alias="MEDILENS_OIDC_ISSUER")
    oidc_client_ids: list[str] = Field([], validation_alias="MEDILENS_OIDC_CLIENT_IDS")
    cors_origins: list[str] = ["http://localhost:3000"]
    knowledge_allow_drafts: bool = False  # BR-024/BR-051: only CSO-reviewed articles in prod

    upload_requests_per_minute: int = 10  # SEC-AP-08 / F7: per authenticated user
    upload_daily_quota: int = 50
    sse_max_streams_per_user: int = 3
    rate_limit_backend: Literal["memory", "redis"] = "memory"  # "redis" once >1 API task (R10-07)
    ct_enabled: bool = False  # S21-T206b: v2 CT series upload; routes answer 404 while off
    ct_viewer_enabled: bool = False  # R10-D05: web CT viewer flag; local dev only (prod: AppConfig)

    # AppConfig Agent sidecar URL of the feature-flags profile; empty = disabled (settings defaults only)
    appconfig_url: str = ""

    @model_validator(mode="after")
    def _prod_is_strict(self) -> "Settings":
        if "*" in self.cors_origins:
            raise ValueError("wildcard CORS origin is not allowed; list explicit origins")
        if self.env != "local" and not (self.oidc_issuer and self.oidc_client_ids):
            raise ValueError("MEDILENS_OIDC_ISSUER and MEDILENS_OIDC_CLIENT_IDS are required")
        return self

    @property
    def docs_enabled(self) -> bool:
        return self.env != "prod"

    @property
    def json_logs(self) -> bool:
        return self.env != "local"


@lru_cache
def get_settings() -> Settings:
    return Settings()
