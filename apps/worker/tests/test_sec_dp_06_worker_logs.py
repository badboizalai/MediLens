"""SEC-DP-06: the worker never logs job payload fields or handler exception text."""

import json
import logging

from medilens_worker.jobs.registry import JobSpec
from medilens_worker.pipeline.idempotency import InMemoryIdempotencyStore
from medilens_worker.pipeline.runner import RetryPolicy, handle
from medilens_worker.pipeline.state import DocStatus, StatusRepo
from medilens_worker.queue.memory import InMemoryQueue

PII = ("Nguyen Van An", "012345678901", "an@example.test")  # synthetic


def _run(caplog, handler, body):
    q, st, store = InMemoryQueue(), StatusRepo(), InMemoryIdempotencyStore()
    reg = {"document.validate": JobSpec(handler, DocStatus.UPLOADED, DocStatus.VALIDATED)}
    q.send(body)
    outcomes = []
    with caplog.at_level(logging.DEBUG):
        for _ in range(3):
            msg = q.receive()
            if msg:
                outcomes.append(handle(q, msg, st, store, RetryPolicy(max_attempts=2), reg))
            q.make_all_visible()
    return outcomes


def _assert_clean(caplog):
    assert caplog.records, "the worker should log something for the scan to mean anything"
    dump = caplog.text + "".join(repr(r.args) + str(r.exc_info) for r in caplog.records)
    for secret in PII:
        assert secret not in dump


def test_handler_failure_logs_no_exception_text(caplog):
    def boom(ctx):
        raise RuntimeError(" ".join(PII))

    body = json.dumps({"type": "document.validate", "documentId": "d1", "attempt": 1})
    assert _run(caplog, boom, body) == ["retry", "dlq"]
    _assert_clean(caplog)


def test_poison_and_unknown_messages_log_no_payload_fields(caplog):
    poison = "{not json " + " ".join(PII)
    unknown = json.dumps(
        {"type": "nope", "documentId": "d1", "attempt": 1, "patientName": PII[0], "ocr": PII[1]}
    )
    _run(caplog, lambda c: None, poison)
    _run(caplog, lambda c: None, unknown)
    _assert_clean(caplog)
