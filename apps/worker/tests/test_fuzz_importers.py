"""Property-based fuzz of FHIR / PDF text-layer / DOCX importers and upload validation (R13-01).

Fail closed: only the documented rejection types, never another exception. Synthetic data only;
derandomize=True, modest max_examples.
"""

import io
import json
import zipfile

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from medilens_worker.importers.docx import DocxRejected, extract_docx_text
from medilens_worker.importers.fhir import MAX_DEPTH, MAX_ENTRIES, FhirRejected, map_fhir_bundle
from medilens_worker.importers.pdf_text import extract_text_layer
from medilens_worker.intake.validate import DOCX, FHIR_JSON, Rejected, sniff_mime, validate_upload
from medilens_worker.ocr.service import InMemoryPageStore

FUZZ = settings(derandomize=True, max_examples=150, deadline=None)
KEY = "quarantine/p1/d1"

JSON = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False) | st.text(max_size=8),
    lambda c: st.lists(c, max_size=4) | st.dictionaries(st.text(max_size=8), c, max_size=4),
    max_leaves=25,
)
CC = st.fixed_dictionaries(
    {},
    optional={
        "text": JSON,
        "coding": st.lists(st.dictionaries(st.text(max_size=6), JSON, max_size=3), max_size=3),
    },
)
RES = st.fixed_dictionaries(
    {"resourceType": st.sampled_from(["Condition", "Observation", "Procedure", "Patient", "X"])},
    optional={
        "code": CC | JSON,
        "bodySite": st.lists(CC, max_size=2) | JSON,
        "valueQuantity": JSON,
        "referenceRange": JSON,
    },
)
BUNDLE = st.fixed_dictionaries(
    {"resourceType": st.just("Bundle"), "type": st.sampled_from(["collection", "document", "x"])},
    optional={
        "entry": st.lists(st.fixed_dictionaries({}, optional={"resource": RES | JSON}), max_size=6)
        | JSON
    },
)


def fhir(data: bytes) -> None:
    try:
        map_fhir_bundle(data, "doc-1")
    except FhirRejected:
        pass


# --- FHIR -------------------------------------------------------------------------------------


@FUZZ
@given(st.binary(max_size=500))
def test_fhir_random_bytes(data):
    fhir(data)


@FUZZ
@given(BUNDLE)
def test_fhir_structured_json(bundle):
    fhir(json.dumps(bundle).encode())


@FUZZ
@given(st.integers(0, 40_000), st.sampled_from(["[", '{"a":']))
def test_fhir_deep_nesting_rejected(depth, opener):
    close = "]" if opener == "[" else "}"
    body = (opener * depth + "1" + close * depth).encode()
    try:
        map_fhir_bundle(body, "d")
    except FhirRejected as e:
        assert e.reason in {"fhir_too_deep", "fhir_invalid_structure", "fhir_invalid_json"}
    else:
        raise AssertionError("a bare nested value is not a Bundle")


@pytest.mark.parametrize("depth", [MAX_DEPTH + 1, 100_000])
def test_fhir_bundle_nested_beyond_cap(depth):
    inner = "[" * depth + "]" * depth
    data = ('{"resourceType":"Bundle","type":"collection","x":' + inner + "}").encode()
    with pytest.raises(FhirRejected) as e:
        map_fhir_bundle(data, "d")
    assert e.value.reason == "fhir_too_deep"


def test_fhir_oversized_and_entry_cap():
    with pytest.raises(FhirRejected) as e:
        map_fhir_bundle(b" " * (5 * 1024 * 1024 + 1), "d")
    assert e.value.reason == "fhir_too_large"
    entries = [{"resource": {"resourceType": "Patient"}}] * (MAX_ENTRIES + 1)
    body = json.dumps({"resourceType": "Bundle", "type": "collection", "entry": entries}).encode()
    with pytest.raises(FhirRejected) as e:
        map_fhir_bundle(body, "d")
    assert e.value.reason == "fhir_too_many_entries"


@FUZZ
@given(st.sampled_from(["NaN", "Infinity", "-Infinity"]))
def test_fhir_non_standard_constants_rejected(const):
    with pytest.raises(FhirRejected):
        map_fhir_bundle(
            f'{{"resourceType":"Bundle","type":"collection","x":{const}}}'.encode(), "d"
        )


# --- PDF text layer ---------------------------------------------------------------------------

PDF = (
    b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"
)


def pdf_text(data: bytes) -> None:
    try:
        extract_text_layer(data)
    except Rejected:
        pass


@FUZZ
@given(st.binary(max_size=800))
def test_pdf_random_bytes(data):
    pdf_text(b"%PDF-1.4\n" + data)


@FUZZ
@given(
    st.integers(0, len(PDF)),
    st.lists(st.tuples(st.integers(0, len(PDF) - 1), st.integers(0, 255)), max_size=5),
)
def test_pdf_truncated_and_flipped(cut, flips):
    d = bytearray(PDF)
    for i, v in flips:
        d[i] = v
    pdf_text(bytes(d[:cut]))


# --- DOCX -------------------------------------------------------------------------------------


def docx_bytes(parts: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in parts.items():
            z.writestr(n, b)
    return buf.getvalue()


W = b'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
DOC_OK = docx_bytes(
    {
        "[Content_Types].xml": b"<Types/>",
        "word/document.xml": b"<w:document "
        + W
        + b"><w:body><w:p><w:r><w:t>hi</w:t></w:r></w:p></w:body></w:document>",
    }
)


def docx(data: bytes) -> None:
    try:
        extract_docx_text(data)
    except DocxRejected:
        pass


@FUZZ
@given(st.binary(max_size=800))
def test_docx_random_bytes(data):
    docx(data)


@FUZZ
@given(
    st.integers(0, len(DOC_OK)),
    st.lists(st.tuples(st.integers(0, len(DOC_OK) - 1), st.integers(0, 255)), max_size=5),
)
def test_docx_truncated_and_flipped(cut, flips):
    d = bytearray(DOC_OK)
    for i, v in flips:
        d[i] = v
    docx(bytes(d[:cut]))


@FUZZ
@given(st.binary(max_size=300))
def test_docx_random_xml_parts(xml):
    docx(docx_bytes({"[Content_Types].xml": xml, "word/document.xml": xml}))


@FUZZ
@given(st.sampled_from(["../x", "/x", "a\\b", "C:x", "word/../../x"]))
def test_docx_unsafe_names_rejected(name):
    with pytest.raises(DocxRejected):
        extract_docx_text(docx_bytes({"[Content_Types].xml": b"<Types/>", name: b"x"}))


def test_docx_dtd_and_bomb_rejected():
    xml = b'<!DOCTYPE d [<!ENTITY a "aaaa">]><w:document ' + W + b">&a;</w:document>"
    with pytest.raises(DocxRejected) as e:
        extract_docx_text(
            docx_bytes({"[Content_Types].xml": b"<Types/>", "word/document.xml": xml})
        )
    assert e.value.reason == "docx_dtd"
    with pytest.raises(DocxRejected) as e:
        extract_docx_text(
            docx_bytes({"[Content_Types].xml": b"<Types/>", "word/document.xml": b"0" * 5_000_000})
        )
    assert e.value.reason == "docx_zip_bomb"


# --- upload validation: declared MIME vs real bytes -------------------------------------------


@FUZZ
@given(
    st.binary(max_size=300),
    st.sampled_from(
        ["image/png", "image/jpeg", "application/pdf", DOCX, FHIR_JSON, "text/html", ""]
    ),
)
def test_validate_upload_fails_closed(data, mime):
    store = InMemoryPageStore()
    store.uploads[KEY] = data
    msg = {"type": "document.validate", "documentId": "d1", "storageKey": KEY, "mime": mime}
    try:
        validate_upload("d1", msg, store, require_scan=False)
    except Rejected as e:
        if sniff_mime(data[:12]) not in (None, mime):
            assert e.reason == "mime_mismatch"
    else:
        assert sniff_mime(data[:12]) == mime
