"""analytics definer: aggregate-only cross-profile reads for the metrics mart (S7-T69b, ADR-0006)

- NOLOGIN `analytics_definer` owns schema `metrics` and three SECURITY DEFINER functions that
  return only aggregates (counts, cost, durations per day/model/prompt_version) and suppress every
  group with fewer than MIN_GROUP_PROFILES distinct profiles, so no profile is identifiable.
- Login role `analytics_job` (no password here: the owner sets credentials at deploy) may EXECUTE
  those functions and nothing else. It holds no privilege on any OLTP table; it only owns the
  derived schema `analytics` that the mart writes to.
- The definer reads via column-level SELECT grants plus permissive SELECT policies (FORCE RLS).

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-02
"""

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

MIN_GROUP_PROFILES = 5  # k-anonymity threshold; raising it later needs a new migration
_DEFINER = "analytics_definer"
_JOB = "analytics_job"
_SIGS = (
    "metrics.run_metrics()",
    "metrics.doc_status()",
    "metrics.source_counts()",
)
_HEAD = "LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$"
# placeholders __HEAD__ and {K} are filled in upgrade(); literal SQL otherwise
_FUNCTIONS = (
    """
CREATE FUNCTION metrics.run_metrics() RETURNS TABLE (
  day date, model text, prompt_version text, runs int, docs int, cost_usd numeric,
  fields_total int, fields_reviewed int, fields_corrected int)
__HEAD__
  WITH r AS (
    SELECT id, profile_id, document_id, created_at::date AS day,
           coalesce(model, 'unknown') AS model, coalesce(prompt_version, 'unknown') AS pv,
           coalesce(cost_usd, 0) AS cost
    FROM clinical.extraction_runs WHERE deleted_at IS NULL
  ), f AS (
    SELECT run_id, count(*) AS total,
           count(*) FILTER (WHERE confirmed_at IS NOT NULL) AS reviewed,
           count(*) FILTER (WHERE confirmed_at IS NOT NULL AND user_value IS NOT NULL
                            AND user_value IS DISTINCT FROM value) AS corrected
    FROM clinical.extraction_fields WHERE deleted_at IS NULL GROUP BY run_id
  )
  SELECT r.day, r.model, r.pv, count(*)::int, count(DISTINCT r.document_id)::int, sum(r.cost),
         coalesce(sum(f.total), 0)::int, coalesce(sum(f.reviewed), 0)::int,
         coalesce(sum(f.corrected), 0)::int
  FROM r LEFT JOIN f ON f.run_id = r.id
  GROUP BY r.day, r.model, r.pv HAVING count(DISTINCT r.profile_id) >= {K}
$$""",
    """
CREATE FUNCTION metrics.doc_status() RETURNS TABLE (
  day date, docs int, needs_retake int, rejected int, failed int,
  latency_p50_s double precision, latency_p95_s double precision)
__HEAD__
  SELECT d.uploaded_at::date, count(*)::int,
         count(*) FILTER (WHERE d.status = 'needs_retake')::int,
         count(*) FILTER (WHERE d.status = 'rejected')::int,
         count(*) FILTER (WHERE d.status = 'failed')::int,
         -- proxy: no status history; updated_at of a doc still in needs_review ~ arrival time
         percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM d.updated_at - d.uploaded_at))
           FILTER (WHERE d.status = 'needs_review'),
         percentile_cont(0.95) WITHIN GROUP (ORDER BY extract(epoch FROM d.updated_at - d.uploaded_at))
           FILTER (WHERE d.status = 'needs_review')
  FROM clinical.documents d WHERE d.deleted_at IS NULL
  GROUP BY 1 HAVING count(DISTINCT d.profile_id) >= {K}
$$""",
    """
CREATE FUNCTION metrics.source_counts() RETURNS TABLE (runs bigint, docs bigint)
__HEAD__
  SELECT (SELECT count(*) FROM clinical.extraction_runs WHERE deleted_at IS NULL),
         (SELECT count(*) FROM clinical.documents WHERE deleted_at IS NULL)
  WHERE (SELECT count(DISTINCT profile_id) FROM clinical.documents WHERE deleted_at IS NULL) >= {K}
$$""",
)
_GRANTS = (
    "GRANT SELECT (id, profile_id, document_id, created_at, model, prompt_version, cost_usd, "
    "deleted_at) ON clinical.extraction_runs TO {D}",
    "GRANT SELECT (run_id, confirmed_at, user_value, value, deleted_at) "
    "ON clinical.extraction_fields TO {D}",
    "GRANT SELECT (id, profile_id, status, uploaded_at, updated_at, deleted_at) "
    "ON clinical.documents TO {D}",
)
_TABLES = ("extraction_runs", "extraction_fields", "documents")


def _create_role(name: str, attrs: str) -> None:
    op.execute(
        f"DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='{name}') "
        f"THEN CREATE ROLE {name} {attrs}; END IF; END $$"
    )


def upgrade() -> None:
    _create_role(_DEFINER, "NOLOGIN")
    _create_role(_JOB, "LOGIN")  # no password: owner sets credentials at deploy
    op.execute(f"CREATE SCHEMA metrics AUTHORIZATION {_DEFINER}")
    op.execute(f"CREATE SCHEMA IF NOT EXISTS analytics AUTHORIZATION {_JOB}")
    op.execute(f"GRANT USAGE ON SCHEMA clinical TO {_DEFINER}")
    for g in _GRANTS:
        op.execute(g.replace("{D}", _DEFINER))
    for t in _TABLES:
        op.execute(
            f"CREATE POLICY analytics_definer_select ON clinical.{t} FOR SELECT TO {_DEFINER} "
            "USING (true)"
        )
    for fn in _FUNCTIONS:
        op.execute(fn.replace("__HEAD__", _HEAD).replace("{K}", str(MIN_GROUP_PROFILES)))
    op.execute(f"GRANT USAGE ON SCHEMA metrics TO {_JOB}")
    for sig in _SIGS:
        op.execute(f"ALTER FUNCTION {sig} OWNER TO {_DEFINER}")
        op.execute(f"REVOKE EXECUTE ON FUNCTION {sig} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {sig} TO {_JOB}")


def downgrade() -> None:
    op.execute("DROP SCHEMA metrics CASCADE")  # functions
    op.execute("DROP SCHEMA IF EXISTS analytics CASCADE")  # derived data, rebuilt by the mart
    for t in _TABLES:
        op.execute(f"DROP POLICY analytics_definer_select ON clinical.{t}")
        op.execute(f"REVOKE ALL ON clinical.{t} FROM {_DEFINER}")
    op.execute(f"REVOKE USAGE ON SCHEMA clinical FROM {_DEFINER}")
    op.execute(f"DROP ROLE {_JOB}")
    op.execute(f"DROP ROLE {_DEFINER}")
