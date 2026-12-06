"""One active consent per (user, type, terms_version) (R13-DX13 / concurrency finding F3).

Two simultaneous grants both saw "no active row" and both inserted. A partial unique index makes
the database the arbiter; SqlDsrRepository.grant uses ON CONFLICT DO NOTHING against it.

Existing duplicates would fail the index build, so they are collapsed first: the highest id (the
latest grant) stays active, older duplicates are withdrawn (not deleted, so history is kept)
at the time of this migration. The latest stays active because ConsentService.granted/current
read the last row by id. Downgrade only drops the index; withdrawn rows stay withdrawn.

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-06
"""

from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE identity.consents c SET withdrawn_at = now()
        WHERE c.withdrawn_at IS NULL AND EXISTS (
            SELECT 1 FROM identity.consents o
            WHERE o.user_id = c.user_id AND o.type = c.type
              AND o.terms_version = c.terms_version AND o.withdrawn_at IS NULL AND o.id > c.id)
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX consents_active_uniq ON identity.consents "
        "(user_id, type, terms_version) WHERE withdrawn_at IS NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX identity.consents_active_uniq")
