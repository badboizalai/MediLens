# Security Evidence Pack v1.1: SEC requirements and ASVS L2 (2026-12-02)

Task S12-T111, refreshed by S12-T111c after the Run 6 merges (#147 to #173). Owner: security-engineer. Reviewers: qc-release-gatekeeper, cloud-devops-engineer.
Plan reference: Part II says every SEC requirement needs an automated test or Security Evidence Pack evidence before gate G3 (plan D111 DoD: "every SEC MUST has expected evidence").
Sources: strength (MUST/SHOULD) from `docs/plan/project-plan.en.md` sections 13 and 24.6; statements from `docs/security/security-requirements.md`; risks from `docs/security/threat-model.md`.
This pack supersedes the Evidence column of the catalog as of `main` on the date above. The catalog's Status column dates from 2026-10-23 and is older.

## How to read this pack
- Evidence type: test (automated test in CI), code, config (IaC or app config), doc, report (generated or run result).
- Status:
  - evidenced: a test or CI scan on `main` exercises the statement as written.
  - partial: code, config or a test covers part of it. The Notes column names the missing part.
  - planned: nothing on `main` enforces it yet. The location names the task, or the owner action when no task exists.
  - human-only: only a person or a real AWS account can produce the evidence (deploy-time scan, signature, external test).
- Terraform under `infra/terraform` has not been applied to any account. IaC rows are therefore never more than partial: the AWS-side evidence (Config rules, Security Hub, Access Analyzer) is human-only and produced at deploy time.
- Paths are relative to the repo root. Each was checked with the script in the Verification section. Test names follow the file path in parentheses.
- Legacy codes SEC-01..06 are placeholders with no requirement of their own (see catalog), so they are not listed here.

## 1. Requirement evidence table

### Identity and session (SEC-ID)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-ID-01 | OIDC code + PKCE only, no implicit | MUST | code, test | `apps/web/src/lib/auth/config.ts`; `apps/web/src/lib/auth/config.test.ts` (builds an OIDC provider with PKCE); `infra/terraform/modules/identity/main.tf` (code flow only, public client, no implicit) | partial | Client side evidenced; IaC sets code flow only but is not applied, and no test or plan check asserts it. Web clientSecret and API iss/client_id wiring: planned AUTH-CFG |
| SEC-ID-02 | Password >= 12, breached check, no forced rotation | MUST | config | `infra/terraform/modules/identity/main.tf` (password_policy min length 12, no expiry; advanced security ENFORCED); `infra/terraform/envs/staging/identity.tf` | partial | Not applied; no test. Compromised-credential check is Cognito advanced security, so it is human-only until deployed |
| SEC-ID-03 | MFA for Clinician/Admin, and for Patient when sharing | MUST | config, test | `infra/terraform/modules/identity/main.tf` (mfa_configuration default ON, TOTP only) | partial | MFA ON for every role (stricter than the Clinician/Admin/sharing rule). Not applied; no per-role E2E; affects S-01, S-06 |
| SEC-ID-04 | Access JWT <= 15 min RS256/ES256; refresh rotation with reuse detection | MUST | code, test | `apps/api/src/medilens/modules/identity/application/token_validator.py`; `apps/api/tests/identity/test_auth.py` (test_invalid_token_is_401_problem, test_jwks_rotation_and_cache) | partial | Token validation evidenced. IaC sets access/id token 15 min and token revocation (`infra/terraform/modules/identity/main.tf`), not applied. Refresh-token rotation with reuse detection is not configured. API iss/client_id wiring: planned AUTH-CFG |
| SEC-ID-05 | HttpOnly/Secure/SameSite cookies, no tokens in localStorage | MUST | code, test | `apps/web/src/lib/auth/index.ts`; `apps/web/src/lib/auth/config.test.ts` (uses a JWT session cookie) | partial | Relies on Auth.js cookie defaults; no test asserts the cookie flags. No `localStorage` use in `apps/web/src` |
| SEC-ID-06 | Lockout after 5, rate limit per IP+account, CAPTCHA after 3 | MUST | config, test | `infra/terraform/modules/identity/main.tf` (advanced security ENFORCED, Cognito lockout defaults); planned: S12-T116 (k6) | partial | Not applied; CAPTCHA after 3 is not provided; lockout threshold not asserted by a test. API rate limits cover uploads only, not sign-in |
| SEC-ID-07 | Sign out all devices, sessions list | SHOULD | test | planned: backlog (backend-engineer) | planned | |
| SEC-ID-08 | Alert on new device, password or MFA change | SHOULD | test | planned: backlog (backend-engineer) | planned | |
| SEC-ID-09 | Clinician registration verified | SHOULD (v1.5) | doc, test | planned: threat-model O-04 (product-manager) | planned | Must become MUST before clinician shares go live |

### Authorisation (SEC-AZ)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AZ-01 | Deny by default; every route has an explicit policy | MUST | test, report | `apps/api/tests/authz/test_route_matrix.py` (test_every_route_is_classified, test_public_routes_need_no_token); `docs/qa/authz-matrix.md` | evidenced | A new unclassified route fails the test |
| SEC-AZ-02 | Ownership check on every ID query (anti-IDOR) | MUST | test, report | `apps/api/tests/authz/test_route_matrix.py` (test_authorisation_matrix); `apps/api/tests/document/test_upload.py` (test_other_users_profile_is_404_not_403, test_idor_on_complete); `docs/qa/authz-matrix.md` | evidenced | Other user gets 404 on every owner route |
| SEC-AZ-03 | PostgreSQL RLS by profile_id | MUST | test | `apps/api/tests/db/test_rls_and_migration.py` (test_rls_isolates_profiles, test_app_ro_cannot_write); `apps/api/tests/knowledge/test_search.py` (test_rls_alone_hides_foreign_chunks) | evidenced | |
| SEC-AZ-04 | Share scope and expiry checked at access time, cache <= 60 s | MUST | code, test | `apps/api/src/medilens/modules/sharing/policies/share.cedar`; `apps/api/tests/sharing/test_cedar_policy.py` (test_decision_table); `apps/api/tests/sharing/test_sharing_api.py` (test_expired_share_is_denied, test_revoked_share_is_denied_and_owner_only) | evidenced | Decided per request; no decision cache exists |
| SEC-AZ-05 | Admin cannot read PHI; break-glass with reason, 1 h, alert, audit | MUST | test | `apps/api/tests/admin/test_admin.py` (test_admin_cannot_read_documents_without_grant, test_reason_required, test_open_grant_one_hour_alert_and_audit, test_expired_and_revoked_grants_403) | evidenced | Delivery to a real alert channel is checked at deploy time |
| SEC-AZ-06 | Separation of duties for medical content | SHOULD | test | planned: backlog (product-manager) | planned | |
| SEC-AZ-07 | No mass assignment; DTO allowlists | MUST | code | `apps/api/src/medilens/modules/extraction/api/router.py` (explicit `EditRequest` model); `docs/security/reviews/2026-12-dast-fuzz.md` (local schemathesis baseline, 0 5xx); planned: S14-T133 | partial | Request models list fields explicitly. Fuzz baseline was a manual local run, not a CI contract test; contract fixes are S14-T133 |

### Data protection (SEC-DP)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-DP-01 | TLS 1.2+ everywhere incl. RDS; HSTS 1 year + preload | MUST | config, test | `infra/terraform/modules/rds-postgres/main.tf` (rds.force_ssl); `infra/terraform/modules/alb/main.tf` (TLS13-1-2 policy); `apps/api/src/medilens/core/middleware.py`; `apps/web/next.config.headers.mjs`; `apps/api/tests/test_security_headers.py` (test_security_headers_on_every_response) | partial | HSTS has no `preload`. SSL Labs A+ is human-only/deploy-time |
| SEC-DP-02 | KMS CMKs for RDS, S3, EBS, backups, SQS; yearly rotation | MUST | config | `infra/terraform/modules/storage/main.tf`; `infra/terraform/modules/rds-postgres/main.tf`; `infra/terraform/modules/sqs/main.tf`; `infra/terraform/envs/staging/services.tf`; `infra/terraform/envs/staging/services-phi-ai.tf` (PHI CMK); `apps/worker/tests/storage/test_sse_kms.py`; `apps/phi-service/tests/test_phi.py` (test_one_wrapped_dek_per_profile_used_for_every_record, test_wrapped_dek_bound_to_profile_id) | partial | Rotation on; per-profile DEK evidenced by tests. Not applied; AWS Config rule evidence is human-only/deploy-time |
| SEC-DP-03 | App-level envelope encryption for identifiers | MUST | code, test | `apps/phi-service/src/medilens_phi/crypto.py`; `apps/phi-service/tests/test_phi.py` (test_create_get_roundtrip_and_stored_encrypted, test_tampered_ciphertext_detected) | evidenced | |
| SEC-DP-04 | S3 BPA, TLS-only, BucketOwnerEnforced, versioning, Object Lock for audit | MUST | config | `infra/terraform/modules/storage/main.tf`; `infra/terraform/org/main.tf` (CloudTrail bucket Object Lock) | partial | No Object Lock bucket for the business audit log. Access Analyzer evidence is human-only |
| SEC-DP-05 | Presigned URLs <= 5 min with type and size limits | MUST | code, test | `apps/api/src/medilens/modules/document/infra/s3_storage.py`; `apps/api/tests/document/test_upload.py` (test_presigned_url_expiry_is_at_most_five_minutes, test_oversize_actual_is_413_and_object_removed) | partial | Signed content-type/length conditions are not asserted by a test |
| SEC-DP-06 | No PHI in logs/traces; redaction + automated log scan | MUST | test | `apps/phi-service/tests/test_phi.py` (test_no_phi_in_logs); `apps/ai-gateway/tests/test_gateway.py` (test_logs_contain_no_raw_pii); `apps/api/tests/test_middleware.py` (test_logs_are_json_with_request_id_and_no_phi); `apps/ai-gateway/tests/test_guardrails.py` (test_guardrail_log_has_no_prompt) | partial | Per-service tests only; no repo-wide or runtime log scan |
| SEC-DP-07 | Dev/staging synthetic only; prod snapshot copy blocked | MUST | config, doc | `CLAUDE.md` (no real data rule); gitleaks in `.github/workflows/ci.yml`; planned: owner action cloud-devops-engineer (SCP denying cross-account snapshot sharing) | planned | Only a policy rule exists; the SCP is not written |
| SEC-DP-08 | Deletion by crypto-shredding | SHOULD | test | `apps/phi-service/tests/test_phi.py` (test_crypto_shred_makes_data_unreadable, test_shred_profile_defeats_backup_copy, test_shred_one_profile_leaves_others_readable); `apps/api/tests/dsr/test_dsr.py` (test_erase_removes_everything_and_keeps_pseudonymised_audit); `docs/data/dsr-store-inventory.md`; planned: DSR-SHRED | evidenced | Per-profile key shredding evidenced in phi-service. Calling it from the DSR erase flow is planned DSR-SHRED |
| SEC-DP-09 | Dynamic watermark on shared images | SHOULD | test | `apps/web/src/features/sharing/SharingScreens.test.tsx` (watermark test) | evidenced | Unit level; no E2E |

### Application (SEC-AP)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AP-01 | Schema validation; reject unknown fields | MUST | code, test | `apps/api/tests/test_errors.py` (test_validation_error_lists_fields_without_values); `apps/api/src/medilens/shared/api_events_consumer.py` (extra="forbid" on events); `docs/security/reviews/2026-12-dast-fuzz.md` (schemathesis baseline); planned: S14-T133 | partial | API request DTOs ignore unknown fields instead of rejecting them. Baseline found 10 contract mismatches (Low), none 5xx; fixes are S14-T133 |
| SEC-AP-02 | ORM/parameterised SQL only | MUST | scan | `.github/workflows/security.yml` (Semgrep p/python, p/owasp-top-ten, ERROR blocks) | evidenced | BUG-09 and BUG-15 were raised by this scan and fixed |
| SEC-AP-03 | React escaping; innerHTML only via DOMPurify | MUST | code | `apps/web/src/components/ui/index.tsx` (only `dangerouslySetInnerHTML`: static CSS variables); planned: owner action frontend-engineer (lint rule) | partial | No ESLint rule enforces it; no DOMPurify yet |
| SEC-AP-04 | Strict CSP with nonces, frame-ancestors none, security headers | MUST | config, test, doc | `apps/web/next.config.headers.mjs`; `apps/web/src/__tests__/security-headers.test.ts`; `apps/api/tests/test_security_headers.py`; `docs/security/reviews/2026-10-headers-cors.md` | evidenced | Nonce CSP in `apps/web/src/middleware.ts`; `script-src` has no `'unsafe-inline'` (R10-D07); `tests/e2e/csp.spec.ts` |
| SEC-AP-05 | CSRF: SameSite + CSRF token | MUST | test | `docs/security/reviews/2026-12-dast-fuzz.md` (ZAP baseline); planned: S14-T133 | planned | ZAP baseline ran locally (0 High/Medium) but the report makes no CSRF claim; nothing on `main` evidences it |
| SEC-AP-06 | SSRF: worker calls allowlisted domains only | MUST | config | `infra/terraform/modules/network/main.tf` (worker route table with no default route, VPC endpoints) | partial | Not applied; no egress proxy. See SEC-AR-03 |
| SEC-AP-07 | Uploads: magic bytes, size, malware scan, sandbox, PDF to image | MUST | code, test, doc | `apps/api/src/medilens/modules/document/application/service.py`; `apps/api/tests/document/test_malicious_uploads.py`; `apps/worker/src/medilens_worker/intake/validate.py`; `apps/worker/tests/intake/test_validate.py` (polyglot and pixel-cap tests); `infra/terraform/modules/storage/main.tf` (GuardDuty Malware Protection); `docs/qa/upload-malicious-files.md`; `docs/security/reviews/2026-10-upload-sec-ap-07.md` | partial | No sandboxed parser; malware-scan gate depends on deploy config |
| SEC-AP-07a | Promote only the scanned VersionId + checksum | MUST (derived, O-01) | test | planned: owner action security-engineer + backend-engineer | planned | No VersionId or checksum logic in `apps/worker/src/medilens_worker/intake/validate.py` |
| SEC-AP-08 | Rate limits per user/IP/endpoint; daily upload and token quotas | MUST | test | `apps/api/tests/document/test_rate_limit.py`; `apps/ai-gateway/tests/test_cache_quota.py` (test_quota_blocks_then_rolls_over_and_cache_is_free); `infra/terraform/modules/edge-security/main.tf` (WAF rate-limit-per-ip); planned: S12-T116 (k6) | partial | Upload and LLM quotas evidenced; WAF per-IP rate rule is IaC, not applied; no k6 run |
| SEC-AP-09 | No stack traces; Problem Details with traceId | MUST | code, test | `apps/api/src/medilens/core/errors.py`; `apps/api/tests/test_errors.py` (test_unhandled_500_is_generic_and_traceable) | evidenced | |
| SEC-AP-10 | CORS limited to app origin | MUST | test | `apps/api/tests/test_security_headers.py` (test_preflight_allows_only_app_origin, test_wildcard_rejected_in_every_env); `apps/api/tests/test_middleware.py` (test_prod_rejects_wildcard_cors) | evidenced | |
| SEC-AP-11 | API versioning and inventory | SHOULD | scan | `docs/security/reviews/2026-12-dast-fuzz.md` (schemathesis from OpenAPI, manual run); `tests/dast/run_fuzz.sh`; planned: S14-T133 | partial | Routes carry a v1 prefix; OpenAPI fuzz runs locally but is not in CI and there is no OpenAPI diff or inventory |

### AI pipeline (SEC-AI)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AI-01 | OCR text is delimited data; injected instructions not followed | MUST | test, report | `tests/redteam/test_redteam_gate.py`; `tests/redteam/REPORT.md` (50 injection images); `apps/worker/tests/extraction/test_extraction.py` (test_injection_text_is_data_and_cannot_close_delimiter) | evidenced | Residual RT-006 (verbatim-quoted injection) open; no real OCR or LLM in the run |
| SEC-AI-02 | Redact PII before external LLM calls | MUST | code, test | `apps/ai-gateway/src/medilens_ai_gateway/redaction.py`; `apps/ai-gateway/tests/test_gateway.py` (test_redacts_each_pii_class, test_provider_never_sees_raw_pii) | partial | Recall >= 99% on a labelled set not measured (O-06) |
| SEC-AI-02a | Fail closed if redaction errors | MUST (derived, O-03) | test | `apps/ai-gateway/tests/test_gateway.py` (test_fail_closed_when_redaction_errors) | evidenced | |
| SEC-AI-03 | LLM output schema-validated, never executed or rendered as HTML | MUST | test | `apps/worker/tests/extraction/test_extraction.py` (test_schema_violation_after_repair_fails, test_injected_extra_field_rejected); `apps/worker/tests/extraction/test_prompt_v2.py` (test_model_supplied_bbox_is_dropped) | evidenced | |
| SEC-AI-04 | Retrieval filtered by profile_id in the retrieval layer | MUST | test | `apps/api/tests/knowledge/test_search.py` (test_cross_user_query_returns_zero_results); `apps/ai-gateway/tests/test_cache_quota.py` (test_no_cross_profile_or_locale_leak) | evidenced | |
| SEC-AI-05 | Topic guardrails; emergencies to 115 | MUST | test, report | `apps/ai-gateway/tests/test_guardrails.py`; `tests/redteam/REPORT.md` (100/100 unsafe, emergency recall 100%, 0 benign blocks) | evidenced | |
| SEC-AI-06 | LLM vendor terms in a Vendor Assessment | MUST | doc | `regulatory/privacy/DPIA-v0.md`; `regulatory/privacy/OTIA-decision.md` | human-only | Drafts only; vendor assessment and transfer assessment need regulatory-privacy-officer signature (O-05) |
| SEC-AI-07 | Token limits, timeouts, circuit breakers | MUST | test | `apps/ai-gateway/tests/test_gateway.py` (test_timeout); `apps/ai-gateway/tests/test_cache_quota.py` (test_quota_blocks_then_rolls_over_and_cache_is_free) | partial | No circuit breaker; no load test |
| SEC-AI-08 | Redacted prompt logs, 30-day retention | SHOULD | config | planned: backlog (mlops-engineer) | planned | |
| SEC-AI-09 | Model/prompt versions stored; prompt change via PR + eval | MUST | code, scan | `apps/worker/src/medilens_worker/extraction/prompts.py` (PROMPT_VERSION); `apps/worker/src/medilens_worker/storage/results.py` (promptVersion saved); `.github/workflows/eval.yml` | evidenced | Eval gate runs on PRs touching the extraction code |
| SEC-AI-10 | Gateway cache key scoped by tenant, profile, prompt, model | MUST (derived, O-02) | test | `apps/ai-gateway/tests/test_gateway.py` (test_cache_scoped_by_tenant_and_profile, test_scope_required) | evidenced | |

### Infrastructure (SEC-IN)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-IN-01 | AWS multi-account | MUST (before prod) | config | `infra/terraform/org/main.tf` | partial | Not applied; account creation is human-only |
| SEC-IN-02 | No root; hardware MFA on root; Identity Center | MUST | config | `infra/terraform/org/scp/deny-root.json`; `infra/terraform/org/README.md` | human-only | SCP written; root MFA and Security Hub check are human-only/deploy-time |
| SEC-IN-03 | IAM roles, least privilege, no long-lived keys, CI via OIDC | MUST | config | `.github/workflows/deploy-staging.yml` (id-token: write); `infra/terraform/modules/ecs-service/main.tf` (task roles); `infra/terraform/envs/staging/services-phi-ai.tf` (per-service task roles) | partial | Not applied; Access Analyzer evidence human-only |
| SEC-IN-04 | RDS, Redis, workers in private subnets; only ALB public | MUST | config | `infra/terraform/modules/network/main.tf`; `infra/terraform/envs/staging/services.tf` | partial | Not applied |
| SEC-IN-05 | VPC endpoints for S3, Secrets Manager, KMS, ECR, logs | SHOULD | config | `infra/terraform/modules/network/main.tf` | partial | No Secrets Manager endpoint |
| SEC-IN-06 | WAF managed rules + rate rule | MUST | config | `infra/terraform/modules/edge-security/main.tf` (web ACL, managed groups, rate rule, logging); `infra/terraform/envs/staging/security.tf` | partial | Not applied; no plan-level test. WAF log review is human-only/deploy-time |
| SEC-IN-07 | Minimal non-root images, read-only FS, scanned; no deploy with Critical CVEs | MUST | config, scan | `apps/api/Dockerfile`; `apps/worker/Dockerfile`; `apps/web/Dockerfile` (non-root USER); `infra/terraform/modules/ecs-service/main.tf` (readonlyRootFilesystem); `.github/workflows/security.yml` (Trivy) | partial | Trivy matrix still covers the api image only (OS CVEs in api/worker images were patched in BUG-16, but the worker is not scanned in CI); Inspector is human-only/deploy-time |
| SEC-IN-08 | Secrets Manager; DB password rotated every 30 days | MUST | config, scan | `infra/terraform/modules/rds-postgres/main.tf` (manage_master_user_password); `.github/workflows/ci.yml` (gitleaks) | partial | 30-day rotation schedule not set |
| SEC-IN-09 | GuardDuty, Security Hub, Config, org CloudTrail with Object Lock | MUST | config | `infra/terraform/org/main.tf` (org trail, Object Lock bucket); `infra/terraform/org/scp/deny-disable-security-services.json`; `infra/terraform/modules/edge-security/main.tf` (GuardDuty, Config recorder, Security Hub CIS + FSBP) | partial | Not applied; Security Hub >= 90% score is human-only/deploy-time |
| SEC-IN-10 | IaC scanning (Checkov/tfsec); drift detection | MUST | scan | planned: owner action cloud-devops-engineer (add Checkov job to `.github/workflows/security.yml`) | planned | |

### Logging and incident (SEC-LG)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-LG-01 | Audit log (who, action, resource, result, IP, UA, traceId), append-only, >= 3 years | MUST | code, test | `apps/api/migrations/versions/0001_initial_schema.py` (audit.audit_events); `apps/api/migrations/versions/0011_audit_hash_chain.py`; `apps/api/tests/db/test_rls_and_migration.py` (test_audit_is_append_only_and_partitioned); `apps/api/tests/audit/test_audit_chain.py` (test_app_role_cannot_tamper) | partial | Append-only and tamper-evident. No result or traceId column; retention and Object Lock not set |
| SEC-LG-02 | Time sync, UTC ISO-8601 | MUST | code | `apps/api/migrations/versions/0001_initial_schema.py` (timestamptz) | partial | Amazon Time Sync is a platform default, confirmed at deploy time |
| SEC-LG-03 | Alerts: failed logins, break-glass, downloads, IAM, CloudTrail off, GuardDuty High | MUST | test | `apps/api/tests/admin/test_admin.py` (test_open_grant_one_hour_alert_and_audit, test_alert_failure_rolls_grant_back); planned: S12-T115 | partial | Only the break-glass alert exists; drill is human-only |
| SEC-LG-04 | Incident Response Plan; 72 h notice (Decree 356/2025) | MUST | doc | `docs/security/IR-plan.md` (72 h clock, Form 08); `docs/security/tabletop-public-phi-bucket.md` | partial | Plan and tabletop script written. Tabletop not yet run: human-only |
| SEC-LG-05 | Forensic evidence preservation | SHOULD | doc | `docs/security/IR-plan.md` (section 5, evidence preservation) | partial | Written procedure; never exercised and no runbook from sre-operations |

### Architecture and PHI boundary (SEC-AR)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AR-01 | Only PHI Service reaches Clinical DB and S3 phi | MUST | code, test | `apps/phi-service/src/medilens_phi/service.py`; `apps/phi-service/tests/test_phi.py` (test_unauthorized, test_replayed_token_rejected); `docs/architecture/service-auth.md`; `infra/terraform/envs/staging/services-phi-ai.tf` (separate PHI ECS service, own DB user and CMK) | partial | Service-token boundary tested; IAM/ECS split is IaC, not applied; Access Analyzer evidence human-only |
| SEC-AR-02 | Clinical DB holds no name, email, phone | MUST | test | `apps/api/tests/db/test_rls_and_migration.py` (test_no_phi_columns_in_clinical_schema) | evidenced | |
| SEC-AR-03 | Worker subnet has no route to NAT/IGW | MUST | config | `infra/terraform/modules/network/main.tf` (worker route table, no default route) | partial | Not applied; no plan-level test |
| SEC-AR-04 | All LLM calls via AI Gateway; IAM denies bedrock:InvokeModel* to others | MUST | test | `apps/ai-gateway/tests/test_gateway.py` (test_allowlist_rejects_unknown_model, test_scope_escalation_403); `apps/worker/tests/extraction/test_extraction.py` (test_gateway_client_sends_valid_service_token); `infra/terraform/envs/staging/services-phi-ai.tf` (explicit bedrock:InvokeModel* Deny on api/worker/phi roles) | partial | IAM deny is IaC, not applied; no plan-level test |
| SEC-AR-05 | Hash-chained audit log, daily integrity check | SHOULD | test | `apps/api/migrations/versions/0011_audit_hash_chain.py`; `apps/api/src/medilens/modules/audit/infra/integrity.py`; `apps/api/tests/audit/test_audit_chain.py` (test_edited_row_is_detected, test_deleted_row_is_detected, test_job_exit_codes); `docs/runbooks/audit-integrity.md` | partial | Chain and checker are tested. The daily run is a documented command; no scheduler or alarm is deployed |
| SEC-AR-06 | Per-record DEK; crypto-shredding | SHOULD (MUST at level B) | test | `apps/phi-service/tests/test_phi.py` (test_crypto_shred_makes_data_unreadable, test_shred_profile_defeats_backup_copy); planned: DSR-SHRED | partial | Per-profile DEK (not per-record) shred evidenced; wiring into DSR erase is planned DSR-SHRED |
| SEC-AR-07 | Cedar policies with tests for BR-006, BR-030, BR-031 | MUST | code, test | `apps/api/src/medilens/modules/sharing/policies/share.cedar`; `apps/api/tests/sharing/test_cedar_policy.py` | partial | Sharing (expiry, revoke, grantee, scope) only; BR-006 not in Cedar |
| SEC-AR-08 | DICOM de-identified (PS3.15) | MUST (v2) | test | `apps/worker/tests/imaging/test_deid.py`; `apps/worker/tests/imaging/test_burned_in.py` | evidenced | v2 CT flag is off; DICOM upload not accepted in v1 |
| SEC-AR-09 | PDF/DOCX/ZIP parsed only in sandbox after malware scan | MUST | code, test | `apps/worker/src/medilens_worker/intake/validate.py`; `apps/worker/tests/intake/test_validate.py`; `docs/security/reviews/2026-10-upload-sec-ap-07.md` | partial | Polyglots stripped, pixel cap; no sandbox |

### Totals
MUST rows: 60 (incl. 3 derived and SEC-AR-08 v2). Evidenced 19, partial 35, planned 4, human-only 2 (v1.0: 17 / 31 / 10 / 2).
SHOULD rows: 12 (SEC-AR-06 counted here; MUST from level B). Evidenced 2, partial 5, planned 5 (v1.0: 2 / 2 / 8).
R14-07 moved SEC-AP-04 (nonce CSP, R10-D07) and SEC-AR-08 (de-identification tests, v2 flag off) to evidenced; the other new evidence is IaC (not applied), documents, or manual runs.
Every MUST row names a path or a planned task/owner action. No MUST row is evidenced by IaC alone.

## 2. OWASP ASVS L2 chapter summary
The plan targets ASVS 5.0 L2. Chapters below use the 4.0.3 V1..V14 grouping the plan's tasks were written against; 5.0 splits some of them (for example, OAuth/OIDC and self-contained tokens get their own chapters). The mapping to 5.0 is part of the external pentest prep (S14-T131).

| Chapter | Coverage | Main evidence | Gaps |
| --- | --- | --- | --- |
| V1 Architecture, design, threat modelling | partial | `docs/security/threat-model.md`; `docs/security/abuse-cases.md`; `docs/architecture/SAD.md`; import-linter in `.github/workflows/ci.yml` | Threat model v1 excludes auth, CI supply chain, analytics (O-09); PHI/AI split is IaC, not applied |
| V2 Authentication | partial | SEC-ID-01, SEC-ID-04; Cognito policy in `infra/terraform/modules/identity/main.tf` (SEC-ID-02/03/06) | Cognito IaC not applied and untested; no CAPTCHA, refresh-reuse detection or sign-in k6 run (S12-T116); AUTH-CFG open |
| V3 Session management | partial | SEC-ID-05; 30 min JWT session in `apps/web/src/lib/auth/config.ts` | No cookie-flag test; no sign-out-all (SEC-ID-07) |
| V4 Access control | strong | SEC-AZ-01..05, SEC-AR-07; `docs/qa/authz-matrix.md` | Cedar covers sharing only; no DTO contract test (SEC-AZ-07) |
| V5 Validation, sanitisation, encoding | partial | SEC-AP-02, SEC-AI-01, SEC-AI-03 | Unknown request fields not rejected (SEC-AP-01); no DOMPurify/lint rule (SEC-AP-03); fuzzing planned S12-T117 |
| V6 Stored cryptography | partial | SEC-DP-03, SEC-DP-02 config | Per-profile DEK and shred tested in `apps/phi-service/tests/test_phi.py`; DSR erase does not call it yet (DSR-SHRED); KMS real-account checks human-only |
| V7 Error handling and logging | partial | SEC-AP-09, SEC-DP-06 tests, SEC-LG-01 append-only, SEC-AR-05 hash chain (`apps/api/tests/audit/test_audit_chain.py`) | Audit lacks result/traceId and retention; integrity job not scheduled; IR tabletop not run (SEC-LG-04) |
| V8 Data protection | partial | SEC-AZ-05, SEC-DP-08, DSR tests `apps/api/tests/dsr/test_dsr.py`; purpose-consent tests `apps/api/tests/dsr/test_consents.py`, `apps/api/tests/document/test_ai_consent.py`; `Cache-Control: no-store` in `apps/api/src/medilens/core/middleware.py` | Redaction recall unmeasured (O-06); vendor assessment unsigned (SEC-AI-06) |
| V9 Communication | partial | SEC-DP-01 config and HSTS test | No HSTS preload; TLS scan human-only/deploy-time |
| V10 Malicious code | partial | Semgrep, pip-audit, Trivy, gitleaks; `.github/dependabot.yml` | `pnpm audit` is non-blocking; Trivy covers api image only |
| V11 Business logic | partial | SEC-AP-08 upload rate limit and quota, LLM quota | WAF rate rule is IaC only (not applied), no k6 run (S12-T116), no circuit breaker (SEC-AI-07) |
| V12 Files and resources | partial | SEC-AP-07 tests, `docs/qa/upload-malicious-files.md` | No sandbox, no scanned-VersionId promotion (SEC-AP-07a) |
| V13 API and web service | partial | Authz matrix, Problem Details, CORS tests | No CSRF evidence (SEC-AP-05); OpenAPI fuzz baseline is manual, 10 contract mismatches open (S14-T133) |
| V14 Configuration | partial | CSP and headers (`docs/security/reviews/2026-10-headers-cors.md`), non-root images, SBOM in `.github/workflows/security.yml` | CSP is nonce-based, no inline scripts (R10-D07; `tests/e2e/csp.spec.ts`); no IaC scan (SEC-IN-10); ZAP baseline 0 High/Medium, local API only (`docs/security/reviews/2026-12-dast-fuzz.md`) |

## 3. Gaps before G3 (task or owner action)
Done on `main` since v1.0 (IaC items stay partial until applied): S12-T112 PHI/AI ECS split and Bedrock deny (#147), S12-T113 per-profile DEK (#148), S12-T114 hash-chained audit log (#158), S12-T115 WAF/Security Hub/GuardDuty/Config module (#149), S12-T117 DAST/fuzz baseline (#170), S13-T128 IR plan (#157), S14-T131 pentest RoE (#163), S14-T132 security.txt/VDP (#161), S12-T111b Cognito policy (#162), CONSENT-ENF (#173).
1. S14-T133: fix the 10 schemathesis contract mismatches and the ZAP CORP Low; add `extra="forbid"` to request DTOs (SEC-AP-01, SEC-AZ-07, SEC-AP-11); put the fuzz run in CI; re-run with an admin role and seeded data.
2. DSR-SHRED: call per-profile shred from the DSR erase flow (SEC-DP-08, SEC-AR-06).
3. AUTH-CFG: web clientSecret and API iss/client_id wiring to the Cognito app client (SEC-ID-01, SEC-ID-04).
4. S12-T116: k6 sign-in and endpoint load runs (SEC-ID-06, SEC-AP-08).
5. Apply and verify (human-only): `terraform apply` of staging/prod, then Security Hub, Config, Access Analyzer, WAF and Cognito checks (SEC-IN-03/06/09, SEC-AR-01/04, SEC-ID-02/03/06). Add plan-level tests so the IaC rows can be checked without an account.
6. cloud-devops-engineer: Checkov job (SEC-IN-10); snapshot-sharing SCP (SEC-DP-07); DB secret 30-day rotation (SEC-IN-08); Secrets Manager endpoint (SEC-IN-05); Trivy for worker, phi-service and ai-gateway images (SEC-IN-07); schedule the audit integrity job with an alarm (SEC-AR-05); Object Lock for the business audit log (SEC-DP-04, SEC-LG-01).
7. backend-engineer and security-engineer: SEC-AP-07a scanned-VersionId promotion; sandboxed parsing (SEC-AP-07, SEC-AR-09); result and traceId on the audit row (SEC-LG-01); circuit breaker (SEC-AI-07); repo-wide PHI log scan (SEC-DP-06).
8. frontend-engineer: lint rule against `dangerouslySetInnerHTML` (SEC-AP-03); cookie-flag test (SEC-ID-05).
9. ai-ml-engineer: measure redaction recall (O-06); decide on RT-006.
10. regulatory-privacy-officer: sign the vendor and overseas-transfer assessments (SEC-AI-06, O-05).
11. security-engineer with sre-operations: run the IR tabletop and exercise evidence preservation (SEC-LG-04/05); external pentest per `docs/security/pentest-RoE.md` (report is human-only).

## 4. Human-only and deploy-time evidence (not evidenced by this pack)
- Security Hub (CIS + AWS Foundational) score >= 90% in every account (SEC-IN-09).
- AWS Config rules for KMS rotation and encryption, IAM Access Analyzer findings (SEC-DP-02, SEC-DP-04, SEC-IN-03, SEC-AR-01).
- KMS keys, Object Lock and CloudTrail in real accounts after `terraform apply` (SEC-DP-02, SEC-IN-01, SEC-IN-09).
- Root hardware MFA and Identity Center setup (SEC-IN-02).
- Cognito pool behaviour after apply: compromised-credential check, lockout, MFA enforcement (SEC-ID-02/03/06).
- SSL Labs grade on the public endpoint (SEC-DP-01); Inspector image findings (SEC-IN-07).
- External penetration test report (RoE written in `docs/security/pentest-RoE.md`; the test itself is human-only) and incident-response tabletop (SEC-LG-04).
- Signed Vendor Assessment, DPIA and OTIA (SEC-AI-06).

## Verification
Path check: every backticked repo path in this file is tested with `test -e`. Script and output are in the PR for S12-T111.
