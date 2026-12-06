"""R13-X01: forced-interleaving checks on real PostgreSQL (Testcontainers; skips without Docker).

Each test pins one interleaving with an Event/Barrier, so the outcome is deterministic. Synthetic
data only. Findings: docs/qa/concurrency-2026-12.md.
"""

import json
import threading
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

import pytest
from medilens.core.db import make_engine, make_session_factory
from medilens.modules.document.application.service import StatusService, UploadService
from medilens.modules.document.infra.sql_repository import (
    SqlDocumentRepository,
    SqlProfileOwnership,
)
from medilens.modules.extraction.infra.ingest import ingest
from medilens.modules.identity.application.dsr_service import DsrService
from medilens.modules.identity.infra.dsr_repository import SqlDsrRepository
from medilens.modules.sharing.infra.sql_repository import SqlShareRepository
from medilens.shared.outbox import SqlOutbox
from medilens.shared.outbox_relay import relay_once
from sqlalchemy import Engine, text
from sqlalchemy import event as sa_event
from sqlalchemy.orm import Session, sessionmaker

from tests.db.conftest import (  # noqa: F401  (Testcontainers fixtures)
    alembic_cfg,
    migrated_url,
    pg_url,
)

WAIT = 15  # seconds; only a hung test ever reaches it


@pytest.fixture
def engine(migrated_url: str) -> Iterator[Engine]:  # noqa: F811
    eng = make_engine(migrated_url)
    yield eng
    eng.dispose()


@pytest.fixture
def consumer(migrated_url: str) -> Iterator[sessionmaker[Session]]:  # noqa: F811
    """Sessions as the api-events consumer role, like the production consumer."""
    eng = make_engine(migrated_url)

    @sa_event.listens_for(eng, "begin")
    def _as_consumer(conn):  # type: ignore[no-untyped-def]
        conn.exec_driver_sql("SET LOCAL ROLE api_events_consumer")

    yield make_session_factory(eng)
    eng.dispose()


def run_threads(*fns: Callable[[], Any]) -> list[Any]:
    """Run each fn in its own thread; return results (or the raised exception) in order."""
    out: list[Any] = [None] * len(fns)

    def wrap(i: int, fn: Callable[[], Any]) -> None:
        try:
            out[i] = fn()
        except BaseException as e:  # noqa: BLE001  the test asserts on it
            out[i] = e

    ts = [threading.Thread(target=wrap, args=(i, f)) for i, f in enumerate(fns)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(WAIT * 2)
        assert not t.is_alive(), "thread hung"
    return out


def seed_doc(engine: Engine, status: str = "uploaded") -> tuple[UUID, UUID]:
    """(profile_id, document_id) for a fresh synthetic user."""
    with engine.begin() as c:
        uid = c.execute(
            text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"),
            {"s": str(uuid4())},
        ).scalar_one()
        pid = c.execute(
            text("INSERT INTO identity.patient_profiles (owner_user_id) VALUES (:u) RETURNING id"),
            {"u": uid},
        ).scalar_one()
        doc = c.execute(
            text(
                "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status) "
                "VALUES (:p, 'k', '', 'image/png', :s) RETURNING id"
            ),
            {"p": pid, "s": status},
        ).scalar_one()
    return pid, doc


def scalar(engine: Engine, sql: str, **p: Any) -> Any:
    with engine.connect() as c:
        return c.execute(text(sql), p).scalar_one()


# --- transactional outbox relay -------------------------------------------------------------


def add_outbox(engine: Engine, n: int) -> None:
    with engine.begin() as c:
        for _ in range(n):
            payload = {"document_id": str(uuid4()), "storage_key": "q/k", "mime": "image/png"}
            c.execute(
                text(
                    "INSERT INTO clinical.outbox (event_type, payload) "
                    "VALUES (:t, CAST(:p AS jsonb))"
                ),
                {"t": "DocumentUploaded", "p": json.dumps(payload)},
            )


def unpublished(engine: Engine) -> int:
    return scalar(engine, "SELECT count(*) FROM clinical.outbox WHERE published_at IS NULL")


def test_two_relays_never_double_publish(engine: Engine) -> None:
    """Relay A holds its batch (rows locked, publish blocked); relay B starts meanwhile."""
    add_outbox(engine, 5)
    a_publishing, release_a = threading.Event(), threading.Event()
    sent_a: list[str] = []
    sent_b: list[str] = []

    def publish_a(body: str) -> None:
        sent_a.append(body)
        a_publishing.set()
        assert release_a.wait(WAIT)

    def relay_b() -> int:
        assert a_publishing.wait(WAIT)  # A has locked all 5 rows
        n = relay_once(engine, sent_b.append)
        release_a.set()
        return n

    a, b = run_threads(lambda: relay_once(engine, publish_a), relay_b)
    assert (a, b) == (5, 0) and len(sent_a) == 5 and sent_b == []
    assert unpublished(engine) == 0


def test_two_relays_split_a_backlog_without_overlap(engine: Engine) -> None:
    """A locks the first 3 rows; B (batch 3) must take the next 3, not the same ones."""
    add_outbox(engine, 6)
    a_publishing, release_a = threading.Event(), threading.Event()
    sent_a: list[str] = []
    sent_b: list[str] = []

    def publish_a(body: str) -> None:
        sent_a.append(body)
        a_publishing.set()
        assert release_a.wait(WAIT)

    def relay_b() -> int:
        assert a_publishing.wait(WAIT)
        n = relay_once(engine, sent_b.append, batch=3)
        release_a.set()
        return n

    a, b = run_threads(lambda: relay_once(engine, publish_a, batch=3), relay_b)
    assert (a, b) == (3, 3)
    assert not set(sent_a) & set(sent_b) and len(set(sent_a + sent_b)) == 6
    assert unpublished(engine) == 0


def test_failed_relay_releases_rows_for_the_next_one(engine: Engine) -> None:
    """A publish error in A rolls back; B then publishes the row exactly once (at-least-once)."""
    add_outbox(engine, 1)

    def boom(_b: str) -> None:
        raise RuntimeError("sqs down")

    (a,) = run_threads(lambda: relay_once(engine, boom))
    assert isinstance(a, RuntimeError)
    sent: list[str] = []
    assert relay_once(engine, sent.append) == 1 and len(sent) == 1


# --- worker status events applied by the api consumer (state machine in SQL) ------------------


def test_status_apply_blocks_on_row_lock_then_ignores_duplicate(
    engine: Engine, consumer: sessionmaker[Session]
) -> None:
    """Delivery 1 holds the document row (uncommitted); delivery 2 of the same event waits."""
    _, doc = seed_doc(engine)
    one_applied, release_one, two_started = (threading.Event() for _ in range(3))

    def first() -> str:
        with consumer.begin() as s:
            r = StatusService(SqlDocumentRepository(s)).apply(doc, "validated")
            one_applied.set()
            assert release_one.wait(WAIT)
            return r

    def second() -> str:
        assert one_applied.wait(WAIT)
        with consumer.begin() as s:
            two_started.set()
            return StatusService(SqlDocumentRepository(s)).apply(doc, "validated")

    def releaser() -> None:
        assert two_started.wait(WAIT)
        release_one.set()

    a, b, _ = run_threads(first, second, releaser)
    assert (a, b) == ("applied", "ignored")
    assert scalar(engine, "SELECT status FROM clinical.documents WHERE id = :i", i=doc) == (
        "validated"
    )


@pytest.mark.parametrize("order", [("validated", "extracted"), ("extracted", "validated")])
def test_status_events_in_any_order_never_regress(
    engine: Engine, consumer: sessionmaker[Session], order: tuple[str, str]
) -> None:
    """Two workers' events for one document, both orders: the later pipeline stage always wins."""
    _, doc = seed_doc(engine)
    barrier = threading.Barrier(2, timeout=WAIT)

    def apply(status: str) -> Callable[[], str]:
        def go() -> str:
            barrier.wait()
            with consumer.begin() as s:
                return StatusService(SqlDocumentRepository(s)).apply(doc, status)

        return go

    results = run_threads(*(apply(s) for s in order))
    assert all(r in ("applied", "ignored") for r in results)
    assert scalar(engine, "SELECT status FROM clinical.documents WHERE id = :i", i=doc) == (
        "extracted"
    )


def test_ingest_same_run_twice_is_ingested_once(
    engine: Engine, consumer: sessionmaker[Session]
) -> None:
    """Redelivery racing the first delivery: the second waits on ON CONFLICT, then 'duplicate'."""
    _, doc = seed_doc(engine)
    run = uuid4()
    msg = {
        "documentId": str(doc),
        "runId": str(run),
        "model": "synthetic",
        "promptVersion": "v0",
        "confidence": 0.9,
        "costUsd": 0,
        "result": {},
    }
    fields = [{"field_path": "a", "value": "1", "confidence": 0.9, "source_page": 1}]
    first_in, release_first, second_started = (threading.Event() for _ in range(3))

    def first() -> str:
        with consumer.begin() as s:
            r = ingest(s, msg, fields)
            first_in.set()
            assert release_first.wait(WAIT)
            return r

    def second() -> str:
        assert first_in.wait(WAIT)
        with consumer.begin() as s:
            second_started.set()
            return ingest(s, msg, fields)

    def releaser() -> None:
        assert second_started.wait(WAIT)
        release_first.set()

    a, b, _ = run_threads(first, second, releaser)
    assert (a, b) == ("ingested", "duplicate")
    assert scalar(engine, "SELECT count(*) FROM clinical.extraction_runs WHERE id = :r", r=run) == 1
    assert (
        scalar(engine, "SELECT count(*) FROM clinical.extraction_fields WHERE run_id = :r", r=run)
        == 1
    )


# --- upload complete (different documents, same content) ---------------------------------------

PNG = b"\x89PNG\r\n\x1a\n" + b"synthetic-bytes"


class _Gate:
    def granted(self, _subject: str, _consent_type: str) -> bool:
        return True


class _Store:
    """Object storage stub; every sha256() call waits for the other request (forced overlap)."""

    def __init__(self, barrier: threading.Barrier) -> None:
        self._barrier = barrier

    def size(self, _key: str) -> int:
        return len(PNG)

    def read_head(self, _key: str, n: int) -> bytes:
        return PNG[:n]

    def sha256(self, _key: str) -> str:
        self._barrier.wait()
        return "a" * 64

    def delete(self, _key: str) -> None:
        pass


def test_concurrent_complete_of_same_content_keeps_one_document(engine: Engine) -> None:
    """Two pending documents, same bytes, both pass the duplicate pre-check, then race to commit:
    the unique index lets one win; the loser is rejected and publishes no event."""
    sub = str(uuid4())
    with engine.begin() as c:
        uid = c.execute(
            text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"), {"s": sub}
        ).scalar_one()
        pid = c.execute(
            text("INSERT INTO identity.patient_profiles (owner_user_id) VALUES (:u) RETURNING id"),
            {"u": uid},
        ).scalar_one()
        docs = [
            c.execute(
                text(
                    "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status)"
                    " VALUES (:p, :k, '', 'image/png', 'uploaded-pending') RETURNING id"
                ),
                {"p": pid, "k": f"quarantine/{pid}/{uuid4()}"},
            ).scalar_one()
            for _ in range(2)
        ]
    barrier = threading.Barrier(2, timeout=WAIT)
    factory = make_session_factory(engine)

    def complete(doc: UUID) -> Callable[[], str]:
        def go() -> str:
            with factory() as s:  # commits like the router: a rejection is kept
                svc = UploadService(
                    _Store(barrier),  # type: ignore[arg-type]
                    SqlDocumentRepository(s),
                    SqlProfileOwnership(s),
                    SqlOutbox(s),
                    _Gate(),
                )
                try:
                    return svc.complete(sub, doc).status
                finally:
                    s.commit()

        return go

    results = run_threads(*(complete(d) for d in docs))
    assert sorted(type(r).__name__ if not isinstance(r, str) else r for r in results) == [
        "DuplicateDocument",
        "uploaded",
    ]
    with engine.connect() as c:
        statuses = sorted(c.execute(text("SELECT status FROM clinical.documents")).scalars())
    assert statuses == ["rejected", "uploaded"]
    assert scalar(engine, "SELECT count(*) FROM clinical.outbox") == 1


# --- pending-upload cap (F5) -------------------------------------------------------------------


class _Presign:
    def presign_put(self, _key: str, _mime: str, _size: int, _ttl: int) -> Any:
        return object()


def test_concurrent_presigns_at_cap_minus_one_admit_exactly_one(engine: Engine) -> None:
    """Profile holds cap-1 pending uploads; two presigns race: one gets the last slot, the other
    gets TooManyPendingUploads (check-then-insert used to admit both)."""
    from medilens.modules.document.domain.models import (
        MAX_PENDING_UPLOADS,
        TooManyPendingUploads,
    )

    sub = str(uuid4())
    with engine.begin() as c:
        uid = c.execute(
            text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"), {"s": sub}
        ).scalar_one()
        pid = c.execute(
            text("INSERT INTO identity.patient_profiles (owner_user_id) VALUES (:u) RETURNING id"),
            {"u": uid},
        ).scalar_one()
        for _ in range(MAX_PENDING_UPLOADS - 1):
            c.execute(
                text(
                    "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status)"
                    " VALUES (:p, :k, '', 'image/png', 'uploaded-pending')"
                ),
                {"p": pid, "k": f"quarantine/{pid}/{uuid4()}"},
            )
    factory = make_session_factory(engine)
    barrier = threading.Barrier(2, timeout=WAIT)

    def presign() -> str:
        with factory() as s:
            repo = SqlDocumentRepository(s)
            real = repo.count_pending

            def synced() -> int:
                n = real()  # with the lock the loser blocks inside real(), so it never pairs up
                try:
                    barrier.wait(timeout=1)  # without the lock both arrive with the same count
                except threading.BrokenBarrierError:
                    pass
                return n

            repo.count_pending = synced  # type: ignore[method-assign]
            svc = UploadService(
                _Presign(),  # type: ignore[arg-type]
                repo,
                SqlProfileOwnership(s),
                SqlOutbox(s),
                _Gate(),
            )
            try:
                svc.request_upload(sub, pid, "image/png", 10)
                s.commit()
                return "ok"
            except TooManyPendingUploads:
                s.rollback()
                return "capped"

    assert sorted(run_threads(presign, presign)) == ["capped", "ok"]
    assert scalar(engine, "SELECT count(*) FROM clinical.documents") == MAX_PENDING_UPLOADS


# --- account erasure --------------------------------------------------------------------------


def test_concurrent_erase_of_one_account_completes_and_leaves_nothing(engine: Engine) -> None:
    """Both requests try to read the profile list before either deletes. Erase is serialised per
    subject, so the second waits, then returns the first's receipt: one receipt, same id (F4)."""
    sub = str(uuid4())
    with engine.begin() as c:
        uid = c.execute(
            text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"), {"s": sub}
        ).scalar_one()
        c.execute(
            text("INSERT INTO identity.patient_profiles (owner_user_id) VALUES (:u)"), {"u": uid}
        )
    factory = make_session_factory(engine)
    barrier = threading.Barrier(2, timeout=2)  # only ever met if erase is NOT serialised

    class Shredder:
        def shred(self, _profile_id: UUID) -> None:
            pass

    def erase() -> UUID:
        with factory() as s:
            repo = SqlDsrRepository(s)
            real_profiles = repo.profiles

            def profiles(user_id: UUID) -> list[dict[str, Any]]:
                rows = real_profiles(user_id)
                try:
                    barrier.wait()  # both have read the profile list (unserialised erase)
                except threading.BrokenBarrierError:
                    pass
                return rows

            repo.profiles = profiles  # type: ignore[method-assign]
            return DsrService(repo, [], Shredder()).erase(sub)

    results = run_threads(erase, erase)
    assert all(isinstance(r, UUID) for r in results), results
    assert results[0] == results[1]
    assert scalar(engine, "SELECT count(*) FROM audit.erasure_receipts") == 1
    assert scalar(engine, "SELECT count(*) FROM identity.users WHERE id = :u", u=uid) == 0
    assert scalar(engine, "SELECT count(*) FROM identity.patient_profiles") == 0


# --- sharing --------------------------------------------------------------------------------


def test_concurrent_revoke_is_idempotent_and_keeps_one_timestamp(engine: Engine) -> None:
    pid, _ = seed_doc(engine)
    with engine.begin() as c:
        grantee = c.execute(
            text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"),
            {"s": str(uuid4())},
        ).scalar_one()
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    factory = make_session_factory(engine)
    with factory.begin() as s:
        grant = SqlShareRepository(s).insert(pid, grantee, "read", now + timedelta(days=1))
    barrier = threading.Barrier(2, timeout=WAIT)

    def revoke(at: datetime) -> Callable[[], bool]:
        def go() -> bool:
            with factory.begin() as s:
                repo = SqlShareRepository(s)
                assert repo.share_profile(grant.id) == pid  # both saw an unrevoked grant
                barrier.wait()
                return repo.revoke(grant.id, at)

        return go

    t1, t2 = now + timedelta(hours=1), now + timedelta(hours=2)
    assert run_threads(revoke(t1), revoke(t2)) == [True, True]
    sql = "SELECT revoked_at FROM clinical.share_grants WHERE id = :i"
    assert scalar(engine, sql, i=grant.id) in (t1, t2)  # one write won; the other was a no-op


# --- consent --------------------------------------------------------------------------------


def test_concurrent_consent_grant_keeps_one_active_row(engine: Engine) -> None:
    with engine.begin() as c:
        user = c.execute(
            text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"),
            {"s": str(uuid4())},
        ).scalar_one()
    factory = make_session_factory(engine)
    barrier = threading.Barrier(2, timeout=WAIT)

    def grant() -> dict[str, Any]:
        with factory.begin() as s:
            seen: list[int] = []

            # hold both transactions at their first consents statement so neither commits before
            # the other has looked: with check-then-insert both see "no row" and both insert
            @sa_event.listens_for(s.connection(), "before_cursor_execute")
            def _sync(conn, cur, stmt, params, ctx, many):  # type: ignore[no-untyped-def]
                if "identity.consents" in stmt and not seen:
                    seen.append(1)
                    barrier.wait()

            return SqlDsrRepository(s).grant(user, "data_donation", "v1")

    r1, r2 = run_threads(grant, grant)
    assert isinstance(r1, dict) and isinstance(r2, dict), (r1, r2)
    assert r1["id"] == r2["id"]
    sql = "SELECT count(*) FROM identity.consents WHERE user_id = :u AND withdrawn_at IS NULL"
    assert scalar(engine, sql, u=user) == 1
