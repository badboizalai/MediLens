from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class IdentitySettings(BaseSettings):
    """Keycloak (local) and Cognito (AWS) differ only in these values."""

    model_config = SettingsConfigDict(env_prefix="MEDILENS_OIDC_", extra="ignore")

    issuer: str = "http://localhost:8080/realms/medilens"
    audience: str = "medilens-api"  # checked only when client_ids is empty (local IdP)
    # Cognito app client ids (terraform identity output `client_id`); JSON list in env.
    client_ids: tuple[str, ...] = ()
    # Keycloak: <issuer>/protocol/openid-connect/certs ; Cognito: <issuer>/.well-known/jwks.json
    jwks_url: str = "http://localhost:8080/realms/medilens/protocol/openid-connect/certs"
    algorithms: tuple[str, ...] = ("RS256",)
    roles_claims: tuple[str, ...] = ("realm_access.roles", "cognito:groups", "roles")
    jwks_ttl_seconds: int = 3600
    jwks_min_refresh_seconds: int = 30
    user_pool_id: str = (
        ""  # Cognito pool for AdminUserGlobalSignOut; empty = local Keycloak (no-op)
    )
    revocation_backend: Literal["memory", "redis"] = "memory"  # "redis" once >1 API task


class PhiServiceSettings(BaseSettings):
    """phi-service base URL and the shared service-token secret (same env name as phi-service;
    from Secrets Manager outside local). Both required unless ENV=local."""

    model_config = SettingsConfigDict(env_prefix="PHI_SERVICE_", extra="ignore")

    url: str = ""
    secret: str = ""


@lru_cache
def get_identity_settings() -> IdentitySettings:
    return IdentitySettings()
