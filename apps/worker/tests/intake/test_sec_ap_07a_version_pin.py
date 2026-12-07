"""SEC-AP-07a / U-06: promote exactly the S3 object version that was scanned and checked."""

import boto3
import pytest
from medilens_worker.intake.validate import Rejected, validate_upload
from medilens_worker.ocr.service import InMemoryPageStore
from medilens_worker.storage.s3 import S3PageStore
from moto import mock_aws

KEY = "quarantine/p1/d1"
TAG = "GuardDutyMalwareScanStatus=NO_THREATS_FOUND"
GOOD = b"%PDF-1.4\n<< /Type /Page >>\ntrailer << /Root 1 0 R >>\nstartxref\n0\n%%EOF\n"
EVIL = GOOD.replace(b"<< /Type /Page >>", b"<< /Type /Page /OpenAction 1 0 R >>")
MSG = {
    "type": "document.validate",
    "documentId": "d1",
    "storageKey": KEY,
    "mime": "application/pdf",
}


@pytest.fixture
def s3(monkeypatch):
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(k, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    with mock_aws():
        c = boto3.client("s3")
        for b in ("raw", "processed"):
            c.create_bucket(Bucket=b)
        c.put_bucket_versioning(Bucket="raw", VersioningConfiguration={"Status": "Enabled"})
        c.put_object(Bucket="raw", Key=KEY, Body=GOOD, Tagging=TAG)
        yield c


class OverwriteAfterScan(S3PageStore):
    """Attacker replaces the object right after the scan/validate step looked at it."""

    def upload_info(self, key):
        info = super().upload_info(key)
        self._c.put_object(Bucket=self._raw_b, Key=key, Body=EVIL)  # new, unscanned version
        return info


def test_overwrite_after_scan_is_not_promoted(s3):
    store = OverwriteAfterScan("processed", raw_bucket="raw")
    validate_upload("d1", MSG, store, require_scan=True)
    assert store.raw_pages("d1") == [GOOD]  # the scanned bytes, never the replacement


def test_happy_path_promotes(s3):
    store = S3PageStore("processed", raw_bucket="raw")
    validate_upload("d1", MSG, store, require_scan=True)
    assert store.raw_pages("d1") == [GOOD]


def test_unversioned_object_fails_closed(s3):
    s3.put_bucket_versioning(Bucket="raw", VersioningConfiguration={"Status": "Suspended"})
    s3.put_object(Bucket="raw", Key=KEY, Body=GOOD, Tagging=TAG)
    store = S3PageStore("processed", raw_bucket="raw")
    with pytest.raises(Rejected) as e:
        validate_upload("d1", MSG, store, require_scan=True)
    assert e.value.reason == "object_version_missing"
    assert store.raw_pages("d1") == []


def test_missing_version_from_store_fails_closed():
    store = InMemoryPageStore()
    store.uploads[KEY] = GOOD
    store.versions[KEY] = None
    with pytest.raises(Rejected) as e:
        validate_upload("d1", MSG, store, require_scan=False)
    assert e.value.reason == "object_version_missing"
