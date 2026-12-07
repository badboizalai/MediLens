"""Structure-aware fuzz of the DOCX importer (R13-X02).

Starts from a VALID synthetic package built in-test (zipfile + minimal OOXML) and mutates XML
structure, relationships and zip metadata. Fail closed: paragraph text or `DocxRejected` with a
documented reason; never another exception, never over the time/memory budget. Synthetic data
only; derandomized.
"""

import io
import struct
import time
import tracemalloc
import zipfile

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from medilens_worker.importers.docx import MAX_ENTRIES, DocxRejected, extract_docx_text

BUDGET_S = 2.0
MAX_PEAK = 200 * 1024 * 1024
FUZZ = settings(derandomize=True, max_examples=60, deadline=None)
REASONS = {
    "docx_invalid",
    "docx_dtd",
    "docx_zip_bomb",
    "docx_macro",
    "docx_embedded_object",
    "docx_external_ref",
}
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
RELNS = 'xmlns="http://schemas.openxmlformats.org/package/2006/relationships"'
CT = b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'


def guarded(data: bytes):
    """Return paragraphs or the rejection reason, under a time and tracemalloc budget."""
    tracemalloc.start()
    t0 = time.perf_counter()
    try:
        return extract_docx_text(data)
    except DocxRejected as e:
        assert e.reason in REASONS
        return e.reason
    finally:
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert time.perf_counter() - t0 < BUDGET_S, "time budget exceeded"
        assert peak < MAX_PEAK, f"peak {peak} bytes"


def pkg(body: str | bytes, extra: dict[str, bytes] | None = None, ct: bytes = CT) -> bytes:
    if isinstance(body, str):
        body = f"<w:document {NS}><w:body>{body}</w:body></w:document>".encode()
    parts = {"[Content_Types].xml": ct, "word/document.xml": body, **(extra or {})}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in parts.items():
            z.writestr(n, b)
    return buf.getvalue()


def rels(*targets: tuple[str, str, bool]) -> bytes:
    items = "".join(
        f'<Relationship Id="r{i}" Type="http://x/relationships/{t}" Target="{tg}"'
        + (' TargetMode="External"' if ext else "")
        + "/>"
        for i, (t, tg, ext) in enumerate(targets)
    )
    return f"<Relationships {RELNS}>{items}</Relationships>".encode()


def para(text: str, hidden: str | None = None) -> str:
    rpr = f"<w:rPr><w:{hidden}/></w:rPr>" if hidden else ""
    return f"<w:p><w:r>{rpr}<w:t>{text}</w:t></w:r></w:p>"


def test_baseline_valid_docx():
    assert guarded(pkg(para("alpha") + para("beta"))) == ["alpha", "beta"]


# --- XML structure ----------------------------------------------------------------------------


@FUZZ
@given(st.integers(0, 150_000))
def test_huge_element_nesting(depth):
    guarded(pkg("<w:p>" * depth + "<w:r><w:t>x</w:t></w:r>" + "</w:p>" * depth))


@FUZZ
@given(st.integers(1, 12), st.integers(1, 12))
def test_billion_laughs_rejected_by_dtd_guard(levels, fan):
    ents = '<!ENTITY l0 "lol">' + "".join(
        f'<!ENTITY l{i} "{f"&l{i - 1};" * fan}">' for i in range(1, levels + 1)
    )
    body = f'<?xml version="1.0"?><!DOCTYPE d [{ents}]><w:document {NS}><w:body><w:p><w:r><w:t>&l{levels};</w:t></w:r></w:p></w:body></w:document>'
    assert guarded(pkg(body.encode())) == "docx_dtd"


@pytest.mark.parametrize(
    "dtd",
    [
        '<!DOCTYPE d SYSTEM "http://127.0.0.1/x.dtd">',
        '<!DOCTYPE d [<!ENTITY x SYSTEM "file:///etc/passwd">]>',
        '<!DOCTYPE d [<!ENTITY % p "x">]>',
        "<!DOCTYPE d>",
    ],
)
@pytest.mark.parametrize("part", ["document", "types", "rels"])
def test_dtd_rejected_in_every_part(dtd, part):
    evil = f"{dtd}<Types/>".encode()
    body = f"{dtd}<w:document {NS}><w:body/></w:document>".encode()
    if part == "document":
        assert guarded(pkg(body)) == "docx_dtd"
    elif part == "types":
        assert guarded(pkg(para("x"), ct=evil)) == "docx_dtd"
    else:
        assert guarded(pkg(para("x"), {"word/_rels/document.xml.rels": evil})) == "docx_dtd"


@FUZZ
@given(
    st.sampled_from(["xi:include", "xinclude:include"]),
    st.sampled_from(["/etc/passwd", "x.xml", "http://a/b"]),
)
def test_xinclude_and_xml_base_are_inert(tag, href):
    # stdlib ElementTree does not process XInclude or xml:base: the element is plain text-less XML
    body = (
        f'<w:document {NS} xmlns:xi="http://www.w3.org/2001/XInclude" xmlns:xinclude="http://www.w3.org/2001/XInclude" '
        f'xml:base="{href}"><w:body><{tag} href="{href}" parse="text"/>{para("ok")}</w:body></w:document>'
    )
    assert guarded(pkg(body.encode())) == ["ok"]


@FUZZ
@given(st.integers(0, 3000), st.integers(0, 200))
def test_many_paragraphs_within_limits(n, extra_attrs):
    attrs = "".join(f' a{i}="v"' for i in range(extra_attrs))
    out = guarded(pkg("".join(f"<w:p{attrs}><w:r><w:t>p{i}</w:t></w:r></w:p>" for i in range(n))))
    # repetitive markup can exceed the 100x ratio cap: rejecting it is fail-closed (see report)
    assert out == "docx_zip_bomb" or out == [f"p{i}" for i in range(n)]


@FUZZ
@given(st.lists(st.sampled_from([None, "vanish", "specVanish", "webHidden"]), max_size=40))
def test_hidden_runs_never_reach_output(kinds):
    out = guarded(pkg("".join(para(f"S{i}E", k) for i, k in enumerate(kinds))))
    for i, k in enumerate(kinds):
        assert (f"S{i}E" in out) == (k is None)


def test_hidden_run_nested_textbox_dropped():
    secret = "<w:p><w:r><w:t>SECRET</w:t></w:r></w:p>"
    body = f"<w:p><w:r><w:rPr><w:vanish/></w:rPr>{secret}</w:r><w:r><w:t>shown</w:t></w:r></w:p>"
    out = guarded(pkg(body))
    assert "SECRET" not in "".join(out)
    assert "shown" in "".join(out)


# --- relationships ----------------------------------------------------------------------------

REL_TYPES = [
    "attachedTemplate",
    "oleObject",
    "frame",
    "image",
    "subDocument",
    "externalLink",
    "hyperlink",
    "package",
    "xyz",
]


@FUZZ
@given(
    st.sampled_from(REL_TYPES),
    st.booleans(),
    st.sampled_from(["word/_rels/document.xml.rels", "_rels/.rels", "word/_rels/footer1.xml.rels"]),
)
def test_external_relationships_of_each_type(rtype, external, path):
    out = guarded(pkg(para("x"), {path: rels((rtype, "http://127.0.0.1/a", external))}))
    if external and rtype != "hyperlink":
        assert out == "docx_external_ref"
    else:
        assert out == ["x"]


@pytest.mark.parametrize(
    "name",
    ["word/vbaProject.bin", "word/embeddings/o.bin", "word/activeX/a.xml", "word/oleObject1.bin"],
)
def test_active_parts_rejected(name):
    assert guarded(pkg(para("x"), {name: b"\0"})) in {"docx_macro", "docx_embedded_object"}


@FUZZ
@given(st.sampled_from(["macroEnabled", "vbaProject", "MACROENABLED.main+xml"]))
def test_macro_content_type_rejected(marker):
    ct = f'<Types xmlns="x"><Override PartName="/word/document.xml" ContentType="application/{marker}"/></Types>'
    assert guarded(pkg(para("x"), ct=ct.encode())) == "docx_macro"


# --- zip structure ----------------------------------------------------------------------------


@FUZZ
@given(st.integers(MAX_ENTRIES - 5, MAX_ENTRIES + 20))
def test_entry_count_boundary(n):
    extra = {f"word/p{i}.xml": b"<a/>" for i in range(n - 2)}
    out = guarded(pkg(para("x"), extra))
    assert out == (["x"] if n <= MAX_ENTRIES else "docx_zip_bomb")


def test_lying_header_size_with_large_inflate_is_bounded():
    # central-directory file_size understated: the size/ratio checks trust it, the read must not
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT)
        z.writestr(
            "word/document.xml",
            b"<w:document " + NS.encode() + b">" + b" " * (60 * 1024 * 1024) + b"</w:document>",
        )
    data = bytearray(buf.getvalue())
    cd = data.rfind(b"PK\x01\x02")
    while cd != -1:
        if data[cd + 46 : cd + 46 + 17] == b"word/document.xml":
            struct.pack_into("<I", data, cd + 24, 1000)  # file_size
            break
        cd = data.rfind(b"PK\x01\x02", 0, cd)
    assert cd != -1
    out = guarded(bytes(data))
    assert out in ("docx_invalid", "docx_zip_bomb") or isinstance(out, list)


@FUZZ
@given(st.data())
def test_mutated_valid_package(data):
    d = bytearray(
        pkg(
            para("alpha") + para("beta", "vanish"),
            {"word/_rels/document.xml.rels": rels(("hyperlink", "http://a", True))},
        )
    )
    for _ in range(data.draw(st.integers(1, 6))):
        i = data.draw(st.integers(0, len(d) - 1))
        op = data.draw(st.sampled_from(["flip", "del", "dup"]))
        n = data.draw(st.integers(1, 20))
        if op == "flip":
            d[i] = data.draw(st.integers(0, 255))
        elif op == "del":
            del d[i : i + n]
        else:
            d[i:i] = d[i : i + n]
        if not d:
            d = bytearray(b"PK")
    guarded(bytes(d))
