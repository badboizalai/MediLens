"""Feature flags from the AWS AppConfig Agent sidecar; any failure falls back to settings defaults."""

import time
from collections.abc import Callable
from typing import Any

import httpx
import structlog

from medilens.core.config import get_settings

log = structlog.get_logger()

FLAGS_TTL_SECONDS = 60.0
FETCH_TIMEOUT_SECONDS = 1.0


class FlagReader:
    def __init__(
        self,
        url: str,
        default: Callable[[str], bool],
        *,
        clock: Callable[[], float] = time.monotonic,
        ttl: float = FLAGS_TTL_SECONDS,
    ) -> None:
        self.url, self._default, self._clock, self._ttl = url, default, clock, ttl
        self._flags: dict[str, bool] = {}
        self._expires = float("-inf")

    def _fetch(self) -> dict[str, bool]:
        r = httpx.get(self.url, timeout=FETCH_TIMEOUT_SECONDS)
        r.raise_for_status()
        raw: dict[str, Any] = r.json()
        return {k: v["enabled"] for k, v in raw.items() if isinstance(v.get("enabled"), bool)}

    def enabled(self, name: str) -> bool:
        if self.url and self._clock() >= self._expires:
            try:
                self._flags = self._fetch()
            except Exception as exc:
                # never raise to the request path; the failure is cached for one TTL
                self._flags = {}
                log.warning("appconfig_unreachable", error=type(exc).__name__)
            self._expires = self._clock() + self._ttl
        return self._flags.get(name, self._default(name))


_reader: FlagReader | None = None


def flag_enabled(name: str) -> bool:
    global _reader
    url = get_settings().appconfig_url
    if _reader is None or _reader.url != url:
        _reader = FlagReader(url, lambda n: bool(getattr(get_settings(), n, False)))
    return _reader.enabled(name)
