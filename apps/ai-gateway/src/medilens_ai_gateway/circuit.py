"""Per-provider circuit breaker (SEC-AI-07): closed -> open after N consecutive failures -> one probe."""

import threading
from collections.abc import Callable


class CircuitOpen(Exception):
    def __init__(self, retry_after_s: int) -> None:
        super().__init__("circuit open")
        self.retry_after_s = retry_after_s


class CircuitBreaker:
    def __init__(self, failures: int, cooldown_s: float, clock: Callable[[], float]) -> None:
        self.failures, self.cooldown_s, self.clock = failures, cooldown_s, clock
        self._count = 0
        self._opened_at: float | None = None  # None = closed
        self._probing = False
        self._lock = threading.Lock()

    def allow(self) -> None:
        """Raise CircuitOpen to fail fast; after the cooldown let exactly one probe through."""
        with self._lock:
            if self._opened_at is None:
                return
            wait = self._opened_at + self.cooldown_s - self.clock()
            if wait > 0 or self._probing:
                raise CircuitOpen(max(1, int(wait) if wait > 0 else int(self.cooldown_s)))
            self._probing = True

    def success(self) -> None:
        with self._lock:
            self._count, self._opened_at, self._probing = 0, None, False

    def failure(self) -> None:
        with self._lock:
            self._count += 1
            if self._probing or self._count >= self.failures:  # a failed probe re-opens at once
                self._opened_at, self._probing = self.clock(), False
