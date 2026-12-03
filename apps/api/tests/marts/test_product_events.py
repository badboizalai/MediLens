"""R7-F8: product events loaded through the consent-aware definer."""

import hashlib
from datetime import datetime, timedelta, timezone

import psycopg
import pytest
from alembic import command
from alembic.config import Config

from tests.marts.test_metrics_mart import _dsn, run

W0 = datetime(2026, 1, 5, tzinfo=timezone.utc)  # a Monday, long past
SALT = "test-salt"


def _profile(c: psycopg.Connection, consent: bool, docs: int, confirmed: int) -> str:
    uid = c.execute(
        "INSERT INTO identity.users (external_sub) VALUES (gen_random_uuid()::text) RETURNING id"
    ).fetchone()[0]
    if consent:
        c.execute(
            "INSERT INTO identity.consents (user_id, type, terms_version, given_at) "
            "VALUES (%s, 'product_analytics', 'v1', %s)",
            (uid, W0),
        )
    pid = c.execute(
        "INSERT INTO identity.patient_profiles (owner_user_id, created_at) "
        "VALUES (%s, %s) RETURNING id",
        (uid, W0),
    ).fetchone()[0]
    for i in range(docs):
        c.execute(
            "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status, "
            "uploaded_at, updated_at) VALUES (%s, %s, %s, 'image/png', %s, %s, %s)",
            (
                pid,
                f"k{pid}{i}",
                f"h{pid}{i}",
                "confirmed" if i < confirmed else "uploaded",
                W0 + timedelta(days=1),
                W0 + timedelta(days=2),
            ),
        )
    return str(pid)


@pytest.fixture
def dsn(migrated_url: str):
    d = _dsn(migrated_url)
    yield d
    with psycopg.connect(d, autocommit=True) as c:
        c.execute("DROP SCHEMA IF EXISTS analytics CASCADE")
        c.execute("DELETE FROM identity.viewer_opens")
        c.execute("DELETE FROM clinical.documents")
        c.execute("DELETE FROM identity.consents")
        c.execute("DELETE FROM identity.patient_profiles")
        c.execute("DELETE FROM identity.users")


def test_activation_consent_and_suppression(dsn: str) -> None:
    with psycopg.connect(dsn, autocommit=True) as c:
        for _ in range(5):
            _profile(c, True, 1, 1)  # activated
        for _ in range(2):
            _profile(c, True, 1, 0)  # uploaded only
        no_consent = _profile(c, False, 1, 1)
    assert run.main(["--dsn", dsn]) == 0
    assert run.main(["--dsn", dsn]) == 0  # idempotent
    with psycopg.connect(dsn) as c:
        assert c.execute(
            "SELECT cohort_week, signed_up, activated, activation_rate "
            "FROM analytics.v_activation_weekly"
        ).fetchall() == [(W0.date(), 7, 5, pytest.approx(5 / 7))]
        assert c.execute("SELECT count(*) FROM analytics.product_events").fetchone()[0] == 7 + 7 + 5
        hashed = hashlib.sha256((SALT + no_consent).encode()).hexdigest()
        assert (
            c.execute(
                "SELECT count(*) FROM analytics.product_events WHERE pseudo_id = %s", (hashed,)
            ).fetchone()[0]
            == 0
        )
        assert (
            c.execute(
                "SELECT count(*) FROM analytics.product_events WHERE event = 'viewer.opened'"
            ).fetchone()[0]
            == 0
        )


def test_viewer_opened_loaded_with_consent_only(dsn: str) -> None:
    with psycopg.connect(dsn, autocommit=True) as c:
        for consent, confirmed in ((True, 1), (True, 0), (False, 1)):
            pid = _profile(c, consent, 1, confirmed)
            c.execute(
                "INSERT INTO identity.viewer_opens (profile_id, opened_on, opened_at) "
                "VALUES (%s, %s, %s)",
                (pid, (W0 + timedelta(days=3)).date(), W0 + timedelta(days=3)),
            )
    assert run.main(["--dsn", dsn]) == 0
    with psycopg.connect(dsn) as c:
        assert c.execute(
            "SELECT doc_confirmed FROM analytics.product_events WHERE event = 'viewer.opened' "
            "ORDER BY 1"
        ).fetchall() == [(False,), (True,)]


def test_numerator_below_five_is_suppressed(dsn: str) -> None:
    with psycopg.connect(dsn, autocommit=True) as c:
        for i in range(6):
            _profile(c, True, 1, 1 if i < 4 else 0)  # cohort 6, activated 4
    assert run.main(["--dsn", dsn]) == 0
    with psycopg.connect(dsn) as c:
        assert c.execute(
            "SELECT signed_up, activated, activation_rate FROM analytics.v_activation_weekly"
        ).fetchall() == [(6, None, None)]


def test_withdrawn_consent_excluded(dsn: str) -> None:
    with psycopg.connect(dsn, autocommit=True) as c:
        _profile(c, True, 1, 1)
        c.execute("UPDATE identity.consents SET withdrawn_at = now()")
    assert run.main(["--dsn", dsn]) == 0
    with psycopg.connect(dsn) as c:
        assert c.execute("SELECT count(*) FROM analytics.product_events").fetchone()[0] == 0


def test_job_role_cannot_read_oltp(dsn: str) -> None:
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute("SET ROLE analytics_job")
        for t in ("identity.patient_profiles", "identity.consents", "clinical.documents"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                c.execute(f"SELECT 1 FROM {t}")
        assert c.execute("SELECT count(*) FROM metrics.product_events('s')").fetchone()[0] == 0


def test_migration_down_up(migrated_url: str, alembic_cfg: Config) -> None:
    probe = "SELECT to_regprocedure('metrics.product_events(text)')"
    with psycopg.connect(_dsn(migrated_url), autocommit=True) as c:
        assert c.execute(probe).fetchone()[0] is not None
        command.downgrade(alembic_cfg, "0014")
        assert c.execute(probe).fetchone()[0] is None
        command.upgrade(alembic_cfg, "head")
        assert c.execute(probe).fetchone()[0] is not None
