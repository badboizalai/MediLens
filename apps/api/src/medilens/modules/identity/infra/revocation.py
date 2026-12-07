"""Per-user "access tokens issued at or before T are invalid" cutoff (SEC-ID-07).

Cognito global sign-out revokes refresh tokens only; access tokens stay valid until `exp`
(<= 15 min, SEC-ID-04). Entries therefore expire after that window. Redis is the shared store
for >1 API task; Redis down on read fails OPEN (logged), because refresh tokens are already
revoked and the remaining exposure is <= 15 min (ADR 0011).
"""

import structlog
from redis import Redis
from redis.exceptions import RedisError

from medilens.modules.identity.application.token_validator import MAX_TOKEN_LIFETIME_SECONDS

log = structlog.get_logger()
TTL = MAX_TOKEN_LIFETIME_SECONDS + 60  # + validator leeway headroom


class InMemoryRevocationStore:
    def __init__(self) -> None:
        self._at: dict[str, int] = {}

    def revoke(self, sub: str, at: int) -> None:
        self._at[sub] = max(at, self._at.get(sub, 0))

    def revoked_after(self, sub: str) -> int | None:
        return self._at.get(sub)


class RedisRevocationStore:
    def __init__(self, client: Redis) -> None:
        self._r = client

    def revoke(self, sub: str, at: int) -> None:
        # Fails closed: a Redis error propagates, so the endpoint never reports a false "signed out".
        self._r.set(f"medilens:revoked:{sub}", at, ex=TTL)

    def revoked_after(self, sub: str) -> int | None:
        try:
            v = self._r.get(f"medilens:revoked:{sub}")
        except RedisError as exc:
            log.warning("revocation_store_unavailable", mode="fail_open", error=type(exc).__name__)
            return None
        return int(v) if v is not None else None
