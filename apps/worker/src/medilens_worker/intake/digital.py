"""Digital records (BR-045) skip OCR: text-layer PDF / DOCX text goes straight to extraction,
a FHIR Bundle that routes to a Unit is mapped without the LLM. Content is never logged."""

from medilens_worker.intake.validate import DOCX, FHIR_JSON
from medilens_worker.ocr.service import PageStore
from medilens_worker.ocr.types import OcrPage
from medilens_worker.pipeline.state import DocStatus


def _as_ocr(document_id: str, store: PageStore, pages: list[str]) -> DocStatus:
    store.save_ocr(document_id, [OcrPage(n, t, quality=1.0) for n, t in enumerate(pages, 1)])
    return DocStatus.OCR_DONE  # the normal extract -> finalize -> Review steps follow


def import_digital(document_id: str, mime: str, store: PageStore) -> DocStatus | None:
    """Status to jump to, or None for the normal OCR path. Importer rejections are terminal."""
    if mime not in ("application/pdf", DOCX, FHIR_JSON):
        return None
    data = store.raw_pages(document_id)[0]
    if mime == "application/pdf":
        from medilens_worker.importers.sandbox import extract_text_layer  # noqa: PLC0415

        pages = extract_text_layer(data)
        return _as_ocr(document_id, store, pages) if pages else None
    if mime == DOCX:
        from medilens_worker.importers.docx import DocxRejected  # noqa: PLC0415
        from medilens_worker.importers.sandbox import extract_docx_text  # noqa: PLC0415

        text = "\n".join(extract_docx_text(data))
        if not text.strip():
            raise DocxRejected("docx_empty")
        return _as_ocr(document_id, store, [text])
    from medilens_worker.extraction.deps import get_deps  # noqa: PLC0415
    from medilens_worker.importers.fhir import fhir_pages, route_unit  # noqa: PLC0415
    from medilens_worker.importers.sandbox import map_fhir_bundle  # noqa: PLC0415

    run = map_fhir_bundle(data, document_id)
    if route_unit(run.result) != run.unit:  # other/mixed/no Unit: extraction's fallback decides
        return _as_ocr(document_id, store, fhir_pages(run.result))
    get_deps().save_run(run)
    return DocStatus.EXTRACTED  # finalize -> NEEDS_REVIEW: the user still reviews it
