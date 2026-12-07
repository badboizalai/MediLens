"""Document upload rules (BR-010, BR-016) and errors. Pure: no framework or storage types."""

from dataclasses import dataclass
from uuid import UUID

from medilens.core.errors import AppError, Forbidden, NotFound

MAX_BYTES = 20 * 1024 * 1024  # BR-010
PRESIGN_TTL_SECONDS = 300  # SEC-DP-05, U-04
STATUS_PENDING = "uploaded-pending"
STATUS_UPLOADED = "uploaded"
STATUS_REJECTED = "rejected"  # BR-010/BR-016: API-only terminal status
EVENT_DOCUMENT_UPLOADED = "DocumentUploaded"
EVENT_CT_UPLOADED = "CtUploaded"  # relay -> worker job `ct.intake`
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
FHIR_JSON = "application/fhir+json"
# digital records (BR-045): DOCX and FHIR are parsed fail-closed by the worker importers
ALLOWED_TYPES = frozenset(
    {"image/jpeg", "image/png", "image/heic", "application/pdf", DOCX, FHIR_JSON}
)
SNIFF_BYTES = 16
MAX_PENDING_UPLOADS = 20  # U-09: no number in the docs, so a default; tune with product
PENDING_WINDOW_SECONDS = (
    2 * PRESIGN_TTL_SECONDS
)  # older pending rows are abandoned and do not count
_HEIC_BRANDS = {b"heic", b"heix", b"heim", b"heis", b"mif1", b"msf1"}

# CT series (S21-T206b): one ZIP per document row, uploaded via S3 multipart, behind ct_enabled
CT_ZIP = "application/zip"
ZIP_MAGIC = b"PK\x03\x04"
CT_MAX_BYTES = 1024 * 1024 * 1024  # 1 GiB
CT_PART_BYTES = 64 * 1024 * 1024  # S3: parts 5 MiB..5 GiB (the last may be smaller)
CT_MAX_PARTS = CT_MAX_BYTES // CT_PART_BYTES  # 16, far below S3's 10 000
# 1 GiB at ~10 Mbit/s takes ~15 min, so the 5-minute PRESIGN_TTL is too short for parts
CT_PRESIGN_TTL_SECONDS = 3600


def ct_part_sizes(size_bytes: int) -> list[int]:
    """Server-chosen part sizes for a declared total; every part but the last is full."""
    full, rest = divmod(size_bytes, CT_PART_BYTES)
    return [CT_PART_BYTES] * full + ([rest] if rest else [])


def quarantine_key(profile_id: UUID, document_id: UUID) -> str:
    """Server-generated key: no user-controlled filename (U-11)."""
    return f"quarantine/{profile_id}/{document_id}"


def sniff_mime(head: bytes) -> str | None:
    """Detect the real type from leading bytes; None when not an allowed format."""
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head[4:8] == b"ftyp" and head[8:12] in _HEIC_BRANDS:
        return "image/heic"
    if head.startswith(b"PK\x03\x04"):  # any zip: the worker checks the DOCX package
        return DOCX
    if head.lstrip(b" \t\r\n").startswith(b"{"):  # the worker validates the FHIR Bundle
        return FHIR_JSON
    return None


@dataclass(frozen=True)
class Document:
    id: UUID
    profile_id: UUID
    storage_key: str
    mime: str
    status: str
    sha256: str = ""


@dataclass(frozen=True)
class Presigned:
    url: str
    headers: dict[str, str]
    expires_in: int


class DocumentNotFound(NotFound):
    """Also used for other users' profiles/documents: existence is never leaked."""

    def __init__(self) -> None:
        super().__init__("Resource not found.")


CONSENT_PROCESSING = "health_data_processing"  # explicit opt-in; no row means refused
CONSENT_AI = "ai_processing_overseas"  # every completed upload is sent to AI extraction


class AiConsentRequired(Forbidden):
    """Either required consent is missing; one type so the web consent step grants both."""

    slug = "ai-consent-required"
    title = "AI processing consent required"


class FileTooLarge(AppError):
    status = 413
    code = "MEDILENS-413"
    slug = "file-too-large"
    title = "File too large"


class UnsupportedFileType(AppError):
    status = 415
    code = "MEDILENS-415"
    slug = "unsupported-file-type"
    title = "Unsupported file type"


class DuplicateDocument(AppError):
    status = 409
    code = "MEDILENS-409"
    slug = "duplicate-document"
    title = "Duplicate document"


class UploadMissing(AppError):
    status = 409
    code = "MEDILENS-409"
    slug = "upload-missing"
    title = "Upload not found in storage"


class UploadAlreadyCompleted(AppError):
    status = 409
    code = "MEDILENS-409"
    slug = "upload-already-completed"
    title = "Upload already completed"


class TooManyPendingUploads(AppError):
    status = 429
    code = "MEDILENS-429"
    slug = "too-many-pending-uploads"
    title = "Too many pending uploads"
