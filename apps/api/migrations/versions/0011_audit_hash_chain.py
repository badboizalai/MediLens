"""hash-chained audit log (T114, SEC-AR-05)

- audit.audit_events gets seq (gap-free global order), prev_hash and hash.
  hash = sha256(canonical JSON array of prev_hash, seq and the immutable row fields).
- A BEFORE INSERT trigger is the single write point for every writer (all modules insert raw SQL).
  It takes a transaction-scoped advisory lock so concurrent writers cannot fork the chain: the
  lock is held until commit, so the next writer always sees the committed head. A plain sequence
  would leave gaps on rollback and would not order the hash links.
- actor_id is NOT hashed: identity.erase_user (0010) must pseudonymise it for erasure requests.
  It stays protected by grants (only dsr_definer may UPDATE it).
- Existing rows are chained in (at, id) order.

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-02
"""

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

# Hash order (also in the verifier): prev_hash, seq, id, at, action, resource_type,
# resource_id, ip, user_agent, deleted_at. Genesis prev_hash = 64 zeros. Literal SQL (no f-strings).
_HASH_FN = """
CREATE FUNCTION audit.event_hash(p_prev text, p_seq bigint, p_id uuid, p_at timestamptz,
  p_action text, p_rtype text, p_rid uuid, p_ip inet, p_ua text, p_deleted timestamptz)
RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT encode(sha256(convert_to(jsonb_build_array(
    p_prev, p_seq, p_id,
    to_char(p_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
    p_action, p_rtype, p_rid, p_ip::text, p_ua,
    to_char(p_deleted AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"')
  )::text, 'UTF8')), 'hex')
$$"""
_TRIGGER_FN = """
CREATE FUNCTION audit.chain_event() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE last record;
BEGIN
  -- Serialise all audit writers until commit (READ COMMITTED: the SELECT below sees the head).
  PERFORM pg_advisory_xact_lock(hashtext('medilens.audit_chain'));
  SELECT seq, hash INTO last FROM audit.audit_events ORDER BY seq DESC LIMIT 1;
  NEW.seq := coalesce(last.seq, 0) + 1;
  NEW.prev_hash := coalesce(last.hash, repeat('0', 64));
  NEW.hash := audit.event_hash(NEW.prev_hash, NEW.seq, NEW.id, NEW.at, NEW.action,
    NEW.resource_type, NEW.resource_id, NEW.ip, NEW.user_agent, NEW.deleted_at);
  RETURN NEW;
END $$"""
_BACKFILL = """
DO $$
DECLARE r record; s bigint := 0; h text := repeat('0', 64);
BEGIN
  FOR r IN SELECT id, at FROM audit.audit_events ORDER BY at, id LOOP
    s := s + 1;
    UPDATE audit.audit_events SET seq = s, prev_hash = h WHERE id = r.id AND at = r.at;
    UPDATE audit.audit_events SET hash = audit.event_hash(prev_hash, seq, id, at, action,
        resource_type, resource_id, ip, user_agent, deleted_at)
      WHERE id = r.id AND at = r.at RETURNING hash INTO h;
  END LOOP;
END $$"""


def upgrade() -> None:
    for stmt in (
        "ALTER TABLE audit.audit_events ADD COLUMN seq bigint, ADD COLUMN prev_hash text, "
        "ADD COLUMN hash text",
        _HASH_FN,
        _BACKFILL,
        "ALTER TABLE audit.audit_events ALTER COLUMN seq SET NOT NULL, "
        "ALTER COLUMN prev_hash SET NOT NULL, ALTER COLUMN hash SET NOT NULL",
        "CREATE INDEX audit_events_seq_idx ON audit.audit_events (seq)",
        _TRIGGER_FN,
        "CREATE TRIGGER trg_chain BEFORE INSERT ON audit.audit_events "
        "FOR EACH ROW EXECUTE FUNCTION audit.chain_event()",
    ):
        op.execute(stmt)


def downgrade() -> None:
    op.execute("DROP TRIGGER trg_chain ON audit.audit_events")
    op.execute("DROP FUNCTION audit.chain_event()")
    op.execute(
        "ALTER TABLE audit.audit_events DROP COLUMN seq, DROP COLUMN prev_hash, DROP COLUMN hash"
    )
    op.execute(
        "DROP FUNCTION audit.event_hash("
        "text, bigint, uuid, timestamptz, text, text, uuid, inet, text, timestamptz)"
    )
