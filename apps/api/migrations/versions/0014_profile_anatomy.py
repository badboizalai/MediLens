"""patient profile special anatomy: organ_status, devices, variants (S18-T174, plan 27.4)

JSONB arrays validated by Pydantic at the API (region_code against region-tree.v1.yaml); the CHECK
only guards the shape. identity.patient_profiles is not under RLS: ownership is enforced by the
patient service (owner_user_id), as for the other profile-scoped routes. New columns inherit the
table-level grants of app_rw / app_ro.

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-03
"""

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

_COLS = ("organ_status", "devices", "variants")


def upgrade() -> None:
    for col in _COLS:
        op.execute(
            f"ALTER TABLE identity.patient_profiles ADD COLUMN {col} jsonb NOT NULL "
            f"DEFAULT '[]'::jsonb CHECK (jsonb_typeof({col}) = 'array')"
        )


def downgrade() -> None:
    for col in _COLS:
        op.execute(f"ALTER TABLE identity.patient_profiles DROP COLUMN {col}")
