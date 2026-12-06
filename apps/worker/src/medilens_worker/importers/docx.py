"""DOCX import: paragraph text from a digital record (BR-045), stdlib only.

Fails closed on anything active or remote (macros, OLE/ActiveX, external relationships), on
zip bombs, unsafe entry names and DTDs. Rejections carry a stable reason code; content is never
logged.
"""

import io
import xml.etree.ElementTree as ET
import zipfile
import zlib

from medilens_worker.pipeline.state import NonRetryable

MAX_ENTRIES = 1000
MAX_TOTAL_UNCOMPRESSED = 50 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100  # per entry; OOXML text parts typically compress < 20x
_DOCUMENT = "word/document.xml"
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_REL_NS = "{http://schemas.openxmlformats.org/package/2006/relationships}"
# Hyperlinks are external by nature but never fetched when the text is read; anything else
# external (attachedTemplate, oleObject, frame, image link) could be.
_HYPERLINK_REL = "/relationships/hyperlink"
_EMBEDDED_MARKERS = ("/embeddings/", "activex", "oleobject")
# run properties that hide text from the reader; it must not reach the LLM either (V15-01)
_HIDDEN_MARKERS = ("vanish", "specVanish", "webHidden")
_ZIP_ERRORS = (
    zipfile.BadZipFile,
    zlib.error,
    RuntimeError,
    NotImplementedError,
    EOFError,
    ValueError,
)  # ValueError: bad offsets (R13-D11)


class DocxRejected(NonRetryable):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class _NoDtdBuilder(ET.TreeBuilder):
    # expat calls this at `<!DOCTYPE`, before any entity in the internal subset is declared
    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise DocxRejected("docx_dtd")


def _parse(data: bytes) -> ET.Element:
    # stdlib by design (no defusedxml dep): entity attacks need a DTD, which the builder rejects
    parser = ET.XMLParser(target=_NoDtdBuilder())  # noqa: S314
    try:
        parser.feed(data)
        return parser.close()
    except ET.ParseError as e:
        raise DocxRejected("docx_invalid") from e


def _unsafe_name(name: str) -> bool:
    return name.startswith("/") or "\\" in name or ":" in name or ".." in name.split("/")


def _check_entries(infos: list[zipfile.ZipInfo]) -> None:
    if len(infos) > MAX_ENTRIES:
        raise DocxRejected("docx_zip_bomb")
    if sum(i.file_size for i in infos) > MAX_TOTAL_UNCOMPRESSED:
        raise DocxRejected("docx_zip_bomb")
    for i in infos:
        if i.file_size > MAX_COMPRESSION_RATIO * max(i.compress_size, 1):
            raise DocxRejected("docx_zip_bomb")
    names = [i.filename for i in infos]
    if len(set(names)) != len(names) or any(_unsafe_name(n) for n in names):
        raise DocxRejected("docx_invalid")
    lower = [n.lower() for n in names]
    if any(n.endswith("vbaproject.bin") for n in lower):
        raise DocxRejected("docx_macro")
    if any(m in n for n in lower for m in _EMBEDDED_MARKERS):
        raise DocxRejected("docx_embedded_object")


def _is_hidden(run: ET.Element) -> bool:
    # shortcut: only direct run markers; hidden via a character/paragraph style in styles.xml
    # or white-on-white colour is not detected, add a styles.xml pass if that is abused
    rpr = run.find(f"{_W}rPr")
    if rpr is None:
        return False
    for tag in _HIDDEN_MARKERS:
        el = rpr.find(f"{_W}{tag}")
        if el is not None and (el.get(f"{_W}val") or "true").lower() not in ("0", "false", "off"):
            return True
    return False


def _drop_hidden_runs(document: ET.Element) -> None:
    # remove the run itself so nested text-box paragraphs inside it go too (V15-01)
    for parent in list(document.iter()):
        for child in list(parent):
            if child.tag == f"{_W}r" and _is_hidden(child):
                parent.remove(child)


def _paragraph_text(p: ET.Element) -> str:
    # shortcut: text boxes nest w:p inside a run, so their text also appears in the outer
    # paragraph; walk only direct runs if duplicated text-box text becomes a problem
    out = []
    for el in p.iter():
        if el.tag == f"{_W}t":
            out.append(el.text or "")
        elif el.tag == f"{_W}tab":
            out.append("\t")
        elif el.tag in (f"{_W}br", f"{_W}cr"):
            out.append("\n")
    return "".join(out)


def extract_docx_text(data: bytes) -> list[str]:
    """Paragraph texts of the main document body, or raise DocxRejected(reason)."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            infos = z.infolist()
            _check_entries(infos)
            names = {i.filename for i in infos}
            if "[Content_Types].xml" not in names or _DOCUMENT not in names:
                raise DocxRejected("docx_invalid")
            content_types = _parse(z.read("[Content_Types].xml"))
            for override in content_types.iter():
                ctype = (override.get("ContentType") or "").lower()
                if "macroenabled" in ctype or "vbaproject" in ctype:
                    raise DocxRejected("docx_macro")
            for name in sorted(n for n in names if n.endswith(".rels")):
                for rel in _parse(z.read(name)).iter(f"{_REL_NS}Relationship"):
                    external = (rel.get("TargetMode") or "").lower() == "external"
                    if external and not (rel.get("Type") or "").endswith(_HYPERLINK_REL):
                        raise DocxRejected("docx_external_ref")
            document = _parse(z.read(_DOCUMENT))
    except _ZIP_ERRORS as e:
        raise DocxRejected("docx_invalid") from e
    _drop_hidden_runs(document)
    return [_paragraph_text(p) for p in document.iter(f"{_W}p")]
