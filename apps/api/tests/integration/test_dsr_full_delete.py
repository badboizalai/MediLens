"""R13-07: erase one synthetic user end to end and sweep EVERY store for what is left.

Real code throughout: the FastAPI app from `medilens.main.create_app` (upload, consents, review,
share, viewer, break-glass, `DELETE /v1/me` with the real DsrService), the outbox relay, the
worker's `handle` over real S3/SQS/Postgres adapters, the api-events consumer, the metrics-mart
refresh and a running phi-service. Backing services are Testcontainers on random ports:
PostgreSQL (tests/db/conftest.py), LocalStack (S3 with versioning, SQS) and Redis. Skips when
Docker is unavailable. Only the external model providers are absent (a FHIR bundle skips OCR/LLM).

Two users: "Nguyen Van Test" (erased) and a control user (must stay byte-for-byte untouched).
Sweeps look for the user's ids, subject and name in every table (row-to-text), every S3 object
version, delete marker and multipart upload, every SQS message and every Redis key and value.
Retention exceptions accepted are only those in docs/data/dsr-store-inventory.md: audit events
(actor pseudonymised) and the erasure receipt. Leftovers are marked xfail(strict) with their
defect id; see docs/data/dsr-verification-2026-12.md.
"""

import hashlib
import json
import os
import sys
import threading
import time
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

import boto3
import httpx
import psycopg
import pytest
import uvicorn
from alembic import command
from alembic.config import Config
from botocore.config import Config as BotoConfig
from fastapi.testclient import TestClient
from medilens.core.config import Settings, get_settings
from medilens.core.db import make_engine, make_session_factory, scope_to_profiles
from medilens.main import create_app
from medilens.modules.admin.api import router as admin_api
from medilens.modules.audit.infra.integrity import verify_chain
from medilens.modules.clinical.api import router as clinical_api
from medilens.modules.document.api import router as doc_api
from medilens.modules.document.infra.redis_limiter import RedisLimiter
from medilens.modules.document.infra.s3_storage import (
    S3DsrStorage,
    S3PageImages,
    S3Storage,
    StorageSettings,
)
from medilens.modules.extraction.api import router as extraction_api
from medilens.modules.extraction.infra.ingest import S3ResultReader
from medilens.modules.identity.api import router as id_router
from medilens.modules.identity.infra.phi_key_shredder import HttpPhiKeyShredder
from medilens.modules.identity.infra.service_token import mint
from medilens.modules.knowledge.api import router as knowledge_api
from medilens.modules.knowledge.application.service import KnowledgeService
from medilens.modules.knowledge.infra.hashing_embedder import HashingEmbedder
from medilens.modules.knowledge.infra.sql_repository import SqlKnowledgeRepository
from medilens.modules.patient.api import router as patient_api
from medilens.modules.sharing.api import router as sharing_api
from medilens.shared import api_events_consumer
from medilens.shared.auth import Principal, get_current_user
from medilens.shared.outbox_relay import relay_once, sqs_publisher
from medilens_phi.crypto import AesGcmEncryptor
from medilens_phi.main import create_app as create_phi_app
from medilens_phi.repository import InMemoryProfileKeyRepository, InMemorySubjectRepository
from medilens_worker.extraction import deps as extract_deps
from medilens_worker.ocr import service as ocr_service
from medilens_worker.ocr.types import Metrics, OcrPage, PreprocessedPage, RetakeReason
from medilens_worker.pipeline.runner import RetryPolicy
from medilens_worker.pipeline.runner import handle as worker_handle
from medilens_worker.queue.events import SqsEventSink
from medilens_worker.queue.sqs import SqsQueue
from medilens_worker.storage.postgres import PgIdempotencyStore, PgStatusRepo
from medilens_worker.storage.results import S3ResultStore
from medilens_worker.storage.s3 import S3PageStore
from sqlalchemy import event, text

from tests.db.conftest import API_DIR, pg_url  # noqa: F401  (pg_url skips without Docker)

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "data"))
from marts import run as marts_run  # noqa: E402

FHIR = REPO / "apps/worker/tests/fixtures/fhir/cardiology-collection.json"
QUARANTINE, PHI, REGION = "medilens-quarantine", "medilens-phi", "ap-southeast-1"
SALT, PHI_SECRET = "synthetic-pseudo-salt", "synthetic-phi-service-secret"
NAME = "Nguyen Van Test"
CONTROL_NAME = "Tran Thi Control"
ZIP = b"PK\x03\x04" + b"\x00" * 64  # synthetic CT "series": the API only checks the ZIP magic
RETENTION_EXCEPTIONS = {"audit.audit_events", "audit.erasure_receipts"}  # docs/data inventory


# ---------------------------------------------------------------- infrastructure fixtures


@pytest.fixture(scope="module")
def cloud() -> Iterator[dict]:
    """LocalStack S3 + SQS and Redis on random ports; the bucket and queue layout of prod."""
    from testcontainers.localstack import LocalStackContainer
    from testcontainers.redis import RedisContainer

    mp = pytest.MonkeyPatch()
    for k, v in {
        "AWS_ACCESS_KEY_ID": "test",
        "AWS_SECRET_ACCESS_KEY": "test",
        "AWS_DEFAULT_REGION": REGION,
    }.items():
        mp.setenv(k, v)
    with (
        LocalStackContainer("localstack/localstack:3.8", region_name=REGION).with_services(
            "s3",
            "sqs",
            "kms",  # the worker writes SSE-KMS objects, as in prod
        ) as ls,
        RedisContainer("redis:7-alpine") as rd,
    ):
        url = ls.get_url()
        kw = {
            "endpoint_url": url,
            "region_name": REGION,
            "config": BotoConfig(retries={"max_attempts": 2}),
        }
        s3, sqs = boto3.client("s3", **kw), boto3.client("sqs", **kw)
        for b in (QUARANTINE, PHI):
            s3.create_bucket(Bucket=b, CreateBucketConfiguration={"LocationConstraint": REGION})
            s3.put_bucket_versioning(
                Bucket=b, VersioningConfiguration={"Status": "Enabled"}
            )  # as prod
        q = {
            n: sqs.create_queue(QueueName=n)["QueueUrl"]
            for n in ("worker", "worker-dlq", "api-events")
        }
        yield {"url": url, "s3": s3, "sqs": sqs, "q": q, "redis": rd.get_client()}
    mp.undo()


@pytest.fixture(scope="module")
def db(pg_url: str) -> Iterator[str]:  # noqa: F811
    """Migrated to head once for the module (the shared fixture is per-test)."""
    mp = pytest.MonkeyPatch()
    mp.setenv("DATABASE_URL", pg_url)
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "migrations"))
    command.upgrade(cfg, "head")
    yield pg_url
    with psycopg.connect(pg_url.replace("+psycopg", ""), autocommit=True) as c:
        c.execute("DROP SCHEMA IF EXISTS analytics CASCADE")  # created by the mart job, not Alembic
    command.downgrade(cfg, "base")
    mp.undo()


@pytest.fixture(scope="module")
def phi() -> Iterator[dict]:
    """The real phi-service app under uvicorn on a random port (in-memory repositories)."""
    repo, keys = InMemorySubjectRepository(), InMemoryProfileKeyRepository()
    app = create_phi_app(
        service_secret=PHI_SECRET, encryptor=AesGcmEncryptor(os.urandom(32)), repo=repo, keys=keys
    )

    class Server(uvicorn.Server):
        def install_signal_handlers(self) -> None:  # runs in a thread
            pass

    server = Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning"))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    while not server.started:
        time.sleep(0.05)
    port = server.servers[0].sockets[0].getsockname()[1]
    yield {"url": f"http://127.0.0.1:{port}", "keys": keys, "repo": repo}
    server.should_exit = True
    t.join(10)


# ---------------------------------------------------------------- the world


@dataclass
class User:
    name: str
    sub: str
    uid: UUID | None = None
    pid: UUID | None = None
    gone_pid: UUID | None = None  # soft-deleted profile
    docs: list[UUID] = field(default_factory=list)
    ct_docs: list[UUID] = field(default_factory=list)
    subject_key: str = ""
    extra: list[str] = field(default_factory=list)  # run ids, share ids, ...

    @property
    def needles(self) -> list[str]:
        ids = [self.uid, self.pid, self.gone_pid, *self.docs, *self.ct_docs]
        return [self.name, self.sub, *map(str, filter(None, ids)), *self.extra]


@dataclass
class World:
    cloud: dict
    engine: object
    alice: User
    bob: User
    before: dict
    after: dict  # sweeps right after DELETE /v1/me, before the worker sees any leftover message
    after_worker: dict  # sweeps after the worker drained whatever the queue still held
    erase_status: int
    receipt: str
    again_receipt: str
    pseudo_ids: dict[str, str]
    bob_before: dict
    bob_after: dict
    phi_get_status: int
    phi_keys_left: bool
    audit_actor_left: int
    chain_break: object


def _sweep_db(conn, needles: list[str]) -> dict[str, int]:
    """Rows (any column, any schema but public) whose text form contains a needle."""
    rels = conn.execute(
        text(
            "SELECT n.nspname, c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE c.relkind IN ('r', 'p') AND NOT c.relispartition AND n.nspname <> 'public' "
            "AND n.nspname NOT LIKE 'pg\\_%' AND n.nspname <> 'information_schema' ORDER BY 1, 2"
        )
    ).all()
    pats = [f"%{n}%" for n in needles]
    out = {}
    for schema, table in rels:
        n = conn.execute(
            text(
                f'SELECT count(*) FROM "{schema}"."{table}" x WHERE x::text LIKE ANY(CAST(:p AS text[]))'
            ),
            {"p": pats},
        ).scalar_one()
        if n:
            out[f"{schema}.{table}"] = n
    return out


def _sweep_s3(s3, needles: list[str]) -> dict[str, list[str]]:
    """kind -> 'bucket/key' for every current object, noncurrent version, delete marker and open
    multipart upload whose key or body mentions a needle."""
    out: dict[str, list[str]] = defaultdict(list)
    for b in (QUARANTINE, PHI):
        for page in s3.get_paginator("list_object_versions").paginate(Bucket=b):
            for v in page.get("Versions", []):
                hit = any(n in v["Key"] for n in needles)
                if not hit:
                    body = s3.get_object(Bucket=b, Key=v["Key"], VersionId=v["VersionId"])[
                        "Body"
                    ].read()
                    hit = any(n.encode() in body for n in needles)
                if hit:
                    out["current" if v["IsLatest"] else "noncurrent"].append(f"{b}/{v['Key']}")
            for m in page.get("DeleteMarkers", []):
                if any(n in m["Key"] for n in needles):
                    out["delete_marker"].append(f"{b}/{m['Key']}")
        for u in s3.list_multipart_uploads(Bucket=b).get("Uploads", []):
            if any(n in u["Key"] for n in needles):
                out["multipart"].append(f"{b}/{u['Key']}")
    return dict(out)


def _peek_sqs(sqs, urls: dict[str, str], needles: list[str]) -> list[str]:
    """Queue names holding a message that mentions a needle (visibility 0: nothing is consumed)."""
    seen: dict[str, str] = {}
    for name, url in urls.items():
        for _ in range(3):
            r = sqs.receive_message(
                QueueUrl=url, MaxNumberOfMessages=10, VisibilityTimeout=0, WaitTimeSeconds=1
            )
            for m in r.get("Messages", []):
                seen[m["MessageId"]] = f"{name}: {m['Body']}"
    return sorted({s.split(":")[0] for s in seen.values() if any(n in s for n in needles)})


def _sweep_redis(r, needles: list[str]) -> list[str]:
    hits = []
    for k in r.scan_iter("*"):
        blob = k.decode() + repr(r.get(k) if r.type(k) == b"string" else r.hgetall(k))
        if any(n in blob for n in needles):
            hits.append(k.decode())
    return sorted(hits)


@pytest.fixture(scope="module")
def world(cloud: dict, db: str, phi: dict) -> Iterator[World]:  # noqa: C901 - one story, top to bottom
    mp = pytest.MonkeyPatch()
    mp.setenv("CT_ENABLED", "true")
    mp.setenv("MARTS_PSEUDO_SALT", SALT)
    get_settings.cache_clear()
    s3, sqs, redis, q = cloud["s3"], cloud["sqs"], cloud["redis"], cloud["q"]
    ep = cloud["url"]
    raw_dsn = db.replace("+psycopg", "")

    # --- app: the real composition root; only infrastructure endpoints are pointed at containers
    su_engine = make_engine(db)  # superuser: seeding, the relay and the sweeps
    app_engine = make_engine(db)

    @event.listens_for(app_engine, "begin")
    def _as_app_rw(conn):  # type: ignore[no-untyped-def]
        conn.exec_driver_sql("SET LOCAL ROLE app_rw")  # RLS applies, like the real login role

    factory = make_session_factory(app_engine)
    consumer_engine = make_engine(db)  # the api-events consumer logs in as its own role (ADR-0005)

    @event.listens_for(consumer_engine, "begin")
    def _as_consumer(conn):  # type: ignore[no-untyped-def]
        conn.exec_driver_sql("SET LOCAL ROLE api_events_consumer")

    consumer_factory = make_session_factory(consumer_engine)
    settings = StorageSettings(bucket=QUARANTINE, pages_bucket=PHI, endpoint_url=ep, region=REGION)
    app = create_app(Settings())
    cur = {"sub": "", "roles": frozenset()}
    app.dependency_overrides[get_current_user] = lambda: Principal(cur["sub"], cur["roles"])
    for m in (
        id_router,
        doc_api,
        extraction_api,
        clinical_api,
        knowledge_api,
        sharing_api,
        patient_api,
        admin_api,
    ):
        app.dependency_overrides[m.get_session_factory] = lambda: factory
    app.dependency_overrides[doc_api.get_storage] = lambda: S3Storage(settings)
    app.dependency_overrides[doc_api.get_page_images] = lambda: S3PageImages(settings)
    app.dependency_overrides[doc_api.get_dsr_storage] = lambda: S3DsrStorage(
        settings
    )  # real DSR storage
    app.dependency_overrides[doc_api.get_limiter] = lambda: RedisLimiter(redis)
    app.dependency_overrides[id_router.get_phi_key_shredder] = lambda: HttpPhiKeyShredder(
        phi["url"], PHI_SECRET
    )
    client = TestClient(app)

    def act(u: User, *roles: str) -> None:
        cur.update(sub=u.sub, roles=frozenset(roles))

    # --- worker wiring: real adapters over LocalStack + Postgres
    pages = S3PageStore(PHI, QUARANTINE, ep)
    results = S3ResultStore(PHI, ep)
    saved = (ocr_service._store, extract_deps._deps)
    ocr_service.configure(store=pages)
    extract_deps.configure(
        extract_deps.ExtractDeps(
            load_pages=lambda d: [],
            client=None,  # type: ignore[arg-type]  # a FHIR bundle never reaches the LLM
            save_run=results.save,
            load_run=results.latest,
            emit=SqsEventSink(q["api-events"], ep),
        )
    )
    queue = SqsQueue(q["worker"], q["worker-dlq"], ep, wait_seconds=1)
    statuses, idem = PgStatusRepo(db), PgIdempotencyStore(db)
    sink = SqsEventSink(q["api-events"], ep)

    def drain_worker() -> None:
        idle = 0
        for _ in range(200):
            msg = queue.receive()
            idle = idle + 1 if msg is None else 0
            if idle == 2:
                return
            if msg:
                worker_handle(queue, msg, statuses, idem, RetryPolicy(0, 0, 0), events=sink)
        raise AssertionError("worker queue never drained")

    class ShortPoll:  # consume_once hard-codes a 10 s long poll
        def __getattr__(self, name):  # type: ignore[no-untyped-def]
            fn = getattr(sqs, name)
            return (
                (lambda **kw: fn(**{**kw, "WaitTimeSeconds": 1}))
                if name == "receive_message"
                else fn
            )

    reader = S3ResultReader(PHI, s3)

    def run_pipeline() -> None:
        relay_once(su_engine, sqs_publisher(q["worker"], sqs))
        drain_worker()
        while api_events_consumer.consume_once(
            ShortPoll(), q["api-events"], consumer_factory, reader
        ):
            pass

    # --- seed identities (no signup endpoint exists: the IdP hook is outside this repo)
    def seed(u: User) -> None:
        with su_engine.begin() as c:
            u.uid = c.execute(
                text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"),
                {"s": u.sub},
            ).scalar_one()
            u.pid = c.execute(
                text(
                    "INSERT INTO identity.patient_profiles (owner_user_id, birth_year) "
                    "VALUES (:u, 1900) RETURNING id"
                ),
                {"u": u.uid},
            ).scalar_one()
        u.subject_key = httpx.post(
            f"{phi['url']}/v1/subjects",
            json={"profile_id": str(u.pid), "display_name": u.name, "birth_date": "1900"},
            headers={
                "Authorization": "Bearer " + mint(PHI_SECRET, caller="api", audience="phi-service")
            },
        ).json()["subject_key"]

    def upload(u: User, payload: bytes) -> UUID:
        act(u)
        r = client.post(
            f"/v1/profiles/{u.pid}/documents",
            json={"content_type": "application/fhir+json", "size_bytes": len(payload)},
        )
        assert r.status_code == 201, r.text
        put = httpx.put(r.json()["upload_url"], content=payload, headers=r.json()["headers"])
        put.raise_for_status()
        doc = UUID(r.json()["document_id"])
        assert client.post(f"/v1/documents/{doc}/complete").status_code == 200
        u.docs.append(doc)
        return doc

    def bundle(name: str) -> bytes:
        b = json.loads(FHIR.read_text())
        b["entry"][0]["resource"]["name"] = [
            {"text": name}
        ]  # the raw copy keeps it; mapping drops it
        return json.dumps(b).encode()

    def onboard(u: User) -> UUID:
        act(u)
        for t in ("health_data_processing", "ai_processing_overseas", "product_analytics"):
            assert (
                client.post(f"/v1/me/consents/{t}", json={"terms_version": "v1"}).status_code == 200
            )
        doc = upload(u, bundle(u.name))
        run_pipeline()
        r = client.post(f"/v1/documents/{doc}/confirm")
        assert r.status_code == 204, r.text  # projects findings into clinical.*
        assert (
            client.post(
                f"/v1/profiles/{u.pid}/reported-findings",
                json={"text": f"{u.name}: pain in the left knee"},
            ).status_code
            == 201
        )
        assert client.get(f"/v1/profiles/{u.pid}/anatomy").status_code == 200  # viewer_opens
        with factory.begin() as s:  # per-profile knowledge chunk (no endpoint writes these yet)
            scope_to_profiles(s, [u.pid])
            KnowledgeService(SqlKnowledgeRepository(s), HashingEmbedder()).index_profile_text(
                u.pid, f"{u.name} record text", str(doc)
            )
        pages.save_preprocessed(
            str(doc), [PreprocessedPage(1, b"\x89PNG", 0.9, Metrics(1.0, 1.0, 0.1))]
        )
        pages.save_ocr(str(doc), [OcrPage(1, f"{u.name} ocr text")])
        pages.save_retake(str(doc), 1, RetakeReason.BLURRY)
        with su_engine.begin() as c:
            u.extra += [
                str(x)
                for x in c.execute(
                    text("SELECT id FROM clinical.extraction_runs WHERE profile_id = :p"),
                    {"p": u.pid},
                ).scalars()
            ]
        return doc

    alice, bob = User(NAME, "alice-sub-synthetic"), User(CONTROL_NAME, "bob-sub-synthetic")
    seed(alice), seed(bob)
    with su_engine.begin() as c:  # a soft-deleted second profile: erasure must reach it too
        alice.gone_pid = c.execute(
            text(
                "INSERT INTO identity.patient_profiles (owner_user_id, deleted_at) VALUES (:u, now()) RETURNING id"
            ),
            {"u": alice.uid},
        ).scalar_one()
    onboard(bob)
    onboard(alice)
    act(
        alice, "medilens-admin"
    )  # alice doubles as support admin here only to open a grant on herself
    assert (
        client.post(
            "/v1/admin/break-glass",
            json={"profile_id": str(alice.pid), "reason": "synthetic support ticket"},
        ).status_code
        == 201
    )
    act(alice)
    share = client.post(
        f"/v1/profiles/{alice.pid}/shares",
        json={"grantee_user_id": str(bob.uid), "expires_in_hours": 24},
    )
    assert share.status_code == 201, share.text
    act(bob)
    assert (
        client.post(
            f"/v1/profiles/{bob.pid}/shares",
            json={"grantee_user_id": str(alice.uid), "expires_in_hours": 24},
        ).status_code
        == 201
    )
    act(alice)
    alice.extra.append(share.json()["id"])
    # CT: one upload abandoned half way (open multipart upload), one completed and processed
    for done in (False, True):
        r = client.post(
            f"/v1/profiles/{alice.pid}/ct-uploads",
            json={"content_type": "application/zip", "size_bytes": len(ZIP)},
        )
        assert r.status_code == 201, r.text
        ct = UUID(r.json()["upload_id"])
        alice.ct_docs.append(ct)
        part = r.json()["parts"][0]
        httpx.put(part["url"], content=ZIP).raise_for_status()
        if done:
            assert client.post(f"/v1/ct-uploads/{ct}/complete").status_code == 200
            pages.save_ct(str(ct), "slices/00001.dcm", b"synthetic-deidentified-slice")
            pages.save_ct(str(ct), "manifest.json", b"{}")
    # one more upload nobody processed: its worker job is still queued when the user erases
    upload(alice, bundle(NAME + " second"))
    relay_once(su_engine, sqs_publisher(q["worker"], sqs))
    # analytics: the daily pseudonymised mart is built before the request
    with psycopg.connect(raw_dsn) as c:
        marts_run.refresh(c)
        c.commit()
    pseudo = {
        u.name: hashlib.sha256((SALT + str(u.pid)).encode()).hexdigest() for u in (alice, bob)
    }
    # phi-service holds ciphertext under alice's key
    assert phi["keys"].get(str(alice.pid)) is not None

    def sweep(user: User) -> dict:
        with su_engine.connect() as c:
            dbh = _sweep_db(c, user.needles)
        return {
            "db": dbh,
            "s3": _sweep_s3(s3, user.needles),
            "sqs": _peek_sqs(sqs, q, user.needles),
            "redis": _sweep_redis(redis, [user.sub, *map(str, filter(None, [user.uid, user.pid]))]),
            "mart": 0,
        }

    def mart_rows(pid_hash: str) -> int:
        with su_engine.connect() as c:
            return c.execute(
                text("SELECT count(*) FROM analytics.product_events WHERE pseudo_id = :p"),
                {"p": pid_hash},
            ).scalar_one()

    before, bob_before = sweep(alice), sweep(bob)
    before["mart"], bob_before["mart"] = mart_rows(pseudo[NAME]), mart_rows(pseudo[CONTROL_NAME])
    export = client.get("/v1/me/export")
    assert export.status_code == 200  # export works before erasure
    assert export.json()["profiles"]

    # --- the request under test
    r = client.request("DELETE", "/v1/me", json={"confirmation": "DELETE MY ACCOUNT"})
    again = client.request("DELETE", "/v1/me", json={"confirmation": "DELETE MY ACCOUNT"})
    after = sweep(alice)
    after["mart"] = mart_rows(pseudo[NAME])  # the mart is rebuilt daily, not by the request
    phi_get = httpx.get(
        f"{phi['url']}/v1/subjects/{alice.subject_key}",
        headers={
            "Authorization": "Bearer " + mint(PHI_SECRET, caller="api", audience="phi-service")
        },
    )
    with su_engine.connect() as c:
        actor_left = c.execute(
            text("SELECT count(*) FROM audit.audit_events WHERE actor_id = :u"), {"u": alice.uid}
        ).scalar_one()
    with su_engine.connect() as c:
        chain_break = verify_chain(c)
    drain_worker()  # the worker now meets jobs of an erased user
    after_worker = sweep(alice)
    after_worker["mart"] = after["mart"]
    bob_after = sweep(bob)
    bob_after["mart"] = mart_rows(pseudo[CONTROL_NAME])

    yield World(
        cloud, su_engine, alice, bob, before, after, after_worker, r.status_code,
        str(r.json().get("receipt_id")), str(again.json().get("receipt_id")), pseudo,
        bob_before, bob_after, phi_get.status_code, phi["keys"].get(str(alice.pid)) is not None,
        actor_left, chain_break,
    )  # fmt: skip
    ocr_service._store, extract_deps._deps = saved
    get_settings.cache_clear()
    su_engine.dispose()
    app_engine.dispose()
    consumer_engine.dispose()
    mp.undo()


# ---------------------------------------------------------------- positive controls


def test_every_store_held_the_user_before_erasure(world: World) -> None:
    """A sweep that finds nothing is only meaningful if it found something first."""
    b = world.before
    assert {"clinical.documents", "clinical.extraction_fields", "clinical.encounters", "clinical.observations",
            "clinical.knowledge_chunks", "clinical.share_grants", "clinical.outbox", "identity.users",
            "identity.patient_profiles", "identity.consents", "identity.viewer_opens", "audit.break_glass_grants",
            "audit.audit_events", "worker.document_status", "worker.idempotency_keys"} <= set(b["db"])  # fmt: skip
    assert len(b["s3"]["current"]) >= 10 and b["s3"]["multipart"]
    assert b["sqs"] == ["worker"] and b["redis"] and b["mart"] > 0


def test_erasure_succeeded_and_is_idempotent(world: World) -> None:
    assert world.erase_status == 200
    assert world.receipt == world.again_receipt != "None"


# ---------------------------------------------------------------- per-store assertions


def test_postgres_rows_are_gone(world: World) -> None:
    left = {
        t: n for t, n in world.after["db"].items()
        if t not in RETENTION_EXCEPTIONS and t not in ("clinical.outbox",) and not t.startswith("worker.")
    }  # fmt: skip
    assert left == {}


@pytest.mark.xfail(strict=True, reason="R13-D73: CtUploaded outbox payload has no profile_id")
def test_outbox_events_are_gone(world: World) -> None:
    assert "clinical.outbox" not in world.after["db"]


def test_audit_events_only_pseudonymised(world: World) -> None:
    assert world.after["db"].get("audit.audit_events", 0) > 0  # retained by design (docs)
    assert world.audit_actor_left == 0
    assert world.chain_break is None  # pseudonymising actor_id keeps the hash chain valid


def test_worker_document_status_rows_are_gone(world: World) -> None:
    assert not [t for t in world.after["db"] if t == "worker.document_status"]


@pytest.mark.xfail(
    strict=True, reason="R13-D75: worker.idempotency_keys keep '<doc id>:<step>:<n>'"
)
def test_worker_idempotency_keys_are_gone(world: World) -> None:
    assert "worker.idempotency_keys" not in world.after["db"]


@pytest.mark.parametrize(
    "prefix",
    [
        "quarantine", "raw", "pre", "ocr", "extractions", "retake",
        pytest.param("ct", marks=pytest.mark.xfail(strict=True, reason="R13-D71: ct/ prefix not erased")),
    ],
)  # fmt: skip
def test_s3_current_objects_are_gone(world: World, prefix: str) -> None:
    left = [
        k
        for k in world.after["s3"].get("current", [])
        if k.split("/", 1)[1].startswith(prefix + "/")
    ]
    assert left == []


@pytest.mark.xfail(
    strict=True, reason="R13-D72: delete_prefix leaves noncurrent versions and delete markers"
)
def test_s3_versions_and_delete_markers_are_gone(world: World) -> None:
    assert (
        world.after["s3"].get("noncurrent", []) + world.after["s3"].get("delete_marker", []) == []
    )


@pytest.mark.xfail(strict=True, reason="R13-D74: open multipart upload parts are not aborted")
def test_s3_open_multipart_uploads_are_gone(world: World) -> None:
    assert world.after["s3"].get("multipart", []) == []


@pytest.mark.xfail(
    strict=True, reason="R13-D76: queued worker jobs, DLQ and api-events messages name erased ids"
)
def test_sqs_has_no_message_about_the_user(world: World) -> None:
    assert world.after["sqs"] == []


@pytest.mark.xfail(
    strict=True, reason="R13-D77: rate-limit keys 'medilens:rl:upload-*:<sub>' survive"
)
def test_redis_has_no_key_about_the_user(world: World) -> None:
    assert world.after["redis"] == []


@pytest.mark.xfail(
    strict=True,
    reason="R13-D78: analytics.product_events keeps pseudonymised events until the next daily rebuild",
)
def test_analytics_mart_has_no_pseudonymised_rows(world: World) -> None:
    assert world.after["mart"] == 0


def test_phi_service_key_is_shredded(world: World) -> None:
    assert world.phi_get_status == 410 and not world.phi_keys_left


@pytest.mark.xfail(
    strict=True, reason="R13-D79: the worker recreates status for an erased document"
)
def test_worker_leaves_nothing_after_meeting_erased_jobs(world: World) -> None:
    assert world.after_worker["db"].get("worker.document_status") is None
    assert world.after_worker["s3"].get("current", []) == world.after["s3"].get("current", [])


# ---------------------------------------------------------------- the other user


def test_second_user_is_untouched(world: World) -> None:
    b, a = world.bob_before, world.bob_after
    expected = dict(b["db"])
    expected["clinical.share_grants"] -= 2  # both grants between the two users go with her account
    expected = {k: v for k, v in expected.items() if v}
    # audit.audit_events: only the actor of alice's own events may change, never bob's rows
    assert {k: v for k, v in a["db"].items() if k != "audit.audit_events"} == {
        k: v for k, v in expected.items() if k != "audit.audit_events"
    }
    assert a["db"]["audit.audit_events"] >= b["db"]["audit.audit_events"]
    assert a["s3"] == b["s3"] and a["redis"] == b["redis"] and a["sqs"] == b["sqs"]
    assert a["mart"] == b["mart"] > 0
