# Concurrency and idempotency on real PostgreSQL (R13-X01, 2026-12)

Method: Testcontainers `pgvector/pgvector:pg16` on a random port (fixtures of `apps/api/tests/db/conftest.py` and
`apps/worker/tests/storage/conftest.py`; skips without Docker). Each test pins one interleaving with an
`Event`/`Barrier`, so the outcome is deterministic. Synthetic data only.

- API: `apps/api/tests/shared/test_concurrency_api.py`
- Worker: `apps/worker/tests/storage/test_concurrency_worker.py`
- 20 repetitions: `pytest --keep-duplicates <file> <file> ... (20 times) -p no:warnings`
  (worker: 80 passed = 4 tests x 20; API: 200 passed = 10 tests x 20).

## Targets with a forced-interleaving test (passing)

| Target | Interleaving forced | Result |
|---|---|---|
| Outbox relay, two relays | A locks its batch and blocks inside `publish`; B starts | B gets 0 rows (`SKIP LOCKED`); 5 rows published once |
| Outbox relay, backlog split | A (batch 3) blocked mid-publish; B (batch 3) | disjoint 3+3 rows, none twice |
| Outbox relay, publish error | A raises in `publish` | row stays unpublished; next relay publishes it once |
| Status events (api consumer) | Delivery 1 holds the document row uncommitted; delivery 2 waits | `applied` then `ignored`; status unchanged |
| Status events, two stages | `validated` and `extracted` released by a barrier, both orders | always ends `extracted`, never regresses |
| Extraction ingest (`ingest_extraction`) | Delivery 1 inserts the run uncommitted; redelivery waits on `ON CONFLICT` | `ingested` + `duplicate`; 1 run, 1 field row |
| Upload complete, same content in two documents | both pass `has_duplicate`, then race `mark_uploaded` | unique index: one `uploaded`, one `rejected` + `DuplicateDocument`; 1 outbox event |
| Share revoke | both read the unrevoked grant, then revoke | both `True`; one timestamp stored, no second row |
| Account erase, twice at once | both read the profile list before either deletes | both finish with the same single receipt; user and profiles gone (F4 fixed) |
| Worker status `set` | two workers `UPLOADED -> VALIDATED` | one OK, one `InvalidTransition` (row lock `FOR UPDATE`, `postgres.py` `PgStatusRepo.set`) |
| Worker status, fail vs advance | `PREPROCESSED` and `FAILED` together | always `FAILED`; advance refused only if `FAILED` was first |
| Worker idempotency lease | 4 redeliveries after the lease expired | exactly one `claim` wins |
| Worker idempotency mark vs claim | `mark` and `claim` together | key ends done; no later claim succeeds |

## Targets that cannot race (reason)

- **Idempotency-Key header** (upload presign, share create, DSR): no handler reads it. `Idempotency-Key` and `If-Match` are only
  allow-listed in CORS (`apps/api/src/medilens/main.py:121-125`). Share create and presign create a new row per call by design;
  the idempotent retries that exist are state based (`UploadService.complete`, `abort_ct`, consent grant/withdraw, erase receipt).
- **ETag / If-Match optimistic concurrency**: not implemented in any endpoint (the only ETag is S3 multipart).
- **Document state machine in the API**: single SQL writer `clinical.apply_document_status` (`SELECT ... FOR UPDATE`, migration 0004).
- **Outbox writer**: the row joins the caller's transaction (`SqlOutbox`); nothing to race beyond the relay.

## Defects found (fixed in separate PRs, or reported)

| Id | Where | Race | Status |
|---|---|---|---|
| R13-DX11 | `document/application/service.py` `UploadService.complete` / `complete_ct` | two `complete` calls on the same pending document both pass the `status == uploaded` check; both write one `DocumentUploaded`/`CtUploaded` outbox row, so the worker gets two jobs | fix PR |
| R13-DX12 | `clinical/infra/sql_repository.py` `load_run` + `replace` (`ClinicalService.project_run`) | two concurrent confirms of one run both clear nothing and both insert: duplicate encounters, conditions, body findings | fix PR |
| F3 | `identity/infra/dsr_repository.py` `grant` | no unique index on active `(user_id, type, terms_version)`: two simultaneous grants insert two active consent rows (the documented idempotency does not hold) | fixed (R14-04): partial unique index `consents_active_uniq` (migration 0019; existing duplicates are withdrawn) + `INSERT ... ON CONFLICT DO NOTHING`; test `test_concurrent_consent_grant_keeps_one_active_row` |
| F4 | `identity/application/dsr_service.py` `erase` | two simultaneous erases both pass and write two receipts; the "original receipt" promise holds only for sequential repeats | fixed (R14-05: per-subject advisory lock, receipt re-checked after it) |
| F5 | `document/infra/sql_repository.py` `count_pending` | `MAX_PENDING_UPLOADS` is check-then-insert; N simultaneous presigns can exceed the cap by N-1 (soft quota, low severity) | fixed in R14-06: per-profile `pg_advisory_xact_lock` taken in `count_pending`, held to commit; `test_concurrent_presigns_at_cap_minus_one_admit_exactly_one` |
