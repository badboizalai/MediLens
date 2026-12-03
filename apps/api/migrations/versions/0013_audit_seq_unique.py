"""globally unique audit seq (R7-F2, SEC-AR-05)

audit.audit_events is partitioned by `at`, and PostgreSQL only allows a unique index on a
partitioned table when it includes the partition key, so UNIQUE (seq) cannot live on the table.
audit.audit_seq (seq PRIMARY KEY) is the global unique index instead: the chain trigger claims
every seq there. A writer that reads a stale head (e.g. a REPEATABLE READ transaction) now fails
instead of forking the chain. The trigger becomes SECURITY DEFINER so app roles need no grant on
audit_seq and cannot pre-claim future seqs.

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-03
"""

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

_FN = """
CREATE OR REPLACE FUNCTION audit.chain_event() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE last record;
BEGIN
  -- Serialise all audit writers until commit (READ COMMITTED: the SELECT below sees the head).
  PERFORM pg_advisory_xact_lock(hashtext('medilens.audit_chain'));
  SELECT seq, hash INTO last FROM audit.audit_events ORDER BY seq DESC LIMIT 1;
  NEW.seq := coalesce(last.seq, 0) + 1;
  NEW.prev_hash := coalesce(last.hash, repeat('0', 64));
  NEW.hash := audit.event_hash(NEW.prev_hash, NEW.seq, NEW.id, NEW.at, NEW.action,
    NEW.resource_type, NEW.resource_id, NEW.ip, NEW.user_agent, NEW.deleted_at);
  __CLAIM__
  RETURN NEW;
END $$"""
_CLAIM = "INSERT INTO audit.audit_seq (seq) VALUES (NEW.seq);"


def upgrade() -> None:
    op.execute("CREATE TABLE audit.audit_seq (seq bigint PRIMARY KEY)")
    # Fails on existing duplicates: that is a broken chain, investigate (runbook) before migrating.
    op.execute("INSERT INTO audit.audit_seq SELECT seq FROM audit.audit_events")
    op.execute(_FN.replace("__CLAIM__", _CLAIM))
    op.execute(
        "ALTER FUNCTION audit.chain_event() SECURITY DEFINER SET search_path = pg_catalog, pg_temp"
    )


def downgrade() -> None:
    op.execute(_FN.replace("__CLAIM__", ""))
    op.execute("ALTER FUNCTION audit.chain_event() SECURITY INVOKER RESET search_path")
    op.execute("DROP TABLE audit.audit_seq")
