"""R7-F2 / SEC-AR-05: unique audit seq, Object Lock head anchor, BYPASSRLS guard.

Docker (Testcontainers) for the DB; S3 via an in-memory fake and botocore Stubber, no real AWS.
Synthetic data only.
"""

import io
import json
from collections.abc import Iterator
from datetime import date

import boto3
import pytest
from botocore.stub import ANY, Stubber
from medilens.core.db import make_engine
from medilens.modules.audit.domain.anchor import Anchor
from medilens.modules.audit.infra.anchor_s3 import S3AnchorStore
from medilens.modules.audit.infra.integrity import main, verify_chain
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from tests.db.conftest import alembic_cfg, migrated_url, pg_url  # noqa: F401

DAY1, DAY2 = date(1900, 1, 1), date(1900, 1, 2)


class FakeAnchorStore:
    def __init__(self) -> None:
        self.anchors: dict[date, Anchor] = {}

    def latest(self) -> Anchor | None:
        return self.anchors[max(self.anchors)] if self.anchors else None

    def put_if_absent(self, anchor: Anchor) -> bool:
        if anchor.day in self.anchors:
            return False
        self.anchors[anchor.day] = anchor
        return True


@pytest.fixture
def engine(
    migrated_url: str,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[Engine]:
    monkeypatch.setenv("DATABASE_URL", migrated_url)
    monkeypatch.delenv("ENV", raising=False)
    e = make_engine(migrated_url)
    yield e
    e.dispose()


def _write(engine: Engine, n: int) -> None:
    for _ in range(n):
        with engine.begin() as c:
            c.execute(text("SET LOCAL ROLE app_rw"))
            c.execute(text("INSERT INTO audit.audit_events (action) VALUES ('document.read')"))


def _sql(engine: Engine, sql: str) -> None:
    with engine.begin() as c:
        c.execute(text(sql))


def test_duplicate_seq_insert_fails(engine: Engine) -> None:
    # REPEATABLE READ: the trigger reads a stale head and would fork the chain at the same seq.
    _write(engine, 1)
    with engine.connect() as c:
        c.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        c.execute(text("SELECT 1 FROM audit.audit_events LIMIT 1"))  # takes the snapshot
        _write(engine, 1)  # seq 2 committed after the snapshot
        with pytest.raises(DBAPIError, match="audit_seq|serializ"):
            c.execute(text("INSERT INTO audit.audit_events (action) VALUES ('stale')"))
        c.rollback()
    with engine.connect() as c:
        assert verify_chain(c) is None


def test_anchor_written_once_per_day(engine: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    store = FakeAnchorStore()
    assert main(store, DAY1) == 0  # empty chain: nothing to anchor
    assert store.anchors == {}
    _write(engine, 3)
    assert main(store, DAY1) == 0
    first = store.anchors[DAY1]
    assert first.seq == 3 and len(first.head_hash) == 64
    _write(engine, 2)
    assert main(store, DAY1) == 0  # same day: kept, not overwritten
    assert store.anchors == {DAY1: first}
    assert main(store, DAY2) == 0
    assert store.anchors[DAY2].seq == 5
    assert "anchor=" in capsys.readouterr().out


def test_rechained_tail_is_flagged_by_the_anchor(
    engine: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    store = FakeAnchorStore()
    _write(engine, 3)
    assert main(store, DAY1) == 0
    # A privileged attacker rewrites row 2 and re-hashes every row after it: chain is valid again.
    _sql(
        engine,
        """DO $$ DECLARE r record; h text; BEGIN
          FOR r IN SELECT id, at, seq FROM audit.audit_events WHERE seq >= 2 ORDER BY seq LOOP
            SELECT hash INTO h FROM audit.audit_events WHERE seq = r.seq - 1;
            UPDATE audit.audit_events SET action = 'tampered', prev_hash = h,
              hash = audit.event_hash(h, seq, id, at, 'tampered', resource_type, resource_id,
                                      ip, user_agent, deleted_at)
            WHERE id = r.id AND at = r.at;
          END LOOP; END $$""",
    )
    with engine.connect() as c:
        assert verify_chain(c) is None
    capsys.readouterr()
    assert main(store, DAY2) == 1
    assert "anchor" in capsys.readouterr().out
    assert DAY2 not in store.anchors  # never anchor a head that failed verification


def test_truncated_tail_is_flagged_by_the_anchor(engine: Engine) -> None:
    store = FakeAnchorStore()
    _write(engine, 3)
    assert main(store, DAY1) == 0
    _sql(engine, "DELETE FROM audit.audit_events WHERE seq = 3")
    assert main(store, DAY2) == 1


def test_job_refuses_bypassrls_login_outside_local(
    engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The Testcontainers login is a superuser.
    monkeypatch.setenv("ENV", "staging")
    monkeypatch.setenv("MEDILENS_AUDIT_ANCHOR_BUCKET", "medilens-test-audit")
    with pytest.raises(RuntimeError, match="BYPASSRLS"):
        main(FakeAnchorStore(), DAY1)


def test_job_requires_anchor_bucket_outside_local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.delenv("MEDILENS_AUDIT_ANCHOR_BUCKET", raising=False)
    with pytest.raises(ValueError, match="MEDILENS_AUDIT_ANCHOR_BUCKET"):
        main()


# ---------- S3 adapter (botocore Stubber, no network) ----------
_BUCKET = "medilens-test-audit"


@pytest.fixture
def s3() -> Iterator[tuple[S3AnchorStore, Stubber]]:
    client = boto3.client(
        "s3", region_name="ap-southeast-1", aws_access_key_id="x", aws_secret_access_key="x"
    )
    with Stubber(client) as stub:
        yield S3AnchorStore(_BUCKET, client), stub
        stub.assert_no_pending_responses()


def test_s3_put_is_conditional(s3: tuple[S3AnchorStore, Stubber]) -> None:
    store, stub = s3
    anchor = Anchor(DAY1, 7, "a" * 64)
    expected = {
        "Bucket": _BUCKET,
        "Key": "audit-anchors/1900-01-01.json",
        "Body": ANY,
        "ContentType": "application/json",
        "IfNoneMatch": "*",
        "ChecksumAlgorithm": "SHA256",
    }
    stub.add_response("put_object", {}, expected)
    stub.add_client_error("put_object", "PreconditionFailed", http_status_code=412)
    assert store.put_if_absent(anchor) is True
    assert store.put_if_absent(anchor) is False


def test_s3_latest_reads_newest_day(s3: tuple[S3AnchorStore, Stubber]) -> None:
    store, stub = s3
    keys = ["audit-anchors/1900-01-01.json", "audit-anchors/1900-01-02.json"]
    stub.add_response(
        "list_objects_v2",
        {"Contents": [{"Key": k} for k in keys], "IsTruncated": False},
        {"Bucket": _BUCKET, "Prefix": "audit-anchors/"},
    )
    body = json.dumps({"date": "1900-01-02", "seq": 9, "head_hash": "b" * 64}).encode()
    stub.add_response("get_object", {"Body": io.BytesIO(body)}, {"Bucket": _BUCKET, "Key": keys[1]})
    assert store.latest() == Anchor(DAY2, 9, "b" * 64)


def test_s3_latest_is_none_without_anchors(s3: tuple[S3AnchorStore, Stubber]) -> None:
    store, stub = s3
    stub.add_response("list_objects_v2", {"IsTruncated": False}, {"Bucket": _BUCKET, "Prefix": ANY})
    assert store.latest() is None
