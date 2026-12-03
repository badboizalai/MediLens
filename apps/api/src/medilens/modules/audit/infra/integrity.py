"""Daily audit-chain integrity job (SEC-AR-05): `python -m medilens.modules.audit.infra.integrity`.

Walks audit.audit_events in seq order and reports the first broken row. Exit 0 = intact,
1 = broken (raise the alarm, see docs/runbooks/audit-integrity.md). Prints seq/reason only, no PHI.
Needs a role with SELECT on audit.audit_events (app_ro is enough) via DATABASE_URL; outside
ENV=local it refuses a superuser/BYPASSRLS login and needs MEDILENS_AUDIT_ANCHOR_BUCKET.
When the chain is intact it also checks the latest S3 Object Lock anchor and writes today's.
"""

import sys
from datetime import date, datetime, timezone
from typing import NamedTuple

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings
from sqlalchemy import Connection, text

from medilens.core.config import Env
from medilens.core.db import assert_rls_enforced, make_engine
from medilens.modules.audit.domain.anchor import Anchor, AnchorStore
from medilens.modules.audit.infra.anchor_s3 import S3AnchorStore

GENESIS = "0" * 64

# Same field order as audit.event_hash / migration 0011.
# shortcut: full scan each run; switch to verifying from the last anchored head when slow.
_VERIFY = text(
    """
SELECT seq, reason FROM (
  SELECT seq, CASE
    WHEN hash IS DISTINCT FROM audit.event_hash(prev_hash, seq, id, at, action, resource_type,
                                                resource_id, ip, user_agent, deleted_at)
      THEN 'hash_mismatch'
    WHEN prev_hash IS DISTINCT FROM coalesce(lag(hash) OVER w, :genesis) THEN 'prev_hash_mismatch'
    WHEN seq <> row_number() OVER w THEN 'seq_gap'
  END AS reason
  FROM audit.audit_events WINDOW w AS (ORDER BY seq)
) t WHERE reason IS NOT NULL ORDER BY seq LIMIT 1"""
)
_HEAD = text(
    "SELECT count(*), max(seq), (array_agg(hash ORDER BY seq DESC))[1] FROM audit.audit_events"
)


_HASH_AT = text("SELECT hash FROM audit.audit_events WHERE seq = :seq")


class JobSettings(BaseSettings):
    env: Env = "local"
    anchor_bucket: str = Field(default="", validation_alias="MEDILENS_AUDIT_ANCHOR_BUCKET")

    @model_validator(mode="after")
    def _anchor_outside_local(self) -> "JobSettings":
        if self.env != "local" and not self.anchor_bucket:
            raise ValueError("MEDILENS_AUDIT_ANCHOR_BUCKET is required outside ENV=local")
        return self


class Break(NamedTuple):
    seq: int
    reason: str


def verify_chain(conn: Connection) -> Break | None:
    row = conn.execute(_VERIFY, {"genesis": GENESIS}).first()
    return Break(row.seq, row.reason) if row else None


def main(store: AnchorStore | None = None, today: date | None = None) -> int:
    settings = JobSettings()
    if store is None and settings.anchor_bucket:
        store = S3AnchorStore(settings.anchor_bucket)
    engine = make_engine()
    try:
        assert_rls_enforced(engine, settings.env)
        with engine.connect() as conn:
            broken = verify_chain(conn)
            n, seq, head = conn.execute(_HEAD).one()
            anchor = store.latest() if store else None
            at_anchor = conn.execute(_HASH_AT, {"seq": anchor.seq}).scalar() if anchor else None
    finally:
        engine.dispose()
    if broken:
        print(f"audit chain BROKEN at seq={broken.seq} reason={broken.reason}")
        return 1
    # The chain alone cannot see a re-chained or truncated tail; the immutable anchor can.
    if anchor and at_anchor != anchor.head_hash:
        print(f"audit chain BROKEN: anchor {anchor.day} seq={anchor.seq} does not match the chain")
        return 1
    status = "off"
    if store and seq:
        day = today or datetime.now(timezone.utc).date()
        status = "written" if store.put_if_absent(Anchor(day, seq, head)) else "kept"
    print(f"audit chain OK: events={n} head_seq={seq} head_hash={head} anchor={status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
