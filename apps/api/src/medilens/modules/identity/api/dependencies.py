from functools import lru_cache

from redis import Redis

from medilens.core.config import get_settings
from medilens.modules.identity.application.session_service import RevocationStore
from medilens.modules.identity.application.token_validator import TokenValidator, ValidatorConfig
from medilens.modules.identity.infra.jwks import CachedJwks
from medilens.modules.identity.infra.revocation import InMemoryRevocationStore, RedisRevocationStore
from medilens.modules.identity.infra.settings import get_identity_settings


@lru_cache
def get_revocation_store() -> RevocationStore:
    if get_identity_settings().revocation_backend == "redis":
        return RedisRevocationStore(Redis.from_url(get_settings().redis_url, socket_timeout=0.5))
    return InMemoryRevocationStore()


@lru_cache
def get_token_validator() -> TokenValidator:
    s = get_identity_settings()
    jwks = CachedJwks(s.jwks_url, ttl=s.jwks_ttl_seconds, min_refresh=s.jwks_min_refresh_seconds)
    cfg = ValidatorConfig(
        issuer=s.issuer,
        audience=s.audience,
        algorithms=s.algorithms,
        roles_claims=s.roles_claims,
        client_ids=s.client_ids,
    )
    return TokenValidator(cfg, jwks.get_key, get_revocation_store().revoked_after)
