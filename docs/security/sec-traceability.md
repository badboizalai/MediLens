# SEC and ASVS traceability matrix (R13-04, 2026-12-06)

Owner: security-engineer. Maps every `SEC-xx` row of `docs/security/security-requirements.md`, the FE-SEC rows of plan 18.6, and every OWASP ASVS L2 item that `docs/security/*` claims, to the test or control that backs it. Written against `main` at `e3d03c3` plus the R13-04 tests.

## Status vocabulary
- **tested**: an automated test or CI gate on `main` exercises the whole statement.
- **partial**: some parts are tested; the Notes column names the gap.
- **untested**: the statement is code-testable but no test exists (not built, or built without a test).
- **outside-code**: enforced in infra, process or a document, with no automated test in this repo. The enforcing place is named. IaC that the new `tests/security/` checks read statically counts as **partial**, not outside-code (the account-side result stays human-only: `docs/security/evidence-pack.md` section 4).

Static IaC tests prove the setting is written in Terraform. They do not prove an account has it (Terraform is not applied).

## How to rebuild
1. List ids: `grep -oE '^\| SEC-[A-Z]+-[0-9]+[a-z]?|^\| SEC-0[0-9]' docs/security/security-requirements.md` (78 rows: 72 typed, 6 legacy placeholders).
2. Per id: `grep -rIl "SEC-XX-NN\|sec_xx_nn" apps tests infra .github docs/security` then read the hits. R13-04 tests are named `test_sec_<area>_<nn>_*.py` (API: `apps/api/tests/`; infra: `tests/security/`) and `*.sec.test.ts` (web); each test name or docstring cites its id.
3. Classify with the vocabulary above, update the row, then recount the Totals.
4. Check paths: `grep -o '`[^`]*`' docs/security/sec-traceability.md | tr -d '`' | grep -E '^(apps|tests|infra|docs|\.github|tools|regulatory)/' | while read p; do test -e "$p" || echo "MISSING $p"; done` (ignore the two glob mentions `apps/*/src` and `docs/security/*`).
5. Mutation check for a new test: break the control (edit the code, config or `.tf`), confirm the test fails, restore.

## 1. SEC requirements

### Identity and session
| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| SEC-ID-01 | OIDC code + PKCE only | `apps/web/src/lib/auth/config.test.ts`; `apps/web/src/__tests__/web-storage-and-html.sec.test.ts`; `tests/security/test_sec_id_cognito_policy.py` | tested | Pool applied state is human-only |
| SEC-ID-02 | Password >= 12, breached check, no forced rotation | `tests/security/test_sec_id_cognito_policy.py`; `tests/security/test_sec_id_02_03_06_r17.py` (#445) | partial | Length, no expiry, advanced security ENFORCED asserted; breached-password behaviour is Cognito-side; Static (#445); Cognito runtime unverified |
| SEC-ID-03 | MFA for Clinician/Admin (Patient when sharing) | `tests/security/test_sec_id_cognito_policy.py`; `tests/security/test_sec_id_02_03_06_r17.py` (#445) | partial | MFA ON, TOTP only asserted; no per-role E2E; Static (#445); Cognito runtime unverified |
| SEC-ID-04 | Access JWT <= 15 min RS256/ES256; refresh rotation | `apps/api/tests/identity/test_auth.py`; `apps/api/tests/identity/test_sec_id_04_token_algorithms.py` (test_sec_id_04_token_lifetime_is_capped_at_15_minutes); `tests/security/test_sec_id_cognito_policy.py` (15 min client setting); `apps/api/tests/identity/test_sec_id_04_r17.py` (#445); `tests/security/test_sec_id_04_refresh_rotation_r17.py` (#452) | partial | alg none/HS256/no-kid rejected; API caps access-token lifetime at 15 min (F4 fixed in #413); refresh rotation and reuse detection not built; #452: `refresh_token_rotation` ENABLED, provider >= 5.98, static, not applied; reuse detection not claimed |
| SEC-ID-05 | HttpOnly/Secure/SameSite cookies, no tokens in localStorage | `apps/web/src/__tests__/web-storage-and-html.sec.test.ts`; `apps/web/src/lib/auth/config.test.ts`; `apps/web/src/__tests__/sec-id-05-cookies.sec.test.ts` (#445) | tested | Real Auth.js handler and config; session cookie HttpOnly, Secure, SameSite, expiry <= 30 min; no browser E2E |
| SEC-ID-06 | Lockout after 5, rate limits, CAPTCHA after 3 | `tests/security/test_sec_id_cognito_policy.py`; `tests/security/test_sec_id_02_03_06_r17.py` (#445) | partial | Advanced security ENFORCED asserted; CAPTCHA not built; k6 sign-in not in CI (`tests/load/`); Static (#445); Cognito runtime unverified |
| SEC-ID-07 | Sign out all devices, sessions list | `apps/api/tests/identity/test_sec_id_07_sign_out_all.py` (#454); infra wiring #457, #460 | partial | POST /v1/me/sessions/revoke revokes Cognito refresh tokens and rejects access tokens with iat <= cutoff; default store is in-memory, Redis backend wired in Terraform (not applied); sessions list not built (product decision). ADR-0011 |
| SEC-ID-08 | Email alert on new device/country | `tests/security/test_sec_id_08_risk_notify.py`; `infra/terraform/modules/identity` (#441) | partial | Static IaC; `aws_cognito_risk_configuration` only when `ses_source_arn` is set; email on password or MFA change not built (owner action) |
| SEC-ID-09 | Clinician registration verified | `apps/api/tests/identity/test_sec_id_09_clinician_unverified.py`; `tests/security/test_sec_id_09_clinician_self_assign.py` | partial | Tests (#427) pin that no clinician claim is honoured in the API and no user-writable role carrier exists in Cognito (static). Not built: licence upload, Admin approval, verified marker. Owner action (R15-01): process decision |

### Authorization
| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| SEC-AZ-01 | Deny by default, explicit policy per route | `apps/api/tests/authz/test_route_matrix.py` (test_every_route_is_classified, test_public_routes_need_no_token) | tested | Catalog still says planned (F1) |
| SEC-AZ-02 | Ownership check in service layer | `apps/api/tests/authz/test_route_matrix.py`; `apps/api/tests/document/test_ownership_without_rls.py`; `apps/api/tests/extraction/test_ownership_without_rls.py`; `apps/api/tests/sharing/test_ownership_without_rls.py` | tested | Catalog still says planned (F1) |
| SEC-AZ-03 | PostgreSQL RLS by profile_id | `apps/api/tests/db/test_rls_and_migration.py`; `apps/api/tests/db/test_rls_role_guard.py` | tested | |
| SEC-AZ-04 | Share scope and expiry checked at access time | `apps/api/tests/sharing/test_sharing_api.py`; `apps/api/tests/sharing/test_cedar_policy.py`; `apps/api/tests/sharing/test_shared_share.py` | tested | Checked per request, no cache; catalog says planned (F1) |
| SEC-AZ-05 | Admin cannot read PHI; break-glass 1 h, alert, audit | `apps/api/tests/admin/test_admin.py` | tested | Catalog says planned (F1) |
| SEC-AZ-06 | Separation of duties for content approval | `apps/api/tests/knowledge/test_sec_az_06_separation.py`; `is_approved` in `apps/api/src/medilens/modules/knowledge/domain/models.py`; `apps/api/tests/knowledge/test_sec_az_06_types_r17.py` (#444) | partial | Code (#433): a chunk is reviewed only if the review date, reviewer and author are all set and reviewer differs from author. Front-matter author and reviewer are free text and self-asserted, identity not verified. Open: who may approve, CODEOWNERS, branch protection. Owner action (R15-01): process decision; #444: only string author/reviewer count (a YAML list could bypass author != reviewer before) |
| SEC-AZ-07 | Mass assignment prevented (DTO allowlists) | `apps/api/src/medilens/modules/extraction/api/router.py` (`EditRequest`); `apps/api/tests/test_request_dtos_forbid_extra.py` (test_request_body_rejects_unknown_fields); `apps/api/tests/integration/test_sec_ap_01_unknown_fields_live.py` (#434); `docs/security/reviews/2026-12-dast-fuzz.md` | tested | Every request body schema sets `additionalProperties: false` (F2 fixed in #419). Live requests (#434, Postgres) get 400 on all 10 JSON-body mutating routes enumerated from the app; 4 body-less routes skipped |

### Data protection
| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| SEC-DP-01 | TLS 1.2+ everywhere incl. RDS; HSTS 1 year | `apps/api/tests/test_sec_ap_05_no_cookie_auth.py` (HSTS >= 1 y); `tests/security/test_sec_dp_02_encryption_at_rest.py` (RDS force_ssl, ALB TLS 1.2 policy + HTTP redirect); `apps/web/src/__tests__/security-headers.test.ts` | partial | SSL Labs grade is human-only; no HSTS preload |
| SEC-DP-02 | KMS CMKs for RDS, S3, EBS, backups, SQS; rotation | `tests/security/test_sec_dp_02_encryption_at_rest.py` (S3, RDS, SQS, rotation); `apps/phi-service/tests/test_phi.py`; `tests/security/test_sec_backup_vault_policy.py` and `infra/terraform/modules/backup-vault` (#430); `tests/security/test_sec_dp_iac_r17.py` (#440) | partial | EBS default encryption with the data CMK and Config ENCRYPTED_VOLUMES rule asserted statically (#440); AWS Config rule human-only. Backup vault CMK and deny-delete policy asserted statically (#430); module not wired into any env |
| SEC-DP-03 | App-level envelope encryption for identifiers | `apps/phi-service/tests/test_phi.py` | tested | |
| SEC-DP-04 | S3 BPA, TLS-only, BucketOwnerEnforced, versioning, Object Lock | `tests/security/test_sec_dp_04_s3_exposure.py`; `apps/api/tests/audit/test_audit_anchor.py`; `tests/security/test_sec_dp_iac_r17.py` (#440) | partial | Static only; Access Analyzer and Config human-only; #440 adds IAM Access Analyzer and S3 public read/write Config rules (static) |
| SEC-DP-05 | Presigned URLs <= 5 min with type and size limits | `apps/api/tests/document/test_upload.py` (test_happy_path, test_presigned_url_expiry_is_at_most_five_minutes); `apps/api/tests/document/test_s3_multipart.py`; `apps/api/tests/dsr/test_dsr.py` (test_export_contains_only_callers_data: DSR original-file URL expiry <= 300 s) | tested | Catalog says "only expiry tested": stale (F1). CT parts 1 h is a documented exception. DSR original-file URL was 900 s: finding F3, fixed by #403 (R13-D41), guarded by the DSR test (mutating the TTL to 900 fails it) |
| SEC-DP-06 | No PHI/PII in logs, traces, error tracking | `tests/security/test_sec_dp_06_log_scan.py` (AST scan of every log call in `apps/*/src`); `apps/worker/tests/test_sec_dp_06_worker_logs.py`; `apps/api/tests/test_sec_dp_06_background_logs.py`; `apps/phi-service/tests/test_phi.py` (test_no_phi_in_logs); `apps/ai-gateway/tests/test_gateway.py` (test_logs_contain_no_raw_pii); `apps/api/tests/test_middleware.py`; `apps/api/tests/test_sec_ap_09_error_leakage.py` | tested | Repo-wide log scan plus runtime checks (#435). Two fixes: `log.exception` in the API events consumer and outbox relay could write row values; both now log the exception type only. No tracing or error-tracking SDK (a test fails if one is added). Real CloudWatch content not inspected |
| SEC-DP-07 | Prod snapshot copy-down blocked | `infra/terraform/org/scp/deny-disable-security-services.json` (Sid DenySnapshotAndImageSharing); `tests/security/test_sec_f5_controls.py` (test_dp07_snapshot_sharing_denied_in_existing_scp, test_dp07_scp_count_within_ou_quota); `tests/security/test_sec_backup_vault_policy.py` and `infra/terraform/modules/backup-vault` (#430) | partial | Static IaC tests; SCP not applied. Cross-account AWS Backup copy limited to listed source accounts by the backup-vault module (#430, static, not wired into any env); ADR-0010 |
| SEC-DP-08 | Deletion by crypto-shredding | `apps/phi-service/tests/test_phi.py`; `apps/api/tests/dsr/test_phi_key_shredder.py` | tested | DSR wiring exists (test_phi_key_shredder); catalog says "planned DSR-SHRED" (F1) |
| SEC-DP-09 | Dynamic watermark on shared images | `apps/web/src/features/sharing/watermark.sec.test.tsx` (#429); `apps/web/src/features/sharing/SharingScreens.test.tsx` | partial | DOM overlay; text asserted to differ per viewer and per share (#429). Viewer id is short, not recipient name (BR-033). Not baked into the image, removable via devtools, no E2E; extended in #443; server-side watermark is owner/product |

### Application
| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| SEC-AP-01 | Schema validation, reject unknown fields | `apps/api/tests/test_errors.py`; `apps/api/tests/test_contract.py`; `apps/api/tests/test_request_dtos_forbid_extra.py` (test_request_body_rejects_unknown_fields); `apps/api/tests/integration/test_sec_ap_01_unknown_fields_live.py` (#434) | tested | Unknown fields rejected on all request bodies (F2 fixed in #419). Schema-level assertion plus live-request test (#434): 400 problem+json naming the field on all 10 JSON-body mutating routes |
| SEC-AP-02 | ORM / parameterised queries only | `apps/api/tests/test_sec_ap_02_no_sql_string_building.py`; `.github/workflows/security.yml` (Semgrep) | tested | AST scan of all `apps/*/src` fails on f-string/concat/format SQL |
| SEC-AP-03 | React escaping; innerHTML only via DOMPurify | `apps/web/src/__tests__/web-storage-and-html.sec.test.ts`; `apps/web/.eslintrc.json` rules; `apps/web/src/__tests__/sec-html-sink-lint.sec.test.ts` (#443) | tested | Lint fails on `dangerouslySetInnerHTML`/`innerHTML`/`eval`/`new Function` outside the one allowlisted static style file; syntactic only |
| SEC-AP-04 | Strict CSP with nonces, frame-ancestors none, headers | `apps/web/src/__tests__/middleware.test.ts`; `apps/web/src/__tests__/security-headers.test.ts`; `tests/e2e/csp.spec.ts`; `apps/api/tests/test_security_headers.py` | tested | Catalog says planned and review H6 says open: both stale since R10-D07 (F1) |
| SEC-AP-05 | CSRF: SameSite cookies + token | `apps/api/tests/test_sec_ap_05_no_cookie_auth.py`; `apps/api/tests/test_security_headers.py`; `apps/web/src/__tests__/sec-csrf.sec.test.ts` (#443) | partial | API is Bearer-only: no Set-Cookie, cookie does not authenticate, no credentialed CORS. Web Auth.js endpoints refuse cross-origin POST without CSRF token (#443); server actions rely on Next's Origin check (no behavioural test) |
| SEC-AP-06 | SSRF: worker egress allowlisted | `infra/terraform/modules/network/main.tf` (`app_to_s3`, #428); `tests/security/test_sec_app_s3_egress.py` (#428); `tests/security/test_sec_f5_controls.py` (test_ap06_worker_sg_egress_never_uses_cidr); `tests/security/test_sec_ar_03_ap_06_r17.py` (#447) | partial | Static, not applied. App SG S3 egress limited to the S3 gateway prefix list (`app_to_s3`, #428); worker SG has no CIDR rule; the app SG `client_https` CIDR rule still exists in envs; runtime reachability untested; no domain-level egress proxy (ADR-0010); #447 test is static, not applied |
| SEC-AP-07 | Uploads: magic bytes, size, malware scan, sandbox | `apps/api/tests/document/test_malicious_uploads.py`; `apps/api/tests/document/test_upload.py`; `apps/worker/tests/intake/test_validate.py`; `docs/security/reviews/2026-10-upload-sec-ap-07.md`; `apps/worker/tests/test_sec_ap_07_scan_gate_r17.py` (#447) | partial | No sandbox; no real scanner in CI. EICAR end to end through runner and `validate_upload` (#447); CT intake enforces the same gate (#463) |
| SEC-AP-07a | Promote only the scanned VersionId | `apps/worker/tests/intake/test_sec_ap_07a_version_pin.py` (#449); `apps/worker/tests/test_ct_intake.py` (#461); `docs/security/threat-model.md` (U-06) | partial | Document and CT intake read exactly the scanned VersionId; missing VersionId fails closed; `read_upload` version is required. VersionId pin tested for document and CT intake (#449, #461); checksum verification and a quarantine overwrite-deny bucket policy not built |
| SEC-AP-08 | Rate limits per user/IP/endpoint; quotas | `apps/api/tests/document/test_rate_limit.py`; `apps/api/tests/document/test_rate_limit_redis.py`; `apps/ai-gateway/tests/test_cache_quota.py`; `tests/security/test_sec_in_waf_and_bedrock.py` (WAF rate rule) | tested | k6 not in CI |
| SEC-AP-09 | No stack traces; Problem Details with traceId | `apps/api/tests/test_errors.py`; `apps/api/tests/test_sec_ap_09_error_leakage.py`; `apps/api/tests/identity/test_sec_id_04_token_algorithms.py` | tested | 404/405/malformed JSON/500 body and 500 log checked; 401 detail is one generic string |
| SEC-AP-10 | CORS limited to app origin | `apps/api/tests/test_security_headers.py`; `apps/api/tests/test_middleware.py` | tested | Catalog says planned: stale (F1) |
| SEC-AP-11 | API versioning, inventory | `apps/api/tests/test_sec_ap_11_api_inventory.py` (#435); `apps/api/tests/authz/test_route_matrix.py`; `tests/dast/run_fuzz.sh`; `docs/security/reviews/2026-12-dast-fuzz.md` | tested | Pinned operation inventory (runs in `make test`); data routes under /v1; deprecated operations must document Deprecation and Sunset (none today) (#435). Fuzz run stays manual |

### AI pipeline
| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| SEC-AI-01 | OCR text is data, delimited | `tests/redteam/test_redteam_gate.py` (injection images, delimiters, obeyed injection caught); `apps/worker/tests/extraction/test_sec_ai_01_delimited_ocr.py` (#442) | tested | Real classify/extract prompt builders, 5 delimiter spoofs; whether a model obeys an injection needs a real LLM run (not in CI) |
| SEC-AI-02 | Redact PII before external LLM calls | `apps/ai-gateway/tests/test_sec_ai_02_redaction_recall.py` (#435); `apps/ai-gateway/tests/test_gateway.py`; `apps/ai-gateway/tests/test_cascade.py`; `apps/ai-gateway/tests/test_sec_ai_02_redaction_recall.py` (#446); `docs/ai/redaction-recall-2026-12.md` | tested | Recall on a seeded synthetic set of 2200 labelled spans (VI+EN, 10 classes): overall Wilson 95% [0.9983, 1.0], worst class lower bound 0.9828 (#446). Recall measured on a seeded synthetic set written by the same team; real-world recall (O-06 human-labelled set) still open |
| SEC-AI-02a | Fail closed if redaction errors | `apps/ai-gateway/tests/test_gateway.py` (test_fail_closed_when_redaction_errors); `apps/ai-gateway/tests/test_cascade.py` | tested | |
| SEC-AI-03 | LLM output schema-validated, never rendered as HTML | `apps/worker/tests/extraction/test_extraction.py` (test_schema_violation_after_repair_fails); `apps/ai-gateway/tests/test_cascade.py` (test_schema_invalid_escalates); `apps/web/src/__tests__/web-storage-and-html.sec.test.ts` | tested | Web has no HTML sink fed by LLM text |
| SEC-AI-04 | Retrieval filtered by profile_id | `apps/api/tests/knowledge/test_sec_ai_04_profile_filter.py` (#432); `apps/api/tests/knowledge/test_search.py` (cross-user search returns 0 results) | tested | Repo search WHERE clause on `profile_id` proven without RLS (test fails if removed, #432); RLS proven separately. Per-profile retrieval exists |
| SEC-AI-05 | Topic guardrails, emergencies to 115 | `apps/ai-gateway/tests/test_guardrails.py`; `tests/redteam/test_redteam_gate.py` (test_questions_gate) | tested | Catalog says planned (F1) |
| SEC-AI-06 | LLM vendor terms in a Vendor Assessment | `regulatory/README.md` | outside-code | Document, unsigned (human-only: regulatory-privacy-officer) |
| SEC-AI-07 | Token limits, timeouts, circuit breakers | `apps/ai-gateway/tests/test_gateway.py` (test_timeout); `apps/ai-gateway/tests/test_cache_quota.py`; `apps/ai-gateway/tests/test_circuit_breaker.py` (#442) | tested | Per-provider breaker, fail fast 503, one half-open probe; state per replica. Token caps not separately evidenced in this row |
| SEC-AI-08 | Redacted prompt/response logs, 30-day retention | `apps/ai-gateway/tests/test_sec_ai_08_redacted_logs.py` (#431); `tests/security/test_sec_ai_08_log_retention.py` (#431); `apps/ai-gateway/tests/test_guardrails.py` (test_guardrail_log_has_no_prompt) | partial | Gateway logs redacted-only, including raw PII in provider responses and exception messages (#431). Prod log retention 365 to 30 days (static Terraform, not applied). Not covered: trace store (no Langfuse configured), log-group access restriction, redaction recall beyond regex classes. Owner action (R15-01): Langfuse hosting decision |
| SEC-AI-09 | Model/prompt versions stored; changes via PR + eval | `apps/ai-gateway/tests/test_sec_ai_09_prompt_versioning.py` (#435); `apps/ai-gateway/tests/test_registry.py`; `.github/workflows/eval.yml` | tested | Released prompt dirs hash-pinned (in-place edit fails); worker `PROMPT_VERSION` must be a registry entry; cache keyed by prompt_version; eval gates `ml/**` PRs (#435). A developer can still edit the pin in the same PR; review catches it |
| SEC-AI-10 | Cache key scoped by tenant, profile, prompt, model | `apps/ai-gateway/tests/test_gateway.py`; `apps/ai-gateway/tests/test_cache_quota.py` | tested | |

### Infrastructure
| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| SEC-IN-01 | Multi-account structure | `infra/terraform/org/main.tf` | outside-code | Terraform org, not applied |
| SEC-IN-02 | No root usage; hardware MFA | `infra/terraform/org/scp/deny-root.json` | outside-code | SCP; root MFA human-only |
| SEC-IN-03 | Least-privilege roles, GitHub OIDC | `.github/workflows/deploy-staging.yml`; `infra/terraform/modules/ecs-service/main.tf` | outside-code | Workflow + IaC; Access Analyzer human-only |
| SEC-IN-04 | Private subnets; only ALB public | `infra/terraform/modules/network/main.tf`; `infra/terraform/modules/rds-postgres/main.tf` | outside-code | RDS `publicly_accessible = false` is asserted in `tests/security/test_sec_dp_02_encryption_at_rest.py`; subnets not |
| SEC-IN-05 | VPC endpoints | `docs/security/evidence-pack.md` | outside-code | Planned, not in Terraform |
| SEC-IN-06 | WAF managed rules + rate rule | `tests/security/test_sec_in_waf_and_bedrock.py`; `infra/terraform/modules/edge-security/main.tf`; `tests/security/test_sec_dp_iac_r17.py` (#440) | partial | Static only; WAF logs human-only; WAF logs redact authorization, cookie and query_string (#440, static) |
| SEC-IN-07 | Non-root images scanned; no Critical CVEs | `.github/workflows/security.yml` (Trivy) | outside-code | CI gate; api image only |
| SEC-IN-08 | Secrets Manager; 30-day DB rotation | `.github/workflows/ci.yml` (gitleaks) | outside-code | Rotation planned; gitleaks only covers committed secrets |
| SEC-IN-09 | GuardDuty, Security Hub, Config, CloudTrail | `infra/terraform/modules/edge-security/main.tf`; `infra/terraform/org/main.tf` | outside-code | Not applied; Security Hub score human-only |
| SEC-IN-10 | IaC scan in CI; drift detection | `Makefile` (`make iac-scan`); `docs/security/iac-scan-2026-12.md` | outside-code | Checkov is a local make target, not a workflow; no drift job |

### Logging and incident
| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| SEC-LG-01 | Append-only audit log kept >= 3 years | `apps/api/tests/db/test_rls_and_migration.py`; `apps/api/tests/audit/test_audit_chain.py`; `apps/api/tests/audit/test_audit_anchor.py`; `apps/api/tests/audit/test_sec_lg_01_retention_r17.py` (#444); `tests/security/test_sec_lg_01_anchor_retention_r17.py` (#451) | partial | Anchor Object Lock default 1096 days, validated >= 1095 (#451, static); Object Lock covers the anchor only |
| SEC-LG-02 | UTC ISO-8601 timestamps, time sync | `apps/api/src/medilens/core/logging.py` | outside-code | Logger emits UTC ISO but no test asserts it; time sync is AWS-side |
| SEC-LG-03 | Alerts for failed logins, break-glass, IAM changes | `infra/terraform/modules/observability/main.tf` | outside-code | CloudWatch alarms in Terraform; drill is human-only |
| SEC-LG-04 | IR plan; 72 h notice | `docs/security/IR-plan.md`; `docs/security/tabletop-public-phi-bucket.md` | outside-code | Document; tabletop not run |
| SEC-LG-05 | Forensic evidence preservation | `docs/security/IR-plan.md` | outside-code | Procedure only |

### Architecture and PHI boundary
| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| SEC-AR-01 | Only PHI Service touches PHI store | `apps/phi-service/tests/test_phi.py`; `apps/api/tests/db/test_rls_and_migration.py`; `tests/security/test_sec_ar_01_phi_boundary_r17.py`; `apps/phi-service/tests/test_sec_ar_01_import_boundary.py` (#447); `tests/security/test_sec_ar_r17.py` (test_ar01_only_phi_service_reaches_phi_key_and_db, strict xfail) | partial | Gap pinned as strict xfail (#447): api and worker task roles hold the PHI CMK and the shared DB SG admits app/worker (owner/architect action) |
| SEC-AR-02 | Clinical DB holds no email/name/phone | `apps/api/tests/db/test_rls_and_migration.py` (test_no_phi_columns_in_clinical_schema) | tested | |
| SEC-AR-03 | Worker subnet has no NAT/IGW route | `infra/terraform/modules/network/main.tf`; `tests/security/test_sec_f5_controls.py` (test_ar03_worker_route_table_has_no_default_route); `tests/security/test_sec_ar_03_ap_06_r17.py` (#447) | partial | Static, not applied: worker route table has no default route; #447 test static, not applied |
| SEC-AR-04 | All LLM calls via AI Gateway; Bedrock denied elsewhere | `tests/security/test_sec_ar_04_llm_via_gateway.py` (#435); `apps/ai-gateway/tests/test_gateway.py` (allowlist); `tests/security/test_sec_in_waf_and_bedrock.py` (staging and prod deny) | tested | No LLM or Bedrock client in any other Python or TS source or manifest (#435). Path allowlist: `ml/eval/ocr_bakeoff/` (offline, synthetic images). IAM deny is static IaC, not applied |
| SEC-AR-05 | Hash-chained audit log, daily integrity check | `apps/api/tests/audit/test_audit_chain.py`; `apps/api/tests/audit/test_audit_anchor.py`; `apps/api/tests/audit` entry point (#444); daily EventBridge schedule, failure alarm and log target (#448); read-only `DATABASE_URL` secret (#460); dedicated least-privilege roles (#462) | partial | Daily EventBridge schedule, failure alarm and log target (#448) are static, not applied; runbook `docs/runbooks/audit-integrity.md` |
| SEC-AR-06 | Per-record DEK; shred on deletion | `apps/phi-service/tests/test_phi.py`; `apps/api/tests/dsr/test_phi_key_shredder.py` | partial | Per-profile, not per-record |
| SEC-AR-07 | Cedar policies with tests for BR-006/030/031 | `apps/api/tests/sharing/test_cedar_policy.py`; `apps/api/tests/sharing/test_sec_ar_07_phi_cedar_r17.py` and `apps/api/src/medilens/modules/sharing/policies/phi_access.cedar` (#444) | partial | Sharing only; BR-006 not in Cedar; BR-006 policy as documentation, not evaluated in production (#444) |
| SEC-AR-08 | DICOM de-identified (PS3.15) | `apps/worker/tests/imaging/test_deid.py`; `apps/worker/tests/imaging/test_burned_in.py` | tested | Catalog says planned: stale (F1). v2 flag off |
| SEC-AR-09 | Imports parsed only in sandbox after scan | `apps/worker/tests/intake/test_validate.py`; `docs/security/reviews/2026-10-upload-sec-ap-07.md` | partial | No sandbox |

### Legacy short codes
SEC-01..SEC-06 are placeholders with no requirement of their own (`docs/security/security-requirements.md`). They are listed for completeness and excluded from the totals.

| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| SEC-01 to SEC-06 | Superseded by typed codes | `docs/plan/project-plan.en.md` | n/a | Remove at the next plan revision |

## 2. FE-SEC (plan 18.6, frontend-engineer)
| ID | Requirement | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| FE-SEC-01 | Tokens only in HttpOnly cookies, never localStorage | `apps/web/src/__tests__/web-storage-and-html.sec.test.ts`; `apps/web/src/__tests__/sec-id-05-cookies.sec.test.ts` (#445) | partial | Cookie flags via the real Auth.js handler (#445); no browser E2E |
| FE-SEC-02 | CSP with nonces; Trusted Types | `apps/web/src/__tests__/middleware.test.ts`; `tests/e2e/csp.spec.ts` | partial | Trusted Types not set |
| FE-SEC-03 | Never render LLM HTML; DOMPurify | `apps/web/src/__tests__/web-storage-and-html.sec.test.ts`; `apps/web/.eslintrc.json` rules; `apps/web/src/__tests__/sec-html-sink-lint.sec.test.ts` (#443) | tested | Same as SEC-AP-03: lint gate and sink tests (#443); syntactic only |
| FE-SEC-04 | No PHI in URL queries, analytics, RUM | `apps/web/src/__tests__/fe-sec-04-no-phi-in-urls.sec.test.ts` (#439) | tested | Static scan |
| FE-SEC-05 | Dependency audit, lockfile | `.github/workflows/security.yml` (pnpm audit); `.github/workflows/ci.yml` | outside-code | `pnpm audit` is non-blocking |
| FE-SEC-06 | Clear query cache and state on logout | `apps/web/src/__tests__/logout-cache.sec.test.ts` (#432); `apps/web/src/app/[locale]/_header.tsx`; `apps/web/src/__tests__/fe-sec-06-logout-runtime.sec.test.tsx` (#450) | partial | Structural guard: every QueryClient is route-scoped (`useState`), no global store or persist, so sign-out navigation drops client state. Runtime clear not asserted; guard fails if a global cache or store is added; #450 asserts runtime clear on ProgressScreen only |

## 3. OWASP ASVS L2 items claimed in `docs/security/*`
The pack (`docs/security/evidence-pack.md` section 2) uses the 4.0.3 V1..V14 grouping and rates chapters strong/partial. Only V4 is claimed strong; V14.4, V14.4.3 and V14.5.3 are claimed fixed in `docs/security/reviews/2026-10-headers-cors.md`.

| Item | Claim | Evidence | Status | Notes |
| --- | --- | --- | --- | --- |
| V1 Architecture, threat model | partial | `docs/security/threat-model.md`; `docs/security/abuse-cases.md`; `.github/workflows/ci.yml` (import-linter) | outside-code | Documents + CI architecture gate |
| V2 Authentication | partial | SEC-ID-01..06 rows above | partial | |
| V3 Session management | partial | SEC-ID-05; `apps/web/src/__tests__/web-storage-and-html.sec.test.ts` | partial | Session maxAge <= 30 min asserted; no sign-out-all |
| V4 Access control | strong | SEC-AZ-01..05; `apps/api/tests/authz/test_route_matrix.py`; `docs/qa/authz-matrix.md` | tested | Claim holds for the API; Cedar covers sharing only (SEC-AR-07) |
| V5 Validation, sanitisation | partial | SEC-AP-01/02/03; `apps/api/tests/test_sec_ap_02_no_sql_string_building.py`; `apps/api/tests/test_request_dtos_forbid_extra.py` | partial | Unknown fields rejected (F2 fixed in #419; schema-level and live-request tests, #434); SEC-AP-03 still partial |
| V6 Stored cryptography | partial | SEC-DP-02/03/08 | partial | |
| V7 Error handling, logging | partial | SEC-AP-09, SEC-DP-06, SEC-LG-01, SEC-AR-05 | partial | |
| V8 Data protection | partial | `apps/api/tests/dsr/test_dsr.py`; `apps/api/tests/dsr/test_consents.py`; `apps/api/tests/document/test_ai_consent.py`; `apps/api/tests/test_security_headers.py` (Cache-Control no-store) | partial | Vendor assessment unsigned |
| V9 Communication | partial | SEC-DP-01 | partial | No HSTS preload; TLS scan human-only |
| V10 Malicious code | partial | `.github/workflows/security.yml`; `.github/dependabot.yml` | outside-code | CI scanners; Trivy api only |
| V11 Business logic | partial | SEC-AP-08 | partial | No circuit breaker, no k6 in CI |
| V12 Files and resources | partial | SEC-AP-07; `apps/api/tests/document/test_malicious_uploads.py` | partial | No sandbox |
| V13 API and web service | partial | `apps/api/tests/authz/test_route_matrix.py`; `apps/api/tests/test_errors.py`; `apps/api/tests/test_security_headers.py` | partial | No CSRF token test; fuzz manual |
| V14 Configuration | partial | SEC-AP-04/10; `docs/security/zap-baseline-2026-12.md` | partial | |
| V14.4 Security headers (H1-H5 fixed) | fixed | `apps/api/tests/test_security_headers.py`; `apps/web/src/__tests__/security-headers.test.ts` | tested | |
| V14.4.3 CSP without inline scripts (H6 open) | open | `apps/web/src/__tests__/middleware.test.ts`; `tests/e2e/csp.spec.ts` | tested | Fixed by R10-D07; the review still says open (F1) |
| V14.5.3 CORS allow-list, no wildcard | fixed | `apps/api/tests/test_security_headers.py`; `apps/api/tests/test_middleware.py` | tested | |

## 4. Totals
SEC rows counted: 72 typed (6 legacy placeholders excluded).

| Status | Before R13-04 | After R13-04 |
| --- | --- | --- |
| tested | 19 | 20 |
| partial | 21 | 27 |
| untested | 8 | 6 |
| outside-code | 24 | 19 |
| total | 72 | 72 |

After R15-02 (Run 14 F2, F4 and F5 evidence): tested 22, partial 28, untested 6, outside-code 16, total 72. Moves: SEC-AP-01 and SEC-AZ-07 partial to tested (#419, schema-level); SEC-DP-07, SEC-AR-03, SEC-AP-06 outside-code to partial (static IaC tests from #422). SEC-ID-04 stays partial (refresh rotation not built); its 15-min access-token cap is tested (#413).

After Run 16: tested 28, partial 27, untested 3, outside-code 14, total 72 (PRs #427 to #435; recounted from the section 1 rows).
Moves from After R15-02: SEC-ID-09 and SEC-AZ-06 outside-code to partial (#427, #433); SEC-AI-08 untested to partial (#431); SEC-DP-09 untested to partial (#429); SEC-AI-04 untested to tested (#432); SEC-DP-06, SEC-AI-02, SEC-AR-04, SEC-AI-09 and SEC-AP-11 partial to tested (#435).
Unchanged status, new evidence: SEC-AP-01 and SEC-AZ-07 (live-request test #434); SEC-AP-06 (app_to_s3 rule, #428; stays partial); SEC-DP-02 and SEC-DP-07 (backup-vault module and test, #430; stay partial, static only, module not wired).
FE-SEC-06 untested to partial (#432); FE-SEC rows are not in the 72.

After Run 17: tested 32, partial 26, untested 0, outside-code 14, total 72 (PRs #439 to #463; recounted from the section 1 rows).
Moves from After Run 16: SEC-ID-07 and SEC-ID-08 untested to partial (#454, #441); SEC-AP-07a untested to partial (#449, #461); SEC-ID-05 and SEC-AP-03 partial to tested (#445, #443); SEC-AI-07 and SEC-AI-01 partial to tested (#442).
Unchanged status, new evidence: SEC-ID-02, SEC-ID-03, SEC-ID-04, SEC-ID-06, SEC-AZ-06, SEC-DP-02, SEC-DP-04, SEC-DP-09, SEC-IN-06, SEC-AP-05, SEC-AP-06, SEC-AP-07, SEC-AR-01, SEC-AR-03, SEC-AR-05, SEC-AR-07, SEC-LG-01 (all partial); SEC-AI-02 (tested, #446). Unchanged with no new evidence: SEC-ID-09, SEC-DP-01, SEC-DP-07, SEC-AR-06, SEC-AR-09, SEC-AI-08.
Still untested: none. FE-SEC: FE-SEC-04 untested to tested (#439); FE-SEC-03 partial to tested (#443); FE-SEC-01 and FE-SEC-06 gain evidence (#445, #450) and stay partial.

Moves: SEC-AP-02 partial to tested; SEC-ID-02, SEC-ID-03, SEC-ID-06, SEC-DP-04, SEC-IN-06 outside-code to partial (static IaC tests); SEC-AP-03, SEC-AP-05 untested to partial.
ASVS: 17 rows (14 chapters + 3 items). V4 and the three V14.x items are tested; 11 chapters are partial or outside-code, as the pack already says.

## 5. Findings
- **F1 (doc drift).** The catalog Status column predates many tests. Rows with evidence on `main` that still say planned: SEC-AZ-01, AZ-02, AZ-04, AZ-05, AP-04, AP-10, AI-01, AI-05, AR-08, DP-08 (DSR wiring exists); SEC-DP-05 says "only expiry is tested" (type and size are tested); review H6 and the pack's V14 gap say CSP still allows inline scripts (R10-D07 removed it). The claims were not edited here; update `security-requirements.md` and `evidence-pack.md` in a docs PR. (tracked as R14-07)
- **F2.** SEC-AP-01 and SEC-AZ-07 were marked implemented but request DTOs ignored unknown fields. **Fixed** in #419 (R14-08): request DTOs reject unknown fields; regression test `apps/api/tests/test_request_dtos_forbid_extra.py` (test_request_body_rejects_unknown_fields).
- **F3.** SEC-DP-05: the DSR export presigned original-file URL lived 900 s (`ORIGINAL_URL_TTL_SECONDS`), above the 5-minute rule with no recorded exception. **Fixed** in #403 (R13-D41), `ORIGINAL_URL_TTL_SECONDS = 300`; regression test `apps/api/tests/dsr/test_dsr.py` (test_export_contains_only_callers_data) (R14-09: mutated to 900, test fails).
- **F4.** SEC-ID-04: the API validator did not cap `exp - iat` at 15 minutes; the cap existed only in the Cognito client setting. **Fixed** in #413 (R14-10): the API caps access-token lifetime at 15 min and requires `iat`; regression test `apps/api/tests/identity/test_sec_id_04_token_algorithms.py` (test_sec_id_04_token_lifetime_is_capped_at_15_minutes).
- **F5.** Claimed controls had no evidence. After R15-01 (#422, ADR-0010) these are evidenced statically (Terraform text, not applied): SEC-DP-07 (SCP statement DenySnapshotAndImageSharing; `test_dp07_snapshot_sharing_denied_in_existing_scp`, `test_dp07_scp_count_within_ou_quota`; cross-account AWS Backup copy not covered), SEC-AR-03 (`test_ar03_worker_route_table_has_no_default_route`), SEC-AP-06 (`test_ap06_worker_sg_egress_never_uses_cidr`; no domain-level egress proxy). After Run 16, code evidence exists for SEC-ID-09 (#427), SEC-AZ-06 (#433) and SEC-AI-08 (#431), all partial. The rest are owner actions: licence-upload and Admin-approval process (SEC-ID-09), CODEOWNERS for `content/articles/**` and branch protection (SEC-AZ-06), Langfuse hosting (SEC-AI-08), `terraform apply` via CI for the static IaC (e.g. SEC-AP-06, SEC-AI-08 retention, SEC-DP-07), and wiring the backup-vault module into an env (SEC-DP-02, SEC-DP-07). (tracked as R14-07 / R14-10)
- **F6.** Several R13-04 tests are second layers: `alg`/`kid` rejection in `token_validator.py` is also enforced by PyJWT, so removing only that guard does not fail `test_sec_id_04_token_algorithms.py`; widening the allowed algorithms does.
- **F7 (Run 17).** SEC-AR-01 gap: the api and worker task roles hold the PHI CMK and the shared DB SG admits app and worker, pinned as a strict xfail in `tests/security/test_sec_ar_r17.py` (owner/architect action). SEC-LG-01 anchor Object Lock default fixed to 1096 days (#451); the xfail on the retention test is removed.
