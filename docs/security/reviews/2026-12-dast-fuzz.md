# DAST and API fuzz baseline: OWASP ZAP + schemathesis (S12-T117)

Date 2026-12-02. Reviewer: security-engineer (+ qa-engineer). Refs: OWASP ASVS L2 V14, plan D117 ("0 High"). Target: **local** API only (staging does not exist yet); results do not cover AWS/WAF/TLS. Findings are not fixed here; fixes are S14-T133.

## Setup

| Item | Value |
|---|---|
| Target | `apps/api` from source at this commit, `uvicorn` on `127.0.0.1:8011`, `ENV=local`, Postgres 16 (pgvector) migrated to head via `tests/dast/compose.yml` (project `medilens-dast`, port 5433, tmpfs) |
| Auth | Real `TokenValidator` (iss/aud/exp/RS256/kid checks). Only the key source is local: `tests/dast/auth_fixture.py` serves a JWKS and mints a 2 h token for a random synthetic user, role `patient`. Token lives outside the repo |
| ZAP | `zaproxy/zap-stable` = ZAP 2.17.1, `zap-api-scan.py -f openapi`, spec `/openapi.json` (25 operations), token injected by replacer rule (`-z`), `-Xmx1536m` (host RAM limited) |
| schemathesis | 4.34.4 (pinned in script), `--checks all --max-examples 25 --seed 117 --workers 1`, `Authorization` header |
| Rules tuning | **None.** `tests/dast/zap-rules.conf` is empty (no IGNORE), so nothing needs justification |
| Duration | ZAP 31 s (119 rules PASS), schemathesis 10 s (1027 test cases generated) |

Commands: see `tests/dast/README.md`.

## Result summary

| Tool | High | Medium | Low | Info | Other |
|---|---|---|---|---|---|
| ZAP | **0** | **0** | 1 | 2 | 119 passive/active rules PASS, `FAIL-NEW: 0 WARN-NEW: 1` |
| schemathesis | 0 | 0 | 0 | 0 | 10 unique failures, all contract mismatches; **0 server errors (5xx)**, 0 crashes |

D117 DoD (0 High) is met for what was reachable (see limits).

## High / Medium

None from either tool. No SQLi, XSS, path traversal, command injection, SSTI, XXE, Log4Shell/Spring rules, or information-leak (`.env`, actuator, hidden files) rules fired.

## ZAP Low / Info

| Alert | Risk | CWE | Where | Proposed fix | Owner |
|---|---|---|---|---|---|
| Cross-Origin-Resource-Policy header missing [90004] | Low | CWE-693 | `GET /healthz`, `/readyz`, `/openapi.json`, `/v1/me` (all responses lack it) | Add `Cross-Origin-Resource-Policy: same-origin` to `SecurityHeadersMiddleware` (API serves JSON to a single web origin via CORS, which CORP does not affect for `fetch` with CORS) | backend-engineer, S14-T133 |
| Client error response code returned [100000] | Info | n/a | 103 URLs, mostly 400 from ZAP's placeholder parameter values | None (expected) | n/a |
| Non-storable content [10049] | Info | CWE-524 | `Cache-Control: no-store` present | None (desired: SEC-DP no PHI caching) | n/a |

## schemathesis failures (10 unique, grouped)

**5xx / server errors: 0.** **Auth issues: 0 bypasses** (no endpoint answered 2xx without or with invalid credentials in the generated cases; the stateful phase passed 29/29). Auth warning below is about coverage, not a defect.

Schema violations (contract drift between runtime and OpenAPI), all Low, owner backend-engineer, fix in S14-T133:

| Check | Count | Endpoints | Evidence | Proposed fix |
|---|---|---|---|---|
| ST103 undocumented status | 6 | `DELETE /v1/shares/{share_id}`, `GET /v1/profiles/{profile_id}/shares`, `GET /v1/shared/{share_id}`, `GET /v1/shared/{share_id}/findings`, `POST /v1/admin/break-glass`, `POST /v1/profiles/{profile_id}/shares` | Runtime returns 400 Problem Details (`/errors/validation`) for invalid input; OpenAPI documents 422 (FastAPI default) | Declare the 400 validation Problem in `responses` (or map the documented 422 to the real 400) so the contract matches the handler |
| ST202 schema-valid request rejected | 2 | `DELETE /v1/me` (`confirmation: ""`), `POST /v1/profiles/{profile_id}/reported-findings` (`text: ""`) | 400 for empty string the schema accepts | Add `minLength` to the OpenAPI schema (Pydantic `Field(min_length=1)` for the DTO) so the spec states the real constraint |
| ST205 Allow header mismatch | 2 | `OPTIONS /v1/me`, `OPTIONS /v1/profiles/{profile_id}/shares` | 405 with `Allow` listing a subset of the documented methods (Starlette router quirk) | Low value; accept or add an OPTIONS handler |

## Limits (what did not run or did not reach)

- **Admin endpoints not exercised past authz.** Token had role `patient`: `GET /v1/admin/stats`, `POST /v1/admin/break-glass`, `GET /v1/admin/break-glass/{grant_id}/documents` returned only 403 (authorization works for a non-admin, but the admin logic was not fuzzed). Re-run with `DAST_ROLES=admin` plus an active grant; follow-up for S14.
- **Shallow depth on id-bearing routes.** ZAP produced many 400/404 (about 1.7 k of 2.4 k responses were 400) and schemathesis warned that 12 operations returned repeated 404 (no seeded documents/profiles/shares/fields). Logic behind real resources (document pages, findings, knowledge search, upload) is under-tested. Seed synthetic data and supply ids in a schemathesis config in S14.
- **Single user** only: no cross-user IDOR probing. IDOR coverage remains in the pytest authz tests (RULES C4), not DAST.
- Only the API was scanned: no web app (`apps/web`), ai-gateway, phi-service; no TLS, WAF or cloud-edge checks (staging absent).
- The first ZAP run hung without output (JVM likely starved of the default 3.9 GB heap on a loaded host); the reported run uses `-Xmx1536m`. Only the successful run is reported.
- Raw ZAP JSON/HTML and schemathesis JUnit are not committed; they are reproducible with the commands in the README (seeded).

## Retest (S14-T133)

Date 2026-12-02. Same tools, versions and seed as the baseline; harness deepened (see `tests/dast/README.md`):

- **Seeded synthetic data** (`seed.py`): patients A and B each with consent `ai_processing_overseas`, profile, document (`needs_review`) with extraction run/field, finding, PDF and page image in an S3 emulator (SeaweedFS, added to `compose.yml`); B's share to grantee C; an **active break-glass grant** by the admin on B. schemathesis path ids are pinned to the actor's real data, so id-bearing routes reach their logic (baseline: 404s).
- **RLS applies**: the API now logs in as `dast_app` (member of `app_rw`). The baseline ran it as the Postgres superuser, which bypasses RLS.
- **Cross-user IDOR probe** (`idor_probe.py`): every operation with a path id is called with B's ids (and the admin's grant) as A and as the admin, with a schema-valid body; owner controls (B, or C for shared views) must succeed first.

### Fixes (this PR, `apps/api/src/medilens/core`, `main.py`)

| Baseline finding | Fix | Regression test |
|---|---|---|
| ZAP 90004 CORP missing (Low) | `Cross-Origin-Resource-Policy: same-origin` on every response; other headers re-asserted (nosniff, XFO, CSP, Referrer-Policy, HSTS, no-store) | `tests/test_security_headers.py` |
| ST103 validation 400 vs documented 422 (6 ops) | OpenAPI post-processing replaces FastAPI's default `422 Validation Error` with the `400` the handler really returns (RFC 9457 does not fix the status; 400 is the existing contract). Domain 422 (extraction confirm) kept | `tests/test_contract.py` (3 tests) |
| ST205 `Allow` subset on 405 (2 ops) | Framework 404/405 now Problem Details; 405 `Allow` lists every method routed for the path | `test_405_allow_lists_every_method_of_the_path`, `test_unknown_route_is_problem_details` |
| **New in retest:** ST101 500 on NUL byte in text / integer out of bigint range (PATCH field, consent grant, page image; 18 hits) | `sqlalchemy.exc.DataError` (SQLSTATE class 22) -> 400 `validation` Problem, no SQL or values echoed | `test_db_data_error_is_400_not_500` |
| ST202 empty string accepted by schema, 400 at runtime (2 ops) | **Not fixed here** (DTOs live in `identity` and `clinical`, outside this task's paths); see open items | n/a |

### Result summary (after fixes)

| Tool / run | High | Medium | Low | Info | Other |
|---|---|---|---|---|---|
| ZAP as A (27 ops, 114 URLs) | **0** | **0** | **0** | 2 | `FAIL-NEW: 0 WARN-NEW: 0`, 120 rules PASS (baseline: 1 Low) |
| schemathesis as A (ids pinned) | 0 | 0 | 6 | 0 | 944 cases, 6 unique failures, **0 server errors** |
| schemathesis as admin (active grant) | 0 | 0 | 4 | 0 | 1078 cases, 4 unique failures, **0 server errors** |
| IDOR probe (A and admin vs B) | **0** | **0** | 0 | 0 | 42 probes, 0 leaks; 8/8 owner controls OK; admin grant lists exactly B's document |

API log over all runs: 0 responses with status 500. Info (ZAP): 100000 client-error codes, 10049 non-storable (`no-store`, desired).

### Remaining schemathesis failures (all Low, contract only, outside this task's paths)

| Check | Endpoint | Evidence | Disposition / owner |
|---|---|---|---|
| ST202 | `DELETE /v1/me` | `confirmation: ""` -> 400; only the exact phrase is valid | Declare the phrase in the schema (`Literal`/`pattern`). backend-engineer (identity) |
| ST202 | `POST /v1/profiles/{profile_id}/reported-findings` | `text: ""` -> 400 | `Field(min_length=1)` on `ReportIn.text`. backend-engineer (clinical) |
| ST202 | `PATCH .../fields/{field_id}`, `POST /v1/me/consents/{type}` | NUL byte -> 400 (was 500) | Accepted: Postgres cannot store NUL; 400 is documented. Optional `pattern` to state it |
| ST202 | `POST /v1/profiles/{profile_id}/documents` | `size_bytes` > 20 MB -> 413, `content_type: ""` -> 415 | Accepted by design: documented business-rule statuses (BR upload limits), not schema rules |
| ST103 | `POST /v1/admin/break-glass` | 404 for unknown `profile_id` not documented | Add 404 to the admin router `_PROBLEMS`. backend-engineer (admin) |
| ST108 | `GET /v1/documents/{document_id}/events` | SSE event documented as `string`, sent as `{event, data}` | Document the SSE event schema. backend-engineer (document) |

### New observation: ownership is enforced by RLS alone on document, extraction and share-revoke routes

First retest attempt ran the API as the superuser (baseline setup). The IDOR probe then reported **15 of 30** cross-user calls succeeding (A and the admin could read B's document, events and fields, edit and confirm B's fields, complete B's upload, revoke B's share). With the RLS-subject login all 30 are denied (404/403). This is the intended design (ADR-0006: RLS is the ownership boundary, tested in `tests/authz`), so it is not a vulnerability in a correct deployment, but it is a single layer: an app login with `SUPERUSER`/`BYPASSRLS` would expose every patient's documents.

| Risk | Severity | Owner | Action |
|---|---|---|---|
| App DB login bypassing RLS = full cross-patient IDOR | Medium (likelihood low; impact high) | cloud-devops-engineer + backend-engineer | Prod/staging login must be a plain `app_rw` member (never the RDS master); add a startup/readiness check that refuses `rolsuper OR rolbypassrls` outside `ENV=local`; consider app-layer owner checks in `document`/`extraction`/`sharing.revoke` as defence in depth |

### Limits (still)

- Local only: no TLS, WAF, CloudFront or Cognito; `apps/web`, ai-gateway and phi-service not scanned.
- Admin fuzz: 15 patient operations returned only 404 for the admin (expected: the admin owns no profile and break-glass does not open patient routes).
- The S3 emulator is SeaweedFS, not AWS S3 (no SSE-KMS or bucket policies exercised).
