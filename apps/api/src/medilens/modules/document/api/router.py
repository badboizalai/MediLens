import json
from collections.abc import AsyncIterator, Iterator
from datetime import datetime, timezone
from functools import lru_cache
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from redis import Redis
from sqlalchemy.orm import Session, sessionmaker

from medilens.core.config import get_settings
from medilens.core.db import make_engine, make_session_factory
from medilens.core.flags import flag_enabled
from medilens.modules.document.application.rate_limit import (
    MINUTE,
    InMemoryLimiter,
    TooManyRequests,
    UsageLimiter,
    check_upload_allowed,
)
from medilens.modules.document.application.service import UploadService
from medilens.modules.document.application.status_stream import Clock, watch_status
from medilens.modules.document.domain.models import (
    CT_MAX_PARTS,
    CT_PART_BYTES,
    CT_PRESIGN_TTL_SECONDS,
    DocumentNotFound,
    DuplicateDocument,
    FileTooLarge,
    UnsupportedFileType,
)
from medilens.modules.document.domain.ports import (
    ConsentGate,
    DsrStorage,
    ObjectStorage,
    PageImages,
)
from medilens.modules.document.infra.redis_limiter import RedisLimiter
from medilens.modules.document.infra.s3_storage import (
    S3DsrStorage,
    S3PageImages,
    S3Storage,
    get_storage_settings,
)
from medilens.modules.document.infra.sql_repository import (
    SqlDocumentRepository,
    SqlProfileOwnership,
)
from medilens.shared.auth import Principal, get_current_user
from medilens.shared.outbox import SqlOutbox

router = APIRouter(tags=["documents"])

_PROBLEMS = {
    400: {"description": "Validation failed"},
    401: {"description": "Unauthenticated"},
    403: {"description": "Health-data or AI processing consent missing or withdrawn"},
    404: {"description": "Not found"},
    409: {"description": "Duplicate or missing upload"},
    429: {"description": "Pending cap, rate limit, daily quota or stream cap (Retry-After)"},
    413: {"description": "File too large"},
    415: {"description": "Unsupported file type"},
}


class UploadRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content_type: str = Field(examples=["application/pdf"])
    size_bytes: int = Field(gt=0)  # oversize is a 413 business rule, not a 400


class UploadResponse(BaseModel):
    document_id: UUID
    upload_url: str
    method: str = "PUT"
    headers: dict[str, str]
    expires_in: int


class DocumentOut(BaseModel):
    id: UUID
    profile_id: UUID
    status: str


PAGE_URL_TTL_SECONDS = 300


class PageImageOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    url: str
    expires_in: int = Field(serialization_alias="expiresIn")


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return make_session_factory(make_engine())


def get_session(
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> Iterator[Session]:
    with factory() as session:  # uncommitted work is rolled back on close
        yield session


@lru_cache
def get_storage() -> ObjectStorage:
    return S3Storage(get_storage_settings())


@lru_cache
def get_page_images() -> PageImages:
    return S3PageImages(get_storage_settings())


@lru_cache
def get_dsr_storage() -> DsrStorage:
    return S3DsrStorage(get_storage_settings())


@lru_cache
def get_limiter() -> UsageLimiter:
    cfg = get_settings()
    if cfg.rate_limit_backend == "redis":
        return RedisLimiter(Redis.from_url(cfg.redis_url, socket_timeout=0.5))
    return InMemoryLimiter()


def get_consent_gate() -> ConsentGate:
    """Wired in main.py (document must not import identity)."""
    raise RuntimeError("consent gate is not wired")


def get_service(
    session: Annotated[Session, Depends(get_session)],
    storage: Annotated[ObjectStorage, Depends(get_storage)],
    consents: Annotated[ConsentGate, Depends(get_consent_gate)],
) -> UploadService:
    return UploadService(
        storage,
        SqlDocumentRepository(session),
        SqlProfileOwnership(session),
        SqlOutbox(session),
        consents,
    )


@router.post(
    "/profiles/{profile_id}/documents",
    response_model=UploadResponse,
    status_code=201,
    responses=_PROBLEMS,
)
def request_upload(
    profile_id: UUID,
    body: UploadRequest,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[UploadService, Depends(get_service)],
    session: Annotated[Session, Depends(get_session)],
    limiter: Annotated[UsageLimiter, Depends(get_limiter)],
) -> UploadResponse:
    cfg = get_settings()
    check_upload_allowed(limiter, user.sub, cfg.upload_requests_per_minute, cfg.upload_daily_quota)
    doc, presigned = service.request_upload(
        user.sub, profile_id, body.content_type, body.size_bytes
    )
    session.commit()
    return UploadResponse(
        document_id=doc.id,
        upload_url=presigned.url,
        headers=presigned.headers,
        expires_in=presigned.expires_in,
    )


@router.post("/documents/{document_id}/complete", response_model=DocumentOut, responses=_PROBLEMS)
def complete_upload(
    document_id: UUID,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[UploadService, Depends(get_service)],
    session: Annotated[Session, Depends(get_session)],
) -> DocumentOut:
    try:
        doc = service.complete(user.sub, document_id)
    except (FileTooLarge, UnsupportedFileType, DuplicateDocument):
        session.commit()  # keep the 'rejected' status; the problem response still goes out
        raise
    session.commit()  # status change and outbox row land together
    return DocumentOut(id=doc.id, profile_id=doc.profile_id, status=doc.status)


@router.get("/documents/{document_id}", response_model=DocumentOut, responses=_PROBLEMS)
def get_document(
    document_id: UUID,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[UploadService, Depends(get_service)],
) -> DocumentOut:
    doc = service.get(user.sub, document_id)
    return DocumentOut(id=doc.id, profile_id=doc.profile_id, status=doc.status)


@router.get(
    "/documents/{document_id}/pages/{page_no}/image",
    response_model=PageImageOut,
    responses=_PROBLEMS,
)
def get_page_image(
    document_id: UUID,
    page_no: int,
    response: Response,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[UploadService, Depends(get_service)],
    pages: Annotated[PageImages, Depends(get_page_images)],
) -> PageImageOut:
    service.get(user.sub, document_id)  # owner-only: anyone else gets the same 404
    url = pages.presign_page(document_id, page_no, PAGE_URL_TTL_SECONDS) if page_no >= 1 else None
    if url is None:
        raise DocumentNotFound
    response.headers["Cache-Control"] = "no-store"
    return PageImageOut(url=url, expires_in=PAGE_URL_TTL_SECONDS)


def require_ct_enabled() -> None:
    if not flag_enabled("ct_enabled"):
        raise DocumentNotFound  # same body as any unknown resource: the feature is not revealed


class CtPartOut(BaseModel):
    part_number: int
    size_bytes: int  # signed: the PUT must send exactly this Content-Length
    url: str


class CtUploadResponse(BaseModel):
    upload_id: UUID
    part_size: int = CT_PART_BYTES
    method: str = "PUT"
    parts: list[CtPartOut]
    expires_in: int = CT_PRESIGN_TTL_SECONDS


@router.post(
    "/profiles/{profile_id}/ct-uploads",
    response_model=CtUploadResponse,
    status_code=201,
    responses=_PROBLEMS,
    dependencies=[Depends(require_ct_enabled)],
)
def request_ct_upload(
    profile_id: UUID,
    body: UploadRequest,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[UploadService, Depends(get_service)],
    session: Annotated[Session, Depends(get_session)],
    limiter: Annotated[UsageLimiter, Depends(get_limiter)],
) -> CtUploadResponse:
    """CT series as one ZIP (≤ 1 GiB) via S3 multipart: PUT every part, then complete."""
    cfg = get_settings()
    check_upload_allowed(limiter, user.sub, cfg.upload_requests_per_minute, cfg.upload_daily_quota)
    doc, parts = service.request_ct_upload(user.sub, profile_id, body.content_type, body.size_bytes)
    session.commit()
    return CtUploadResponse(
        upload_id=doc.id,
        parts=[CtPartOut(part_number=n, size_bytes=s, url=u) for n, s, u in parts],
    )


class CtRepresignPart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    part_number: int = Field(ge=1, le=CT_MAX_PARTS)
    size_bytes: int = Field(ge=1, le=CT_PART_BYTES)  # must equal the size of the part to PUT


class CtRepresignRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    parts: list[CtRepresignPart] = Field(min_length=1, max_length=CT_MAX_PARTS)

    @field_validator("parts")
    @classmethod
    def _unique(cls, v: list[CtRepresignPart]) -> list[CtRepresignPart]:
        if len({p.part_number for p in v}) != len(v):
            raise ValueError("duplicate part numbers")
        return v


class CtRepresignResponse(BaseModel):
    parts: list[CtPartOut]
    method: str = "PUT"
    expires_in: int = CT_PRESIGN_TTL_SECONDS


@router.post(
    "/ct-uploads/{upload_id}/parts:presign",
    response_model=CtRepresignResponse,
    responses=_PROBLEMS,
    dependencies=[Depends(require_ct_enabled)],
)
def represign_ct_parts(
    upload_id: UUID,
    body: CtRepresignRequest,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[UploadService, Depends(get_service)],
    limiter: Annotated[UsageLimiter, Depends(get_limiter)],
) -> CtRepresignResponse:
    """Fresh part URLs (same TTL) for a slow upload; only while the upload is still open."""
    wait = limiter.hit(f"upload-rate:{user.sub}", get_settings().upload_requests_per_minute, MINUTE)
    if wait is not None:
        raise TooManyRequests("Too many upload requests; slow down.", wait)
    parts = service.represign_ct_parts(
        user.sub, upload_id, [(p.part_number, p.size_bytes) for p in body.parts]
    )
    return CtRepresignResponse(
        parts=[CtPartOut(part_number=n, size_bytes=s, url=u) for n, s, u in parts]
    )


@router.post(
    "/ct-uploads/{upload_id}/complete",
    response_model=DocumentOut,
    responses=_PROBLEMS,
    dependencies=[Depends(require_ct_enabled)],
)
def complete_ct_upload(
    upload_id: UUID,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[UploadService, Depends(get_service)],
    session: Annotated[Session, Depends(get_session)],
) -> DocumentOut:
    try:
        doc = service.complete_ct(user.sub, upload_id)
    except (FileTooLarge, UnsupportedFileType):
        session.commit()  # keep the 'rejected' status; the problem response still goes out
        raise
    session.commit()
    return DocumentOut(id=doc.id, profile_id=doc.profile_id, status=doc.status)


@router.delete(
    "/ct-uploads/{upload_id}",
    status_code=204,
    responses=_PROBLEMS,
    dependencies=[Depends(require_ct_enabled)],
)
def abort_ct_upload(
    upload_id: UUID,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[UploadService, Depends(get_service)],
    session: Annotated[Session, Depends(get_session)],
) -> Response:
    service.abort_ct(user.sub, upload_id)
    session.commit()
    return Response(status_code=204)


def get_clock() -> Clock:
    return Clock()


@router.get(
    "/documents/{document_id}/events",
    responses={
        **_PROBLEMS,
        200: {
            "description": "Server-Sent Events: `event: status` with `{status, updatedAt}` "
            "(updatedAt = when the API observed it) first, then on every change; "
            "`: keep-alive` comments; closes on a terminal status or after 5 minutes.",
            "content": {
                "text/event-stream": {
                    "schema": {
                        "type": "object",
                        "properties": {"event": {"type": "string"}, "data": {"type": "string"}},
                    }
                }
            },
        },
    },
)
def document_events(
    document_id: UUID,
    user: Annotated[Principal, Depends(get_current_user)],
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    storage: Annotated[ObjectStorage, Depends(get_storage)],
    clock: Annotated[Clock, Depends(get_clock)],
    limiter: Annotated[UsageLimiter, Depends(get_limiter)],
    consents: Annotated[ConsentGate, Depends(get_consent_gate)],
) -> StreamingResponse:
    def poll() -> str | None:
        with factory() as session:  # short transaction per poll: no connection held while idle
            service = UploadService(
                storage,
                SqlDocumentRepository(session),
                SqlProfileOwnership(session),
                SqlOutbox(session),
                consents,  # unused by get()
            )
            try:
                return service.get(user.sub, document_id).status
            except DocumentNotFound:
                return None

    if poll() is None:  # 404 as a normal Problem Details response, before the stream starts
        raise DocumentNotFound

    slot = f"sse:{user.sub}"
    if not limiter.acquire(slot, get_settings().sse_max_streams_per_user):
        raise TooManyRequests("Too many open status streams.", 5)

    async def frames() -> AsyncIterator[str]:
        try:
            async for status in watch_status(poll, clock):
                if status is None:
                    yield ": keep-alive\n\n"
                    continue
                data = {"status": status, "updatedAt": datetime.now(timezone.utc).isoformat()}
                yield f"event: status\ndata: {json.dumps(data)}\n\n"
        finally:
            limiter.release(slot)  # also runs when the client disconnects

    return StreamingResponse(
        frames(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
    )
