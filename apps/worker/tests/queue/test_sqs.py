"""SqsQueue against moto's in-process SQS (no network, no real time)."""

import boto3
import pytest
from medilens_worker.queue.sqs import SqsQueue
from moto import mock_aws


@pytest.fixture(autouse=True)
def _aws_env(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-southeast-1")


@pytest.fixture
def env():
    with mock_aws():
        c = boto3.client("sqs")
        q = c.create_queue(QueueName="jobs", Attributes={"VisibilityTimeout": "30"})["QueueUrl"]
        d = c.create_queue(QueueName="jobs-dlq")["QueueUrl"]
        yield c, q, d, SqsQueue(q, d, wait_seconds=0)


def _attr(c, url, name):
    return int(c.get_queue_attributes(QueueUrl=url, AttributeNames=["All"])["Attributes"][name])


def test_receive_on_empty_queue_returns_none(env):
    assert env[3].receive() is None


def test_send_then_receive_round_trips_body_and_receipt(env):
    q = env[3]
    q.send('{"doc":"d1"}')
    msg = q.receive()
    assert msg is not None and msg.body == '{"doc":"d1"}' and msg.receipt


def test_received_message_is_invisible_until_acked_then_gone(env):
    c, url, _, q = env
    q.send("a")
    msg = q.receive()
    assert q.receive() is None  # in flight
    assert _attr(c, url, "ApproximateNumberOfMessagesNotVisible") == 1
    q.ack(msg)
    assert _attr(c, url, "ApproximateNumberOfMessagesNotVisible") == 0
    assert _attr(c, url, "ApproximateNumberOfMessages") == 0


def test_send_with_delay_hides_message_and_caps_delay_at_900(env):
    c, url, _, q = env
    q.send("later", delay_seconds=5)
    assert q.receive() is None
    assert _attr(c, url, "ApproximateNumberOfMessagesDelayed") == 1
    q.send("capped", delay_seconds=10_000)  # SQS rejects >900; the wrapper must clamp
    assert _attr(c, url, "ApproximateNumberOfMessagesDelayed") == 2


def test_extend_visibility_to_zero_makes_message_receivable_again(env):
    q = env[3]
    q.send("a")
    msg = q.receive()
    q.extend_visibility(msg, 0)
    again = q.receive()
    assert again is not None and again.body == "a"


def test_send_dlq_moves_body_with_truncated_reason_and_acks_original(env):
    c, url, dlq, q = env
    q.send("poison")
    msg = q.receive()
    q.send_dlq(msg, "x" * 500)
    got = c.receive_message(QueueUrl=dlq, MessageAttributeNames=["All"], MaxNumberOfMessages=1)[
        "Messages"
    ][0]
    assert got["Body"] == "poison"
    assert got["MessageAttributes"]["reason"]["StringValue"] == "x" * 200
    assert _attr(c, url, "ApproximateNumberOfMessagesNotVisible") == 0


def test_endpoint_url_is_passed_to_the_client(monkeypatch):
    seen = {}

    def fake_client(name, **kw):
        seen.update(name=name, **kw)
        return object()

    monkeypatch.setattr("medilens_worker.queue.sqs.boto3.client", fake_client)
    SqsQueue("u", "d", endpoint_url="http://localstack:4566")
    assert seen == {"name": "sqs", "endpoint_url": "http://localstack:4566"}
