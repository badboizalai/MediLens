# k6 smoke/load on the local stack (R10-09)

Date: 2026-12-05. Local WSL2 only, **not** prod or staging. Synthetic data only. Method and NFRs as in `docs/qa/perf-report.md` (NFR-02 read p95 <= 300 ms, p99 <= 1 s; NFR-03 50 req/s sustained, 200 req/s peak; NFR-04 95% of documents terminal < 2 min).

## Environment
- Host: WSL2, 32 logical CPUs (`nproc`), 15 GB RAM (`free -g`) with about 9-11 GB already used by other work, so results are noisy.
- Versions: k6 v2.3.0, Docker 29.1.3, uv 0.13.5, Python 3.10 for the API (uv venv), Postgres 16 + pgvector and SeaweedFS (latest image) in docker.
- Stack: the minimal `tests/load/docker-compose.k6.yml` (Postgres + S3) as in the perf report, not the full `make up` stack (no Redis, Keycloak, worker, OCR or LLM). API = single `uvicorn` process, no reload, DB role `app_load` (RLS applies), real token validation against a local JWKS. k6 shares the host with the API.
- Data: 20 users x 5 documents x 50 findings (`tests/load/seed.py`).

## Commands
```bash
docker compose -p medilens-k6 -f tests/load/docker-compose.k6.yml up -d --wait
export DATABASE_URL=postgresql+psycopg://medilens:medilens_dev@localhost:55432/medilens
(cd apps/api && uv run alembic upgrade head)
uv run --project apps/api python tests/load/seed.py --out /tmp/medilens-k6-seed
# JWKS: python3 -m http.server 8765 --bind 127.0.0.1 (in the seed dir); create bucket medilens-quarantine
# API: uvicorn medilens.main:app --host 127.0.0.1 --port 8000 (env as in perf-report.md)
k6 run tests/load/smoke.js
RATE=50  DURATION=2m k6 run tests/load/read.js
RATE=200 DURATION=5m k6 run tests/load/read.js
TERMINAL=uploaded VUS=5 DURATION=1m k6 run tests/load/upload.js
```

## Results
| Script | Load | p50 | p95 | p99 | Error rate | RPS | Thresholds |
|---|---|---|---|---|---|---|---|
| `smoke.js` (`/healthz`) | 5 VUs, 30 s | 3.04 ms | 5.05 ms | not exported | 0% (0/44565) | 1485/s | PASS (p95 < 500 ms) |
| `read.js` | 50 req/s, 2 min, <= 20 VUs | 7.49 ms | 10.77 ms | 87.08 ms | 0% (0/5740) | 47.83/s | PASS (p95 < 300, p99 < 1000, rate >= 47.5) |
| `read.js` | 200 req/s, 5 min, <= 20 VUs | 120.55 ms | 162.11 ms | 209.75 ms | 0% (0/50012) | 166.66/s | FAIL: throughput only (needs >= 190); latency within NFR-02 |
| `upload.js` `TERMINAL=uploaded` | 5 VUs, 1 min, paced 7 s | 22.14 ms | 63.3 ms | not exported | 0% (0/135) | 2.09/s (0.70 uploads/s) | PASS; `doc_processing_ms` p95 1.1 s |

Notes:
- 50 req/s run: 261 iterations dropped (k6 "Insufficient VUs", 20 VU cap) and one request took 6.9 s (max). A single outlier of this size was not seen in the 2026-12-02 run (max 31 ms); it coincided with a busy host and was not reproduced in the 5-min run (max 317 ms). Not treated as a defect, but worth a re-run on quieter hardware.
- 200 req/s: 9988 iterations dropped (33/s). Same saturation as 2026-12-02 (164/s then, 167/s now): one uvicorn process plus the generator on one host. It does not show the deployed limit.
- Upload: API-side stage only (presign, PUT, complete). NFR-04 is **not measured**; no worker, OCR or LLM runs locally, so documents stay at `uploaded`.
- Upload p99 and smoke p99 were not recorded (default k6 summary has no p99); max upload request was 1 s.

## Caveats
Single host (WSL2, docker bridge networking), k6 competes with the API for CPU, no CDN/WAF/TLS, SeaweedFS instead of S3/KMS, no worker/OCR/LLM (none stubbed, simply absent), VUs capped at 20, one API process, host RAM shared.

## Harness fix required to run
`upload.js` returned 403 on 100% of presigns (45/45): the seed only granted `ai_processing_overseas`, but uploads now also require `health_data_processing` (`CONSENT_PROCESSING` in `apps/api/src/medilens/modules/document/domain/models.py`). `tests/load/seed.py` now grants both. No threshold changed. The numbers above are from the re-run after the fix.

## Defects
No real failures (no 5xx, no crashes; API log had no tracebacks or 500s). Not defects: 200 req/s throughput shortfall (laptop, single process).

| Id | Title | Severity | Suspected file | Repro |
|---|---|---|---|---|
| R10-D01 (placeholder) | Load seed missed the `health_data_processing` consent, so every upload presign gave 403 | Low (test harness, fixed here) | `tests/load/seed.py` | Seed on `main` (before this PR), run `upload.js`: 100% 403 on presign |

## Cleanup
API, JWKS server and the k6 compose project (`down -v`) were stopped after the runs; the full `make up` stack was never started, so `make down` had nothing to stop. Raw k6 outputs and tokens stayed outside the repo.
