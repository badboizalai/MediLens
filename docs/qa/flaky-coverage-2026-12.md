# Flaky-test hunt and coverage, 2026-12 (R11-07)

Synthetic data only. Machine: WSL2, Python 3.10, Testcontainers Postgres (no local stack).

## Commands

```
uv run pytest -p no:cacheprovider -rf                     # full python suite (testpaths from pyproject), x3
NODE_OPTIONS=--max-old-space-size=2048 pnpm test           # design-system + web vitest, x3
uv run pytest apps --cov=apps/api/src/medilens --cov=apps/worker/src/medilens_worker \
  --cov=apps/ai-gateway/src/medilens_ai_gateway --cov=apps/phi-service/src/medilens_phi \
  --cov-report=json:cov.json --cov-report=term-missing:skip-covered
pnpm --filter @medilens/web exec vitest run --coverage
```

## Flake runs (no code changes between runs)

| Suite | Run 1 | Run 2 | Run 3 | Failed in some runs only |
|---|---|---|---|---|
| python (1393 tests) | 1393 pass, 10 skip, 331 s | 1393 pass, 10 skip, 330 s | 1393 pass, 10 skip, 334 s | none |
| vitest design-system (16) | pass | pass | pass | none |
| vitest web (268, 40 files) | pass | pass | pass | none |

No flake observed in 3 runs each, so no flake fix was made (no retries or sleeps added). 3 runs only
rule out frequent flakes; the 10 skips are env-gated (e.g. real Redis, optional extras).

## Coverage (line coverage, `apps` tests only; before = origin/main, after = this PR)

| App | Before | After |
|---|---|---|
| api | 96.1% (3272/3406) | 96.2% (3275/3406) |
| worker | 89.5% (2267/2532) | 89.5% (2267/2532) |
| ai-gateway | 97.6% (490/502) | 97.6% (490/502) |
| phi-service | 97.5% (269/276) | 97.5% (269/276) |
| web (vitest v8, lines) | 76.54% stmts / 89.85% branch | unchanged (no web tests added) |

## Uncovered lines in `apps/api` routers (before)

All authz (401/403/404 ownership) paths of every route are exercised by
`tests/authz/test_route_matrix.py` plus per-module tests; the misses are:

- Dependency wiring, not behaviour (`get_session_factory`, `get_storage`, `get_page_images`,
  `get_dsr_storage`, `get_consent_gate`/`get_dsr_stores` "not wired" guards): admin 40, clinical 107,
  document 99/111/116/121/126-129/134, extraction 49, identity 43/55, knowledge 47/58, patient 74, sharing 69.
  Tests override these; left uncovered on purpose.
- Error branches (now covered):
  - document 309: CT re-presign rate limit -> 429 with Retry-After.
  - patient 98-99: `viewer.opened` commit failure is swallowed, the read still returns 200.

## Tests added

- `apps/api/tests/document/test_ct_upload.py::test_represign_rate_limit_is_429_with_retry_after`
- `apps/api/tests/patient/test_anatomy.py::test_viewer_open_commit_failure_is_swallowed`

## Remaining gaps (not addressed)

worker: `ocr/preprocess.py` 1%, `queue/sqs.py` 0%, `ocr/adapters.py` 54%, `main.py` 57% (need the OCR
extra or AWS; out of scope for a test-only PR). api: `knowledge/ingest.py` 0% (CLI).
