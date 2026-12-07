"""S7-T69b: analytics_job reads cross-profile aggregates only, via ADR-0006 definer functions."""

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from psycopg import errors
from sqlalchemy.engine import make_url

K = 5  # MIN_GROUP_PROFILES in migration 0012


def _dsn(url: str, user: str | None = None, password: str | None = None) -> str:
    u = make_url(url).set(drivername="postgresql")
    if user:
        u = u.set(username=user, password=password)
    return u.render_as_string(hide_password=False)


def _seed(dsn: str, profiles: int) -> None:
    """Synthetic profiles, each with one document and one run (superuser bypasses RLS)."""
    with psycopg.connect(dsn, autocommit=True) as c:
        uid = c.execute(
            "INSERT INTO identity.users (external_sub) VALUES ('t') RETURNING id"
        ).fetchone()[0]
        for i in range(profiles):
            pid = c.execute(
                "INSERT INTO identity.patient_profiles (owner_user_id) VALUES (%s) RETURNING id",
                (uid,),
            ).fetchone()[0]
            did = c.execute(
                "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status) "
                "VALUES (%s, %s, %s, 'image/png', 'needs_review') RETURNING id",
                (pid, f"k{i}", f"h{i}"),
            ).fetchone()[0]
            c.execute(
                "INSERT INTO clinical.extraction_runs (profile_id, document_id, model, "
                "prompt_version, cost_usd, status) VALUES (%s, %s, 'm', 'p', 1, 'completed')",
                (pid, did),
            )


@pytest.fixture
def job_dsn(migrated_url: str) -> str:
    with psycopg.connect(_dsn(migrated_url), autocommit=True) as c:
        c.execute("ALTER ROLE analytics_job PASSWORD 'test-only'")
    return _dsn(migrated_url, "analytics_job", "test-only")


def test_job_gets_cross_profile_aggregates(migrated_url: str, job_dsn: str) -> None:
    _seed(_dsn(migrated_url), K)  # K profiles, each with its own RLS scope
    with psycopg.connect(job_dsn) as c:
        rows = c.execute("SELECT runs, docs, cost_usd FROM metrics.run_metrics()").fetchall()
        assert rows == [(K, K, K)]
        assert c.execute("SELECT docs FROM metrics.doc_status()").fetchall() == [(K,)]
        assert c.execute("SELECT runs, docs FROM metrics.source_counts()").fetchall() == [(K, K)]


def test_groups_below_k_are_suppressed(migrated_url: str, job_dsn: str) -> None:
    _seed(_dsn(migrated_url), K - 1)
    with psycopg.connect(job_dsn) as c:
        for fn in ("run_metrics", "doc_status", "source_counts"):
            assert c.execute(f"SELECT * FROM metrics.{fn}()").fetchall() == []  # noqa: S608


def test_job_cannot_select_any_oltp_table(migrated_url: str, job_dsn: str) -> None:
    with psycopg.connect(_dsn(migrated_url)) as su:
        tables = [
            r[0]
            for r in su.execute(
                "SELECT table_schema||'.'||table_name FROM information_schema.tables "
                "WHERE table_schema IN ('identity','clinical','audit','worker')"
            )
        ]
    assert tables
    for t in tables:
        with (
            psycopg.connect(job_dsn, autocommit=True) as c,
            pytest.raises(errors.InsufficientPrivilege),
        ):
            c.execute(f"SELECT 1 FROM {t} LIMIT 1")  # noqa: S608


def test_job_executes_only_the_metrics_functions(migrated_url: str, job_dsn: str) -> None:
    with psycopg.connect(job_dsn) as c:
        allowed = {
            r[0]
            for r in c.execute(
                "SELECT p.oid::regprocedure::text FROM pg_proc p "
                "JOIN pg_namespace n ON n.oid = p.pronamespace "
                "WHERE n.nspname IN ('metrics','identity','clinical','audit','worker','analytics') "
                "AND has_schema_privilege('analytics_job', n.oid, 'USAGE') "
                "AND has_function_privilege('analytics_job', p.oid, 'EXECUTE')"
            )
        }
        assert allowed == {
            "metrics.run_metrics()",
            "metrics.doc_status()",
            "metrics.product_events(text)",
            "metrics.viewer_opens(text)",
            "metrics.source_counts()",
        }
        with pytest.raises(errors.InsufficientPrivilege):
            c.execute("SELECT identity.erase_user(gen_random_uuid(), 's')")


def test_function_hardening(migrated_url: str) -> None:
    with psycopg.connect(_dsn(migrated_url)) as c:
        rows = c.execute(
            "SELECT prosecdef, proconfig, pg_get_userbyid(proowner), r.rolcanlogin "
            "FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace "
            "JOIN pg_roles r ON r.oid = p.proowner WHERE n.nspname = 'metrics'"
        ).fetchall()
    assert len(rows) == 5
    for secdef, cfg, owner, can_login in rows:
        assert secdef and "search_path=pg_catalog, pg_temp" in cfg
        assert owner == "analytics_definer" and not can_login


def test_single_head_and_roundtrip(alembic_cfg: Config) -> None:
    assert len(ScriptDirectory.from_config(alembic_cfg).get_heads()) == 1
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "0011")
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "base")
