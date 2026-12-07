"""R9-F1 `ct.intake`: flag, reason codes and an end-to-end run on a tiny synthetic ZIP."""

import io
import json
import zipfile

import boto3
import numpy as np
import pytest
from medilens_worker.imaging.segment import (
    CtDisabledError,
    SegmentationResult,
    SegmenterUnavailableError,
)
from medilens_worker.imaging.synthetic import make_ct_slice
from medilens_worker.jobs import ct_intake
from medilens_worker.jobs.registry import REGISTRY
from medilens_worker.ocr.service import InMemoryPageStore
from medilens_worker.pipeline.idempotency import InMemoryIdempotencyStore
from medilens_worker.pipeline.runner import handle
from medilens_worker.pipeline.state import DocStatus, StatusRepo
from medilens_worker.queue.events import InMemoryEventSink
from medilens_worker.queue.memory import InMemoryQueue
from medilens_worker.storage.s3 import S3PageStore
from moto import mock_aws
from pydicom.uid import generate_uid

DOC = "11111111-1111-4111-8111-111111111111"
KEY = f"quarantine/{DOC}/{DOC}"
NAME = "Nguyen Van Test"


class CleanOcr:
    def check(self, ds):
        return "clean"


SERIES = generate_uid()


def slice_bytes(index: int = 0) -> bytes:
    ds = make_ct_slice(SERIES, index)
    ds.StudyInstanceUID = generate_uid()
    ds.ImageType, ds.BurnedInAnnotation = ["ORIGINAL", "PRIMARY"], "NO"
    ds.PatientName, ds.PatientID = NAME, "FAKE-001"
    buf = io.BytesIO()
    ds.save_as(buf, enforce_file_format=True)
    return buf.getvalue()


def make_zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")
    monkeypatch.setenv("WORKER_CT_DEID_SALT", "test-salt-not-a-secret")
    monkeypatch.setattr(ct_intake, "BURNED_IN_OCR", CleanOcr())


def store_with(data: bytes) -> InMemoryPageStore:
    s = InMemoryPageStore()
    s.uploads[KEY] = data
    return s


def test_flag_off_refuses(monkeypatch):
    monkeypatch.delenv("WORKER_CT_ENABLED", raising=False)
    with pytest.raises(CtDisabledError):
        ct_intake.run_ct_intake(DOC, {"storageKey": KEY}, store_with(b""))


def test_end_to_end_on_a_tiny_synthetic_zip(on):
    zbytes = make_zip({"a/1.dcm": slice_bytes(), "a/2.dcm": slice_bytes(1)})
    assert ct_intake.run_ct_intake(DOC, {"storageKey": KEY}, store_with(zbytes)) == 2


@pytest.mark.parametrize(
    ("files", "reason"),
    [
        ({"x.dcm": b"not dicom at all" * 50}, "ct_invalid_series"),
        ({"../evil.dcm": b"x"}, "ct_unsafe_path"),
        ({}, "ct_empty_series"),
    ],
)
def test_failures_are_non_retryable_with_stable_reason(on, files, reason):
    with pytest.raises(ct_intake.NonRetryable) as e:
        ct_intake.run_ct_intake(DOC, {"storageKey": KEY}, store_with(make_zip(files)))
    assert e.value.reason == reason


def test_truncated_dicom_is_rejected_with_fixed_reason(on):
    zbytes = make_zip({"1.dcm": slice_bytes()[:150]})
    with pytest.raises(ct_intake.NonRetryable) as e:
        ct_intake.run_ct_intake(DOC, {"storageKey": KEY}, store_with(zbytes))
    assert e.value.reason == "ct_invalid_series"
    assert NAME not in str(e.value)


def test_deid_rejection_reports_code_not_tag_values(on, monkeypatch):
    monkeypatch.setattr(ct_intake, "BURNED_IN_OCR", None)  # StubOcr -> not checked -> reject
    with pytest.raises(ct_intake.NonRetryable) as e:
        ct_intake.run_ct_intake(
            DOC, {"storageKey": KEY}, store_with(make_zip({"1.dcm": slice_bytes()}))
        )
    assert e.value.reason == "deid_ocr_not_checked"
    assert NAME not in str(e.value)


def test_runner_marks_failed_with_reason_and_does_not_chain(on):
    q, st, store, ev = (
        InMemoryQueue(),
        StatusRepo(),
        InMemoryIdempotencyStore(),
        InMemoryEventSink(),
    )
    from medilens_worker.ocr import service

    page_store = store_with(make_zip({"1.dcm": b"garbage" * 100}))
    service._store = page_store  # restored below
    try:
        q.send(
            json.dumps({"type": "ct.intake", "documentId": DOC, "storageKey": KEY, "attempt": 1})
        )
        assert handle(q, q.receive(), st, store, registry=REGISTRY, events=ev) == "terminal"
    finally:
        service._store = InMemoryPageStore()
    assert st.get(DOC) == DocStatus.FAILED and st.reasons[DOC] == "ct_invalid_series"
    assert q.receive() is None  # no document.preprocess chained


def test_job_is_registered_and_does_not_chain():
    spec = REGISTRY["ct.intake"]
    assert spec.src == DocStatus.UPLOADED and spec.chain is False


# --- R10-02: persisted outputs and the mesh manifest (fake segmenter) ---


class FakeSegmenter:
    def __init__(self, tmp_path, stub=False, fail=False, labels=("liver", "unknown_label")):
        self.tmp, self.stub, self.fail, self.labels = tmp_path, stub, fail, labels
        self.dirs = []

    def segment(self, volume, task="total"):
        if self.fail:
            raise SegmenterUnavailableError("TotalSegmentator not found on PATH")
        self.dirs.append(sorted(p.name for p in volume.iterdir()))
        z, y, x = np.indices((12, 12, 12))
        masks = {}
        for label in self.labels:
            f = self.tmp / f"{label}.npy"
            np.save(f, ((z - 6) ** 2 + (y - 6) ** 2 + (x - 6) ** 2) <= 16)
            masks[label] = str(f)
        return SegmentationResult(masks, "fake", "1", stub=self.stub)


def run(store=None, segmenter=None, emit=None):
    store = store or store_with(make_zip({"a/1.dcm": slice_bytes(), "a/2.dcm": slice_bytes(1)}))
    return ct_intake.run_ct_intake(DOC, {"storageKey": KEY}, store, segmenter, emit), store


def status_of(store):
    return json.loads(store.ct[f"ct/{DOC}/status.json"])["segmentation"]


def test_slices_persisted_deidentified_under_document_prefix_without_segmenter(on):
    n, store = run()
    assert n == 2
    assert sorted(store.ct) == [
        f"ct/{DOC}/slices/00000.dcm",
        f"ct/{DOC}/slices/00001.dcm",
        f"ct/{DOC}/status.json",
    ]
    assert all(NAME.encode() not in v for v in store.ct.values())
    assert status_of(store) == "segmentation_unavailable"
    assert KEY in store.uploads  # quarantine original untouched


def test_real_segmentation_writes_validated_manifest_and_glb(on, tmp_path):
    seg = FakeSegmenter(tmp_path)
    _, store = run(segmenter=seg)
    assert seg.dirs == [["00000.dcm", "00001.dcm"]]  # segmenter sees de-identified slices only
    assert json.loads(store.ct[f"ct/{DOC}/manifest.json"]) == {
        "mesh_regions": ["liver"],
        "provenance": "segmentation",
        "model": "fake",
        "version": "1",
    }
    assert f"ct/{DOC}/mesh.glb" in store.ct
    assert status_of(store) == "segmented"


@pytest.mark.parametrize("kind", ["stub", "fail", "unmapped"])
def test_stub_failed_or_unmapped_segmentation_never_writes_manifest(on, tmp_path, kind):
    labels = ("unknown_label",) if kind == "unmapped" else ("liver",)
    seg = FakeSegmenter(tmp_path, stub=kind == "stub", fail=kind == "fail", labels=labels)
    n, store = run(segmenter=seg)
    assert n == 2 and f"ct/{DOC}/manifest.json" not in store.ct
    assert status_of(store) == "segmentation_failed"
    assert f"ct/{DOC}/mesh.glb" not in store.ct
    assert f"ct/{DOC}/slices/00000.dcm" in store.ct  # slices still persisted


def test_retry_is_idempotent(on, tmp_path):
    _, store = run(segmenter=FakeSegmenter(tmp_path))
    first = dict(store.ct)
    run(store, FakeSegmenter(tmp_path))
    assert store.ct == first and f"ct/{DOC}/manifest.json" in first


def test_mesh_ready_emitted_only_after_real_segmentation(on, tmp_path):
    sink = InMemoryEventSink()
    run(segmenter=FakeSegmenter(tmp_path), emit=sink)
    assert sink.events == [
        {
            "event": "ct.mesh_ready",
            "version": 1,
            "documentId": DOC,
            "manifestKey": f"ct/{DOC}/manifest.json",
        }
    ]
    run(emit=sink)  # no segmenter
    run(segmenter=FakeSegmenter(tmp_path, stub=True), emit=sink)
    run(segmenter=FakeSegmenter(tmp_path, fail=True), emit=sink)
    run(segmenter=FakeSegmenter(tmp_path))  # no emitter: no crash
    assert len(sink.events) == 1


# --- SEC-AP-07a follow-up (R17-22): read exactly the version that was checked ---
PIN_GOOD = make_zip({"a/1.dcm": slice_bytes(), "a/2.dcm": slice_bytes(1)})
PIN_EVIL = make_zip({"a/1.dcm": slice_bytes()})  # replacement: one slice only


@pytest.fixture
def s3_ct(monkeypatch):
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(k, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")
    monkeypatch.setenv("WORKER_CT_DEID_SALT", "test-salt-not-a-secret")
    monkeypatch.setattr(ct_intake, "BURNED_IN_OCR", CleanOcr())
    with mock_aws():
        c = boto3.client("s3")
        for b in ("raw", "processed"):
            c.create_bucket(Bucket=b)
        c.put_bucket_versioning(Bucket="raw", VersioningConfiguration={"Status": "Enabled"})
        c.put_object(Bucket="raw", Key=KEY, Body=PIN_GOOD)
        yield c


class OverwriteAfterHead(S3PageStore):
    def upload_info(self, key):
        info = super().upload_info(key)
        self._c.put_object(Bucket=self._raw_b, Key=key, Body=PIN_EVIL)  # new, unchecked version
        return info


def test_happy_path(s3_ct):
    store = S3PageStore("processed", raw_bucket="raw")
    assert ct_intake.run_ct_intake(DOC, {"storageKey": KEY}, store) == 2


def test_overwrite_after_head_is_not_ingested(s3_ct):
    store = OverwriteAfterHead("processed", raw_bucket="raw")
    assert ct_intake.run_ct_intake(DOC, {"storageKey": KEY}, store) == 2  # not the 1-slice PIN_EVIL


def test_unversioned_bucket_fails_closed(s3_ct):
    s3_ct.put_bucket_versioning(Bucket="raw", VersioningConfiguration={"Status": "Suspended"})
    s3_ct.put_object(Bucket="raw", Key=KEY, Body=PIN_GOOD)
    store = S3PageStore("processed", raw_bucket="raw")
    with pytest.raises(ct_intake.CtIntakeRejected) as e:
        ct_intake.run_ct_intake(DOC, {"storageKey": KEY}, store)
    assert e.value.reason == "object_version_missing"


def scanned(tag):
    store = store_with(make_zip({"a/1.dcm": slice_bytes(), "a/2.dcm": slice_bytes(1)}))
    if tag:
        store.scan[KEY] = tag
    return store


def test_scan_gate_on_rejects_threat_and_ingests_nothing(on, monkeypatch):
    monkeypatch.setenv("WORKER_REQUIRE_MALWARE_SCAN", "true")
    store = scanned("THREATS_FOUND")  # EICAR-tagged
    with pytest.raises(ct_intake.CtIntakeRejected) as e:
        run(store)
    assert e.value.reason == "malware_detected"
    assert store.ct == {}


def test_scan_gate_on_clean_is_ingested(on, monkeypatch):
    monkeypatch.setenv("WORKER_REQUIRE_MALWARE_SCAN", "true")
    n, _ = run(scanned("NO_THREATS_FOUND"))
    assert n == 2


def test_scan_gate_on_pending_is_retryable(on, monkeypatch):
    from medilens_worker.intake.validate import ScanPending

    monkeypatch.setenv("WORKER_REQUIRE_MALWARE_SCAN", "true")
    store = scanned(None)
    with pytest.raises(ScanPending, match="malware_scan_pending"):
        run(store)
    assert store.ct == {}


def test_scan_gate_off_ignores_tag(on, monkeypatch):
    monkeypatch.delenv("WORKER_REQUIRE_MALWARE_SCAN", raising=False)
    n, _ = run(scanned("THREATS_FOUND"))
    assert n == 2
