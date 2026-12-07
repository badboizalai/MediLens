"""Indexes found missing by the R13-06 EXPLAIN run (docs/qa/db-perf-2026-12.md).

- identity.patient_profiles (owner_user_id): every authenticated request resolves the caller's
  profile by owner; it was a sequential scan of all profiles.
- clinical.body_findings (condition_id): the reproject clear and the FHIR export join findings to
  conditions by condition_id; only the profile_id index existed, so a large profile bitmap-scanned
  all of its findings and filtered.

CREATE INDEX CONCURRENTLY: on a live table it avoids the write lock of a plain CREATE INDEX, so
the upload/review paths keep working during the deploy. It cannot run inside a transaction, hence
autocommit_block. IF [NOT] EXISTS makes a re-run after a failed (INVALID) attempt safe: drop the
invalid index by hand first.

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-06
"""

from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None

_INDEXES = {
    "patient_profiles_owner_user_id_idx": "identity.patient_profiles (owner_user_id)",
    "body_findings_condition_id_idx": "clinical.body_findings (condition_id)",
}


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for name, target in _INDEXES.items():
            op.execute(f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {name} ON {target}")


def downgrade() -> None:
    with op.get_context().autocommit_block():
        for name, target in _INDEXES.items():
            op.execute(
                f"DROP INDEX CONCURRENTLY IF EXISTS {target.split(' ')[0].split('.')[0]}.{name}"
            )
