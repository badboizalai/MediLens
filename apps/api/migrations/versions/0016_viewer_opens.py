"""viewer.opened product event source (R8-F1)

identity.viewer_opens holds one row per profile per UTC day, written when the viewer's anatomy
read is served (patient module): ids, time and a boolean only, no clinical content. Rows go with
the profile (ON DELETE CASCADE, so erase_user needs no change). metrics.viewer_opens(p_salt) is the
consent-aware SECURITY DEFINER read, same rules as metrics.product_events (migration 0015).
doc_confirmed = the profile had a confirmed document at open time (North Star numerator).

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-03
"""

from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None

_D = "analytics_definer"
_SIG = "metrics.viewer_opens(text)"
_FN = """
CREATE FUNCTION metrics.viewer_opens(p_salt text)
RETURNS TABLE (pseudo_id text, occurred_at timestamptz, doc_confirmed boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
  SELECT encode(sha256(convert_to(p_salt || pp.id::text, 'UTF8')), 'hex'), v.opened_at,
         v.doc_confirmed
  FROM identity.viewer_opens v
  JOIN identity.patient_profiles pp ON pp.id = v.profile_id AND pp.deleted_at IS NULL
  WHERE EXISTS (
    SELECT 1 FROM identity.consents c
    WHERE c.user_id = pp.owner_user_id AND c.type = 'product_analytics'
      AND c.withdrawn_at IS NULL)
$$"""


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE identity.viewer_opens (
          profile_id uuid NOT NULL REFERENCES identity.patient_profiles(id) ON DELETE CASCADE,
          opened_on date NOT NULL,
          opened_at timestamptz NOT NULL DEFAULT now(),
          doc_confirmed boolean NOT NULL,
          PRIMARY KEY (profile_id, opened_on)
        )"""
    )
    op.execute("GRANT SELECT, INSERT ON identity.viewer_opens TO app_rw")
    op.execute("GRANT SELECT ON identity.viewer_opens TO app_ro")
    op.execute(f"GRANT SELECT ON identity.viewer_opens TO {_D}")
    op.execute(_FN)
    op.execute(f"ALTER FUNCTION {_SIG} OWNER TO {_D}")
    op.execute(f"REVOKE EXECUTE ON FUNCTION {_SIG} FROM PUBLIC")
    op.execute(f"GRANT EXECUTE ON FUNCTION {_SIG} TO analytics_job")


def downgrade() -> None:
    op.execute(f"DROP FUNCTION {_SIG}")
    op.execute("DROP TABLE identity.viewer_opens")
