"""R13-DX12: two simultaneous confirms of one run project its findings once (real Postgres)."""

import json
import threading
from collections.abc import Iterator
from typing import Any
from uuid import UUID, uuid4

import pytest
from medilens.core.db import make_engine, make_session_factory
from medilens.modules.clinical.application.service import ClinicalService
from medilens.modules.clinical.domain.models import Projection
from medilens.modules.clinical.infra.sql_repository import SqlClinicalRepository
from sqlalchemy import Engine, text

from tests.db.conftest import (  # noqa: F401  (Testcontainers fixtures)
    alembic_cfg,
    migrated_url,
    pg_url,
)

WAIT = 15
RAW = {
    "encounter": {
        "date": {"value": "2026-04-02", "confidence": 0.9, "source": {"page": 1}},
    },
    "diagnoses": [
        {
            "text": {"value": "synthetic finding", "confidence": 0.9, "source": {"page": 1}},
            "severity": "mild",
            "region": {"region_code": "heart_lv", "confidence": 0.8},
        }
    ],
}


@pytest.fixture
def engine(migrated_url: str) -> Iterator[Engine]:  # noqa: F811
    eng = make_engine(migrated_url)
    yield eng
    eng.dispose()


def live(engine: Engine, table: str, run: UUID) -> int:
    with engine.connect() as c:
        return c.execute(
            text(
                f"SELECT count(*) FROM clinical.{table} WHERE source_run_id = :r AND deleted_at IS NULL"
            ),  # noqa: S608
            {"r": run},
        ).scalar_one()


def test_simultaneous_confirm_projects_once(engine: Engine) -> None:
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
                "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime) "
                "VALUES (:p, 'k', 'h', 'application/pdf') RETURNING id"
            ),
            {"p": pid},
        ).scalar_one()
        run = c.execute(
            text(
                "INSERT INTO clinical.extraction_runs (profile_id, document_id, status, raw_output) "
                "VALUES (:p, :d, 'needs_review', CAST(:raw AS jsonb)) RETURNING id"
            ),
            {"p": pid, "d": doc, "raw": json.dumps(RAW)},
        ).scalar_one()
    factory = make_session_factory(engine)
    # Both projections reach `replace` together. With a lock on the run the second one waits for
    # the first to commit, never arrives, and the barrier times out: that is fine, it proceeds.
    barrier = threading.Barrier(2, timeout=2)
    errors: list[BaseException] = []

    def confirm() -> None:
        try:
            with factory.begin() as s:
                repo = SqlClinicalRepository(s)
                real_replace = repo.replace

                def replace(run_id: UUID, profile_id: UUID, pr: Projection) -> None:
                    try:
                        barrier.wait()
                    except threading.BrokenBarrierError:
                        pass
                    real_replace(run_id, profile_id, pr)

                repo.replace = replace  # type: ignore[method-assign]
                ClinicalService(repo).project_run(run)
        except BaseException as e:  # noqa: BLE001  asserted below
            errors.append(e)

    ts: list[Any] = [threading.Thread(target=confirm) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(WAIT * 2)
        assert not t.is_alive(), "thread hung"
    assert errors == []
    assert live(engine, "encounters", run) == 1
    assert live(engine, "conditions", run) == 1
