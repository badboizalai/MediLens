"""T114 / SEC-AR-05: hash-chained audit log + integrity job. Needs Docker (Testcontainers).

Synthetic data only.
"""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from medilens.core.db import make_engine
from medilens.modules.audit.infra.integrity import GENESIS, Break, main, verify_chain
from sqlalchemy import Engine, text

from tests.db.conftest import alembic_cfg, migrated_url, pg_url  # noqa: F401


@pytest.fixture
def engine(migrated_url: str) -> Iterator[Engine]:  # noqa: F811
    e = make_engine(migrated_url)
    yield e
    e.dispose()


def _write(engine: Engine, n: int) -> None:
    """Insert like the app does: as app_rw, one event per transaction."""
    for _ in range(n):
        with engine.begin() as c:
            c.execute(text("SET LOCAL ROLE app_rw"))
            c.execute(
                text(
                    "INSERT INTO audit.audit_events (actor_id, action, resource_type, resource_id) "
                    "VALUES (:a, 'document.read', 'document', :r)"
                ),
                {"a": uuid4(), "r": uuid4()},
            )


def _sql(engine: Engine, sql: str) -> None:
    with engine.begin() as c:
        c.execute(text(sql))


def _verify(engine: Engine) -> Break | None:
    with engine.connect() as c:
        return verify_chain(c)


def test_clean_chain_verifies_and_links(engine: Engine) -> None:
    _write(engine, 5)
    assert _verify(engine) is None
    with engine.connect() as c:
        rows = list(
            c.execute(text("SELECT seq, prev_hash, hash FROM audit.audit_events ORDER BY seq"))
        )
    assert [r.seq for r in rows] == [1, 2, 3, 4, 5]
    assert rows[0].prev_hash == GENESIS
    assert all(b.prev_hash == a.hash for a, b in zip(rows, rows[1:], strict=False))
    assert all(len(r.hash) == 64 for r in rows)


def test_multi_row_insert_chains(engine: Engine) -> None:
    _write(engine, 1)
    _sql(engine, "INSERT INTO audit.audit_events (action) VALUES ('a'), ('b'), ('c')")
    assert _verify(engine) is None


def test_edited_row_is_detected(engine: Engine) -> None:
    _write(engine, 5)
    _sql(engine, "UPDATE audit.audit_events SET action = 'tampered' WHERE seq = 3")
    assert _verify(engine) == Break(3, "hash_mismatch")


def test_edit_with_recomputed_row_hash_breaks_the_next_link(engine: Engine) -> None:
    _write(engine, 5)
    _sql(
        engine,
        "UPDATE audit.audit_events SET action = 'tampered', hash = audit.event_hash("
        "prev_hash, seq, id, at, 'tampered', resource_type, resource_id, ip, user_agent, "
        "deleted_at) WHERE seq = 3",
    )
    assert _verify(engine) == Break(4, "prev_hash_mismatch")


def test_deleted_row_is_detected(engine: Engine) -> None:
    _write(engine, 5)
    _sql(engine, "DELETE FROM audit.audit_events WHERE seq = 2")
    assert _verify(engine) == Break(3, "prev_hash_mismatch")


def test_app_role_cannot_tamper(engine: Engine) -> None:
    _write(engine, 1)
    for sql in ("UPDATE audit.audit_events SET action = 'x'", "DELETE FROM audit.audit_events"):
        with pytest.raises(Exception, match="permission denied"), engine.begin() as c:
            c.execute(text("SET LOCAL ROLE app_rw"))
            c.execute(text(sql))


def test_concurrent_writers_do_not_fork_the_chain(engine: Engine) -> None:
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _: _write(engine, 5), range(8)))
    assert _verify(engine) is None
    with engine.connect() as c:
        seqs = [r[0] for r in c.execute(text("SELECT seq FROM audit.audit_events ORDER BY seq"))]
    assert seqs == list(range(1, 41))


def test_dsr_pseudonymisation_keeps_chain_valid(engine: Engine) -> None:
    # identity.erase_user (0010) rewrites actor_id; actor_id is deliberately outside the hash.
    _write(engine, 3)
    _sql(engine, "UPDATE audit.audit_events SET actor_id = md5('salt' || actor_id::text)::uuid")
    assert _verify(engine) is None


def test_job_exit_codes(
    engine: Engine,
    migrated_url: str,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DATABASE_URL", migrated_url)
    _write(engine, 2)
    assert main() == 0
    assert "audit chain OK" in capsys.readouterr().out
    _sql(engine, "UPDATE audit.audit_events SET resource_type = 'x' WHERE seq = 1")
    assert main() == 1
    out = capsys.readouterr().out
    assert "BROKEN" in out and "seq=1" in out


def test_backfill_chains_existing_rows(alembic_cfg: Config, migrated_url: str) -> None:  # noqa: F811
    command.downgrade(alembic_cfg, "0010")
    e = make_engine(migrated_url)
    try:
        _sql(e, "INSERT INTO audit.audit_events (action) VALUES ('a'), ('b'), ('c')")
        command.upgrade(alembic_cfg, "head")
        assert _verify(e) is None
        _write(e, 1)
        assert _verify(e) is None
    finally:
        e.dispose()
