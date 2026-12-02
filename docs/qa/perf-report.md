# Performance report: k6 local baseline (S12-T116)

Targets: NFR-02 read p95 <= 300 ms (p99 <= 1 s), NFR-03 50 req/s sustained and 200 req/s for a 5-min peak, NFR-04 95% of documents reach a terminal status < 2 min.
All numbers below are real k6 output from one local run (2026-12-02). Staging/prod: **pending**.

## Environment
- Host: WSL2, AMD Ryzen 9 9950X3D (32 logical CPUs), 15.5 GB RAM shared with other work. k6 v2.3.0 on the same host (load generator competes with the API).
- API: FastAPI via `uvicorn` **single process**, Python 3.10, no reload; DB role `app_load` (non-owner, RLS applies). Postgres 16 + pgvector and SeaweedFS S3 in docker (`-p medilens-k6`). Token validation is real, against a local JWKS (`tests/load/seed.py`).
- Data: 20 synthetic users x 5 documents x 10 fields x 50 findings. No real data.
- VUs capped at 20.

## Commands
```bash
docker compose -p medilens-k6 -f tests/load/docker-compose.k6.yml up -d --wait
export DATABASE_URL=postgresql+psycopg://medilens:medilens_dev@localhost:55432/medilens
(cd apps/api && uv run alembic upgrade head)
uv run --project apps/api python tests/load/seed.py --out /tmp/medilens-k6-seed
(cd /tmp/medilens-k6-seed && python3 -m http.server 8765 --bind 127.0.0.1 &)      # JWKS
# create bucket medilens-quarantine on the S3 endpoint (boto3 create_bucket, dummy creds)
cd apps/api && AWS_ACCESS_KEY_ID=x AWS_SECRET_ACCESS_KEY=x AWS_DEFAULT_REGION=ap-southeast-1 \
  DATABASE_URL=postgresql+psycopg://app_load:app_load@localhost:55432/medilens \
  MEDILENS_OIDC_ISSUER=http://localhost:8765/ MEDILENS_OIDC_JWKS_URL=http://127.0.0.1:8765/jwks.json \
  MEDILENS_S3_ENDPOINT_URL=http://127.0.0.1:59000 \
  uv run uvicorn medilens.main:app --host 127.0.0.1 --port 8000 &
RATE=50  DURATION=2m k6 run tests/load/read.js
RATE=200 DURATION=5m k6 run tests/load/read.js
TERMINAL=uploaded VUS=5 DURATION=1m k6 run tests/load/upload.js
docker compose -p medilens-k6 down -v
```

## Results

### NFR-02 / NFR-03 sustained: read path, 50 req/s, 2 min: PASS
```
http_req_duration: avg=6.38ms med=7.02ms p(90)=8.9ms p(95)=9.42ms max=30.91ms   (p99=13.71ms)
http_req_failed..: 0.00% 0 out of 6000
http_reqs........: 6000 49.999579/s
checks 100% (6000/6000)   ✓ p(95)<300  ✓ p(99)<1000  ✓ rate<0.01  ✓ rate>=47.5
```

### NFR-03 peak: read path, 200 req/s, 5 min, 20 VUs: FAIL (throughput), latency within NFR-02
```
http_req_duration: avg=109.66ms med=124.95ms p(90)=153.47ms p(95)=162.82ms max=321.08ms  (p99=201.51ms)
http_req_failed..: 0.00% 0 out of 49231
http_reqs........: 49231 164.068766/s
dropped_iterations: 10770 (35.9/s)
✓ p(95)<300  ✓ p(99)<1000  ✓ rate<0.01  ✗ http_reqs rate>=190 (got 164.07/s)
```
The 200 req/s target was not served: one uvicorn worker plus the k6 generator on the same host saturated at about 164 req/s (latency rose from ~7 ms to ~125 ms median as all 20 VUs stayed busy). No errors. Prod runs several ECS tasks; this does not show the deployed limit. Re-run against staging with more tasks and a separate load generator before concluding either way.

### NFR-04: upload to terminal status: NOT MEASURED (partial)
Run with `TERMINAL=uploaded`, i.e. the API-side stage only (presign, PUT, complete), because no worker, OCR or LLM runs locally and documents never go past `uploaded`.
```
doc_processing_ms: avg=302.68ms med=85ms p(90)=1.3s p(95)=2.11s max=2.11s
doc_processed_within_2min: 100.00% 45 out of 45   (this is "reached `uploaded`", NOT the NFR-04 outcome)
http_req_failed: 0.00% 0 out of 135
```
Do not read this as NFR-04 compliance. Uploads are paced at one per 7 s per VU because the API caps uploads at 10/min and 50/day per user (SEC-AP-08); an unpaced first attempt got 429 on 99% of presigns, which is the limiter working. Seed includes consent `ai_processing_overseas`, required since #173.

## Not measured, and why
- NFR-04 end to end (OCR + LLM extraction): needs worker, SQS, OCR engine and Bedrock; none run locally. Run `upload.js` with the default `TERMINAL` against staging.
- Real S3/KMS/network latency, multiple API tasks, RDS sizing, WAF/CloudFront: local only.
- Mixed read/write load, 100 docs/hour target, soak/spike tests, DB behaviour beyond 20 users x 250 rows.
- Latency under a load generator on separate hardware (here it shares the CPU with the API).

## Pending
Staging and prod runs (`API_URL`, `TOKEN`, `PROFILE_ID`, `DOC_ID` env; same scripts). Raw outputs of this run were not committed (they sit in `/tmp`).
