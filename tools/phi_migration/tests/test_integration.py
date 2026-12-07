"""Integration: LocalStack S3+KMS and PostgreSQL 16 via Testcontainers. Skipped without Docker.

Synthetic data only. One container at a time (module-scoped fixtures, torn down on exit).
"""

from collections.abc import Iterator

import boto3
import db_cutover as db
import psycopg
import pytest
import reencrypt_bucket as rb

REGION = "us-east-1"
BUCKET = "phi-it-docs"


def _docker() -> bool:
    try:
        import docker

        docker.from_env().ping()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _docker(), reason="Docker not available")


# ------------------------------------------------------------------ S3 + KMS (LocalStack)


@pytest.fixture(scope="module")
def s3_kms() -> Iterator[tuple]:
    from testcontainers.localstack import LocalStackContainer

    mp = pytest.MonkeyPatch()
    mp.setenv("AWS_ACCESS_KEY_ID", "test")
    mp.setenv("AWS_SECRET_ACCESS_KEY", "test")
    with LocalStackContainer("localstack/localstack:3.8", region_name=REGION).with_services(
        "s3", "kms"
    ) as ls:
        kw = {"endpoint_url": ls.get_url(), "region_name": REGION}
        s3, kms = boto3.client("s3", **kw), boto3.client("kms", **kw)
        s3.create_bucket(Bucket=BUCKET)
        s3.put_bucket_versioning(Bucket=BUCKET, VersioningConfiguration={"Status": "Enabled"})
        old = kms.create_key()["KeyMetadata"]["KeyId"]
        new = kms.create_key()["KeyMetadata"]["KeyId"]
        for i in range(3):
            s3.put_object(
                Bucket=BUCKET,
                Key=f"docs/{i}.pdf",
                Body=b"synthetic: Nguyen Van Test",
                ContentType="application/pdf",
                ServerSideEncryption="aws:kms",
                SSEKMSKeyId=old,
            )
        yield s3, old, new
    mp.undo()


def _enc(s3, key: str) -> str:
    return rb._key_id(s3.head_object(Bucket=BUCKET, Key=key)["SSEKMSKeyId"])


def test_s3_dry_run_then_apply_then_noop(s3_kms):
    s3, old, new = s3_kms
    dry = rb.reencrypt(s3, BUCKET, new)
    assert dry.to_copy == 3 and dry.copied == 0
    assert {_enc(s3, f"docs/{i}.pdf") for i in range(3)} == {old}  # dry run wrote nothing

    applied = rb.reencrypt(s3, BUCKET, new, apply=True)
    assert applied.copied == 3 and not applied.failed
    assert {_enc(s3, f"docs/{i}.pdf") for i in range(3)} == {new}
    assert s3.get_object(Bucket=BUCKET, Key="docs/0.pdf")["ContentType"] == "application/pdf"

    again = rb.reencrypt(s3, BUCKET, new, apply=True)
    assert (again.skipped, again.copied) == (3, 0)


# ------------------------------------------------------------------ PostgreSQL


@pytest.fixture(scope="module")
def pg() -> Iterator[tuple[str, str, str]]:
    """(admin DSN of the source DB `app`, DSN of the target DB `phi_rds`, admin DSN of server)."""
    from testcontainers.postgres import PostgresContainer

    with PostgresContainer("pgvector/pgvector:pg16", driver=None) as c:
        base = c.get_connection_url()  # postgresql://test:test@host:port/test
        root = base.rsplit("/", 1)[0]
        with psycopg.connect(base, autocommit=True) as admin:
            admin.execute("CREATE ROLE medilens_phi NOLOGIN")
            admin.execute("CREATE DATABASE app")
            admin.execute("CREATE DATABASE phi_rds")
        yield f"{root}/app", f"{root}/phi_rds", base


_DDL = """
CREATE SCHEMA phi;
CREATE TABLE phi.subjects (id int PRIMARY KEY, full_name text NOT NULL);
CREATE TABLE phi.profile_keys (id int PRIMARY KEY, subject_id int NOT NULL
  REFERENCES phi.subjects(id), wrapped_key bytea NOT NULL);
"""


@pytest.fixture
def conns(pg) -> Iterator[tuple[psycopg.Connection, psycopg.Connection]]:
    src_dsn, dst_dsn, _ = pg
    with psycopg.connect(src_dsn) as src, psycopg.connect(dst_dsn) as dst:
        for c in (src, dst):
            c.execute("DROP SCHEMA IF EXISTS phi CASCADE")
            c.execute(_DDL)
        src.execute("GRANT USAGE ON SCHEMA phi TO medilens_phi")
        src.execute("GRANT SELECT ON ALL TABLES IN SCHEMA phi TO medilens_phi")
        src.execute("INSERT INTO phi.subjects VALUES (1, 'Nguyen Van Test'), (2, 'Tran Thi Test')")
        src.execute("INSERT INTO phi.profile_keys VALUES (1, 1, '\\x01'), (2, 2, '\\x02')")
        src.commit()
        dst.commit()
        yield src, dst


def _grants(src: psycopg.Connection) -> int:
    row = src.execute(
        "SELECT count(*) FROM information_schema.role_table_grants "
        "WHERE grantee = 'medilens_phi' AND table_schema = 'phi'"
    ).fetchone()
    return int(row[0])


def test_copy_dry_run_writes_nothing_and_apply_copies_in_fk_order(conns):
    src, dst = conns
    assert db.copy_tables(src, dst, "phi", apply=False) == 2
    assert db.count(dst, "phi", "subjects") == 0
    assert db.tables(src, "phi") == ["subjects", "profile_keys"]  # parent first

    assert db.copy_tables(src, dst, "phi", apply=True) == 2
    assert db.mismatches(db.compare(src, dst, "phi")) == []
    assert dst.execute("SELECT full_name FROM phi.subjects WHERE id = 1").fetchone() == (
        "Nguyen Van Test",
    )
    with pytest.raises(RuntimeError, match="not empty"):  # second run refuses, never duplicates
        db.copy_tables(src, dst, "phi", apply=True)


def test_row_count_mismatch_blocks_grant_revoke(conns):
    src, dst = conns
    db.copy_tables(src, dst, "phi", apply=True)
    dst.execute("DELETE FROM phi.profile_keys WHERE id = 2")
    dst.commit()
    assert db.mismatches(db.compare(src, dst, "phi")) == ["profile_keys"]
    before = _grants(src)
    assert before > 0
    assert db.revoke(src, dst, "phi", "medilens_phi", apply=True, drop_schema=True) == 1
    assert _grants(src) == before
    assert src.execute("SELECT count(*) FROM phi.subjects").fetchone() == (2,)  # schema kept


def test_revoke_is_dry_run_by_default_then_applies_when_counts_match(conns):
    src, dst = conns
    db.copy_tables(src, dst, "phi", apply=True)
    before = _grants(src)
    assert db.revoke(src, dst, "phi", "medilens_phi", apply=False, drop_schema=False) == 0
    assert _grants(src) == before
    assert db.revoke(src, dst, "phi", "medilens_phi", apply=True, drop_schema=False) == 0
    assert _grants(src) == 0


def test_cli_requires_dsns_from_env_and_distinct(monkeypatch, pg):
    monkeypatch.delenv("PHI_SOURCE_DSN", raising=False)
    monkeypatch.delenv("PHI_TARGET_DSN", raising=False)
    assert db.main(["verify"]) == 2
    monkeypatch.setenv("PHI_SOURCE_DSN", pg[0])
    monkeypatch.setenv("PHI_TARGET_DSN", pg[0])
    assert db.main(["verify"]) == 2


def test_cli_verify_exit_codes(conns, pg, monkeypatch):
    src, dst = conns
    monkeypatch.setenv("PHI_SOURCE_DSN", pg[0])
    monkeypatch.setenv("PHI_TARGET_DSN", pg[1])
    assert db.main(["verify"]) == 1  # target empty
    db.copy_tables(src, dst, "phi", apply=True)
    assert db.main(["verify"]) == 0
