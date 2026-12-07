from collections.abc import Sequence
from uuid import UUID

from medilens.modules.document.domain.models import (
    ALLOWED_TYPES,
    CONSENT_AI,
    CONSENT_PROCESSING,
    CT_MAX_BYTES,
    CT_PRESIGN_TTL_SECONDS,
    CT_ZIP,
    EVENT_CT_UPLOADED,
    EVENT_DOCUMENT_UPLOADED,
    MAX_BYTES,
    MAX_PENDING_UPLOADS,
    PRESIGN_TTL_SECONDS,
    SNIFF_BYTES,
    STATUS_PENDING,
    STATUS_REJECTED,
    STATUS_UPLOADED,
    ZIP_MAGIC,
    AiConsentRequired,
    Document,
    DocumentNotFound,
    DuplicateDocument,
    FileTooLarge,
    Presigned,
    TooManyPendingUploads,
    UnsupportedFileType,
    UploadAlreadyCompleted,
    UploadMissing,
    ct_part_sizes,
    quarantine_key,
    sniff_mime,
)
from medilens.modules.document.domain.ports import (
    ConsentGate,
    DocumentRepository,
    EventOutbox,
    ObjectStorage,
    ProfileOwnership,
)


class UploadService:
    """The caller commits the DB transaction; the outbox row shares it.

    Health-data and AI consents (CONSENT-LEGACY, CONSENT-ENF) are checked when an upload is
    requested and again right before DocumentUploaded is enqueued, so a withdrawal also stops
    uploads still in flight. Jobs enqueued before the withdrawal are not recalled."""

    def __init__(
        self,
        storage: ObjectStorage,
        repo: DocumentRepository,
        owners: ProfileOwnership,
        outbox: EventOutbox,
        consents: ConsentGate,
    ) -> None:
        self._storage, self._repo, self._owners, self._outbox = storage, repo, owners, outbox
        self._consents = consents

    def _require_consents(self, subject: str) -> None:
        if not all(self._consents.granted(subject, t) for t in (CONSENT_PROCESSING, CONSENT_AI)):
            raise AiConsentRequired("Grant the health-data and AI processing consents to upload.")

    def _scope(self, subject: str) -> list[UUID]:
        ids = list(self._owners.owned_profile_ids(subject))
        self._repo.scope_to(ids)
        return ids

    def request_upload(
        self, subject: str, profile_id: UUID, content_type: str, size_bytes: int
    ) -> tuple[Document, Presigned]:
        if profile_id not in self._scope(subject):
            raise DocumentNotFound
        self._require_consents(subject)
        if content_type not in ALLOWED_TYPES:
            raise UnsupportedFileType("Accepted formats: JPEG, PNG, HEIC, PDF.")
        if size_bytes > MAX_BYTES:
            raise FileTooLarge("Maximum file size is 20 MB.")
        if self._repo.count_pending() >= MAX_PENDING_UPLOADS:
            raise TooManyPendingUploads("Finish or wait for your pending uploads first.")
        doc_id = self._repo.new_id()
        doc = Document(
            doc_id, profile_id, quarantine_key(profile_id, doc_id), content_type, STATUS_PENDING
        )
        self._repo.add_pending(doc)
        presigned = self._storage.presign_put(
            doc.storage_key, content_type, size_bytes, PRESIGN_TTL_SECONDS
        )
        return doc, presigned

    def get(self, subject: str, document_id: UUID) -> Document:
        owned = self._scope(subject)
        doc = self._repo.get(document_id)
        # Checked here too, not only by RLS: a BYPASSRLS login must not open others' documents.
        if doc is None or doc.profile_id not in owned:
            raise DocumentNotFound
        return doc

    def complete(self, subject: str, document_id: UUID) -> Document:
        doc = self.get(subject, document_id)
        if doc.status == STATUS_UPLOADED:
            return doc  # idempotent retry: no second event
        self._require_consents(subject)  # stays pending; completes after a re-grant
        size = self._storage.size(doc.storage_key)
        if size is None:
            raise UploadMissing("No uploaded object found for this document.")
        if size > MAX_BYTES:
            self._reject(doc)
            raise FileTooLarge("Maximum file size is 20 MB.")
        if sniff_mime(self._storage.read_head(doc.storage_key, SNIFF_BYTES)) != doc.mime:
            self._reject(doc)
            raise UnsupportedFileType("File content does not match an accepted format.")
        digest = self._storage.sha256(doc.storage_key)
        if self._repo.has_duplicate(doc.profile_id, digest, doc.id):
            self._reject(doc)
            raise DuplicateDocument("This file was already uploaded for this profile.")
        try:
            if not self._repo.mark_uploaded(doc.id, digest):
                return self.get(subject, doc.id)  # a concurrent complete won: it queued the event
        except DuplicateDocument:  # lost the race against a concurrent complete
            self._reject(doc)
            raise
        self._outbox.add(
            EVENT_DOCUMENT_UPLOADED,
            {
                "document_id": str(doc.id),
                "profile_id": str(doc.profile_id),
                "mime": doc.mime,
                "storage_key": doc.storage_key,
            },
        )
        return Document(doc.id, doc.profile_id, doc.storage_key, doc.mime, STATUS_UPLOADED, digest)

    def request_ct_upload(
        self, subject: str, profile_id: UUID, content_type: str, size_bytes: int
    ) -> tuple[Document, list[tuple[int, int, str]]]:
        """Pending CT ZIP document plus (part_number, size_bytes, url) for every part."""
        if profile_id not in self._scope(subject):
            raise DocumentNotFound
        self._require_consents(subject)
        if content_type != CT_ZIP:
            raise UnsupportedFileType("CT series must be uploaded as one ZIP file.")
        if size_bytes > CT_MAX_BYTES:
            raise FileTooLarge("Maximum CT series size is 1 GB.")
        if self._repo.count_pending() >= MAX_PENDING_UPLOADS:
            raise TooManyPendingUploads("Finish or wait for your pending uploads first.")
        doc_id = self._repo.new_id()
        doc = Document(
            doc_id, profile_id, quarantine_key(profile_id, doc_id), CT_ZIP, STATUS_PENDING
        )
        self._repo.add_pending(doc)
        upload_id = self._storage.start_multipart(doc.storage_key, CT_ZIP)
        parts = [
            (
                n,
                size,
                self._storage.presign_part(
                    doc.storage_key, upload_id, n, size, CT_PRESIGN_TTL_SECONDS
                ),
            )
            for n, size in enumerate(ct_part_sizes(size_bytes), start=1)
        ]
        return doc, parts

    def _get_ct(self, subject: str, document_id: UUID) -> Document:
        doc = self.get(subject, document_id)
        if doc.mime != CT_ZIP:  # a regular document is not a CT upload
            raise DocumentNotFound
        return doc

    def represign_ct_parts(
        self, subject: str, document_id: UUID, parts: Sequence[tuple[int, int]]
    ) -> list[tuple[int, int, str]]:
        """Fresh (part_number, size_bytes, url) for parts of the same open multipart upload."""
        doc = self._get_ct(subject, document_id)
        if doc.status != STATUS_PENDING:
            raise UploadAlreadyCompleted("This CT upload is no longer open.")
        upload_id = self._storage.open_upload_id(doc.storage_key)
        if upload_id is None:
            raise UploadAlreadyCompleted("This CT upload is no longer open.")
        return [
            (
                n,
                size,
                self._storage.presign_part(
                    doc.storage_key, upload_id, n, size, CT_PRESIGN_TTL_SECONDS
                ),
            )
            for n, size in parts
        ]

    def complete_ct(self, subject: str, document_id: UUID) -> Document:
        doc = self._get_ct(subject, document_id)
        if doc.status == STATUS_UPLOADED:
            return doc  # idempotent retry
        self._require_consents(subject)
        # False also when S3 already completed (lost DB commit, concurrent complete): the
        # object's presence decides, so a retry succeeds instead of leaving the row pending.
        self._storage.complete_multipart(doc.storage_key)
        size = self._storage.size(doc.storage_key)
        if size is None:
            raise UploadMissing("No uploaded parts found for this CT upload.")
        if size > CT_MAX_BYTES:
            self._reject(doc)
            raise FileTooLarge("Maximum CT series size is 1 GB.")
        if self._storage.read_head(doc.storage_key, len(ZIP_MAGIC)) != ZIP_MAGIC:
            self._reject(doc)
            raise UnsupportedFileType("File content is not a ZIP archive.")
        # No sha256 here: hashing 1 GiB in a request is too slow; dedup is not enforced for CT.
        if not self._repo.mark_uploaded(doc.id, ""):
            return self.get(subject, doc.id)  # a concurrent complete won: it queued the event
        self._outbox.add(  # same transaction as mark_uploaded; a repeat complete returned early
            EVENT_CT_UPLOADED,
            {
                "document_id": str(doc.id),
                "profile_id": str(doc.profile_id),  # DSR deletes outbox rows by profile_id
                "storage_key": doc.storage_key,
            },
        )
        return Document(doc.id, doc.profile_id, doc.storage_key, doc.mime, STATUS_UPLOADED)

    def abort_ct(self, subject: str, document_id: UUID) -> None:
        doc = self._get_ct(subject, document_id)
        if doc.status == STATUS_REJECTED:
            return  # idempotent retry
        if doc.status != STATUS_PENDING:
            raise UploadAlreadyCompleted("This CT upload is already complete.")
        self._storage.abort_multipart(doc.storage_key)
        self._reject(doc)  # also deletes an object S3 already assembled

    def _reject(self, doc: Document) -> None:
        self._repo.mark_rejected(doc.id)  # sha256 stays '': outside the unique index
        self._storage.delete(doc.storage_key)  # U-08: no rejected leftovers in quarantine


class StatusService:
    """Applies worker status events (ADR-0005 decision 2). The caller commits."""

    def __init__(self, repo: DocumentRepository) -> None:
        self._repo = repo

    def apply(self, document_id: UUID, status: str) -> str:
        """Returns `applied`, `ignored` (regression/duplicate/final) or `unknown`."""
        return self._repo.apply_status(document_id, status)
