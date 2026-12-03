"""viewer.opened product event source (R8-F1)

identity.viewer_opens holds one row per profile per UTC day, written when the viewer's anatomy
read is served (patient module): ids and time only, no clinical content. Rows go with the
profile (ON DELETE CASCADE, so erase_user needs no change). The app role may only INSERT, under
RLS by profile_id. metrics.viewer_opens(p_salt) is the consent-aware SECURITY DEFINER read (same
rules as metrics.product_events, migration 0015); it derives doc_confirmed (a confirmed document
with updated_at <= opened_at, the same proxy as document.confirmed) so the patient module never
reads clinical.documents.

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-03
"""

from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None

_D = "analytics_definer"
_PRED = (
    "profile_id = ANY (string_to_array("
    "coalesce(nullif(current_setting('app.profile_ids', true), ''), ''), ',')::uuid[])"
)
_SIG = "metrics.viewer_opens(text)"
_FN = """
CREATE FUNCTION metrics.viewer_opens(p_salt text)
RETURNS TABLE (pseudo_id text, occurred_at timestamptz, doc_confirmed boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
  SELECT encode(sha256(convert_to(p_salt || pp.id::text, 'UTF8')), 'hex'), v.opened_at,
         EXISTS (SELECT 1 FROM clinical.documents d
                 WHERE d.profile_id = pp.id AND d.deleted_at IS NULL
                   AND d.status = 'confirmed' AND d.updated_at <= v.opened_at)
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
          PRIMARY KEY (profile_id, opened_on)
        )"""
    )
    op.execute("ALTER TABLE identity.viewer_opens ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE identity.viewer_opens FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY profile_scope ON identity.viewer_opens FOR INSERT TO app_rw "
        f"WITH CHECK ({_PRED})"
    )
    op.execute(
        f"CREATE POLICY analytics_definer_select ON identity.viewer_opens FOR SELECT TO {_D} "
        "USING (true)"
    )
    op.execute("GRANT INSERT ON identity.viewer_opens TO app_rw")
    op.execute(f"GRANT SELECT ON identity.viewer_opens TO {_D}")
    op.execute(_FN)
    op.execute(f"ALTER FUNCTION {_SIG} OWNER TO {_D}")
    op.execute(f"REVOKE EXECUTE ON FUNCTION {_SIG} FROM PUBLIC")
    op.execute(f"GRANT EXECUTE ON FUNCTION {_SIG} TO analytics_job")


def downgrade() -> None:
    op.execute(f"DROP FUNCTION {_SIG}")
    op.execute("DROP TABLE identity.viewer_opens")
