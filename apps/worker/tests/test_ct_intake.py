"""R9-F1 `ct.intake`: flag, reason codes and an end-to-end run on a tiny synthetic ZIP."""

import io
import json
import zipfile

import pytest
from medilens_worker.imaging.segment import CtDisabledError
from medilens_worker.imaging.synthetic import make_ct_slice
from medilens_worker.jobs import ct_intake
from medilens_worker.jobs.registry import REGISTRY
from medilens_worker.ocr.service import InMemoryPageStore
from medilens_worker.pipeline.idempotency import InMemoryIdempotencyStore
from medilens_worker.pipeline.runner import handle
from medilens_worker.pipeline.state import DocStatus, StatusRepo
from medilens_worker.queue.events import InMemoryEventSink
from medilens_worker.queue.memory import InMemoryQueue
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
