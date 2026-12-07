"""R13-X01: worker-side races on real PostgreSQL (shares the Testcontainers `pg_url` fixture).

Two workers handling the same document/job; the interleaving is pinned with a Barrier.
"""

import threading
import uuid
from collections.abc import Callable
from typing import Any

from medilens_worker.pipeline.state import DocStatus, InvalidTransition
from medilens_worker.storage.postgres import PgIdempotencyStore, PgStatusRepo
from sqlalchemy import create_engine, text

WAIT = 15


def run_threads(*fns: Callable[[], Any]) -> list[Any]:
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


def test_two_workers_finishing_the_same_step_one_wins(pg_url: str) -> None:
    """Both ask for UPLOADED -> VALIDATED together; the row lock serialises them, so the loser
    sees VALIDATED -> VALIDATED and gets InvalidTransition (an already-done step)."""
    repo = PgStatusRepo(pg_url)
    doc = str(uuid.uuid4())
    barrier = threading.Barrier(2, timeout=WAIT)

    def finish() -> str:
        barrier.wait()
        repo.set(doc, DocStatus.VALIDATED)
        return "ok"

    results = run_threads(finish, finish)
    assert sorted(type(r).__name__ for r in results) == ["InvalidTransition", "str"]
    assert repo.get(doc) == DocStatus.VALIDATED


def test_fail_racing_the_next_step_always_ends_failed(pg_url: str) -> None:
    """One worker fails the job while another advances it. FAILED is terminal and legal from both
    states, so either order ends FAILED; the advance is refused only when FAILED came first."""
    repo = PgStatusRepo(pg_url)
    doc = str(uuid.uuid4())
    repo.set(doc, DocStatus.VALIDATED)
    barrier = threading.Barrier(2, timeout=WAIT)

    def to(status: DocStatus) -> Callable[[], str]:
        def go() -> str:
            barrier.wait()
            repo.set(doc, status)
            return "ok"

        return go

    results = run_threads(to(DocStatus.PREPROCESSED), to(DocStatus.FAILED))
    assert repo.get(doc) == DocStatus.FAILED
    assert results[1] == "ok" and (results[0] == "ok" or isinstance(results[0], InvalidTransition))


def test_expired_lease_is_taken_over_by_exactly_one_worker(pg_url: str) -> None:
    """The lease holder died; four redeliveries arrive together and one takes the lease."""
    idem = PgIdempotencyStore(pg_url, lease_seconds=60)
    key = f"{uuid.uuid4()}:ocr:1"
    assert idem.claim(key)
    eng = create_engine(pg_url)
    with eng.begin() as c:  # age the lease past its timeout
        c.execute(
            text(
                "UPDATE worker.idempotency_keys SET claimed_at = now() - interval '2 hours' "
                "WHERE key = :k"
            ),
            {"k": key},
        )
    eng.dispose()
    barrier = threading.Barrier(4, timeout=WAIT)

    def claim() -> bool:
        barrier.wait()
        return idem.claim(key)

    assert run_threads(*[claim] * 4).count(True) == 1


def test_mark_racing_a_claim_never_reopens_a_done_key(pg_url: str) -> None:
    """A worker marks the key done while a redelivery tries to claim it: afterwards it is done and
    no claim succeeds, whichever won the race."""
    idem = PgIdempotencyStore(pg_url, lease_seconds=0)  # lease 0: an unfinished key is claimable
    key = f"{uuid.uuid4()}:ocr:1"
    assert idem.claim(key)
    barrier = threading.Barrier(2, timeout=WAIT)

    def mark() -> None:
        barrier.wait()
        idem.mark(key)

    def claim() -> bool:
        barrier.wait()
        return idem.claim(key)

    results = run_threads(mark, claim)
    assert not isinstance(results[0], BaseException) and not isinstance(results[1], BaseException)
    assert idem.seen(key)
    assert not idem.claim(key)
