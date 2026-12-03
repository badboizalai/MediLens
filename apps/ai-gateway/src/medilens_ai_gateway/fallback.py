"""AppConfig flag `ai_fallback_provider` reader (S19-T186).

Reads the AppConfig agent sidecar (http://localhost:2772/...). Fail-safe: any error, bad payload or
disabled flag means "no fallback". Off unless AI_GATEWAY_APPCONFIG_URL is set.
"""

import json
import logging
import os
import time
import urllib.request
from collections.abc import Callable

FLAG = "ai_fallback_provider"
CACHE_S = (
    45.0  # within the 30-60 s window; a flip reaches the gateway within this plus the agent poll
)
TIMEOUT_S = 0.5
log = logging.getLogger(__name__)


class FallbackSwitch:
    def __init__(
        self,
        url: str | None = None,
        clock: Callable[[], float] = time.monotonic,
        cache_s: float = CACHE_S,
    ) -> None:
        self.url = url if url is not None else os.environ.get("AI_GATEWAY_APPCONFIG_URL", "")
        self.clock, self.cache_s = clock, cache_s
        self._at = -1e12
        self._value: str | None = None

    def provider(self) -> str | None:
        """Fallback provider name, or None for the normal provider."""
        if not self.url:
            return None
        now = self.clock()
        if now - self._at >= self.cache_s:
            self._at, self._value = now, self._fetch()  # failures are cached too: no hammering
        return self._value

    def _fetch(self) -> str | None:
        try:
            with urllib.request.urlopen(self.url, timeout=TIMEOUT_S) as r:  # noqa: S310 (localhost agent)
                flag = json.load(r)[FLAG]
            name = flag["provider"]
            return name if flag["enabled"] is True and isinstance(name, str) else None
        except Exception as e:  # fail-safe, but visible; class only (no URL/payload)
            log.warning("appconfig_fallback_fetch_failed error_class=%s", type(e).__name__)
            return None
