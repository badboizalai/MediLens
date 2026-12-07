# DSR full-delete verification (R13-07, 2026-12)

Does `DELETE /v1/me` leave anything of a user in any store, locally? This compares `docs/data/dsr-store-inventory.md` and the ADR-0007 list with the code, then proves it end to end with `apps/api/tests/integration/test_dsr_full_delete.py`.

## How it was tested
One synthetic user ("Nguyen Van Test", birth year 1900) and one control user ("Tran Thi Control") get data in every store through the real code, then the first is erased and every store is swept for her ids, IdP subject and name.

- Real code: the app from `medilens.main.create_app` (consents, upload, confirm, reported finding, viewer read, share, break-glass, `GET /v1/me/export`, `DELETE /v1/me` with the real `DsrService`, `S3DsrStorage` and `HttpPhiKeyShredder`), the outbox relay, the worker's `handle` with `PgStatusRepo`, `PgIdempotencyStore`, `S3PageStore`, `S3ResultStore` and `SqsQueue`, the api-events consumer, the metrics-mart refresh (`data/marts`) and a running phi-service (uvicorn, random port).
- Testcontainers on random ports (no compose): PostgreSQL (`tests/db/conftest.py`), LocalStack 3.8 with S3 (versioning on, as in `infra/terraform/modules/storage`), SQS and KMS, and Redis 7. The test skips when Docker is unavailable.
- Not through a service (no code path exists): the user and profile rows (no signup endpoint in this repo), per-profile knowledge chunks (`KnowledgeService.index_profile_text` is called directly), `pre/` `ocr/` `retake/` `ct/` objects (written with the worker's own `S3PageStore` methods, since OCR needs the `ocr` extra and CT intake needs real DICOM). A FHIR bundle is the uploaded record, which the worker maps without OCR or an LLM.
- Sweeps: every row of every non-public table as text (all columns, JSON included), every S3 object version, delete marker and open multipart upload (key and body), every SQS message in the three queues and every Redis key and value.
- Retention exceptions accepted are only those the inventory already defines: `audit.audit_events` (actor pseudonymised, ids only; hash chain verified intact after erasure) and `audit.erasure_receipts`.

## Inventory (store, data, deleting code, verifying assertion)
Assertions are in `test_dsr_full_delete.py`. "xfail" = leftover found; the defect id is in the strict xfail reason.

| Store | User data held | Deleting code | Verifying assertion | Result |
|---|---|---|---|---|
| `identity.users`, `patient_profiles` (incl. soft-deleted), `consents` | account, profiles, birth year, consents | `identity.erase_user()` via `SqlDsrRepository.erase_user` | `test_postgres_rows_are_gone` (row sweep) | clean |
| `identity.viewer_opens` | profile id, day | `ON DELETE CASCADE` from `patient_profiles` | same | clean |
| `clinical.documents`, `document_pages`, `extraction_runs`, `extraction_fields` | metadata, OCR fields, confirmed values | `SqlDocumentDsr`, `SqlExtractionDsr` | same | clean |
| `clinical.encounters`, `conditions`, `body_findings`, `observations` | clinical facts, patient-reported text | `SqlClinicalDsr` | same | clean |
| `clinical.knowledge_chunks` | per-profile text and embedding | `SqlKnowledgeDsr` | same | clean |
| `clinical.share_grants` | shares given and received | `SqlSharingDsr`, `erase_user` (grantee) | same; `test_second_user_is_untouched` | clean |
| `audit.break_glass_grants` | support grant on the profile | `erase_user` | same | clean |
| `clinical.outbox` | event with profile/document ids | `erase_user` by `payload.profile_id` | `test_outbox_events_are_gone` | **D73** fixed (#395): `CtUploaded` had no `profile_id` |
| `audit.audit_events` | who did what, ids only | actor pseudonymised in `erase_user` | `test_audit_events_only_pseudonymised` | as documented; chain intact |
| `audit.erasure_receipts` | receipt id, hash of the IdP subject | kept | swept, holds no needle | as documented |
| `worker.document_status` | status per document id | `SqlDocumentDsr` | `test_worker_document_status_rows_are_gone` | clean (see D79) |
| `worker.idempotency_keys` | `<document id>:<step>:<attempt>` | none | `test_worker_idempotency_keys_are_gone` | **D75** |
| S3 `quarantine/{profile}/`, `raw/`, `pre/`, `ocr/`, `extractions/`, `retake/` current objects | originals, derived images, OCR text, results | `S3DsrStorage.delete_prefix` | `test_s3_current_objects_are_gone[...]` | clean |
| S3 `ct/{doc}/` | de-identified slices, mesh, manifest | none | `test_s3_current_objects_are_gone[ct]` | **D71** fixed (#390) |
| S3 noncurrent versions and delete markers (buckets are versioned) | the same bytes, readable until lifecycle (1 day quarantine, 90 days phi) | none | `test_s3_versions_and_delete_markers_are_gone` | **D72** fixed (#394) |
| S3 open multipart uploads | uploaded CT parts | `S3DsrStorage.delete_prefix` aborts open uploads first | `test_s3_open_multipart_uploads_are_gone` | **D74** fixed (R14-01) |
| phi-service subjects and per-profile key | direct identifiers under the profile key | `HttpPhiKeyShredder` | `test_phi_service_key_is_shredded` (410, key gone) | clean; ciphertext stays by design (crypto-shred) |
| SQS worker queue, worker DLQ, api-events | job and event bodies with document ids; `document.validate` carries `storageKey` with the profile id | none | `test_sqs_has_no_message_about_the_user` | **D76** |
| Redis `medilens:rl:upload-{rate,day}:<IdP subject>` | rate-limit counters keyed by the subject (also `sse:<sub>`) | `UsageLimiter.erase_subject` via `DsrService.erase` | `test_redis_has_no_key_about_the_user` | **D77** fixed (R14-01) |
| `analytics.product_events` | salted per-profile pseudonym, event, time | `SqlAnalyticsDsr` deletes the rows at erase time (needs `MARTS_PSEUDO_SALT` and a DELETE-capable `ANALYTICS_DATABASE_URL`) | `test_analytics_mart_has_no_pseudonymised_rows` | **D78** fixed (R14-01) |
| Control user, every store above | all of it | not touched | `test_second_user_is_untouched` (rows, objects, keys, messages, mart) | clean (two grants between the users go with her account, as intended) |

## Leftovers and defects
Fixed (one PR each, regression test first, each flips the matching strict xfail here):

| Id | Leftover | PR |
|---|---|---|
| R13-D71 | `ct/<doc>/` objects never deleted (ADR-0007 requires derived CT artefacts gone) | #390 (fixed, merged) |
| R13-D72 | noncurrent versions and delete markers keep the bytes after `delete_objects` on a versioned bucket; `verify_erased` could not see them | #394 (fixed, merged) |
| R13-D73 | `CtUploaded` outbox row has no `profile_id`, so `erase_user` and `verify_erased` skip it; its key embeds the profile id | #395 (fixed, merged) |

Reported, not fixed (the test keeps a strict xfail):

| Id | Leftover | Why not fixed here / suggested fix | Severity |
|---|---|---|---|
| R13-D74 | open multipart upload of an abandoned CT upload keeps its parts (data bytes) | add `list_multipart_uploads` + `abort_multipart_upload` to `S3DsrStorage.delete_prefix`; bucket lifecycle aborts after 1 day (quarantine) | low **Fixed in R14-01.** |
| R13-D75 | `worker.idempotency_keys` hold the erased document ids | needs a migration (`app_rw` has no DELETE on the worker schema) and a `LIKE '<doc>:%'` delete; ids only, unlinkable once rows are gone | low | **Status: fixed in R14-02 (renamed to hashes + tombstone; physical DELETE needs a grant, next migration).**
| R13-D76 | SQS: a job queued before the erasure still names the erased profile (in `storageKey`) and document; when the worker then fails on it, the DLQ and api-events get messages with the same ids. Retention 4 days (queue) and 14 days (DLQ) | SQS cannot delete by content. Either accept ids-only messages for the retention window and document it, or have the worker skip jobs whose document is gone (needs a deletion event, see D79) | low | **Status: fixed in R14-02 (worker drops tombstoned jobs; R17-16 closes two gaps: unknown-type jobs and failing steps of an erased document were still DLQd with the id; the test now asserts the queues are empty after the worker ran, as SQS cannot delete by content before that).**
| R13-D77 | Redis rate-limit keys use the IdP subject; they expire by TTL (1 minute and 24 hours) | delete `medilens:rl:*:<sub>` in the erase flow (new `UsageLimiter` port), or document the 24 h TTL as the exception | low **Fixed in R14-01.** |
| R13-D78 | `analytics.product_events` keeps `sha256(salt \|\| profile_id)` events until the next daily rebuild (up to 24 h); the table is missing from the inventory | document the 24 h lag, or run the mart refresh after an erasure | low **Fixed in R14-01.** |
| R13-D79 | there is no deletion event for the worker. A job that is still queued or in flight is run against an erased document: the worker recreates a `worker.document_status` row (`failed`) for it and sends events to api-events. It cannot recreate objects when the source object is gone, but a job already past its read could write `raw/ pre/ ocr/` after the erasure (race, not reproduced) A READ COMMITTED window between the tombstone check and the status upsert in `PgStatusRepo.set` can leave at most one orphan `worker.document_status` row (no profile data). | emit an erasure event (or check document existence through the API) before each step | medium | **Status: fixed in R14-02 (tombstone written in the erase transaction; worker checks it before running, before writing status and in `PgStatusRepo.set`).**
| R13-D80 | **AWS only, not testable locally:** `api_task` in `infra/terraform/envs/{staging,prod}/services.tf` grants `s3:GetObject` on `extractions/*` of the phi bucket and no `s3:ListBucket`, `s3:DeleteObject`, `s3:ListBucketVersions` or `s3:DeleteObjectVersion` on it (and no `ListBucket` on quarantine). `S3DsrStorage` therefore gets AccessDenied and `DELETE /v1/me` fails (and `GET /v1/me/export` fails the same way when it looks up originals). Compare ADR-0007 and the PR #394 risk note | owner/infra decision: add the statements to `api_task` (apply from CI only) and re-run this test against the real policy in a staging drill | **high** |
| R13-D81 | ai-gateway keeps per-profile answers (`SemanticCache`, `_cache`, TTL 3600 s by default) and token usage in process memory with no erasure hook; not driven by `DELETE /v1/me` and not testable through it | add an authenticated purge endpoint called from the erase flow, or document the 1 h bound | low |

## Not covered
- Backups, RDS snapshots and phi-service ciphertext in backups: expire by retention (inventory); not testable locally.
- Real AWS (IAM, KMS key deletion, S3 lifecycle timing, CloudFront, Orthanc): out of scope for a local test; see D80.
- Orthanc and DICOMweb stores (ADR-0007, `CT-O03`): not in the repository yet.
- OCR text from the `ocr` extra and real CT intake (needs `cv2` and PaddleOCR; replaced by the worker's own store methods).
- Concurrency (a request arriving while an erasure runs).

## Inventory updates needed (follow-up, not in this PR)
`docs/data/dsr-store-inventory.md` should gain: `ct/{doc}/` in the S3 prefix list (D71), versions and multipart (D72/D74), `worker.idempotency_keys`, the SQS queues, Redis `medilens:rl:*`, `analytics.product_events` and the ai-gateway caches, each with its erase rule or its documented retention.
