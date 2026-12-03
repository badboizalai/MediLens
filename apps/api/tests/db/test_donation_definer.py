"""R8-F5 (V15-04): donation.records(as_of) returns consent and records from one snapshot."""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import errors
from sqlalchemy.engine import make_url

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
FN = "donation.records(timestamptz)"
COLS = [
    "profile_id", "record_id", "kind", "code", "code_system", "region_code", "laterality",
    "value", "unit", "record_date",
]  # fmt: skip


def _url(url: str, driver: str = "postgresql", user: str | None = None, pw: str | None = None):
    u = make_url(url).set(drivername=driver)
    if user:
        u = u.set(username=user, password=pw)
    return u.render_as_string(hide_password=False)


def _profile(c: psycopg.Connection, given=T0, withdrawn=None, minor=False) -> UUID:
    """Synthetic profile with one condition, one body finding and one observation."""
    uid = c.execute(
        "INSERT INTO identity.users (external_sub) VALUES (gen_random_uuid()::text) RETURNING id"
    ).fetchone()[0]
    if given:
        c.execute(
            "INSERT INTO identity.consents (user_id, type, terms_version, given_at, withdrawn_at) "
            "VALUES (%s, 'data_donation', 'v1', %s, %s)",
            (uid, given, withdrawn),
        )
    pid = c.execute(
        "INSERT INTO identity.patient_profiles (owner_user_id, birth_year, is_minor) "
        "VALUES (%s, 1980, %s) RETURNING id",
        (uid, minor),
    ).fetchone()[0]
    cid = c.execute(
        "INSERT INTO clinical.conditions (profile_id, icd10_code, onset_date, created_at) "
        "VALUES (%s, 'C34.1', '2025-03-04', %s) RETURNING id",
        (pid, T0),
    ).fetchone()[0]
    c.execute(
        "INSERT INTO clinical.body_findings (profile_id, condition_id, region_code, laterality, "
        "observed_at, created_at) VALUES (%s, %s, 'lung.upper_lobe', 'left', %s, %s)",
        (pid, cid, T0, T0),
    )
    c.execute(
        "INSERT INTO clinical.observations (profile_id, loinc_code, name, value, unit, "
        "observed_at, created_at) VALUES (%s, '2345-7', 'Glucose', '5.4', 'mmol/L', %s, %s)",
        (pid, T0, T0),
    )
    return pid


@pytest.fixture
def su(migrated_url: str):
    with psycopg.connect(_url(migrated_url), autocommit=True) as c:
        yield c


def _rows(c: psycopg.Connection, as_of: datetime) -> list[dict]:
    cur = c.execute("SELECT * FROM donation.records(%s)", (as_of,))
    assert [d.name for d in cur.description] == COLS  # only fields the pipeline KEEPs
    return [dict(zip(COLS, r, strict=True)) for r in cur.fetchall()]


def test_consent_and_records_from_one_snapshot(su: psycopg.Connection) -> None:
    keep = _profile(su)
    _profile(su, withdrawn=T0 + timedelta(days=1))  # withdrawn before as_of
    _profile(su, given=None)  # never consented
    _profile(su, minor=True)
    late = _profile(su, given=T0 + timedelta(days=5))  # consented after as_of
    as_of = T0 + timedelta(days=2)
    su.execute("SET ROLE donation_reader")
    rows = _rows(su, as_of)
    assert {r["profile_id"] for r in rows} == {keep}
    assert sorted(r["kind"] for r in rows) == ["body_finding", "condition", "observation"]
    finding = next(r for r in rows if r["kind"] == "body_finding")
    assert (finding["code"], finding["region_code"], finding["laterality"]) == (
        "C34.1",
        "lung.upper_lobe",
        "left",
    )
    assert all(r["record_date"] is None or r["record_date"].month == 1 for r in rows)  # year only
    assert {r["profile_id"] for r in _rows(su, T0 + timedelta(days=6))} == {keep, late}
    assert _rows(su, T0 - timedelta(days=1)) == []  # before any consent


def test_reader_cannot_read_base_tables(su: psycopg.Connection) -> None:
    su.execute("SET ROLE donation_reader")
    for t in (
        "identity.patient_profiles", "identity.consents", "identity.users",
        "clinical.conditions", "clinical.body_findings", "clinical.observations",
    ):  # fmt: skip
        with pytest.raises(errors.InsufficientPrivilege):
            su.execute(f"SELECT 1 FROM {t}")  # noqa: S608


def test_only_donation_reader_may_execute(su: psycopg.Connection) -> None:
    for role in ("app_rw", "app_ro", "analytics_job", "public"):
        assert not su.execute(
            "SELECT has_function_privilege(%s, %s, 'EXECUTE')", (role, FN)
        ).fetchone()[0]
    su.execute("SET ROLE app_rw")
    with pytest.raises(errors.InsufficientPrivilege):
        su.execute("SELECT * FROM donation.records(now())")


def test_function_and_role_hardening(su: psycopg.Connection) -> None:
    secdef, cfg, owner_login, owner = su.execute(
        "SELECT prosecdef, proconfig, r.rolcanlogin, r.rolname FROM pg_proc p "
        "JOIN pg_roles r ON r.oid = p.proowner WHERE p.oid = to_regprocedure(%s)",
        (FN,),
    ).fetchone()
    assert secdef and "search_path=pg_catalog, pg_temp" in cfg
    assert owner == "donation_definer" and not owner_login
    for role in ("donation_reader", "donation_definer"):
        assert su.execute(
            "SELECT NOT rolcanlogin AND NOT rolbypassrls AND NOT rolsuper FROM pg_roles "
            "WHERE rolname = %s",
            (role,),
        ).fetchone()[0]


def test_build_version_reads_the_definer_and_refuses_bypassrls(
    su: psycopg.Connection, migrated_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "ml/donation"))
    import build_version

    _profile(su)
    monkeypatch.delenv("ENV", raising=False)  # unset ENV counts as non-local
    url = _url(migrated_url, "postgresql+psycopg")
    with pytest.raises(RuntimeError, match="BYPASSRLS"):
        build_version.read_snapshot(url, T0 + timedelta(days=1))  # testcontainers superuser
    su.execute(
        "DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='donation_op_test') "
        "THEN CREATE ROLE donation_op_test LOGIN PASSWORD 'test-only'; END IF; END $$"
    )
    su.execute("GRANT donation_reader TO donation_op_test")
    op_url = _url(migrated_url, "postgresql+psycopg", "donation_op_test", "test-only")
    records = build_version.read_snapshot(op_url, T0 + timedelta(days=1))
    assert len(records) == 3 and all(isinstance(r["profile_id"], str) for r in records)


def test_migration_down_up(migrated_url: str, alembic_cfg: Config) -> None:
    probe = f"SELECT to_regprocedure('{FN}')"
    with psycopg.connect(_url(migrated_url), autocommit=True) as c:
        assert c.execute(probe).fetchone()[0] is not None
        command.downgrade(alembic_cfg, "0015")
        assert c.execute(probe).fetchone()[0] is None
        assert c.execute("SELECT to_regrole('donation_reader')").fetchone()[0] is None
        command.upgrade(alembic_cfg, "head")
        assert c.execute(probe).fetchone()[0] is not None
