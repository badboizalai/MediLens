"""Fast tests against moto (no Docker). Synthetic data only."""

import boto3
import pytest
import reencrypt_bucket as rb
from moto import mock_aws

BUCKET = "phi-test-docs"
BODY = b"synthetic record for Nguyen Van Test"


@pytest.fixture
def env(monkeypatch):
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(k, "test")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-southeast-1")
    with mock_aws():
        s3 = boto3.client("s3")
        kms = boto3.client("kms")
        s3.create_bucket(
            Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": "ap-southeast-1"}
        )
        s3.put_bucket_versioning(Bucket=BUCKET, VersioningConfiguration={"Status": "Enabled"})
        old = kms.create_key()["KeyMetadata"]["KeyId"]
        new = kms.create_key()["KeyMetadata"]["KeyId"]
        for i in range(5):
            s3.put_object(
                Bucket=BUCKET,
                Key=f"docs/{i}.pdf",
                Body=BODY,
                ContentType="application/pdf",
                Metadata={"sha256": f"abc{i}"},
                Tagging="kind=scan",
                ServerSideEncryption="aws:kms",
                SSEKMSKeyId=old,
            )
        yield s3, old, new


def _keys(s3):
    return {
        o["Key"]: s3.head_object(Bucket=BUCKET, Key=o["Key"])
        for o in s3.list_objects_v2(Bucket=BUCKET)["Contents"]
    }


def test_dry_run_writes_nothing(env):
    s3, old, new = env
    before = {k: h["VersionId"] for k, h in _keys(s3).items()}
    res = rb.reencrypt(s3, BUCKET, new)
    assert (res.scanned, res.to_copy, res.copied) == (5, 5, 0)
    after = _keys(s3)
    assert {k: h["VersionId"] for k, h in after.items()} == before
    assert all(rb._key_id(h["SSEKMSKeyId"]) == old for h in after.values())


def test_apply_reencrypts_and_keeps_metadata_then_second_run_is_noop(env):
    s3, _, new = env
    res = rb.reencrypt(s3, BUCKET, new, apply=True)
    assert (res.copied, res.failed) == (5, [])
    for k, h in _keys(s3).items():
        assert rb._key_id(h["SSEKMSKeyId"]) == new
        assert h["ContentType"] == "application/pdf"
        assert h["Metadata"]["sha256"].startswith("abc")
        assert s3.get_object(Bucket=BUCKET, Key=k)["Body"].read() == BODY
    assert s3.get_object_tagging(Bucket=BUCKET, Key="docs/0.pdf")["TagSet"] == [
        {"Key": "kind", "Value": "scan"}
    ]
    versions = s3.list_object_versions(Bucket=BUCKET)["Versions"]
    again = rb.reencrypt(s3, BUCKET, new, apply=True)
    assert (again.skipped, again.copied, again.to_copy) == (5, 0, 0)
    assert s3.list_object_versions(Bucket=BUCKET)["Versions"] == versions


def test_pagination(env, monkeypatch):
    s3, _, new = env
    for i in range(5, 1005):
        s3.put_object(Bucket=BUCKET, Key=f"docs/{i}.pdf", Body=b"x")
    res = rb.reencrypt(s3, BUCKET, new)
    assert res.scanned == 1005 and res.to_copy == 1005


def test_failure_is_counted_and_exit_code_nonzero(env, monkeypatch):
    s3, _, new = env
    real = s3.copy_object

    def flaky(**kw):
        if kw["Key"] == "docs/2.pdf":
            raise rb.ClientError({"Error": {"Code": "AccessDenied", "Message": "x"}}, "CopyObject")
        return real(**kw)

    monkeypatch.setattr(s3, "copy_object", flaky)
    res = rb.reencrypt(s3, BUCKET, new, apply=True)
    assert res.failed == ["docs/2.pdf"] and res.copied == 4

    monkeypatch.setattr(boto3, "client", lambda *a, **k: s3)
    assert rb.main(["--bucket", BUCKET, "--target-key-id", new, "--apply"]) == 1


def test_logs_never_contain_object_body(env, caplog):
    s3, _, new = env
    with caplog.at_level("DEBUG"):
        rb.reencrypt(s3, BUCKET, new, apply=True)
    assert "Nguyen" not in caplog.text
