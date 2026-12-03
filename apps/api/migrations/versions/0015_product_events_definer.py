"""analytics definer: consent-aware product events for the product dashboard (R7-F8)

metrics.product_events(p_salt) is a SECURITY DEFINER function (owner analytics_definer) returning
(pseudo_id, event, occurred_at) for profile.created, document.uploaded, document.confirmed. Only
profiles whose owner holds an active product_analytics consent (not withdrawn) are returned, and
pseudo_id = sha256(salt || profile_id): no raw id, no clinical content. analytics_job gets EXECUTE
only; the salt is supplied by the job (env), never stored. identity.* is not under RLS, so the
definer needs column grants only. document.confirmed uses updated_at of a confirmed document
(no status history yet: proxy). viewer.opened has no OLTP source (needs a client event + API).

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-03
"""

from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

_D = "analytics_definer"
_SIG = "metrics.product_events(text)"
_GRANTS = (
    f"GRANT USAGE ON SCHEMA identity TO {_D}",
    f"GRANT SELECT (id, owner_user_id, created_at, deleted_at) ON identity.patient_profiles TO {_D}",
    f"GRANT SELECT (user_id, type, withdrawn_at) ON identity.consents TO {_D}",
)
_FN = """
CREATE FUNCTION metrics.product_events(p_salt text)
RETURNS TABLE (pseudo_id text, event text, occurred_at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
  WITH p AS (
    SELECT pp.id, pp.created_at,
           encode(sha256(convert_to(p_salt || pp.id::text, 'UTF8')), 'hex') AS pid
    FROM identity.patient_profiles pp
    WHERE pp.deleted_at IS NULL AND EXISTS (
      SELECT 1 FROM identity.consents c
      WHERE c.user_id = pp.owner_user_id AND c.type = 'product_analytics'
        AND c.withdrawn_at IS NULL)
  )
  SELECT p.pid, 'profile.created', p.created_at FROM p
  UNION ALL
  SELECT p.pid, 'document.uploaded', d.uploaded_at
  FROM p JOIN clinical.documents d ON d.profile_id = p.id AND d.deleted_at IS NULL
  UNION ALL
  SELECT p.pid, 'document.confirmed', d.updated_at
  FROM p JOIN clinical.documents d ON d.profile_id = p.id AND d.deleted_at IS NULL
  WHERE d.status = 'confirmed'
$$"""


def upgrade() -> None:
    for g in _GRANTS:
        op.execute(g)
    op.execute(_FN)
    op.execute(f"ALTER FUNCTION {_SIG} OWNER TO {_D}")
    op.execute(f"REVOKE EXECUTE ON FUNCTION {_SIG} FROM PUBLIC")
    op.execute(f"GRANT EXECUTE ON FUNCTION {_SIG} TO analytics_job")


def downgrade() -> None:
    op.execute(f"DROP FUNCTION {_SIG}")
    op.execute(f"REVOKE ALL ON identity.consents, identity.patient_profiles FROM {_D}")
    op.execute(f"REVOKE USAGE ON SCHEMA identity FROM {_D}")
