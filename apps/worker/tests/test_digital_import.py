"""BR-045 wiring: digital records skip OCR (and FHIR skips the LLM); hostile files fail closed.
All files are synthetic and built in-test."""

import io
import json
import zipfile
from pathlib import Path

import pytest
from medilens_worker.extraction import deps as extract_deps
from medilens_worker.extraction.service import Completion
from medilens_worker.importers.fhir import route_unit
from medilens_worker.intake.validate import DOCX, FHIR_JSON
from medilens_worker.jobs.registry import REGISTRY
from medilens_worker.ocr import service as ocr_service
from medilens_worker.ocr.service import InMemoryPageStore
from medilens_worker.pipeline.idempotency import InMemoryIdempotencyStore
from medilens_worker.pipeline.runner import handle
from medilens_worker.pipeline.state import DocStatus, StatusRepo
from medilens_worker.queue.events import InMemoryEventSink
from medilens_worker.queue.memory import InMemoryQueue
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, TextStringObject

DOC = "11111111-1111-4111-8111-111111111111"
KEY = f"quarantine/{DOC}/{DOC}"
FHIR_FIXTURE = (Path(__file__).parent / "fixtures/fhir/cardiology-collection.json").read_bytes()
OCR_STEPS = {"document.preprocess", "document.classify", "document.ocr"}


LINE = "Synthetic record: Nguyen Van Test, chest x-ray normal."
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def make_pdf(texts: list[str], action: str | None = None) -> bytes:
    w = PdfWriter()
    for text in texts:
        page = w.add_blank_page(612, 792)
        font = {"/Type": "/Font", "/Subtype": "/Type1", "/BaseFont": "/Helvetica"}
        font = DictionaryObject({NameObject(k): NameObject(v) for k, v in font.items()})
        f1 = DictionaryObject({NameObject("/F1"): w._add_object(font)})
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): f1})
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode())
        page[NameObject("/Contents")] = w._add_object(stream)
    if action:  # e.g. /OpenAction << /S /JavaScript >> in the catalog
        w._root_object[NameObject("/OpenAction")] = DictionaryObject(
            {NameObject("/S"): NameObject(action), NameObject("/JS"): TextStringObject("x")}
        )
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def make_docx(extra: dict[str, bytes] | None = None) -> bytes:
    ct = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
    files = {
        "[Content_Types].xml": '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
        f'content-types"><Override PartName="/word/document.xml" ContentType="{ct}"/></Types>',
        "word/document.xml": f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>Ket luan: '
        "binh thuong</w:t></w:r></w:p></w:body></w:document>",
        **(extra or {}),
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


class FakeClient:
    def __init__(self) -> None:
        self.calls = 0

    def complete(self, prompt: str, *, max_output_tokens: int = 4096) -> Completion:
        self.calls += 1
        return Completion('{"encounter": {}, "diagnoses": []}', "fake", 0.0)


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setattr(ocr_service, "_store", InMemoryPageStore())
    client, runs = FakeClient(), []

    def load_pages(doc):
        return [p.text for p in ocr_service.get_store().ocr_pages(doc)]

    extract_deps.configure(
        extract_deps.ExtractDeps(
            load_pages=load_pages,
            client=client,
            save_run=runs.append,
            load_run=lambda d: runs[-1] if runs else None,
            emit=lambda e: None,
            unit_for=lambda d: "cardiology",
        )
    )
    yield client, runs
    extract_deps.configure(None)


def run(data: bytes, mime: str, stop_at: set[str] = frozenset()):
    """Drain the real job chain; returns (outcomes, job types seen, status repo)."""
    ocr_service.get_store().uploads[KEY] = data
    q, st, store, ev = (
        InMemoryQueue(),
        StatusRepo(),
        InMemoryIdempotencyStore(),
        InMemoryEventSink(),
    )
    first = {"type": "document.validate", "documentId": DOC, "storageKey": KEY, "mime": mime}
    q.send(json.dumps({**first, "attempt": 1}))
    outcomes, seen = [], []
    while (m := q.receive()) is not None:
        seen.append(json.loads(m.body)["type"])
        if seen[-1] in stop_at:
            break
        outcomes.append(handle(q, m, st, store, registry=REGISTRY, events=ev))
        q.make_all_visible()
    return outcomes, seen, st


def test_text_layer_pdf_skips_ocr_and_reaches_review(env):
    client, runs = env
    outcomes, seen, st = run(make_pdf([LINE]), "application/pdf")
    assert outcomes == ["done"] * 3
    assert not OCR_STEPS & set(seen)  # no OCR job ever enqueued
    assert st.get(DOC) == DocStatus.NEEDS_REVIEW  # user Review still required
    assert client.calls == 1 and runs[0].unit == "cardiology"


def test_scanned_pdf_keeps_ocr_path(env):
    outcomes, seen, st = run(make_pdf(["", ""]), "application/pdf", stop_at={"document.preprocess"})
    assert (outcomes, seen[-1], st.get(DOC)) == (
        ["done"],
        "document.preprocess",
        DocStatus.VALIDATED,
    )


def test_docx_skips_ocr(env):
    client, _ = env
    outcomes, seen, st = run(make_docx(), DOCX)
    assert not OCR_STEPS & set(seen)
    assert st.get(DOC) == DocStatus.NEEDS_REVIEW
    assert "Ket luan" in ocr_service.get_store().ocr_pages(DOC)[0].text


def test_fhir_cardiology_skips_ocr_and_llm(env):
    client, runs = env
    outcomes, seen, st = run(FHIR_FIXTURE, FHIR_JSON)
    assert seen == ["document.validate", "document.finalize"]
    assert client.calls == 0  # BR-045: no LLM for a valid FHIR Bundle
    assert st.get(DOC) == DocStatus.NEEDS_REVIEW  # never auto-confirmed
    assert runs[0].unit == "cardiology"


def _bundle(*codes: str) -> bytes:
    cond = [
        {
            "resource": {
                "resourceType": "Condition",
                "code": {
                    "text": f"Synthetic finding {c}",
                    "coding": [{"system": "http://hl7.org/fhir/sid/icd-10", "code": c}],
                },
            }
        }
        for c in codes
    ]
    patient = {"resource": {"resourceType": "Patient", "name": [{"text": "Nguyen Van Test"}]}}
    return json.dumps(
        {"resourceType": "Bundle", "type": "collection", "entry": [patient, *cond]}
    ).encode()


@pytest.mark.parametrize(
    ("codes", "unit"),
    [
        (("I10", "E11.9"), "cardiology"),
        (("K02.1",), "dental"),
        (("C50.9", "D05.1"), "oncology"),
        (("I10", "K02.1"), None),  # mixed: never pick one
        (("E11.9",), None),
        ((), None),
    ],
)
def test_route_unit(codes, unit):
    from medilens_worker.importers.fhir import map_fhir_bundle

    assert route_unit(map_fhir_bundle(_bundle(*codes), DOC).result) == unit


def test_fhir_non_cardiology_uses_extraction_fallback(env):
    _, runs = env
    outcomes, seen, st = run(_bundle("K02.1"), FHIR_JSON, stop_at={"document.extract"})
    assert (seen[-1], st.get(DOC), runs) == ("document.extract", DocStatus.OCR_DONE, [])
    text = ocr_service.get_store().ocr_pages(DOC)[0].text
    assert "Synthetic finding K02.1" in text and "Nguyen Van Test" not in text


@pytest.mark.parametrize(
    ("data", "mime", "reason"),
    [
        (make_pdf([LINE], "/JavaScript"), "application/pdf", "pdf_active_content"),
        (make_pdf([LINE], "/Launch"), "application/pdf", "pdf_active_content"),
        (make_docx({"word/vbaProject.bin": b"\x00" * 64}), DOCX, "docx_macro"),
        (b'{"resourceType": "Bundle", "type": "transaction"}', FHIR_JSON, "fhir_invalid_structure"),
        (b'{"a":' * 40 + b"1" + b"}" * 40, FHIR_JSON, "fhir_too_deep"),
        (b"{" + b" " * (5 * 1024 * 1024), FHIR_JSON, "fhir_too_large"),
    ],
    ids=[
        "pdf-openaction-js",
        "pdf-openaction-launch",
        "docx-macro",
        "fhir-schema",
        "fhir-deep",
        "fhir-big",
    ],
)
def test_malicious_files_fail_closed(env, data, mime, reason):
    client, runs = env
    outcomes, seen, st = run(data, mime)
    assert outcomes == ["terminal"] and seen == ["document.validate"]  # no retry, no next step
    assert (st.get(DOC), st.reasons[DOC]) == (DocStatus.FAILED, reason)
    assert client.calls == 0 and runs == []


def test_redelivered_validate_after_skip_rechains(env):
    run(make_pdf([LINE]), "application/pdf", stop_at={"document.extract"})
    q, st, store = InMemoryQueue(), StatusRepo(), InMemoryIdempotencyStore()
    st.set(DOC, DocStatus.OCR_DONE)  # crashed after the skip, before the next step was sent
    q.send(json.dumps({"type": "document.validate", "documentId": DOC, "attempt": 1}))
    assert handle(q, q.receive(), st, store, registry=REGISTRY) == "duplicate"
    assert json.loads(q.receive().body)["type"] == "document.extract"


@pytest.mark.parametrize("mime", ["application/pdf", DOCX, FHIR_JSON])
def test_import_digital_runs_parsers_in_the_sandbox(monkeypatch, mime):
    """SEC-AR-09: the job path must go through importers.sandbox, never parse in-process."""
    from medilens_worker.importers import sandbox
    from medilens_worker.intake.digital import import_digital

    def boom(target, data, limits=None):
        raise sandbox.SandboxFailed(sandbox.LIMIT_EXCEEDED)

    monkeypatch.setattr(sandbox, "run_sandboxed", boom)
    store = InMemoryPageStore()
    store.save_raw(DOC, b"not parsed in-process")
    with pytest.raises(sandbox.SandboxFailed, match=sandbox.LIMIT_EXCEEDED):
        import_digital(DOC, mime, store)
