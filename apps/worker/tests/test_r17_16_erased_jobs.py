"""R17-16: a job queued before a DSR erasure must be a terminal no-op in every path."""

import json
import logging

import pytest
from medilens_worker.jobs.registry import JobSpec
from medilens_worker.pipeline.idempotency import InMemoryIdempotencyStore, tombstone_key
from medilens_worker.pipeline.runner import RetryPolicy, handle
from medilens_worker.pipeline.state import DocStatus, NonRetryable, StatusRepo
from medilens_worker.queue.events import InMemoryEventSink
from medilens_worker.queue.memory import InMemoryQueue

DOC = "erased-doc-id-123"


def _body(type_="document.validate", attempt=1):
    return json.dumps({"type": type_, "documentId": DOC, "attempt": attempt})


@pytest.fixture
def env():
    store = InMemoryIdempotencyStore()
    store.mark(tombstone_key(DOC))
    return InMemoryQueue(), StatusRepo(), store


def _assert_nothing_left(q, st, caplog):
    assert q.receive() is None and not q.dlq
    assert st.get(DOC) == DocStatus.UPLOADED and not st.reasons
    assert DOC not in caplog.text


def test_unknown_job_type_for_erased_doc_is_dropped_not_dlqd(env, caplog):
    q, st, store = env
    caplog.set_level(logging.INFO)
    q.send(_body("document.nonsense"))
    assert handle(q, q.receive(), st, store, registry={}) == "erased"
    _assert_nothing_left(q, st, caplog)


def test_erased_while_step_fails_is_dropped_not_retried_or_failed(caplog):
    q, st, store = InMemoryQueue(), StatusRepo(), InMemoryIdempotencyStore()  # not erased yet

    def boom(_c):
        store.mark(tombstone_key(DOC))
        raise RuntimeError("storage object gone")

    reg = {"document.validate": JobSpec(boom, DocStatus.UPLOADED, DocStatus.VALIDATED)}
    caplog.set_level(logging.INFO)
    q.send(_body())
    assert handle(q, q.receive(), st, store, RetryPolicy(max_attempts=1), registry=reg) == "erased"
    _assert_nothing_left(q, st, caplog)


def test_erased_job_log_has_only_step_and_event(env, caplog):
    q, st, store = env
    caplog.set_level(logging.INFO)
    reg = {"document.validate": JobSpec(lambda c: None, DocStatus.UPLOADED, DocStatus.VALIDATED)}
    q.send(_body())
    assert handle(q, q.receive(), st, store, registry=reg) == "erased"
    _assert_nothing_left(q, st, caplog)


def test_erased_while_step_raises_nonretryable_writes_nothing(caplog):
    q, st, store = InMemoryQueue(), StatusRepo(), InMemoryIdempotencyStore()
    sink = InMemoryEventSink()

    def boom(_c):
        store.mark(tombstone_key(DOC))
        raise NonRetryable()  # default FAILED/non_retryable

    reg = {"document.validate": JobSpec(boom, DocStatus.UPLOADED, DocStatus.VALIDATED)}
    caplog.set_level(logging.INFO)
    q.send(_body())
    assert handle(q, q.receive(), st, store, registry=reg, events=sink) == "erased"
    _assert_nothing_left(q, st, caplog)
    assert not sink.events
