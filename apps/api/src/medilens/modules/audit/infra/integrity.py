"""Daily audit-chain integrity job (SEC-AR-05): `python -m medilens.modules.audit.infra.integrity`.

Walks audit.audit_events in seq order and reports the first broken row. Exit 0 = intact,
1 = broken (raise the alarm, see docs/runbooks/audit-integrity.md). Prints seq/reason only, no PHI.
Needs a role with SELECT on audit.audit_events (app_ro is enough) via DATABASE_URL.
"""

import sys
from typing import NamedTuple

from sqlalchemy import Connection, text

from medilens.core.db import make_engine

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


class Break(NamedTuple):
    seq: int
    reason: str


def verify_chain(conn: Connection) -> Break | None:
    row = conn.execute(_VERIFY, {"genesis": GENESIS}).first()
    return Break(row.seq, row.reason) if row else None


def main() -> int:
    engine = make_engine()
    try:
        with engine.connect() as conn:
            broken = verify_chain(conn)
            n, seq, head = conn.execute(_HEAD).one()
    finally:
        engine.dispose()
    if broken:
        print(f"audit chain BROKEN at seq={broken.seq} reason={broken.reason}")
        return 1
    # The head is the anchor: compare with yesterday's run to detect a truncated tail.
    print(f"audit chain OK: events={n} head_seq={seq} head_hash={head}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
