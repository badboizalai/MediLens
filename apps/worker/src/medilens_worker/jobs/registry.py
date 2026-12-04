"""Job handler registry. One handler per pipeline step; bodies are stubs."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from medilens_worker.pipeline.state import DocStatus


@dataclass
class JobContext:
    document_id: str
    attempt: int
    extend_visibility: Callable[[int], None]  # call periodically in long steps
    message: Mapping[str, object] = field(default_factory=dict)  # parsed job body


Handler = Callable[[JobContext], DocStatus | None]  # a returned status (one of `skips`) jumps ahead


@dataclass(frozen=True)
class JobSpec:
    handler: Handler
    src: DocStatus
    dst: DocStatus
    skips: tuple[DocStatus, ...] = ()
    chain: bool = True  # False: a side pipeline (CT) that must not start the next document step


REGISTRY: dict[str, JobSpec] = {}


def job(
    job_type: str,
    src: DocStatus,
    dst: DocStatus,
    skips: tuple[DocStatus, ...] = (),
    chain: bool = True,
) -> Callable[[Handler], Handler]:
    def deco(fn: Handler) -> Handler:
        REGISTRY[job_type] = JobSpec(fn, src, dst, skips, chain)
        return fn

    return deco


@job(
    "document.validate",
    DocStatus.UPLOADED,
    DocStatus.VALIDATED,
    skips=(DocStatus.OCR_DONE, DocStatus.EXTRACTED),
)
def validate(ctx: JobContext) -> DocStatus | None:
    """Check the raw upload and promote it; digital records (BR-045) jump past OCR."""
    from medilens_worker.intake.digital import import_digital
    from medilens_worker.intake.validate import validate_upload
    from medilens_worker.ocr import service

    validate_upload(ctx.document_id, ctx.message, service.get_store())
    return import_digital(ctx.document_id, str(ctx.message.get("mime")), service.get_store())


@job("document.preprocess", DocStatus.VALIDATED, DocStatus.PREPROCESSED)
def preprocess(ctx: JobContext) -> None:
    """Quality gate + crop + deskew; a failing page raises RetakeRequired(reason code)."""
    from medilens_worker.ocr import service

    service.run_preprocess(ctx.document_id, service.get_store())


@job("document.classify", DocStatus.PREPROCESSED, DocStatus.CLASSIFIED)
def classify(ctx: JobContext) -> None:
    """TODO(S5-T43): page classification."""


@job("document.ocr", DocStatus.CLASSIFIED, DocStatus.OCR_DONE)
def ocr(ctx: JobContext) -> None:
    """OCR: page text + boxes + quality (long step: extends visibility per page)."""
    from medilens_worker.ocr import service

    service.run_ocr(
        ctx.document_id, service.get_store(), service.get_engine(), ctx.extend_visibility
    )


@job("document.extract", DocStatus.OCR_DONE, DocStatus.EXTRACTED)
def extract(ctx: JobContext) -> None:
    """LLM structured extraction via the AI Gateway (S5-T45)."""
    from medilens_worker.extraction.deps import get_deps
    from medilens_worker.extraction.service import run_extraction

    d = get_deps()
    ctx.extend_visibility(300)
    d.save_run(
        run_extraction(
            ctx.document_id, d.load_pages(ctx.document_id), d.client, d.unit_for(ctx.document_id)
        )
    )


@job("ct.intake", DocStatus.UPLOADED, DocStatus.VALIDATED, chain=False)
def ct_intake(ctx: JobContext) -> None:
    """CT ZIP -> safe extraction -> DICOM read -> de-id (R9-F1). Raises CtDisabledError when off."""
    from medilens_worker.extraction.deps import get_deps
    from medilens_worker.jobs.ct_intake import run_ct_intake
    from medilens_worker.ocr import service

    try:
        emit = get_deps().emit  # the api-events sink shared with extraction
    except RuntimeError:
        emit = None  # not configured: no event, no crash
    run_ct_intake(ctx.document_id, ctx.message, service.get_store(), emit=emit)


@job("document.finalize", DocStatus.EXTRACTED, DocStatus.NEEDS_REVIEW)
def finalize(ctx: JobContext) -> None:
    """Tell the API the saved run is ready (ids only); the runner then sets NEEDS_REVIEW."""
    from medilens_worker.extraction.deps import get_deps

    d = get_deps()
    run = d.load_run(ctx.document_id)
    if run is None:
        raise LookupError("no_extraction_run")  # retryable: extract may not have committed yet
    d.emit(
        {
            "event": "extraction.completed",
            "schemaVersion": 1,
            "documentId": run.document_id,
            "runId": run.run_id,
        }
    )
