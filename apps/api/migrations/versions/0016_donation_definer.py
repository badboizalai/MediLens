"""donation definer: consent and records in one snapshot for the donation build (R8-F5, V15-04)

donation.records(p_as_of) is a SECURITY DEFINER function (ADR-0006; owner NOLOGIN
donation_definer) that returns, in ONE statement and so one MVCC snapshot, the confirmed records of
live adult profiles whose owner had an active data_donation consent at p_as_of (the same rule as
DsrRepository.donation_profile_ids). Records created after p_as_of are excluded too. It returns
only the fields the build KEEPs (codes, not names or free text) and dates truncated to the year.
EXECUTE goes to donation_reader only (NOLOGIN, NOBYPASSRLS): the operator login is granted that
role at deploy and holds no table privilege, so it cannot read the base tables directly.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-03
"""

from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None

_D = "donation_definer"
_R = "donation_reader"
_SIG = "donation.records(timestamptz)"
_CLINICAL = ("conditions", "body_findings", "observations")
_GRANTS = (
    "GRANT USAGE ON SCHEMA identity, clinical TO {D}",
    "GRANT SELECT (id, deleted_at) ON identity.users TO {D}",
    "GRANT SELECT (id, owner_user_id, is_minor, deleted_at) ON identity.patient_profiles TO {D}",
    "GRANT SELECT (user_id, type, given_at, withdrawn_at) ON identity.consents TO {D}",
    "GRANT SELECT (id, profile_id, icd10_code, onset_date, created_at, deleted_at) "
    "ON clinical.conditions TO {D}",
    "GRANT SELECT (id, profile_id, condition_id, region_code, laterality, observed_at, "
    "created_at, deleted_at) ON clinical.body_findings TO {D}",
    "GRANT SELECT (id, profile_id, loinc_code, value, unit, observed_at, created_at, deleted_at) "
    "ON clinical.observations TO {D}",
)
_FN = """
CREATE FUNCTION donation.records(p_as_of timestamptz)
RETURNS TABLE (profile_id uuid, record_id uuid, kind text, code text, code_system text,
               region_code text, laterality text, value text, unit text, record_date date)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
  WITH p AS (
    SELECT pp.id FROM identity.patient_profiles pp
    JOIN identity.users u ON u.id = pp.owner_user_id
    WHERE pp.deleted_at IS NULL AND u.deleted_at IS NULL AND NOT pp.is_minor
      AND EXISTS (SELECT 1 FROM identity.consents c WHERE c.user_id = u.id
        AND c.type = 'data_donation' AND c.given_at <= p_as_of
        AND (c.withdrawn_at IS NULL OR c.withdrawn_at > p_as_of))
  )
  SELECT * FROM (
    SELECT c.profile_id, c.id, 'condition', c.icd10_code, 'ICD-10', NULL::text, NULL::text,
           NULL::text, NULL::text, date_trunc('year', c.onset_date)::date
    FROM clinical.conditions c JOIN p ON p.id = c.profile_id
    WHERE c.deleted_at IS NULL AND c.created_at <= p_as_of
    UNION ALL
    SELECT f.profile_id, f.id, 'body_finding', c.icd10_code, 'ICD-10', f.region_code,
           f.laterality, NULL, NULL, date_trunc('year', f.observed_at)::date
    FROM clinical.body_findings f JOIN p ON p.id = f.profile_id
    JOIN clinical.conditions c ON c.id = f.condition_id AND c.deleted_at IS NULL
    WHERE f.deleted_at IS NULL AND f.created_at <= p_as_of
    UNION ALL
    SELECT o.profile_id, o.id, 'observation', o.loinc_code, 'LOINC', NULL, NULL, o.value,
           o.unit, date_trunc('year', o.observed_at)::date
    FROM clinical.observations o JOIN p ON p.id = o.profile_id
    WHERE o.deleted_at IS NULL AND o.created_at <= p_as_of
  ) r ORDER BY 1, 2
$$"""


def _create_role(name: str) -> None:
    op.execute(
        f"DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='{name}') "
        f"THEN CREATE ROLE {name} NOLOGIN NOBYPASSRLS; END IF; END $$"
    )


def upgrade() -> None:
    _create_role(_D)
    _create_role(_R)
    op.execute(f"CREATE SCHEMA donation AUTHORIZATION {_D}")
    for g in _GRANTS:
        op.execute(g.replace("{D}", _D))
    for t in _CLINICAL:  # FORCE RLS: the definer needs its own permissive read policy
        op.execute(
            f"CREATE POLICY donation_definer_select ON clinical.{t} FOR SELECT TO {_D} USING (true)"
        )
    op.execute(_FN)
    op.execute(f"ALTER FUNCTION {_SIG} OWNER TO {_D}")
    op.execute(f"REVOKE EXECUTE ON FUNCTION {_SIG} FROM PUBLIC")
    op.execute(f"GRANT USAGE ON SCHEMA donation TO {_R}")
    op.execute(f"GRANT EXECUTE ON FUNCTION {_SIG} TO {_R}")


def downgrade() -> None:
    op.execute("DROP SCHEMA donation CASCADE")  # the function
    for t in _CLINICAL:
        op.execute(f"DROP POLICY donation_definer_select ON clinical.{t}")
    for t in ("identity.users", "identity.patient_profiles", "identity.consents") + tuple(
        f"clinical.{t}" for t in _CLINICAL
    ):
        op.execute(f"REVOKE ALL ON {t} FROM {_D}")
    op.execute(f"REVOKE USAGE ON SCHEMA identity, clinical FROM {_D}")
    op.execute(f"DROP ROLE {_R}")
    op.execute(f"DROP ROLE {_D}")
