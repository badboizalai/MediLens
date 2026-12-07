"""Structure-aware fuzz of the PDF text-layer importer and its intake gate (R13-X02).

Starts from VALID synthetic PDFs built in-test and mutates structure (page tree, actions,
encryption, xref, streams). Fail closed: valid text, None (route to OCR) or `Rejected`; never
another exception, never over the time/memory budget. Synthetic data only; derandomized.
"""

import io
import time
import tracemalloc
import zlib

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from medilens_worker.importers.pdf_text import extract_text_layer
from medilens_worker.intake.validate import MAX_PDF_PAGES, Rejected, _check_pdf

BUDGET_S = 2.0
MAX_PEAK = 200 * 1024 * 1024
FUZZ = settings(derandomize=True, max_examples=60, deadline=None)
TEXT = "Synthetic discharge note: stable condition, follow up in clinic next month."


def guarded(fn, *args):
    """Run fn under a time and tracemalloc budget; return its result or the Rejected reason."""
    tracemalloc.start()
    t0 = time.perf_counter()
    try:
        return fn(*args)
    except Rejected as e:
        return e.reason
    finally:
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert time.perf_counter() - t0 < BUDGET_S, "time budget exceeded"
        assert peak < MAX_PEAK, f"peak {peak} bytes"


def build(objs: dict[int, bytes], trailer: bytes = b"/Root 1 0 R", xref_ok: bool = True) -> bytes:
    out = io.BytesIO()
    out.write(b"%PDF-1.7\n")
    offs = {}
    for n, body in sorted(objs.items()):
        offs[n] = out.tell()
        out.write(b"%d 0 obj\n%s\nendobj\n" % (n, body))
    size = max(objs) + 1
    xref = out.tell() if xref_ok else 7
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % size)
    for n in range(1, size):
        out.write(b"%010d 00000 n \n" % offs.get(n, 0))
    out.write(b"trailer\n<</Size %d %s>>\nstartxref\n%d\n%%%%EOF\n" % (size, trailer, xref))
    return out.getvalue()


def stream(content: bytes, extra: bytes = b"", length: int | None = None) -> bytes:
    n = len(content) if length is None else length
    return b"<</Length %d %s>>\nstream\n%s\nendstream" % (n, extra, content)


def page_content(tr: int | None = None, text: str = TEXT) -> bytes:
    mode = b"" if tr is None else b"%d Tr " % tr
    return b"BT /F1 12 Tf %s72 700 Td (%s) Tj ET" % (mode, text.encode())


def doc(
    content: bytes | None = None,
    catalog_extra: bytes = b"",
    page_extra: bytes = b"",
    pages_extra: bytes = b"",
    **kw,
) -> bytes:
    content = page_content() if content is None else content
    return build(
        {
            1: b"<</Type/Catalog/Pages 2 0 R %s>>" % catalog_extra,
            2: b"<</Type/Pages/Kids[3 0 R]/Count 1 %s>>" % pages_extra,
            3: b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R"
            b"/Resources<</Font<</F1 5 0 R>>>> %s>>" % page_extra,
            4: stream(content),
            5: b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
        },
        **kw,
    )


def one_page(content_obj: bytes) -> bytes:
    return build(
        {
            1: b"<</Type/Catalog/Pages 2 0 R>>",
            2: b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
            3: b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]/Contents 4 0 R>>",
            4: content_obj,
        }
    )


def test_baseline_valid_pdf_yields_text():
    assert guarded(extract_text_layer, doc()) == [TEXT]
    assert guarded(_check_pdf, doc()) is None


# --- hidden text (R46 / V15-01): any invisible render mode sends the document to OCR ---------


@FUZZ
@given(st.sampled_from([3, 7]), st.booleans())
def test_invisible_render_mode_routes_to_ocr(mode, visible_first):
    vis, hid = page_content(None), page_content(mode)
    content = vis + b"\n" + hid if visible_first else hid + b"\n" + vis
    assert guarded(extract_text_layer, doc(content)) is None


@FUZZ
@given(st.integers(0, 2), st.booleans())
def test_visible_render_modes_pass(mode, q_wrapped):
    c = page_content(mode)
    assert guarded(extract_text_layer, doc(b"q " + c + b" Q" if q_wrapped else c)) == [TEXT]


def test_white_text_is_known_gap():
    # documented shortcut in pdf_text.py (colour not checked); pinned so a change is noticed
    white = b"1 1 1 rg " + page_content()
    assert guarded(extract_text_layer, doc(white)) == [TEXT]


# --- active content anywhere in the graph -----------------------------------------------------

ACTIVE = [
    ("catalog", b"/OpenAction<</S/JavaScript/JS(app.alert(1))>>"),
    ("catalog", b"/OpenAction<</S/Launch/F(calc.exe)>>"),
    ("catalog", b"/AA<</WC<</S/JavaScript/JS(1)>>>>"),
    ("catalog", b"/Names<</EmbeddedFiles<</Names[(a)<</Type/Filespec>>]>>>>"),
    ("catalog", b"/AcroForm<</XFA[(x)]>>"),
    ("page", b"/AA<</O<</S/Launch/F(x)>>>>"),
    ("page", b"/Annots[<</Subtype/Link/A<</S/Launch/F(x)>>>>]"),
    ("page", b"/Annots[<</Subtype/Widget/A<</S/SubmitForm/F(x)>>>>]"),
    ("pages", b"/AA<</O<</S/JavaScript/JS(1)>>>>"),
    ("catalog", b"/OpenAction<</S/Java#53cript/JS(1)>>"),  # hex-escaped name
]
_KW = {"catalog": "catalog_extra", "page": "page_extra", "pages": "pages_extra"}


@pytest.mark.parametrize(("where", "frag"), ACTIVE)
def test_active_content_rejected_everywhere(where, frag):
    assert guarded(extract_text_layer, doc(**{_KW[where]: frag})) == "pdf_active_content"


@FUZZ
@given(st.sampled_from([a[1] for a in ACTIVE if a[0] == "catalog"]), st.integers(0, 100))
def test_active_content_wrapped_in_nesting(frag, depth):
    wrapped = b"/Hide " + b"<</W " * depth + b"1" + b">>" * depth
    r = guarded(extract_text_layer, doc(catalog_extra=wrapped + b" " + frag))
    assert r == "pdf_active_content"


# --- encryption, xref, streams ----------------------------------------------------------------


def test_encrypted_pdf_rejected():
    from pypdf import PdfReader, PdfWriter  # noqa: PLC0415

    w = PdfWriter(clone_from=PdfReader(io.BytesIO(doc())))
    w.encrypt("pw")
    buf = io.BytesIO()
    w.write(buf)
    assert guarded(extract_text_layer, buf.getvalue()) == "pdf_encrypted"
    assert guarded(_check_pdf, buf.getvalue()) == "pdf_uninspectable"


@FUZZ
@given(st.integers(-5, 10**9), st.booleans())
def test_lying_stream_length_and_broken_xref(length, xref_ok):
    objs = {
        1: b"<</Type/Catalog/Pages 2 0 R>>",
        2: b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        3: b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]/Contents 4 0 R>>",
        4: stream(page_content(), length=length),
    }
    guarded(extract_text_layer, build(objs, xref_ok=xref_ok))


@FUZZ
@given(st.binary(max_size=64), st.sampled_from([b"/FlateDecode", b"/LZWDecode", b"/ASCII85Decode"]))
def test_garbage_filtered_stream(junk, flt):
    guarded(extract_text_layer, one_page(stream(junk, b"/Filter " + flt)))


def test_flate_bomb_content_stream_bounded():
    bomb = zlib.compress(b"A" * (150 * 1024 * 1024), 9)  # ~150 kB on disk
    guarded(extract_text_layer, one_page(stream(bomb, b"/Filter/FlateDecode")))


@FUZZ
@given(st.integers(0, 3000), st.sampled_from([b"[", b"<</K "]))
def test_deeply_nested_objects(depth, opener):
    close = b"]" if opener == b"[" else b">>"
    nest = opener * depth + b"1" + close * depth
    r = guarded(extract_text_layer, doc(catalog_extra=b"/Deep " + nest))
    assert r == "pdf_malformed" or r == [TEXT]


# --- page tree --------------------------------------------------------------------------------


def tree(count: bytes, kids: bytes = b"[3 0 R]", parent: bytes = b"2 0 R") -> bytes:
    return build(
        {
            1: b"<</Type/Catalog/Pages 2 0 R>>",
            2: b"<</Type/Pages/Kids %s/Count %s>>" % (kids, count),
            3: b"<</Type/Page/Parent %s/MediaBox[0 0 9 9]>>" % parent,
        }
    )


@FUZZ
@given(st.integers(-(10**12), 10**12))
def test_page_count_any_integer(count):
    guarded(extract_text_layer, tree(b"%d" % count))


@FUZZ
@given(st.sampled_from([b"[2 0 R]", b"[3 0 R 3 0 R 3 0 R]", b"[2 0 R 3 0 R]", b"[1 0 R]"]))
def test_cyclic_kids(kids):
    guarded(extract_text_layer, tree(b"1", kids=kids))


@FUZZ
@given(st.sampled_from([b"3 0 R", b"2 0 R", b"1 0 R", b"99 0 R"]))
def test_cyclic_parent(parent):
    guarded(extract_text_layer, tree(b"1", parent=parent))


@FUZZ
@given(st.integers(1, 3000))
def test_deep_pages_chain(depth):
    objs = {1: b"<</Type/Catalog/Pages 2 0 R>>"}
    for i in range(depth):
        n = 2 + i
        objs[n] = b"<</Type/Pages/Kids[%d 0 R]/Count 1/Parent %d 0 R>>" % (n + 1, n - 1)
    objs[2 + depth] = b"<</Type/Page/Parent %d 0 R/MediaBox[0 0 9 9]>>" % (1 + depth)
    guarded(extract_text_layer, build(objs))


@FUZZ
@given(st.integers(1, 400))
def test_many_flat_pages_cap(n):
    kids = b" ".join(b"%d 0 R" % (3 + i) for i in range(n))
    objs = {
        1: b"<</Type/Catalog/Pages 2 0 R>>",
        2: b"<</Type/Pages/Kids[%s]/Count %d>>" % (kids, n),
    }
    for i in range(n):
        objs[3 + i] = b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]>>"
    data = build(objs)
    if n > MAX_PDF_PAGES:
        assert guarded(extract_text_layer, data) == "pdf_too_many_pages"
        assert guarded(_check_pdf, data) == "too_many_pages"
    else:
        guarded(extract_text_layer, data)


# --- generic structural mutation of a valid file ---------------------------------------------

BASE = doc()


@FUZZ
@given(st.data())
def test_mutated_valid_pdf(data):
    d = bytearray(BASE)
    for _ in range(data.draw(st.integers(1, 6))):
        i = data.draw(st.integers(0, len(d) - 1))
        op = data.draw(st.sampled_from(["flip", "del", "dup"]))
        n = data.draw(st.integers(1, 30))
        if op == "flip":
            d[i] = data.draw(st.integers(0, 255))
        elif op == "del":
            del d[i : i + n]
        else:
            d[i:i] = d[i : i + n]
        if not d:
            d = bytearray(b"%PDF-")
    out = bytes(d)
    guarded(extract_text_layer, out)
    guarded(_check_pdf, out)
