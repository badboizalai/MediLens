# DAST and fuzz (S12-T117)

ZAP API scan and schemathesis against the **local** API as a synthetic user. Results: `docs/security/reviews/2026-12-dast-fuzz.md`. Needs docker, uv, ~3 GB free RAM. Run from the repo root.

```bash
OUT=/tmp/medilens-dast   # outside the repo: holds the token and raw reports; never commit it

# 1. DB on port 5433 (own compose project) and migrations
docker compose -p medilens-dast -f tests/dast/compose.yml up -d --wait
DATABASE_URL=postgresql+psycopg://medilens:medilens_dev@127.0.0.1:5433/medilens \
  uv run --project apps/api alembic upgrade head

# 2. Local JWKS + synthetic-user token (port 8099); DAST_ROLES=admin for admin endpoints
uv run --project apps/api python tests/dast/auth_fixture.py $OUT &

# 3. API on 8011 using the real token validator against that JWKS
DATABASE_URL=postgresql+psycopg://medilens:medilens_dev@127.0.0.1:5433/medilens \
MEDILENS_OIDC_ISSUER=http://127.0.0.1:8099/realms/medilens \
MEDILENS_OIDC_JWKS_URL=http://127.0.0.1:8099/jwks \
  uv run --project apps/api uvicorn medilens.main:app --host 127.0.0.1 --port 8011 &

# 4. Scans (ZAP ~30 s, schemathesis ~10 s). Exit code 1 = findings
tests/dast/run_zap.sh   http://127.0.0.1:8011 $OUT    # reports: $OUT/zap/zap.{json,html}
tests/dast/run_fuzz.sh  http://127.0.0.1:8011 $OUT    # JUnit: $OUT/schemathesis/

# 5. Tear down
kill %1 %2; docker compose -p medilens-dast -f tests/dast/compose.yml down -v
```

`zap-rules.conf` is empty on purpose: tuning (IGNORE) requires a written justification in the review. ZAP uses `--network host` and `-Xmx1536m`; raise the heap if you have RAM.
