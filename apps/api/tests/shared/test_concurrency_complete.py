"""R13-DX11: two simultaneous `complete` calls on one document publish one event (real Postgres)."""

import threading
from collections.abc import Callable, Iterator
from typing import Any
from uuid import uuid4

import pytest
from medilens.core.db import make_engine, make_session_factory
from medilens.modules.document.application.service import UploadService
from medilens.modules.document.infra.sql_repository import (
    SqlDocumentRepository,
    SqlProfileOwnership,
)
from medilens.shared.outbox import SqlOutbox
from sqlalchemy import Engine, text

from tests.db.conftest import (  # noqa: F401  (Testcontainers fixtures)
    alembic_cfg,
    migrated_url,
    pg_url,
)

WAIT = 15
PNG = b"\x89PNG\r\n\x1a\n" + b"synthetic-bytes"
ZIP = b"PK\x03\x04" + b"synthetic-bytes"


class Gate:
    def granted(self, _subject: str, _consent_type: str) -> bool:
        return True


class Store:
    """Both requests wait inside the storage call, after each read `uploaded-pending`."""

    def __init__(self, barrier: threading.Barrier, head: bytes) -> None:
        self._barrier, self._head = barrier, head

    def size(self, _key: str) -> int:
        return len(self._head)

    def read_head(self, _key: str, n: int) -> bytes:
        return self._head[:n]

    def sha256(self, _key: str) -> str:
        self._barrier.wait()
        return "a" * 64

    def complete_multipart(self, _key: str) -> bool:
        self._barrier.wait()
        return True

    def delete(self, _key: str) -> None:
        pass


@pytest.fixture
def engine(migrated_url: str) -> Iterator[Engine]:  # noqa: F811
    eng = make_engine(migrated_url)
    yield eng
    eng.dispose()


def run_twice(fn: Callable[[], Any]) -> list[Any]:
    out: list[Any] = [None, None]

    def wrap(i: int) -> None:
        try:
            out[i] = fn()
        except BaseException as e:  # noqa: BLE001  the test asserts on it
            out[i] = e

    ts = [threading.Thread(target=wrap, args=(i,)) for i in (0, 1)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(WAIT * 2)
        assert not t.is_alive(), "thread hung"
    return out


@pytest.mark.parametrize(
    ("mime", "head", "event"),
    [
        ("image/png", PNG, "DocumentUploaded"),
        ("application/zip", ZIP, "CtUploaded"),
    ],
)
def test_simultaneous_complete_publishes_one_event(
    engine: Engine, mime: str, head: bytes, event: str
) -> None:
    sub = str(uuid4())
    with engine.begin() as c:
        uid = c.execute(
            text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"), {"s": sub}
        ).scalar_one()
        pid = c.execute(
            text("INSERT INTO identity.patient_profiles (owner_user_id) VALUES (:u) RETURNING id"),
            {"u": uid},
        ).scalar_one()
        doc = c.execute(
            text(
                "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status) "
                "VALUES (:p, :k, '', :m, 'uploaded-pending') RETURNING id"
            ),
            {"p": pid, "k": f"quarantine/{pid}/{uuid4()}", "m": mime},
        ).scalar_one()
    barrier = threading.Barrier(2, timeout=WAIT)
    factory = make_session_factory(engine)

    def complete() -> str:
        with factory() as s:
            svc = UploadService(
                Store(barrier, head),  # type: ignore[arg-type]
                SqlDocumentRepository(s),
                SqlProfileOwnership(s),
                SqlOutbox(s),
                Gate(),
            )
            done = (
                svc.complete(sub, doc) if mime != "application/zip" else svc.complete_ct(sub, doc)
            )
            s.commit()
            return done.status

    assert run_twice(complete) == ["uploaded", "uploaded"]  # a retry still succeeds
    with engine.connect() as c:
        events = c.execute(text("SELECT event_type FROM clinical.outbox")).scalars().all()
    assert events == [event]  # one worker job, not two
