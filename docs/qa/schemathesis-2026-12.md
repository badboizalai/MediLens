# Schemathesis contract run, 2026-12 (R11-06)

Owner: backend-engineer + qa-engineer. Target: local API from this branch, synthetic data only. Builds on the S12-T117 / S14-T133 harness in `tests/dast/` (JWKS auth fixture, seeded synthetic patients A/B/C and admin, API running as the RLS-subject login `dast_app`), so requests carry a real bearer token and path ids hit real rows.

## Command

```bash
# stack + seed: see tests/dast/README.md steps 1-4 (fresh DB each run)
uvx --from schemathesis==4.34.4 schemathesis --config-file $OUT/fuzz-a.toml run http://127.0.0.1:8011/openapi.json \
  --url http://127.0.0.1:8011 --checks all --max-examples 25 --seed 117 --workers 1 \
  -H "Authorization: Bearer $(cat $OUT/token_a)"          # same with fuzz-admin.toml / token_admin
```

`--checks all` includes the four required checks (`not_a_server_error`, `status_code_conformance`, `content_type_conformance`, `response_schema_conformance`) plus the others (`negative_data_rejection`, `positive_data_acceptance`, `missing_required_header`, `unsupported_method`, `use_after_free`, `ensure_resource_availability`, ...). **25 examples per operation**, all four phases (examples, coverage, fuzzing, stateful).

## Scope

36 of 36 operations selected and tested, as patient A and as admin (admin logic reached via an active break-glass grant). No operation excluded: S3/Bedrock/SQS are not called by the API request path in `ENV=local` (storage is a local S3 emulator), and the destructive `DELETE /v1/me` runs against a throwaway seeded user in a throwaway database. Ownership is enforced by RLS, so the API must run as a non-superuser (see 2026-12-dast-fuzz.md).

## Results

| Run | Test cases | Unique failures | 5xx |
|---|---|---|---|
| Before (main), actor A | 1781 | 7 (6x ST202, 1x ST108) | 0 |
| After fixes, actor A | 1794 | 0 | 0 |
| After fixes, actor admin | 1970 | 0 | 0 |

No 5xx was found: the S14-T133 handlers (DB `DataError` to 400, Problem Details for 404/405) already hold. Remaining findings were contract drift, all fixed here.

## Findings

| # | Endpoint | Check | Status | Fix | Regression test |
|---|---|---|---|---|---|
| 1 | `DELETE /v1/me` | ST202 | `confirmation: ""` schema-valid, 400 at runtime | `pattern` = the exact confirmation phrase in `EraseIn` | `test_erase_confirmation_schema_states_the_phrase` |
| 2 | `POST /v1/profiles/{id}/reported-findings` | ST202 | `text: ""` / blank | `min_length=1`, `pattern=\S` on `ReportIn.text` | `test_report_text_schema_rejects_blank` |
| 3 | `PUT /v1/profiles/{id}/...` (organ status, devices) | ST202 | `region_code: ""` schema-valid, unknown region 400 | `RegionCode` type emits `enum` of the known region codes in OpenAPI | `test_profile_region_code_schema_lists_known_regions` |
| 4 | `GET /v1/documents/{id}/events` | ST108 | SSE event documented as `string`, sent as `{event, data}` | document the object schema | `test_sse_event_schema_is_event_and_data` |
| 5 | `POST /v1/profiles/{id}/reported-findings` | ST201 | `observed_at: 0` accepted (epoch coerced to datetime) after fix 2 let the fuzzer get further | `mode="before"` validator accepts only ISO strings | `test_report_observed_at_rejects_numbers_accepts_iso_json` |
| 6 | `POST /v1/admin/break-glass` | ST103 | 404 for unknown profile not documented | add 404 to the route `responses` | `test_400_documented_where_baseline_found_drift` |

The two NUL-byte ST202 cases (PATCH field, consent grant: 400 since S14-T133) and the upload 415 case also appeared in the before run and did not reproduce after the fixes with the same seed (generation shifts once the schemas change). They are accepted by design (Postgres cannot store NUL; documented upload limits), not fixed here. Fixes 5 and 6 surfaced only in intermediate re-runs after fixes 2 and 3.

## Open items

- **Fixed in R11-D05 (#365): 62 probes, 0 leaks.** R11-D04: `tests/dast/idor_probe.py` crashes with `KeyError: 'upload_id'` since the CT upload routes (`/v1/ct-uploads/{upload_id}/...`) were added; it needs victim ids for them. Outside this task's paths (`tests/dast`).
- Warnings, not defects: 3 operations (`/v1/admin/*`, document upload as admin) only return 403 for the patient token by design; some id routes still return 404 for fuzzed ids (no `upload_id` seed). Seed CT uploads in `tests/dast/seed.py` to deepen coverage.
- `packages/api-client/src/schema.d.ts` was not regenerated: it needs the pinned `openapi-typescript` via network; the OpenAPI changes are constraints (`enum`, `pattern`, `minLength`), a 404 response and the SSE schema.
