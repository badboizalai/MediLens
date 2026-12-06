"""Redis implementation of the UsageLimiter port, shared by all API instances (SEC-AP-08, R10-07).

Keys are `medilens:rl:<key>` where <key> is built from the authenticated subject (never IP/PHI).

- hit: fixed window per key (INCR; the first hit sets EXPIRE). A rejected hit is rolled back with
  DECR so, like InMemoryLimiter, denied attempts are not recorded. A fixed window can allow up to
  2x the limit across a window boundary; acceptable for abuse control.
- acquire/release: INCR/DECR slot counter. TTL safety net: every successful acquire refreshes SLOT_TTL (600 s,
  2x the 300 s max stream), so slots leaked by a crashed instance vanish 10 min after the user's
  last stream start. release never leaves a negative count.
- Redis down: `hit` fails OPEN (uploads stay available; auth, size and malware checks still apply),
  `acquire` fails CLOSED (429; protects DB pollers, status is still readable via GET), `release`
  is swallowed (the TTL cleans up).
"""

import math

import structlog
from redis import Redis
from redis.exceptions import RedisError

log = structlog.get_logger()

PREFIX = "medilens:rl:"
SLOT_TTL = 600


class RedisLimiter:
    def __init__(self, client: Redis) -> None:
        self._r = client

    def hit(self, key: str, limit: int, window: float) -> float | None:
        k = PREFIX + key
        try:
            n = self._r.incr(k)
            ttl_ms = self._r.pttl(k)
            if n == 1 or ttl_ms < 0:  # ttl_ms < 0: heals a key left without expiry
                self._r.pexpire(k, int(window * 1000))
                ttl_ms = int(window * 1000)
            if n <= limit:
                return None
            self._r.decr(k)
            return max(1.0, math.ceil(ttl_ms / 1000))
        except RedisError as exc:
            log.warning("rate_limiter_unavailable", mode="fail_open", error=type(exc).__name__)
            return None

    def acquire(self, key: str, limit: int) -> bool:
        k = PREFIX + key
        try:
            n = self._r.incr(k)
            if n <= limit:
                self._r.expire(k, SLOT_TTL)
                return True
            self._r.decr(k)
            if self._r.pttl(k) < 0:  # denied calls never push the expiry forward
                self._r.expire(k, SLOT_TTL)
            return False
        except RedisError as exc:
            log.warning("rate_limiter_unavailable", mode="fail_closed", error=type(exc).__name__)
            return False

    def release(self, key: str) -> None:
        k = PREFIX + key
        try:
            if self._r.decr(k) < 0:
                self._r.delete(k)
        except RedisError as exc:
            log.warning("rate_limiter_unavailable", mode="ttl_cleanup", error=type(exc).__name__)

    def erase_subject(self, subject: str) -> None:
        """DSR: drop every counter naming the subject (upload-rate, upload-day, sse). Raises on
        Redis errors so an erasure never completes with the keys alive."""
        escaped = "".join("\\" + c if c in "*?[]\\" else c for c in subject)
        for k in self._r.scan_iter(f"{PREFIX}*:{escaped}"):
            self._r.delete(k)
