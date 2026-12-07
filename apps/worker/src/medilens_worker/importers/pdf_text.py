"""Text-layer PDF import (BR-045): read the embedded text so no OCR job is needed.

Returns per-page text, or None when the PDF must go to OCR. Unsafe or unreadable PDFs raise
`Rejected` with a stable reason code; document content is never logged.
"""

import io

from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, NameObject

from medilens_worker.intake.validate import MAX_BYTES, MAX_PDF_PAGES, Rejected
from medilens_worker.metrics import emit_metrics

# assumption: fewer non-whitespace chars than this on any page means scanned/image content
MIN_CHARS_PER_PAGE = 20
# text render modes that paint nothing: 3 = invisible, 7 = clip only (PDF 32000-1 9.3.6)
_INVISIBLE_MODES = frozenset({3, 7})
# action/attachment names never accepted, matching intake's byte-level _ACTIVE check
_ACTIVE_NAMES = frozenset(
    f"/{n}"
    for n in (
        "JavaScript",
        "JS",
        "Launch",
        "EmbeddedFile",
        "EmbeddedFiles",
        "OpenAction",
        "AA",
        "SubmitForm",
        "XFA",
        "RichMedia",
    )
)


def _has_active_content(root: object) -> bool:
    """Walk the whole object graph (incl. object streams) for action/attachment names."""
    seen: set[tuple[int, int]] = set()
    stack = [root]
    while stack:
        obj = stack.pop()
        if isinstance(obj, IndirectObject):
            ref = (obj.idnum, obj.generation)
            if ref in seen:
                continue
            seen.add(ref)
            obj = obj.get_object()
        if isinstance(obj, DictionaryObject):  # stream dicts too; stream data is not decoded
            if _ACTIVE_NAMES.intersection(obj.keys()):
                return True
            stack.extend(obj.values())
        elif isinstance(obj, ArrayObject):
            stack.extend(obj)
        elif isinstance(obj, NameObject) and obj in _ACTIVE_NAMES:
            return True
    return False


def extract_text_layer(
    data: bytes, *, max_pages: int = MAX_PDF_PAGES, max_bytes: int = MAX_BYTES
) -> list[str] | None:
    if len(data) > max_bytes:
        raise Rejected("pdf_too_large")
    try:
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise Rejected("pdf_encrypted")
        if len(reader.pages) > max_pages:
            raise Rejected("pdf_too_many_pages")
        if _has_active_content(reader.trailer):
            raise Rejected("pdf_active_content")
        invisible = False

        def _watch_tr(op: bytes, args: list, _cm: object, _tm: object) -> None:
            nonlocal invisible
            if op == b"Tr" and args and int(args[0]) in _INVISIBLE_MODES:
                invisible = True

        hidden_pages = 0
        pages = []
        for page in reader.pages:
            invisible = False
            pages.append(page.extract_text(visitor_operand_before=_watch_tr))
            hidden_pages += invisible
    except Rejected:
        raise
    except Exception as exc:  # pypdf raises many types on hostile input; all mean "unreadable"
        raise Rejected("pdf_malformed") from exc
    # V15-01: invisible text could steer the LLM unseen. pypdf's visitor_text gets no render
    # mode, so per-run filtering would mean re-tracking Tr across q/Q; OCR reads only what renders.
    # shortcut: white-on-white, clipped and off-page text still pass; add a colour/bbox check
    # (or a 1-page OCR cross-check) if that is abused
    # R46: a hidden page sends the whole document to OCR; emit pages routed (0 when clean)
    emit_metrics(HiddenTextOcrPages=len(pages) if hidden_pages else 0, HiddenTextPages=hidden_pages)
    if hidden_pages:
        return None
    if not pages or any(len("".join(p.split())) < MIN_CHARS_PER_PAGE for p in pages):
        return None
    return pages
