# Local image smoke of PR #382 (R13-05)

Question: is risk R56 (worker image cannot start; api image lacks `data/terminology`) fixed by #382
(`fix/R12-D01-worker-image-assets`, head 6a3a5e1)? Local, synthetic data only, no paid API.

## Verdict
R56 as stated: **fixed**. The worker image starts and processes a document with real OCR, and the api image
carries `data/terminology`. **One more defect, not in R56:** the api image still crashes on import
(`No module named 'httpx'`, runtime dep missing). Fixed separately in #399; #382 plus #399 gives a working api image.

## Method
- Images built exactly as the #382 workflow diff: `docker build -f apps/<svc>/Dockerfile -t ... .` from the repo root
  (per-Dockerfile `Dockerfile.dockerignore`), one at a time.
- Stack: compose project `r13smoke` (Postgres from `tests/dast/compose.yml`, port 5433), moto server for S3+SQS
  on the host (5555; the repo compose has SeaweedFS S3 but no SQS), Alembic migrations from the repo,
  DAST JWKS auth fixture. Containers `--network host`: api (uvicorn), outbox relay, api-events consumer
  (same api image), worker. This is the harness of `tests/perf/nfr04_stack.py` with the four processes swapped for images.
- Extraction: no LLM. `tests/perf/stack_worker.py` (mounted read-only) swaps the gateway client for `CannedGateway`.
  OCR is real (`WORKER_OCR_ENGINE=paddle-vietocr`, CPU). The page is the NFR-04 synthetic PNG, not a "Nguyen Van Test"
  page; no real data.
- Flow: presign -> PUT -> complete -> relay -> SQS -> worker -> events -> consumer -> `GET /v1/documents/{id}`.

## Results
| Check | Result |
|---|---|
| Image size api / worker | 425 MB / 977 MB (`/opt/models` 161 MB) |
| Build time (cold-ish cache, this host) | worker 3 min 25 s; api seconds (cached base) |
| Non-root | api, relay, consumer, worker all `uid=10001` |
| Worker imports `medilens_worker.main` | ok; package at `/app/apps/worker/src` (editable) |
| ml/prompts, ml/schemas, units, data/terminology in worker | present under `/app` |
| OCR weights offline (`--network none`) | `PaddleVietOcrEngine().load()` ok in 6.5 s |
| `/opt/models` read-only for runtime user | `touch` -> Permission denied |
| api as built by #382 | **crash: `ModuleNotFoundError: httpx`** (core/flags.py) |
| api + httpx (#399) | starts; OpenAPI region enum has 141 codes; `region_codes()` = 141; `locate("left ventricle")` -> `heart_lv`, `locate("hàm trên")` -> `jaw_upper` |
| Document end to end | 1 doc, `needs_review` in 10.6 s (includes first OCR model load); DLQs 0 |
| Memory (docker stats, after doc) | worker 1.02 GiB, api 116 MiB, relay 59 MiB, consumer 77 MiB, postgres 79 MiB |

Worker log excerpt: `document.ocr -> ocr_done`, `rules_unit pages=1 unit=dental`, `document.extract -> extracted`,
`document.finalize -> needs_review`.

## Not checked
- Whole worker run with the network disabled (needs SQS/S3 over the network); only the OCR load was checked offline.
- Trivy scan, ECR push, ECS task start, `ai-gateway` image, GPU/CT (`WORKER_CT_ENABLED` off).
- Alembic ran from the host repo, not from an image (neither image ships migrations; the deploy path is outside #382).
- Single document, not a load test (see `csp-nfr04-2026-12.md`).
