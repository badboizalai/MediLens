# k6 load tests (S12-T116)

Local run only; results and NFR verdicts in `docs/qa/perf-report.md`. Synthetic data only.

| Script | Scenario | Env |
|---|---|---|
| `read.js` | Authenticated GETs (me, document, fields, findings), constant arrival rate. NFR-02/03 | `API_URL` `RATE` `DURATION` `VUS` `SEED_FILE` or `TOKEN`+`PROFILE_ID`+`DOC_ID` |
| `upload.js` | presign, PUT, complete, poll to terminal status; Trend `doc_processing_ms`. NFR-04 | `API_URL` `VUS` `DURATION` `PACE` `TERMINAL` `SEED_FILE` or `TOKEN`+`PROFILE_ID` |
| `seed.py` | Seeds synthetic users (with `ai_processing_overseas` consent), mints dev tokens + JWKS. Refuses non-local DBs | `DATABASE_URL`, `--out` |
| `docker-compose.k6.yml` | Postgres + SeaweedFS S3 only | |

Exact commands: `docs/qa/perf-report.md`. Tokens land in `/tmp/medilens-k6-seed` (outside the repo): never commit them.
