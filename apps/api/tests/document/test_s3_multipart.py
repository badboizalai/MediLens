"""S3Storage multipart adapter (S21-T206b) against botocore Stubber: no network, no AWS."""

from collections.abc import Iterator
from urllib.parse import parse_qs, urlparse

import boto3
import pytest
from botocore.client import Config
from botocore.stub import Stubber
from medilens.modules.document.infra.s3_storage import S3Storage, StorageSettings

BUCKET = "medilens-test-quarantine"
KEY = "quarantine/00000000-0000-0000-0000-000000000001/00000000-0000-0000-0000-000000000002"


@pytest.fixture
def s3() -> Iterator[tuple[S3Storage, Stubber]]:
    client = boto3.client(
        "s3",
        region_name="ap-southeast-1",
        aws_access_key_id="x",
        aws_secret_access_key="x",
        config=Config(signature_version="s3v4"),  # as in S3Storage
    )
    with Stubber(client) as stub:
        yield S3Storage(StorageSettings(bucket=BUCKET), client), stub
        stub.assert_no_pending_responses()


def test_start_multipart_leaves_encryption_to_the_bucket_cmk(
    s3: tuple[S3Storage, Stubber],
) -> None:
    # "aws:kms" without a key id would use the AWS managed aws/s3 key, not the quarantine CMK
    storage, stub = s3
    stub.add_response(
        "create_multipart_upload",
        {"UploadId": "u1"},
        {"Bucket": BUCKET, "Key": KEY, "ContentType": "application/zip"},
    )
    assert storage.start_multipart(KEY, "application/zip") == "u1"


def test_presign_part_signs_size(s3: tuple[S3Storage, Stubber]) -> None:
    storage, _ = s3
    url = storage.presign_part(KEY, "u1", 3, 1234, 3600)
    q = parse_qs(urlparse(url).query)
    assert q["uploadId"] == ["u1"] and q["partNumber"] == ["3"]
    assert "content-length" in q["X-Amz-SignedHeaders"][0]
    assert KEY in url


def _open_upload(stub: Stubber, key: str = KEY) -> None:
    stub.add_response(
        "list_multipart_uploads",
        {"Uploads": [{"Key": key, "UploadId": "u1"}]},
        {"Bucket": BUCKET, "Prefix": KEY},
    )


def test_complete_uses_the_stored_parts(s3: tuple[S3Storage, Stubber]) -> None:
    storage, stub = s3
    _open_upload(stub)
    stub.add_response(
        "list_parts",
        {"Parts": [{"PartNumber": 1, "ETag": '"a"'}, {"PartNumber": 2, "ETag": '"b"'}]},
        {"Bucket": BUCKET, "Key": KEY, "UploadId": "u1"},
    )
    stub.add_response(
        "complete_multipart_upload",
        {},
        {
            "Bucket": BUCKET,
            "Key": KEY,
            "UploadId": "u1",
            "MultipartUpload": {
                "Parts": [{"PartNumber": 1, "ETag": '"a"'}, {"PartNumber": 2, "ETag": '"b"'}]
            },
        },
    )
    assert storage.complete_multipart(KEY) is True


def test_complete_without_upload_or_parts_is_false(s3: tuple[S3Storage, Stubber]) -> None:
    storage, stub = s3
    _open_upload(stub, KEY + "-longer")  # a prefix match for another key does not count
    assert storage.complete_multipart(KEY) is False
    _open_upload(stub)
    stub.add_response("list_parts", {"Parts": []}, {"Bucket": BUCKET, "Key": KEY, "UploadId": "u1"})
    assert storage.complete_multipart(KEY) is False


def test_complete_lost_race_is_false(s3: tuple[S3Storage, Stubber]) -> None:
    storage, stub = s3
    _open_upload(stub)
    stub.add_client_error("list_parts", "NoSuchUpload", http_status_code=404)
    assert storage.complete_multipart(KEY) is False


def test_abort(s3: tuple[S3Storage, Stubber]) -> None:
    storage, stub = s3
    _open_upload(stub)
    stub.add_response(
        "abort_multipart_upload", {}, {"Bucket": BUCKET, "Key": KEY, "UploadId": "u1"}
    )
    storage.abort_multipart(KEY)
