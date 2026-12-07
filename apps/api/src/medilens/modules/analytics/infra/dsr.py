"""DSR adapter for analytics.product_events (R13-D78): the mart is a daily rebuild, so an erasure
deletes the profile's pseudonymised rows now instead of waiting up to 24 h.

The table belongs to the analytics job, not the API role, so this uses its own connection
(ANALYTICS_DATABASE_URL, a role that may DELETE there; falls back to DATABASE_URL). It commits on
its own; the data is derived and the delete idempotent, so a retried erasure is safe.
"""

import hashlib
from typing import Any
from uuid import UUID

from sqlalchemy import Engine, text


class SqlAnalyticsDsr:
    def __init__(self, engine: Engine, salt: str) -> None:
        self._engine, self._salt = engine, salt

    def _pseudo(self, profile_id: UUID) -> str:
        # same pseudonym as metrics.product_events: sha256(salt || profile_id)
        return hashlib.sha256((self._salt + str(profile_id)).encode()).hexdigest()

    def export_profile(self, profile_id: UUID) -> dict[str, Any]:
        return {}  # pseudonymised and derived: not the user's own record

    def erase_profile(self, profile_id: UUID) -> None:
        if not self._salt:  # no salt, no mart was ever built
            return
        with self._engine.begin() as c:
            if c.execute(text("SELECT to_regclass('analytics.product_events')")).scalar():
                c.execute(
                    text("DELETE FROM analytics.product_events WHERE pseudo_id = :p"),
                    {"p": self._pseudo(profile_id)},
                )

    def leftovers(self, profile_ids: list[UUID]) -> list[str]:
        return []  # the DSR integration test sweeps the table
