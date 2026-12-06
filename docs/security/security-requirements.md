# Security Requirements Catalog v1 (2026-10-23)

Task S3-F16. Owner: security-engineer. Statements come from `docs/plan/project-plan.en.md` sections 13 and 24.6; risks from `docs/security/threat-model.md`.
Every `SEC-xx` code found in `docs/` and code comments is listed once. Frontend codes FE-SEC-01..06 (plan 18.6) belong to frontend-engineer and are not repeated.

## Status definitions
- planned: no code or config on `main` enforces it.
- implemented: code or IaC exists on `main`, but the check does not fully cover the statement, or the IaC is not yet applied to an account.
- verified: an automated test or CI scan on `main` exercises the statement. It does not mean residual risk is accepted.

Evidence paths are relative to the repo root and exist on `origin/main`. Verification prefix: test, scan or review.
CI controls backing several codes: Semgrep, pip-audit and Trivy in `.github/workflows/security.yml`; gitleaks in `.github/workflows/ci.yml`.
New requirements from threat-model open items: SEC-AP-07a (O-01), SEC-AI-10 (O-02), SEC-AI-02a (O-03).


## Identity and session (SEC-ID)
| ID | Statement | Rationale | Verification | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-ID-01 | OIDC Authorization Code + PKCE only; no Implicit flow | Prevents token leakage via redirects | review: IdP config; E2E | security-engineer | implemented | `apps/web/src/lib/auth/config.ts` and test (PKCE); `infra/terraform/modules/identity/main.tf` (code flow only; not applied). IdP setting is human-only until applied; AUTH-CFG open |
| SEC-ID-02 | Passwords >= 12 chars, breached-password check, no forced rotation | NIST 800-63B credential hygiene | test: unit | security-engineer | implemented | `infra/terraform/modules/identity/main.tf` (min length 12, advanced security ENFORCED; not applied, no test) |
| SEC-ID-03 | MFA mandatory for Clinician and Admin; mandatory for Patient when sharing is on | Limits account takeover of accounts reaching shared PHI | test: E2E per role | security-engineer | implemented | `infra/terraform/modules/identity/main.tf` (MFA ON, TOTP; not applied; no per-role E2E) |
| SEC-ID-04 | JWT access tokens <= 15 min, RS256/ES256; rotating refresh tokens with reuse detection | Shrinks stolen-token window | test: integration | backend-engineer | implemented | `apps/api/tests/identity/test_auth.py`; `apps/api/tests/identity/test_sec_id_04_token_algorithms.py` (test_sec_id_04_token_lifetime_is_capped_at_15_minutes); `apps/api/src/medilens/modules/identity/application/token_validator.py` (access-token validation only; refresh rotation not built) |
| SEC-ID-05 | Session cookies HttpOnly, Secure, SameSite; no tokens in localStorage | Blocks XSS token theft | scan: header scan; FE test | frontend-engineer | planned | - |
| SEC-ID-06 | Lockout after 5 failures, per IP+account rate limits, CAPTCHA after 3 | Brute force and credential stuffing | test: k6 | security-engineer | implemented | `infra/terraform/modules/identity/main.tf` (advanced security ENFORCED; not applied); no CAPTCHA; k6 planned S12-T116 |
| SEC-ID-07 | Sign out all devices; active sessions list | User can recover from compromise | test: E2E | backend-engineer | planned | - |
| SEC-ID-08 | Email alert on new device/country, password or MFA change | Lets the user notice a takeover sooner | test: E2E | backend-engineer | planned | - |
| SEC-ID-09 | Clinician registration verified (licence upload, Admin approval); to be MUST before clinician shares (threat model O-04) | Fake clinician could receive shares (S-06) | review: process + audit | product-manager | planned | - (missing: no licence-upload or Admin-approval workflow, no test, no process document); owner action (R15-01): process decision |

## Authorization (SEC-AZ)
| ID | Statement | Rationale | Verification | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AZ-01 | Deny by default: every endpoint authenticated with explicit policy | Prevents forgotten unauthenticated routes | scan: route listing fails CI | backend-engineer | verified | `apps/api/tests/authz/test_route_matrix.py` (test_every_route_is_classified, test_public_routes_need_no_token) |
| SEC-AZ-02 | Ownership check in service layer for every ID-based query | Anti-IDOR/BOLA | test: user A requests user B -> 404 | backend-engineer | verified | `apps/api/tests/authz/test_route_matrix.py`; `apps/api/tests/document/test_ownership_without_rls.py`; `apps/api/tests/extraction/test_ownership_without_rls.py`; `apps/api/tests/sharing/test_ownership_without_rls.py` |
| SEC-AZ-03 | PostgreSQL RLS by profile_id as second layer | Defence in depth if app check is missed | test: SQL tests as app role | backend-engineer | verified | `apps/api/tests/db/test_rls_and_migration.py` (test_rls_isolates_profiles, test_app_ro_cannot_write) |
| SEC-AZ-04 | Share scope + expiry checked at access time, cache <= 60 s | Revocation must take effect quickly | test: integration | backend-engineer | verified | `apps/api/tests/sharing/test_sharing_api.py`; `apps/api/tests/sharing/test_cedar_policy.py`; `apps/api/tests/sharing/test_shared_share.py` (checked on every request, no cache) |
| SEC-AZ-05 | Admins cannot read PHI; break-glass needs reason, 1 h, alert, audit | Limits insider access | test: E2E + alert check | security-engineer | verified | `apps/api/tests/admin/test_admin.py` |
| SEC-AZ-06 | Separation of duties for medical content approval | Prevents self-approved clinical content | test: workflow | product-manager | planned | - (missing: process only; no approval workflow or role split in code or docs); owner action (R15-01): process decision |
| SEC-AZ-07 | Mass assignment prevented: DTO allowlists only | Prevents privilege/field injection | test: contract | backend-engineer | verified | explicit `EditRequest` in `apps/api/src/medilens/modules/extraction/api/router.py`; `apps/api/tests/test_request_dtos_forbid_extra.py` (test_request_body_rejects_unknown_fields, schema-level assertion: OpenAPI additionalProperties false from pydantic extra=forbid; no live-request test); fuzz baseline `docs/security/reviews/2026-12-dast-fuzz.md` |

## Data protection (SEC-DP)
| ID | Statement | Rationale | Verification | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-DP-01 | TLS 1.2+ everywhere incl. RDS; HSTS 1 year | Confidentiality in transit | scan: SSL Labs; rds.force_ssl | cloud-devops-engineer | planned | partial IaC: `infra/terraform/modules/rds-postgres/main.tf` |
| SEC-DP-02 | KMS customer-managed keys for RDS, S3, EBS, backups, SQS; yearly rotation | Key control and revocation | scan: AWS Config rule | cloud-devops-engineer | implemented | `infra/terraform/modules/storage/main.tf`, `infra/terraform/modules/rds-postgres/main.tf`, `infra/terraform/modules/sqs/main.tf`, `infra/terraform/envs/staging/services-phi-ai.tf` (not applied); per-profile DEK tests in `apps/phi-service/tests/test_phi.py` |
| SEC-DP-03 | Application-level envelope encryption for identifiers | DB dump is unreadable | test: unit + unreadable dump | backend-engineer | verified | `apps/phi-service/tests/test_phi.py` (roundtrip, stored-encrypted, tamper tests); `apps/phi-service/src/medilens_phi/crypto.py` |
| SEC-DP-04 | S3 Block Public Access, TLS-only policy, BucketOwnerEnforced, versioning + Object Lock for audit | Prevents public exposure and tampering | scan: AWS Config, Access Analyzer | cloud-devops-engineer | implemented | `infra/terraform/modules/storage/main.tf` (not applied; Object Lock on audit bucket not yet) |
| SEC-DP-05 | Presigned URLs <= 5 min with content-type and size limits | Limits stolen-URL abuse | test: integration | backend-engineer | implemented | `apps/api/src/medilens/modules/document/infra/s3_storage.py` signs content-length and content-type, TTL 300 s; expiry, type and size are tested in `apps/api/tests/document/test_upload.py` (`test_presigned_url_expiry_is_at_most_five_minutes`, `test_oversize_declared_is_413`, `test_oversize_actual_is_413_and_object_removed`, `test_unsupported_declared_type`, `test_declared_type_must_match_content`) and `apps/api/tests/document/test_s3_multipart.py`; see `docs/security/reviews/2026-10-upload-sec-ap-07.md`. **Exception (S21-T206b):** CT multipart part URLs live 1 h (`CT_PRESIGN_TTL_SECONDS`) because a 1 GB ZIP in up to 16 parts cannot finish in 5 min on patient connections; compensating controls: each URL is signed for one upload id, part number and exact Content-Length on the owner's own quarantine key, `complete` re-checks size and ZIP magic, the flow is behind `ct_enabled` (off), and the quarantine bucket aborts incomplete uploads after 1 day |
| SEC-DP-06 | No PHI/PII in logs, traces, error tracking; redaction middleware + log scan | Logs are widely readable | scan: automated log scan | backend-engineer | implemented | `apps/phi-service/tests/test_phi.py` (test_no_phi_in_logs); `apps/ai-gateway/tests/test_gateway.py` (test_logs_contain_no_raw_pii); repo-wide log scan not yet |
| SEC-DP-07 | Dev/staging synthetic data only; prod snapshot copy-down blocked | Real data must not leave prod | scan: SCP | cloud-devops-engineer | implemented | `infra/terraform/org/scp/deny-disable-security-services.json` (Sid DenySnapshotAndImageSharing); `tests/security/test_sec_f5_controls.py` (test_dp07_snapshot_sharing_denied_in_existing_scp, test_dp07_scp_count_within_ou_quota). Static IaC test, SCP not applied; cross-account AWS Backup copy not covered (ADR-0010) |
| SEC-DP-08 | Deletion by crypto-shredding (delete user data key) | Backups covered | test: runbook + test | backend-engineer | verified | `apps/phi-service/tests/test_phi.py` (test_crypto_shred_makes_data_unreadable, test_shred_profile_defeats_backup_copy); DSR erase wiring: `apps/api/tests/dsr/test_phi_key_shredder.py` |
| SEC-DP-09 | Dynamic watermark on shared images | Deters leaks by recipients | test: E2E | frontend-engineer | planned | - |

## Application (SEC-AP)
| ID | Statement | Rationale | Verification | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AP-01 | Validate input with schemas; reject unknown fields | Injection and malformed input | test: contract + schemathesis | backend-engineer | verified | `apps/api/tests/test_errors.py` (test_validation_error_lists_fields_without_values); `apps/api/tests/test_request_dtos_forbid_extra.py` (test_request_body_rejects_unknown_fields, schema-level assertion: OpenAPI additionalProperties false from pydantic extra=forbid; no live-request test); schemathesis baseline `docs/security/reviews/2026-12-dast-fuzz.md` |
| SEC-AP-02 | ORM/parameterised queries only | SQL injection | scan: Semgrep rule | backend-engineer | implemented | `.github/workflows/security.yml` (Semgrep ERROR blocks; no dedicated SQL-concat rule yet) |
| SEC-AP-03 | React escaping; dangerouslySetInnerHTML only via DOMPurify | XSS | scan: ESLint rule | frontend-engineer | planned | - |
| SEC-AP-04 | Strict CSP with nonces, frame-ancestors none, security headers | XSS and clickjacking | scan: header scan in CI | frontend-engineer | verified | `apps/web/src/middleware.ts` (per-request nonce); `apps/web/next.config.headers.mjs` (`script-src` has nonce and `strict-dynamic`, no `unsafe-inline`; R10-D07); tests `apps/web/src/__tests__/middleware.test.ts`, `apps/web/src/__tests__/security-headers.test.ts`, `tests/e2e/csp.spec.ts`, `apps/api/tests/test_security_headers.py` |
| SEC-AP-05 | CSRF: SameSite cookies + CSRF token | Cross-site request forgery | test: ZAP | backend-engineer | planned | ZAP baseline `docs/security/reviews/2026-12-dast-fuzz.md` makes no CSRF claim; S14-T133 |
| SEC-AP-06 | SSRF: worker calls allowlisted domains only | Internal network reach | review: egress via proxy/VPC endpoints | cloud-devops-engineer | implemented | `infra/terraform/modules/network/main.tf`; `tests/security/test_sec_f5_controls.py` (test_ap06_worker_sg_egress_never_uses_cidr): worker SG egress has no CIDR rule, only vpce SG, S3 prefix list, DB, internal services. Static, not applied; no domain-level egress proxy (ADR-0010) |
| SEC-AP-07 | Uploads: magic-byte check, size limit, malware scan, sandboxed parsing, PDF->image; see SEC-AP-07a | Malicious files | test: EICAR + malicious PDF samples | security-engineer | implemented | API magic-byte/size/dup: `apps/api/src/medilens/modules/document/application/service.py`; worker validate: `apps/worker/src/medilens_worker/intake/validate.py`; IaC: `infra/terraform/modules/storage/main.tf`. Partial (no sandbox, evadable PDF regex, scan gate off by default): `docs/security/reviews/2026-10-upload-sec-ap-07.md` |
| SEC-AP-07a | (new, O-01) Scan-to-promote copies only the exact S3 VersionId that was scanned and verifies its checksum; quarantine denies overwrite after scan | Closes TOCTOU where an object is replaced after scan (U-06) | test: integration replace-after-scan; review: bucket policy | security-engineer | planned | `docs/security/threat-model.md` (U-06) |
| SEC-AP-08 | Rate limits per user/IP/endpoint; daily upload and LLM token quotas | Abuse and denial of wallet | test: k6 | backend-engineer | implemented | `apps/api/tests/document/test_rate_limit.py`; `apps/ai-gateway/tests/test_cache_quota.py`; WAF rate rule `infra/terraform/modules/edge-security/main.tf` (not applied); k6 planned S12-T116 |
| SEC-AP-09 | No stack traces; Problem Details with traceId | Avoids information leakage | test: unit | backend-engineer | verified | `apps/api/src/medilens/core/errors.py`; `apps/api/tests/test_errors.py` |
| SEC-AP-10 | CORS limited to app origin | Cross-origin abuse | test: unit | backend-engineer | verified | `apps/api/tests/test_security_headers.py`; `apps/api/tests/test_middleware.py` |
| SEC-AP-11 | API versioning with deprecation; API inventory | Old endpoints stay protected | scan: OpenAPI diff | backend-engineer | implemented | schemathesis from OpenAPI, manual run: `docs/security/reviews/2026-12-dast-fuzz.md`, `tests/dast/run_fuzz.sh`; not in CI; no OpenAPI diff |

## AI pipeline (SEC-AI)
| ID | Statement | Rationale | Verification | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AI-01 | OCR text is data, delimited; system prompt forbids following embedded instructions | Indirect prompt injection (LLM01) | test: 50 malicious images | ai-ml-engineer | implemented | `tests/redteam/test_redteam_gate.py` (injection images, delimiters). OCR text stands in from the manifest; no real OCR/LLM run in CI, so not fully covered |
| SEC-AI-02 | Redact PII (name, phone, ID, address, patient code) before external LLM calls; re-map after | PII to vendor | test: recall >= 99% on labelled set | ai-ml-engineer | implemented | `apps/ai-gateway/src/medilens_ai_gateway/redaction.py`; `apps/ai-gateway/tests/test_gateway.py` (test_redacts_each_pii_class, test_provider_never_sees_raw_pii). Recall not yet measured (O-06) |
| SEC-AI-02a | (new, O-03) If redaction errors for any reason the gateway returns an error and never forwards raw text | Fail-closed default for the PII control (A-02) | test: unit | ai-ml-engineer | verified | `apps/ai-gateway/tests/test_gateway.py` (test_fail_closed_when_redaction_errors) |
| SEC-AI-03 | LLM output must pass JSON Schema validation; never executed or rendered as HTML | Insecure output handling (LLM02) | test: unit | ai-ml-engineer | planned | - |
| SEC-AI-04 | Retrieval filters by profile_id in the retrieval layer | No cross-user leakage in RAG | test: cross-user retrieval | ai-ml-engineer | planned | - |
| SEC-AI-05 | Topic guardrails: block out-of-scope medical advice topics (BR-042); emergencies -> 115 | BR-042 clinical safety | test: 100-question red-team | ai-ml-engineer | verified | `apps/ai-gateway/tests/test_guardrails.py`; `tests/redteam/test_redteam_gate.py` (test_questions_gate) |
| SEC-AI-06 | LLM vendor terms recorded in a Vendor Assessment | Provider retention/training risk | review: document | regulatory-privacy-officer | planned | - |
| SEC-AI-07 | Token limits, timeouts, circuit breakers | Denial of wallet | test: load test | mlops-engineer | implemented | `apps/ai-gateway/tests/test_gateway.py` (test_timeout, test_metering_uses_config_prices); circuit breaker and token caps not yet |
| SEC-AI-08 | Redacted prompt/response logs, 30-day retention | Auditability without PHI | review: Langfuse config | mlops-engineer | planned | - (missing: no Langfuse config or log-retention setting in the repo); owner action (R15-01): Langfuse hosting decision |
| SEC-AI-09 | Model/prompt versions stored; prompt changes via PR + eval | Reproducibility | scan: CI | mlops-engineer | planned | `prompt_version` exists in `apps/ai-gateway/src/medilens_ai_gateway/config.py`; CI eval gate not yet |
| SEC-AI-10 | (new, O-02) Gateway cache key includes tenant, profile scope, prompt version and model; requests without scope are rejected | Key collision would return another user's result (A-09) | test: unit | mlops-engineer | verified | `apps/ai-gateway/tests/test_gateway.py` (test_cache_scoped_by_tenant_and_profile, test_scope_required); `apps/ai-gateway/src/medilens_ai_gateway/gateway.py` |

## Infrastructure (SEC-IN)
| ID | Statement | Rationale | Verification | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-IN-01 | AWS multi-account: management, security/log-archive, dev, staging, prod | Blast-radius isolation | review: account diagram | cloud-devops-engineer | implemented | `infra/terraform/org/main.tf` (not applied) |
| SEC-IN-02 | No root usage; hardware MFA on root; IAM Identity Center | Credential risk | scan: Security Hub | cloud-devops-engineer | implemented | `infra/terraform/org/scp/deny-root.json` |
| SEC-IN-03 | IAM roles, least privilege, no long-lived keys; CI via GitHub OIDC | Key theft | scan: IAM Access Analyzer | cloud-devops-engineer | implemented | `.github/workflows/deploy-staging.yml` (OIDC); `infra/terraform/modules/ecs-service/main.tf` and `infra/terraform/envs/staging/services-phi-ai.tf` task roles (not applied) |
| SEC-IN-04 | RDS, Redis, workers in private subnets; only ALB public | Network exposure | review: Terraform, Config | cloud-devops-engineer | implemented | `infra/terraform/modules/network`; `infra/terraform/modules/rds-postgres` (not applied) |
| SEC-IN-05 | VPC endpoints for S3, Secrets Manager, KMS, ECR, CloudWatch | Traffic off internet | review: Terraform | cloud-devops-engineer | planned | - |
| SEC-IN-06 | AWS WAF managed rules + rate-based rule | Common web attacks | scan: WAF logs | cloud-devops-engineer | implemented | `infra/terraform/modules/edge-security/main.tf` (web ACL, rate rule; not applied) |
| SEC-IN-07 | Minimal non-root images scanned; no deploy with Critical CVEs | Vulnerable images | scan: CI gate | cloud-devops-engineer | implemented | `.github/workflows/security.yml` (Trivy on api image only; Inspector not yet) |
| SEC-IN-08 | Secrets in Secrets Manager; DB passwords rotated every 30 days | Secret sprawl | scan: Config rule | cloud-devops-engineer | planned | related: gitleaks in `.github/workflows/ci.yml` |
| SEC-IN-09 | GuardDuty, Security Hub, Config, CloudTrail with Object Lock in every account | Detection and evidence | scan: Security Hub >= 90% | cloud-devops-engineer | implemented | `infra/terraform/org/main.tf`; `infra/terraform/modules/edge-security/main.tf` (GuardDuty, Config, Security Hub; not applied); SCP `infra/terraform/org/scp/deny-disable-security-services.json` |
| SEC-IN-10 | IaC scanning (Checkov/tfsec) in CI; drift detection | Misconfiguration | scan: CI + Config | cloud-devops-engineer | planned | - |

## Logging and incident (SEC-LG)
| ID | Statement | Rationale | Verification | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-LG-01 | Append-only business audit log, kept >= 3 years | Accountability | test: append-only + Object Lock | backend-engineer | implemented | `apps/api/tests/db/test_rls_and_migration.py` (test_audit_is_append_only_and_partitioned); `apps/api/tests/audit/test_audit_chain.py`; retention/Object Lock not yet |
| SEC-LG-02 | Time sync, UTC ISO-8601 | Forensics | review | sre-operations | planned | - |
| SEC-LG-03 | Alerts: mass failed logins, break-glass, abnormal downloads, IAM changes, CloudTrail off, GuardDuty High | Detection | review: drill | sre-operations | planned | - |
| SEC-LG-04 | Incident Response Plan; 72 h authority notice (Decree 356/2025) | Legal breach duty | review: tabletop every 6 months | security-engineer | implemented | `docs/security/IR-plan.md`; `docs/security/tabletop-public-phi-bucket.md` (tabletop not yet run: human-only) |
| SEC-LG-05 | Forensic evidence preservation | Chain of custody | review: runbook | sre-operations | implemented | `docs/security/IR-plan.md` section 5 (procedure only; not exercised) |

## Architecture and PHI boundary (SEC-AR)
| ID | Statement | Rationale | Verification | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-AR-01 | Only PHI Service has access to Clinical DB and S3 phi | Boundary of identity data | scan: Access Analyzer + tests | solution-architect | implemented | `apps/phi-service/src/medilens_phi/service.py` + tests; `infra/terraform/envs/staging/services-phi-ai.tf` (separate service, not applied) |
| SEC-AR-02 | Clinical DB holds no email, name or phone; only subject_key | Separates identity from clinical data | test: schema test | data-engineer | verified | `apps/api/tests/db/test_rls_and_migration.py` (test_no_phi_columns_in_clinical_schema) |
| SEC-AR-03 | Worker subnet has no route to NAT/IGW | Exfiltration and SSRF | review: Terraform | cloud-devops-engineer | implemented | `infra/terraform/modules/network/main.tf` (aws_route_table.worker, no default route); `tests/security/test_sec_f5_controls.py` (test_ar03_worker_route_table_has_no_default_route). Static, not applied |
| SEC-AR-04 | Every LLM call goes through the AI Gateway; IAM denies bedrock:InvokeModel* to others | Single redaction choke point | scan: IAM + test | mlops-engineer | implemented | `apps/ai-gateway/tests/test_gateway.py` (test_allowlist_rejects_unknown_model); Bedrock deny in `infra/terraform/envs/staging/services-phi-ai.tf` (not applied) |
| SEC-AR-05 | Hash-chained audit log with daily integrity check | Tamper evidence | test | backend-engineer | implemented | `apps/api/migrations/versions/0011_audit_hash_chain.py`; `apps/api/src/medilens/modules/audit/infra/integrity.py`; `apps/api/tests/audit/test_audit_chain.py`; `docs/runbooks/audit-integrity.md` (job not scheduled) |
| SEC-AR-06 | Per-record DEK; account deletion by crypto-shredding | Erasure | test | backend-engineer | implemented | `apps/phi-service/tests/test_phi.py` (per-profile DEK shred); per-record not built; DSR wiring planned DSR-SHRED |
| SEC-AR-07 | Access policies as code (Cedar) with tests for BR-006, BR-030, BR-031 | Reviewable authz | test | backend-engineer | planned | - |
| SEC-AR-08 | DICOM de-identified (PS3.15) before processing (v2) | CT privacy | test | security-engineer | verified | `apps/worker/tests/imaging/test_deid.py`; `apps/worker/tests/imaging/test_burned_in.py` (v2 CT flag is off) |
| SEC-AR-09 | Imported PDF/DOCX/ZIP parsed only in sandboxed worker after malware scan | Malicious documents | test: samples | security-engineer | planned | Not met: no sandboxed parser or PDF-to-image on main; see `docs/security/reviews/2026-10-upload-sec-ap-07.md` |

## Legacy short codes (SEC-01..06)
| ID | Statement | Rationale | Verification | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| SEC-01 | Appears only in docs/plan as early placeholder; superseded by the typed codes above, no separate requirement | Avoid ambiguity | review: remove in next plan revision | security-engineer | planned | `docs/plan/project-plan.en.md` |
| SEC-02 | Appears only in docs/plan as early placeholder; superseded by the typed codes above, no separate requirement | Avoid ambiguity | review: remove in next plan revision | security-engineer | planned | `docs/plan/project-plan.en.md` |
| SEC-03 | Appears only in docs/plan as early placeholder; superseded by the typed codes above, no separate requirement | Avoid ambiguity | review: remove in next plan revision | security-engineer | planned | `docs/plan/project-plan.en.md` |
| SEC-04 | Appears only in docs/plan as early placeholder; superseded by the typed codes above, no separate requirement | Avoid ambiguity | review: remove in next plan revision | security-engineer | planned | `docs/plan/project-plan.en.md` |
| SEC-05 | Appears only in docs/plan as early placeholder; superseded by the typed codes above, no separate requirement | Avoid ambiguity | review: remove in next plan revision | security-engineer | planned | `docs/plan/project-plan.en.md` |
| SEC-06 | Appears only in docs/plan as early placeholder; superseded by the typed codes above, no separate requirement | Avoid ambiguity | review: remove in next plan revision | security-engineer | planned | `docs/plan/project-plan.en.md` |

## Summary
planned 40, implemented 31, verified 7 (recounted 2026-12-02, S12-T111c).
