"""R10-02b: `ct.mesh_ready` -> one 'completed' (never confirmed) run via the definer function."""

import json
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from medilens.core.db import make_engine, make_session_factory
from medilens.shared.api_events_consumer import InvalidEvent, handle
from sqlalchemy import Engine, text
from sqlalchemy import event as sa_event

from tests.db.conftest import (  # noqa: F401  (Testcontainers fixtures)
    alembic_cfg,
    migrated_url,
    pg_url,
)
from tests.shared.test_api_events_consumer import new_doc
from tests.shared.test_extraction_ingest import FakeReader

MANIFEST = {"mesh_regions": ["liver"], "provenance": "segmentation", "model": "m", "version": "1"}


def ready(doc: object, key: str | None = None) -> str:
    return json.dumps(
        {
            "event": "ct.mesh_ready",
            "version": 1,
            "documentId": str(doc),
            "manifestKey": key or f"ct/{doc}/manifest.json",
        }
    )


def reader_with(doc: object, manifest: dict[str, Any] | None = None) -> FakeReader:
    r = FakeReader()
    r.objects[f"ct/{doc}/manifest.json"] = json.dumps(manifest or MANIFEST).encode()
    return r


def reject(body: str, reader: FakeReader) -> str:
    with pytest.raises(InvalidEvent) as e:  # all raised before any DB access
        handle(body, None, reader)  # type: ignore[arg-type]
    return e.value.reason


def test_bad_key_rejected_before_reading() -> None:
    doc = uuid4()
    assert reject(ready(doc, f"ct/{uuid4()}/manifest.json"), reader_with(doc)) == "bad_manifest_key"


@pytest.mark.parametrize(
    ("manifest", "reason"),
    [
        ({**MANIFEST, "provenance": "stub"}, "manifest_schema_violation"),
        ({**MANIFEST, "mesh_regions": []}, "manifest_schema_violation"),
        ({**MANIFEST, "mesh_regions": ["liver", "not_a_region"]}, "manifest_unknown_region"),
    ],
)
def test_bad_manifest_rejected(manifest: dict[str, Any], reason: str) -> None:
    doc = uuid4()
    assert reject(ready(doc), reader_with(doc, manifest)) == reason


@pytest.fixture
def admin(migrated_url: str) -> Iterator[Engine]:  # noqa: F811
    eng = make_engine(migrated_url)
    yield eng
    eng.dispose()


@pytest.fixture
def engine(migrated_url: str) -> Iterator[Engine]:  # noqa: F811
    eng = make_engine(migrated_url)

    @sa_event.listens_for(eng, "begin")
    def _as_consumer(conn):  # type: ignore[no-untyped-def]
        conn.exec_driver_sql("SET LOCAL ROLE api_events_consumer")

    yield eng
    eng.dispose()


def test_happy_path_completed_not_confirmed_and_idempotent(admin: Engine, engine: Engine) -> None:
    doc = new_doc(admin, "validated")
    sf = make_session_factory(engine)
    assert handle(ready(doc), sf, reader_with(doc)) == "ingested"
    assert handle(ready(doc), sf, reader_with(doc)) == "duplicate"  # redelivery
    with admin.connect() as c:
        rows = c.execute(
            text(
                "SELECT status, raw_output, model, profile_id FROM clinical.extraction_runs "
                "WHERE document_id = :d"
            ),
            {"d": doc},
        ).all()
        prof = c.execute(
            text("SELECT profile_id FROM clinical.documents WHERE id=:d"), {"d": doc}
        ).scalar_one()
        n_fields = c.execute(
            text(
                "SELECT count(*) FROM clinical.extraction_fields f JOIN clinical.extraction_runs r "
                "ON r.id = f.run_id WHERE r.document_id = :d"
            ),
            {"d": doc},
        ).scalar_one()
    assert n_fields == 0
    assert len(rows) == 1
    assert (rows[0].status, rows[0].raw_output, rows[0].model) == ("completed", MANIFEST, "m")
    assert rows[0].profile_id == prof


def test_unknown_document_goes_to_dlq_path(engine: Engine) -> None:
    ghost = uuid4()
    with pytest.raises(InvalidEvent) as e:
        handle(ready(ghost), make_session_factory(engine), reader_with(ghost))
    assert e.value.reason == "unknown_document"
