"""Worker entrypoint wiring: env -> deps, with AWS clients and the queue faked."""

import pytest
from medilens_worker import main as m
from medilens_worker.extraction import deps as extract_deps
from medilens_worker.ocr import service as ocr_service
from medilens_worker.ocr.service import InMemoryPageStore
from medilens_worker.ocr.types import OcrPage
from medilens_worker.queue.events import InMemoryEventSink
from medilens_worker.queue.memory import InMemoryQueue

ENV_KEYS = ["WORKER_QUEUE_URL", "WORKER_DLQ_URL", "API_EVENTS_QUEUE_URL", "AWS_ENDPOINT_URL"]


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for k in ENV_KEYS:
        monkeypatch.delenv(k, raising=False)


def test_build_queue_defaults_to_memory():
    assert isinstance(m.build_queue(), InMemoryQueue)


def test_build_queue_sqs_uses_dlq_and_endpoint(monkeypatch):
    import medilens_worker.queue.sqs as sqs

    seen = []
    monkeypatch.setattr(sqs, "SqsQueue", lambda *a: seen.append(a) or "q")
    monkeypatch.setenv("WORKER_QUEUE_URL", "http://q")
    monkeypatch.setenv("WORKER_DLQ_URL", "http://dlq")
    monkeypatch.setenv("AWS_ENDPOINT_URL", "http://ls")
    assert m.build_queue() == "q"
    assert seen == [("http://q", "http://dlq", "http://ls")]


def test_build_queue_sqs_requires_dlq(monkeypatch):
    import medilens_worker.queue.sqs  # noqa: F401

    monkeypatch.setenv("WORKER_QUEUE_URL", "http://q")
    with pytest.raises(KeyError):
        m.build_queue()


def test_build_events_local_is_in_memory():
    assert isinstance(m.build_events(), InMemoryEventSink)


def test_build_events_sqs(monkeypatch):
    seen = []
    monkeypatch.setattr(m, "SqsEventSink", lambda *a: seen.append(a) or "sink")
    monkeypatch.setenv("API_EVENTS_QUEUE_URL", "http://ev")
    assert m.build_events() == "sink" and seen == [("http://ev", None)]


def test_extract_deps_non_local_requires_everything():
    with pytest.raises(RuntimeError) as e:
        m.build_extract_deps({})
    for k in (
        "EXTRACTION_RESULTS_BUCKET",
        "AI_GATEWAY_URL",
        "AI_GATEWAY_SERVICE_SECRET",
        "WORKER_TENANT_ID",
    ):
        assert k in str(e.value)


def test_extract_deps_partial_env_names_only_missing():
    env = {"EXTRACTION_RESULTS_BUCKET": "b", "AI_GATEWAY_URL": "http://g", "WORKER_TENANT_ID": "t"}
    with pytest.raises(RuntimeError, match="AI_GATEWAY_SERVICE_SECRET$"):
        m.build_extract_deps(env)


def test_extract_deps_local_defaults_use_given_event_sink():
    sink = InMemoryEventSink()
    d = m.build_extract_deps({"ENV": "local"}, events=sink)
    assert d.emit is sink


def test_extract_deps_with_bucket_builds_s3_store(monkeypatch):
    seen = []

    class FakeS3:
        def __init__(self, *a):
            seen.append(a)

        def save(self, run): ...

        def latest(self, doc): ...

    monkeypatch.setattr(m, "S3ResultStore", FakeS3)
    env = {
        "EXTRACTION_RESULTS_BUCKET": "res",
        "AI_GATEWAY_URL": "http://g",
        "AI_GATEWAY_SERVICE_SECRET": "s",
        "WORKER_TENANT_ID": "t",
        "AWS_ENDPOINT_URL": "http://ls",
        "DOCS_KMS_KEY_ID": "k",
    }
    d = m.build_extract_deps(env)
    assert seen == [("res", "http://ls", "k")]
    assert isinstance(d.save_run.__self__, FakeS3)


def test_load_pages_returns_text_and_refuses_empty(monkeypatch):
    store = InMemoryPageStore()
    store.ocr["d1"] = [OcrPage(1, "hello", [], 0.9)]
    monkeypatch.setattr(ocr_service, "get_store", lambda: store)
    d = m.build_extract_deps({"ENV": "local"})
    assert d.load_pages("d1") == ["hello"]
    with pytest.raises(LookupError, match="no_ocr_pages"):
        d.load_pages("other")


def _stub_main(monkeypatch, queue, handled):
    monkeypatch.setattr(m, "build_queue", lambda: queue)
    monkeypatch.setattr(m, "build_events", lambda: InMemoryEventSink())
    monkeypatch.setattr(m, "build_extract_deps", lambda events=None: "deps")
    monkeypatch.setattr(m, "build_stores", lambda: ("statuses", "store"))
    monkeypatch.setattr(m, "handle", lambda q, msg, s, st, events: handled.append(msg))
    monkeypatch.setattr(extract_deps, "configure", lambda d: None)


def test_main_drains_in_memory_queue_and_returns(monkeypatch):
    handled = []
    msgs = iter(["m1", "m2", None])

    class Q:
        def receive(self):
            return next(msgs)

    _stub_main(monkeypatch, Q(), handled)
    m.main()
    assert handled == ["m1", "m2"]


def test_main_with_sqs_url_keeps_polling_through_empty_receives(monkeypatch):
    monkeypatch.setenv("WORKER_QUEUE_URL", "http://q")
    handled = []

    class Stop(Exception): ...

    seq = iter([None, "m1"])

    class Q:
        def receive(self):
            try:
                return next(seq)
            except StopIteration:
                raise Stop from None

    _stub_main(monkeypatch, Q(), handled)
    with pytest.raises(Stop):
        m.main()
    assert handled == ["m1"]
