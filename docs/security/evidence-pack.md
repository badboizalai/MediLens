# Security Evidence Pack v1: SEC requirements and ASVS L2 (2026-12-02)

Task S12-T111. Owner: security-engineer. Reviewers: qc-release-gatekeeper, cloud-devops-engineer.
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
| SEC-ID-01 | OIDC code + PKCE only, no implicit | MUST | code, test | `apps/web/src/lib/auth/config.ts`; `apps/web/src/lib/auth/config.test.ts` (builds an OIDC provider with PKCE) | partial | Client side evidenced. IdP app-client setting (implicit off) is human-only until Cognito is in IaC |
| SEC-ID-02 | Password >= 12, breached check, no forced rotation | MUST | config | planned: owner action cloud-devops-engineer (Cognito user pool policy in Terraform) | planned | No password policy in the repo; the IdP owns it |
| SEC-ID-03 | MFA for Clinician/Admin, and for Patient when sharing | MUST | config, test | planned: owner action cloud-devops-engineer + backend-engineer (Cognito MFA, per-role E2E) | planned | Not built; affects S-01, S-06 |
| SEC-ID-04 | Access JWT <= 15 min RS256/ES256; refresh rotation with reuse detection | MUST | code, test | `apps/api/src/medilens/modules/identity/application/token_validator.py`; `apps/api/tests/identity/test_auth.py` (test_invalid_token_is_401_problem, test_jwks_rotation_and_cache) | partial | Token validation evidenced. Lifetime and refresh-token reuse detection are IdP config, not in repo |
| SEC-ID-05 | HttpOnly/Secure/SameSite cookies, no tokens in localStorage | MUST | code, test | `apps/web/src/lib/auth/index.ts`; `apps/web/src/lib/auth/config.test.ts` (uses a JWT session cookie) | partial | Relies on Auth.js cookie defaults; no test asserts the cookie flags. No `localStorage` use in `apps/web/src` |
| SEC-ID-06 | Lockout after 5, rate limit per IP+account, CAPTCHA after 3 | MUST | config, test | planned: owner action cloud-devops-engineer (Cognito threat protection) + qa-engineer (k6) | planned | API rate limits cover uploads only, not sign-in |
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
| SEC-AZ-07 | No mass assignment; DTO allowlists | MUST | code | `apps/api/src/medilens/modules/extraction/api/router.py` (explicit `EditRequest` model); planned: S12-T117 (schemathesis) | partial | Request models list fields explicitly, but no contract test exists |

### Data protection (SEC-DP)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-DP-01 | TLS 1.2+ everywhere incl. RDS; HSTS 1 year + preload | MUST | config, test | `infra/terraform/modules/rds-postgres/main.tf` (rds.force_ssl); `infra/terraform/modules/alb/main.tf` (TLS13-1-2 policy); `apps/api/src/medilens/core/middleware.py`; `apps/web/next.config.headers.mjs`; `apps/api/tests/test_security_headers.py` (test_security_headers_on_every_response) | partial | HSTS has no `preload`. SSL Labs A+ is human-only/deploy-time |
| SEC-DP-02 | KMS CMKs for RDS, S3, EBS, backups, SQS; yearly rotation | MUST | config | `infra/terraform/modules/storage/main.tf`; `infra/terraform/modules/rds-postgres/main.tf`; `infra/terraform/modules/sqs/main.tf`; `infra/terraform/envs/staging/services.tf`; `apps/worker/tests/storage/test_sse_kms.py` | partial | Rotation on. Not applied; AWS Config rule evidence is human-only/deploy-time. Per-profile DEK: planned S12-T113 |
| SEC-DP-03 | App-level envelope encryption for identifiers | MUST | code, test | `apps/phi-service/src/medilens_phi/crypto.py`; `apps/phi-service/tests/test_phi.py` (test_create_get_roundtrip_and_stored_encrypted, test_tampered_ciphertext_detected) | evidenced | |
| SEC-DP-04 | S3 BPA, TLS-only, BucketOwnerEnforced, versioning, Object Lock for audit | MUST | config | `infra/terraform/modules/storage/main.tf`; `infra/terraform/org/main.tf` (CloudTrail bucket Object Lock) | partial | No Object Lock bucket for the business audit log. Access Analyzer evidence is human-only |
| SEC-DP-05 | Presigned URLs <= 5 min with type and size limits | MUST | code, test | `apps/api/src/medilens/modules/document/infra/s3_storage.py`; `apps/api/tests/document/test_upload.py` (test_presigned_url_expiry_is_at_most_five_minutes, test_oversize_actual_is_413_and_object_removed) | partial | Signed content-type/length conditions are not asserted by a test |
| SEC-DP-06 | No PHI in logs/traces; redaction + automated log scan | MUST | test | `apps/phi-service/tests/test_phi.py` (test_no_phi_in_logs); `apps/ai-gateway/tests/test_gateway.py` (test_logs_contain_no_raw_pii); `apps/api/tests/test_middleware.py` (test_logs_are_json_with_request_id_and_no_phi); `apps/ai-gateway/tests/test_guardrails.py` (test_guardrail_log_has_no_prompt) | partial | Per-service tests only; no repo-wide or runtime log scan |
| SEC-DP-07 | Dev/staging synthetic only; prod snapshot copy blocked | MUST | config, doc | `CLAUDE.md` (no real data rule); gitleaks in `.github/workflows/ci.yml`; planned: owner action cloud-devops-engineer (SCP denying cross-account snapshot sharing) | planned | Only a policy rule exists; the SCP is not written |
| SEC-DP-08 | Deletion by crypto-shredding | SHOULD | test | `apps/phi-service/tests/test_phi.py` (test_crypto_shred_makes_data_unreadable); `apps/api/tests/dsr/test_dsr.py` (test_erase_removes_everything_and_keeps_pseudonymised_audit); `docs/data/dsr-store-inventory.md` | evidenced | Per-profile key: planned S12-T113 |
| SEC-DP-09 | Dynamic watermark on shared images | SHOULD | test | `apps/web/src/features/sharing/SharingScreens.test.tsx` (watermark test) | evidenced | Unit level; no E2E |

### Application (SEC-AP)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AP-01 | Schema validation; reject unknown fields | MUST | code, test | `apps/api/tests/test_errors.py` (test_validation_error_lists_fields_without_values); `apps/api/src/medilens/shared/api_events_consumer.py` (extra="forbid" on events); planned: S12-T117 (schemathesis) | partial | API request DTOs ignore unknown fields instead of rejecting them |
| SEC-AP-02 | ORM/parameterised SQL only | MUST | scan | `.github/workflows/security.yml` (Semgrep p/python, p/owasp-top-ten, ERROR blocks) | evidenced | BUG-09 and BUG-15 were raised by this scan and fixed |
| SEC-AP-03 | React escaping; innerHTML only via DOMPurify | MUST | code | `apps/web/src/components/ui/index.tsx` (only `dangerouslySetInnerHTML`: static CSS variables); planned: owner action frontend-engineer (lint rule) | partial | No ESLint rule enforces it; no DOMPurify yet |
| SEC-AP-04 | Strict CSP with nonces, frame-ancestors none, security headers | MUST | config, test, doc | `apps/web/next.config.headers.mjs`; `apps/web/src/__tests__/security-headers.test.ts`; `apps/api/tests/test_security_headers.py`; `docs/security/reviews/2026-10-headers-cors.md` | partial | Web `script-src` keeps `'unsafe-inline'` (no nonce yet, shortcut noted in config) |
| SEC-AP-05 | CSRF: SameSite + CSRF token | MUST | test | planned: S12-T117 (ZAP DAST) | planned | Not assessed; nothing on `main` claims it |
| SEC-AP-06 | SSRF: worker calls allowlisted domains only | MUST | config | `infra/terraform/modules/network/main.tf` (worker route table with no default route, VPC endpoints) | partial | Not applied; no egress proxy. See SEC-AR-03 |
| SEC-AP-07 | Uploads: magic bytes, size, malware scan, sandbox, PDF to image | MUST | code, test, doc | `apps/api/src/medilens/modules/document/application/service.py`; `apps/api/tests/document/test_malicious_uploads.py`; `apps/worker/src/medilens_worker/intake/validate.py`; `apps/worker/tests/intake/test_validate.py` (polyglot and pixel-cap tests); `infra/terraform/modules/storage/main.tf` (GuardDuty Malware Protection); `docs/qa/upload-malicious-files.md`; `docs/security/reviews/2026-10-upload-sec-ap-07.md` | partial | No sandboxed parser; malware-scan gate depends on deploy config |
| SEC-AP-07a | Promote only the scanned VersionId + checksum | MUST (derived, O-01) | test | planned: owner action security-engineer + backend-engineer | planned | No VersionId or checksum logic in `validate.py` |
| SEC-AP-08 | Rate limits per user/IP/endpoint; daily upload and token quotas | MUST | test | `apps/api/tests/document/test_rate_limit.py`; `apps/ai-gateway/tests/test_cache_quota.py` (test_quota_blocks_then_rolls_over_and_cache_is_free); planned: S12-T115 (WAF rate rule) | partial | Upload and LLM quotas evidenced; no per-IP or general endpoint limit; no k6 run |
| SEC-AP-09 | No stack traces; Problem Details with traceId | MUST | code, test | `apps/api/src/medilens/core/errors.py`; `apps/api/tests/test_errors.py` (test_unhandled_500_is_generic_and_traceable) | evidenced | |
| SEC-AP-10 | CORS limited to app origin | MUST | test | `apps/api/tests/test_security_headers.py` (test_preflight_allows_only_app_origin, test_wildcard_rejected_in_every_env); `apps/api/tests/test_middleware.py` (test_prod_rejects_wildcard_cors) | evidenced | |
| SEC-AP-11 | API versioning and inventory | SHOULD | scan | planned: S12-T117 (schemathesis from OpenAPI) | planned | Routes carry a v1 prefix; no OpenAPI diff in CI |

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
| SEC-IN-03 | IAM roles, least privilege, no long-lived keys, CI via OIDC | MUST | config | `.github/workflows/deploy-staging.yml` (id-token: write); `infra/terraform/modules/ecs-service/main.tf` (task roles); planned: S12-T112 (PHI/AI split, IAM) | partial | Access Analyzer evidence human-only |
| SEC-IN-04 | RDS, Redis, workers in private subnets; only ALB public | MUST | config | `infra/terraform/modules/network/main.tf`; `infra/terraform/envs/staging/services.tf` | partial | Not applied |
| SEC-IN-05 | VPC endpoints for S3, Secrets Manager, KMS, ECR, logs | SHOULD | config | `infra/terraform/modules/network/main.tf` | partial | No Secrets Manager endpoint |
| SEC-IN-06 | WAF managed rules + rate rule | MUST | config | `infra/terraform/modules/alb/main.tf` (association hook only); planned: S12-T115 | planned | No web ACL defined |
| SEC-IN-07 | Minimal non-root images, read-only FS, scanned; no deploy with Critical CVEs | MUST | config, scan | `apps/api/Dockerfile`; `apps/worker/Dockerfile`; `apps/web/Dockerfile` (non-root USER); `infra/terraform/modules/ecs-service/main.tf` (readonlyRootFilesystem); `.github/workflows/security.yml` (Trivy) | partial | Trivy covers the api image only; Inspector is human-only/deploy-time |
| SEC-IN-08 | Secrets Manager; DB password rotated every 30 days | MUST | config, scan | `infra/terraform/modules/rds-postgres/main.tf` (manage_master_user_password); `.github/workflows/ci.yml` (gitleaks) | partial | 30-day rotation schedule not set |
| SEC-IN-09 | GuardDuty, Security Hub, Config, org CloudTrail with Object Lock | MUST | config | `infra/terraform/org/main.tf` (org trail, Object Lock bucket); `infra/terraform/org/scp/deny-disable-security-services.json`; planned: S12-T115 | partial | Security Hub >= 90% score is human-only/deploy-time |
| SEC-IN-10 | IaC scanning (Checkov/tfsec); drift detection | MUST | scan | planned: owner action cloud-devops-engineer (add Checkov job to `.github/workflows/security.yml`) | planned | |

### Logging and incident (SEC-LG)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-LG-01 | Audit log (who, action, resource, result, IP, UA, traceId), append-only, >= 3 years | MUST | code, test | `apps/api/migrations/versions/0001_initial_schema.py` (audit.audit_events); `apps/api/tests/db/test_rls_and_migration.py` (test_audit_is_append_only_and_partitioned); planned: S12-T114 (hash chain) | partial | No result or traceId column; retention and Object Lock not set |
| SEC-LG-02 | Time sync, UTC ISO-8601 | MUST | code | `apps/api/migrations/versions/0001_initial_schema.py` (timestamptz) | partial | Amazon Time Sync is a platform default, confirmed at deploy time |
| SEC-LG-03 | Alerts: failed logins, break-glass, downloads, IAM, CloudTrail off, GuardDuty High | MUST | test | `apps/api/tests/admin/test_admin.py` (test_open_grant_one_hour_alert_and_audit, test_alert_failure_rolls_grant_back); planned: S12-T115 | partial | Only the break-glass alert exists; drill is human-only |
| SEC-LG-04 | Incident Response Plan; 72 h notice (Decree 356/2025) | MUST | doc | planned: owner action security-engineer (IR plan in `docs/runbooks`) | planned | Tabletop exercise is human-only |
| SEC-LG-05 | Forensic evidence preservation | SHOULD | doc | planned: owner action sre-operations | planned | |

### Architecture and PHI boundary (SEC-AR)
| SEC code | Requirement (short) | Strength | Evidence type | Evidence location | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AR-01 | Only PHI Service reaches Clinical DB and S3 phi | MUST | code, test | `apps/phi-service/src/medilens_phi/service.py`; `apps/phi-service/tests/test_phi.py` (test_unauthorized, test_replayed_token_rejected); `docs/architecture/service-auth.md`; planned: S12-T112 (ECS/IAM split) | partial | Service-token boundary only; IAM enforcement not built |
| SEC-AR-02 | Clinical DB holds no name, email, phone | MUST | test | `apps/api/tests/db/test_rls_and_migration.py` (test_no_phi_columns_in_clinical_schema) | evidenced | |
| SEC-AR-03 | Worker subnet has no route to NAT/IGW | MUST | config | `infra/terraform/modules/network/main.tf` (worker route table, no default route) | partial | Not applied; no plan-level test |
| SEC-AR-04 | All LLM calls via AI Gateway; IAM denies bedrock:InvokeModel* to others | MUST | test | `apps/ai-gateway/tests/test_gateway.py` (test_allowlist_rejects_unknown_model, test_scope_escalation_403); `apps/worker/tests/extraction/test_extraction.py` (test_gateway_client_sends_valid_service_token); planned: S12-T112 (Bedrock deny) | partial | IAM deny not built |
| SEC-AR-05 | Hash-chained audit log, daily integrity check | SHOULD | test | planned: S12-T114 | planned | |
| SEC-AR-06 | Per-record DEK; crypto-shredding | SHOULD (MUST at level B) | test | `apps/phi-service/tests/test_phi.py` (test_crypto_shred_makes_data_unreadable); planned: S12-T113 (per-profile DEK) | partial | |
| SEC-AR-07 | Cedar policies with tests for BR-006, BR-030, BR-031 | MUST | code, test | `apps/api/src/medilens/modules/sharing/policies/share.cedar`; `apps/api/tests/sharing/test_cedar_policy.py` | partial | Sharing (expiry, revoke, grantee, scope) only; BR-006 not in Cedar |
| SEC-AR-08 | DICOM de-identified (PS3.15) | MUST (v2) | test | planned: v2 CT scope (medical-imaging-engineer) | planned | Out of v1 scope; DICOM upload not accepted |
| SEC-AR-09 | PDF/DOCX/ZIP parsed only in sandbox after malware scan | MUST | code, test | `apps/worker/src/medilens_worker/intake/validate.py`; `apps/worker/tests/intake/test_validate.py`; `docs/security/reviews/2026-10-upload-sec-ap-07.md` | partial | Polyglots stripped, pixel cap; no sandbox |

### Totals
MUST rows: 60 (incl. 3 derived and SEC-AR-08 v2). Evidenced 17, partial 31, planned 10, human-only 2.
SHOULD rows: 12 (SEC-AR-06 counted here; MUST from level B). Evidenced 2, partial 2, planned 8.
Every MUST row names a path or a planned task/owner action. No MUST row is evidenced by IaC alone.

## 2. OWASP ASVS L2 chapter summary
The plan targets ASVS 5.0 L2. Chapters below use the 4.0.3 V1..V14 grouping the plan's tasks were written against; 5.0 splits some of them (for example, OAuth/OIDC and self-contained tokens get their own chapters). The mapping to 5.0 is part of the external pentest prep (S14-T131).

| Chapter | Coverage | Main evidence | Gaps |
| --- | --- | --- | --- |
| V1 Architecture, design, threat modelling | partial | `docs/security/threat-model.md`; `docs/security/abuse-cases.md`; `docs/architecture/SAD.md`; import-linter in `.github/workflows/ci.yml` | Threat model v1 excludes auth, CI supply chain, analytics (O-09); PHI/AI split only logical (S12-T112) |
| V2 Authentication | weak | SEC-ID-01, SEC-ID-04 | Password policy, MFA, lockout depend on IdP config not in repo (SEC-ID-02/03/06) |
| V3 Session management | partial | SEC-ID-05; 30 min JWT session in `apps/web/src/lib/auth/config.ts` | No cookie-flag test; no sign-out-all (SEC-ID-07) |
| V4 Access control | strong | SEC-AZ-01..05, SEC-AR-07; `docs/qa/authz-matrix.md` | Cedar covers sharing only; no DTO contract test (SEC-AZ-07) |
| V5 Validation, sanitisation, encoding | partial | SEC-AP-02, SEC-AI-01, SEC-AI-03 | Unknown request fields not rejected (SEC-AP-01); no DOMPurify/lint rule (SEC-AP-03); fuzzing planned S12-T117 |
| V6 Stored cryptography | partial | SEC-DP-03, SEC-DP-02 config | Per-profile DEK and crypto-shredding planned S12-T113; KMS real-account checks human-only |
| V7 Error handling and logging | partial | SEC-AP-09, SEC-DP-06 tests, SEC-LG-01 append-only | Audit lacks result/traceId and retention; hash chain S12-T114; no IR plan (SEC-LG-04) |
| V8 Data protection | partial | SEC-AZ-05, SEC-DP-08, DSR tests `apps/api/tests/dsr/test_dsr.py`; `Cache-Control: no-store` in `apps/api/src/medilens/core/middleware.py` | Redaction recall unmeasured (O-06); vendor assessment unsigned (SEC-AI-06) |
| V9 Communication | partial | SEC-DP-01 config and HSTS test | No HSTS preload; TLS scan human-only/deploy-time |
| V10 Malicious code | partial | Semgrep, pip-audit, Trivy, gitleaks; `.github/dependabot.yml` | `pnpm audit` is non-blocking; Trivy covers api image only |
| V11 Business logic | partial | SEC-AP-08 upload rate limit and quota, LLM quota | No per-IP limits, no WAF rate rule (S12-T115), no circuit breaker (SEC-AI-07) |
| V12 Files and resources | partial | SEC-AP-07 tests, `docs/qa/upload-malicious-files.md` | No sandbox, no scanned-VersionId promotion (SEC-AP-07a) |
| V13 API and web service | partial | Authz matrix, Problem Details, CORS tests | No CSRF evidence (SEC-AP-05); no OpenAPI fuzzing (S12-T117) |
| V14 Configuration | partial | CSP and headers (`docs/security/reviews/2026-10-headers-cors.md`), non-root images, SBOM in `.github/workflows/security.yml` | CSP still allows inline scripts; no IaC scan (SEC-IN-10) |

## 3. Gaps before G3 (task or owner action)
1. S12-T112: PHI/AI ECS split, least-privilege IAM, Bedrock deny (SEC-AR-01, SEC-AR-04, SEC-IN-03).
2. S12-T113: per-profile DEK and crypto-shredding (SEC-AR-06, SEC-DP-02/08).
3. S12-T114: hash-chained audit log with daily check (SEC-AR-05); add result and traceId to the audit row in the same task (SEC-LG-01).
4. S12-T115: WAF web ACL, Security Hub, GuardDuty, Config Terraform (SEC-IN-06, SEC-IN-09, SEC-AP-08, SEC-LG-03).
5. S12-T117: ZAP DAST and schemathesis (SEC-AP-01, SEC-AP-05, SEC-AZ-07, SEC-AP-11).
6. S14-T131 (pentest RoE) and S14-T132 (security.txt/VDP): external test and disclosure route; the pentest report is human-only.
7. cloud-devops-engineer: Cognito in Terraform with password policy, MFA, threat protection and no implicit flow (SEC-ID-01/02/03/06); Checkov job (SEC-IN-10); snapshot-sharing SCP (SEC-DP-07); DB secret 30-day rotation (SEC-IN-08); Secrets Manager endpoint (SEC-IN-05).
8. backend-engineer and security-engineer: SEC-AP-07a scanned-VersionId promotion; sandboxed parsing (SEC-AP-07, SEC-AR-09); `extra="forbid"` on request DTOs (SEC-AP-01); circuit breaker (SEC-AI-07).
9. frontend-engineer: CSP nonces instead of `'unsafe-inline'` (SEC-AP-04); lint rule against `dangerouslySetInnerHTML` (SEC-AP-03); cookie-flag test (SEC-ID-05).
10. security-engineer: Incident Response Plan with the 72 h notice (SEC-LG-04); repo-wide PHI log scan (SEC-DP-06).
11. ai-ml-engineer: measure redaction recall (O-06); decide on RT-006.
12. regulatory-privacy-officer: sign the vendor and overseas-transfer assessments (SEC-AI-06, O-05).

## 4. Human-only and deploy-time evidence (not evidenced by this pack)
- Security Hub (CIS + AWS Foundational) score >= 90% in every account (SEC-IN-09).
- AWS Config rules for KMS rotation and encryption, IAM Access Analyzer findings (SEC-DP-02, SEC-DP-04, SEC-IN-03, SEC-AR-01).
- KMS keys, Object Lock and CloudTrail in real accounts after `terraform apply` (SEC-DP-02, SEC-IN-01, SEC-IN-09).
- Root hardware MFA and Identity Center setup (SEC-IN-02).
- SSL Labs grade on the public endpoint (SEC-DP-01); Inspector image findings (SEC-IN-07).
- External penetration test report (S14-T131) and incident-response tabletop (SEC-LG-04).
- Signed Vendor Assessment, DPIA and OTIA (SEC-AI-06).

## Verification
Path check: every backticked repo path in this file is tested with `test -e`. Script and output are in the PR for S12-T111.
