"""SEC-DP-06: background loops must not log exception text (a DB error can quote row values)."""

import logging

import pytest
from medilens.shared import api_events_consumer, outbox_relay

PII = "Nguyen Van An 012345678901"  # synthetic


class FakeSqs:
    def receive_message(self, **_):
        return {"Messages": [{"MessageId": "m1", "Body": "{}", "ReceiptHandle": "r"}]}

    def delete_message(self, **_):
        raise AssertionError("a failed message must stay on the queue")


def test_consumer_apply_failure_logs_no_exception_text(monkeypatch, caplog):
    def boom(*_a, **_k):
        raise RuntimeError(f"duplicate key (patient_name)=({PII})")

    monkeypatch.setattr(api_events_consumer, "handle", boom)
    with caplog.at_level(logging.DEBUG):
        assert api_events_consumer.consume_once(FakeSqs(), "q", None) == 0
    assert "m1" in caplog.text and "failed" in caplog.text
    assert PII not in caplog.text and "012345678901" not in caplog.text


def test_outbox_relay_failure_logs_no_exception_text(monkeypatch, caplog):
    def boom(*_a, **_k):
        raise RuntimeError(f"payload for {PII}")

    monkeypatch.setattr(outbox_relay, "relay_once", boom)

    def stop(_seconds):
        raise KeyboardInterrupt  # ends the infinite loop after one failed iteration

    monkeypatch.setattr(outbox_relay.time, "sleep", stop)
    monkeypatch.setenv("DATABASE_URL", "x")
    monkeypatch.setenv("WORKER_QUEUE_URL", "x")
    monkeypatch.setattr("medilens.core.db.make_engine", lambda _u: None)
    monkeypatch.setattr("medilens.core.db.assert_rls_enforced", lambda *_a: None)
    monkeypatch.setattr(outbox_relay, "sqs_publisher", lambda _u: None)
    with caplog.at_level(logging.DEBUG), pytest.raises(KeyboardInterrupt):
        outbox_relay.main()
    assert "outbox relay iteration failed" in caplog.text
    assert PII not in caplog.text and "012345678901" not in caplog.text
