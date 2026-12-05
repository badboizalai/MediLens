# DAST and fuzz (S12-T117, deepened in S14-T133)

ZAP API scan, schemathesis and a cross-user IDOR probe against the **local** API with synthetic users and data. Results: `docs/security/reviews/2026-12-dast-fuzz.md`. Needs docker, uv, ~3 GB free RAM. Run from the repo root.

```bash
OUT=/tmp/medilens-dast   # outside the repo: holds tokens, ids and raw reports; never commit it
DB=postgresql+psycopg://medilens:medilens_dev@127.0.0.1:5433/medilens   # superuser: migrate + seed only
export AWS_ACCESS_KEY_ID=dast AWS_SECRET_ACCESS_KEY=dast MEDILENS_S3_ENDPOINT_URL=http://127.0.0.1:9333

# 1. Postgres (5433) + S3 emulator (9333), migrations, and an RLS-subject login for the API.
#    The API must NOT run as the superuser: superusers bypass RLS, which is the ownership boundary.
docker compose -p medilens-dast -f tests/dast/compose.yml up -d --wait
(cd apps/api && DATABASE_URL=$DB uv run alembic upgrade head)
docker compose -p medilens-dast -f tests/dast/compose.yml exec -T postgres \
  psql -U medilens -c "CREATE ROLE dast_app LOGIN PASSWORD 'dast_app' IN ROLE app_rw"

# 2. Local JWKS (8099) + tokens for patients A, B, grantee C and an admin
uv run --project apps/api python tests/dast/auth_fixture.py $OUT &

# 3. API on 8011 with the real token validator against that JWKS
(cd apps/api && DATABASE_URL=postgresql+psycopg://dast_app:dast_app@127.0.0.1:5433/medilens \
  MEDILENS_OIDC_ISSUER=http://127.0.0.1:8099/realms/medilens \
  MEDILENS_OIDC_JWKS_URL=http://127.0.0.1:8099/jwks \
  CT_ENABLED=true uv run uvicorn medilens.main:app --host 127.0.0.1 --port 8011) &

# 4. Synthetic data for A and B (+ B's share to C, admin break-glass grant on B)
DATABASE_URL=$DB uv run --project apps/api python tests/dast/seed.py http://127.0.0.1:8011 $OUT

# 5. Probes and scans. Exit code 1 = findings
uv run --project apps/api python tests/dast/idor_probe.py http://127.0.0.1:8011 $OUT  # A/admin vs B's ids
tests/dast/run_fuzz.sh http://127.0.0.1:8011 $OUT a       # A, path ids pinned to A's data
tests/dast/run_fuzz.sh http://127.0.0.1:8011 $OUT admin   # admin, active break-glass grant pinned
tests/dast/run_zap.sh  http://127.0.0.1:8011 $OUT         # as A; reports in $OUT/zap/

# 6. Tear down
kill %1 %2; docker compose -p medilens-dast -f tests/dast/compose.yml down -v
```

Order matters: run `idor_probe.py` before the fuzz runs (schemathesis may withdraw consents, revoke shares or confirm documents). `zap-rules.conf` is empty on purpose: tuning (IGNORE) requires a written justification in the review. ZAP uses `--network host` and `-Xmx1536m`; raise the heap if you have RAM.
