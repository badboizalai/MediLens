"""S3DsrStorage on versioned buckets (R13-D72): erasure removes every version and delete marker,
and its leftover check sees them. botocore Stubber: no network, no AWS."""

from collections.abc import Iterator

import boto3
import pytest
from botocore.stub import Stubber
from medilens.modules.document.infra.s3_storage import S3DsrStorage, StorageSettings

QUARANTINE, PHI = "medilens-test-quarantine", "medilens-test-phi"
PREFIX = "raw/00000000-0000-0000-0000-000000000002/"
KEY = PREFIX + "0000"


@pytest.fixture
def s3() -> Iterator[tuple[S3DsrStorage, Stubber]]:
    client = boto3.client(
        "s3", region_name="ap-southeast-1", aws_access_key_id="x", aws_secret_access_key="x"
    )
    with Stubber(client) as stub:
        yield S3DsrStorage(StorageSettings(bucket=QUARANTINE, pages_bucket=PHI), client), stub
        stub.assert_no_pending_responses()


def test_delete_prefix_removes_current_noncurrent_versions_and_markers(
    s3: tuple[S3DsrStorage, Stubber],
) -> None:
    storage, stub = s3
    stub.add_response("list_multipart_uploads", {}, {"Bucket": QUARANTINE, "Prefix": PREFIX})
    stub.add_response("list_object_versions", {}, {"Bucket": QUARANTINE, "Prefix": PREFIX})
    stub.add_response(
        "list_multipart_uploads",
        {"Uploads": [{"Key": KEY, "UploadId": "u1"}]},
        {"Bucket": PHI, "Prefix": PREFIX},
    )
    stub.add_response("abort_multipart_upload", {}, {"Bucket": PHI, "Key": KEY, "UploadId": "u1"})
    stub.add_response(
        "list_object_versions",
        {
            "Versions": [{"Key": KEY, "VersionId": "v1", "IsLatest": False}],
            "DeleteMarkers": [{"Key": KEY, "VersionId": "m1", "IsLatest": True}],
        },
        {"Bucket": PHI, "Prefix": PREFIX},
    )
    stub.add_response(
        "delete_objects",
        {},
        {
            "Bucket": PHI,
            "Delete": {
                "Objects": [{"Key": KEY, "VersionId": "v1"}, {"Key": KEY, "VersionId": "m1"}]
            },
        },
    )
    storage.delete_prefix(PREFIX)


def test_list_prefix_reports_a_key_that_only_survives_as_a_noncurrent_version(
    s3: tuple[S3DsrStorage, Stubber],
) -> None:
    storage, stub = s3
    stub.add_response("list_object_versions", {}, {"Bucket": QUARANTINE, "Prefix": PREFIX})
    stub.add_response(
        "list_object_versions",
        {
            "Versions": [{"Key": KEY, "VersionId": "v1", "IsLatest": False}],
            "DeleteMarkers": [{"Key": KEY, "VersionId": "m1", "IsLatest": True}],
        },
        {"Bucket": PHI, "Prefix": PREFIX},
    )
    assert storage.list_prefix(PREFIX) == [KEY]  # once, although it has two entries
