# Authorisation matrix (generated)

Generated on 2026-12-05 at commit `8860613` by `AUTHZ_MATRIX_OUT=../../docs/qa/authz-matrix.md uv run pytest tests/authz` in `apps/api`, against a Testcontainers PostgreSQL database (R10-06). All 34 `/v1` routes are measured; none are unmeasured, none deviate. Cells show `observed status` and a tick when it meets the expectation of the route class. `deny` = 403/404; `allow` = authorised (any status other than 401/403/404/5xx, e.g. 200/201/204 or a business 4xx).

| Route | Class | anonymous | other | grantee | admin | owner | admin+break-glass |
|---|---|---|---|---|---|---|---|
| `GET /v1/me` | self | 401 (want 401) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok |
| `DELETE /v1/me` | self | 401 (want 401) ok | 400 (want allow) ok | 400 (want allow) ok | 400 (want allow) ok | 400 (want allow) ok | 400 (want allow) ok |
| `GET /v1/me/export` | self | 401 (want 401) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok |
| `GET /v1/me/consents` | self | 401 (want 401) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok |
| `POST /v1/me/consents/{consent_type}` | self | 401 (want 401) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok |
| `POST /v1/me/consents/{consent_type}/withdraw` | self | 401 (want 401) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok |
| `POST /v1/profiles/{profile_id}/documents` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 201 (want allow) ok | 404 (want deny) ok |
| `POST /v1/documents/{document_id}/complete` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 409 (want allow) ok | 404 (want deny) ok |
| `GET /v1/documents/{document_id}` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `GET /v1/documents/{document_id}/pages/{page_no}/image` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `GET /v1/documents/{document_id}/events` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `POST /v1/profiles/{profile_id}/ct-uploads` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 201 (want allow) ok | 404 (want deny) ok |
| `POST /v1/ct-uploads/{upload_id}/parts:presign` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 409 (want allow) ok | 404 (want deny) ok |
| `POST /v1/ct-uploads/{upload_id}/complete` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 409 (want allow) ok | 404 (want deny) ok |
| `DELETE /v1/ct-uploads/{upload_id}` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 204 (want allow) ok | 404 (want deny) ok |
| `GET /v1/documents/{document_id}/fields` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `PATCH /v1/documents/{document_id}/fields/{field_id}` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `POST /v1/documents/{document_id}/confirm` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 204 (want allow) ok | 404 (want deny) ok |
| `GET /v1/profiles/{profile_id}/findings` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `POST /v1/profiles/{profile_id}/reported-findings` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 201 (want allow) ok | 404 (want deny) ok |
| `GET /v1/profiles/{profile_id}/export/fhir` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `GET /v1/profiles/{profile_id}/ct-findings` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `POST /v1/profiles/{profile_id}/knowledge/search` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `GET /v1/profiles/{profile_id}/anatomy` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `PUT /v1/profiles/{profile_id}/anatomy` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `POST /v1/profiles/{profile_id}/shares` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 201 (want allow) ok | 404 (want deny) ok |
| `GET /v1/profiles/{profile_id}/shares` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok |
| `DELETE /v1/shares/{share_id}` | owner | 401 (want 401) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok | 204 (want allow) ok | 404 (want deny) ok |
| `GET /v1/shared/{share_id}` | grantee | 401 (want 401) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok |
| `GET /v1/shared/{share_id}/findings` | grantee | 401 (want 401) ok | 404 (want deny) ok | 200 (want allow) ok | 404 (want deny) ok | 404 (want deny) ok | 404 (want deny) ok |
| `GET /v1/admin/stats` | admin | 401 (want 401) ok | 403 (want 403) ok | 403 (want 403) ok | 200 (want allow) ok | 403 (want 403) ok | 200 (want allow) ok |
| `POST /v1/admin/break-glass` | admin | 401 (want 401) ok | 403 (want 403) ok | 403 (want 403) ok | 201 (want allow) ok | 403 (want 403) ok | 201 (want allow) ok |
| `GET /v1/admin/break-glass/{grant_id}/documents` | break-glass | 401 (want 401) ok | 403 (want 403) ok | 403 (want 403) ok | 403 (want 403) ok | 403 (want 403) ok | 200 (want allow) ok |
| `GET /v1/flags` | self | 401 (want 401) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok | 200 (want allow) ok |

## Public allow-list

| Route | Reason |
|---|---|
| `GET /healthz` | liveness probe, no data |
| `GET /readyz` | readiness probe, no data |
| `GET /openapi.json` | API schema; hidden in prod (docs_enabled=False) |
| `GET /docs` | Swagger UI; hidden in prod (docs_enabled=False) |
| `GET /docs/oauth2-redirect` | Swagger UI helper; hidden in prod |

## Service-to-service routes (not in the API app)

These are separate FastAPI apps authenticated with short-lived HMAC service tokens
(`docs/architecture/service-auth.md`), not user tokens, so they have no owner/other/grantee
actors. Observed by their own suites, not by this generator.

| Service | Route | Anonymous / bad token | Valid service token | Tests |
|---|---|---|---|---|
| ai-gateway | `GET /healthz` | 200 (public probe) | 200 | `apps/ai-gateway/tests` |
| ai-gateway | `POST /v1/complete` | 401 (missing, garbage, expired, wrong audience, tampered, wrong secret, secret unset) | 200 inside token scope; 403 when `tenant_id`/`profile_id` is not in the token claims | `test_gateway.py::test_bad_token_401`, `test_secret_unset_fails_closed`, scope cases |
| phi-service | `GET /healthz` | 200 (public probe) | 200 | `apps/phi-service/tests/test_health.py` |
| phi-service | `POST /v1/subjects` | 401 (same bad-token set, replay, secret unset) | 201 | `test_phi.py::test_unauthorized`, `test_replayed_token_rejected`, `test_no_token_configured_denies_all` |
| phi-service | `GET /v1/subjects/{key}` | 401 | 200 | same |
| phi-service | `DELETE /v1/subjects/{key}` | 401 | 204 | same |

No test was missing, so none was added.
