# Gate G3-P - Penetration test: evidence pack

> Draft prepared by AI (owner skill: medilens-qc-release-gatekeeper; with medilens-security-engineer; reviewers: cloud-devops-engineer, regulatory-privacy-officer). **AI does not sign gates and does not run the external pentest.** Version 0.1, 2026-12-02. Task S14-T140 (D140).

**Criterion (plan G3-P):** "Before receiving real data. No open High/Critical; pentest report archived." The tester must be independent of the team (`docs/security/pentest-RoE.md`). **Approver:** security lead (human). Parent gate: [G3.md](G3.md). Release check: RG-18.

## Recommendation: NOT READY
The external pentest is a human/vendor activity and has not started. Blocking list:
1. `docs/security/pentest-RoE.md` is an unsigned draft (#163, merged); placeholders (vendor, staging account, hosts) are unfilled; testing must not start until both parties sign.
2. No staging environment exists: Terraform never applied, so there is nothing to test (scope is staging only).
3. No vendor selected or contracted; no pentest report exists or is archived.
4. Our own DAST/fuzz (below) is local-only and is not a substitute for independent testing.
5. The BUG-17 fix (#188) is an open PR; the Medium it closes is not yet on `main`.
6. Open items from `docs/security/evidence-pack.md` section 3 (CSP `unsafe-inline`, no CSRF evidence, IaC unverified).

## 1. Scope and RoE status
| Item | State | Evidence |
| --- | --- | --- |
| Scope (web, public API, sign-in, upload, AI pipeline via app, internal services via foothold, read-only cloud review) | drafted | `docs/security/pentest-RoE.md` section 2 (#163) |
| Out of scope (prod, AWS-owned services, DoS, social engineering, real PHI, DICOM) | drafted | same, section 2.2 |
| Test types TT1..TT5 (WSTG/ASVS L2, authz/IDOR, malicious upload, LLM, cloud config) | drafted | same, section 3 |
| Signatures (owner and vendor) | **unsigned** | same, section 15 |
| Disclosure channel | published | `docs/security/VDP.md`, `apps/web/public/.well-known/security.txt` (#161) |
| Incident response if the test finds live exposure | drafted; tabletop not run | `docs/security/IR-plan.md` (#157) |

## 2. Pre-pentest evidence (our own, local, synthetic)
Source: `docs/security/reviews/2026-12-dast-fuzz.md` (baseline #170, retest and fixes #183, both merged). Tools: ZAP 2.17.1, schemathesis 4.34.4, IDOR probe, seeded synthetic data, API running as an RLS-subject login. Reproduce with `tests/dast/README.md`.

| Run | High | Medium | Low | Notes |
| --- | --- | --- | --- | --- |
| ZAP baseline (#170) | 0 | 0 | 1 | CORP header missing; fixed in #183 |
| ZAP retest as patient (27 ops) | 0 | 0 | 0 | 120 rules PASS |
| schemathesis patient / admin | 0 | 0 | 6 / 4 | Low, contract drift only; 0 server errors |
| IDOR probe (patient and admin vs another patient) | 0 | 0 | 0 | 42 probes, 0 leaks |

The retest also found that, with the API on a superuser login, 15 of 30 cross-user calls succeeded (RLS was the only ownership layer). Rated Medium (likelihood low, impact high). Fix: BUG-17, #188 (open): app-layer ownership checks and a startup guard that refuses `rolsuper`/`rolbypassrls` outside `ENV=local`. The prod/staging DB login must also be a plain `app_rw` member (devops check after apply, human).

## 3. Open findings
| ID | Finding | Severity | State |
| --- | --- | --- | --- |
| BUG-17 | RLS as the single ownership layer (document, extraction, share-revoke) | Medium | fix in #188 (open PR) |
| F-01 | 6 remaining schemathesis contract mismatches (empty-string schema constraints, undocumented 404 on break-glass, SSE event schema) | Low | open, backend-engineer |
| F-02 | CSP uses `'unsafe-inline'` (SEC-AP-04), `docs/security/reviews/2026-10-headers-cors.md` | not rated in source | open, frontend-engineer |
| F-03 | No CSRF evidence (SEC-AP-05); RT-006 verbatim-quoted injection residual | not rated | open |
| F-04 | Upload SEC-AP-07 PARTIAL: scanned-VersionId promotion and sandboxed parsing outstanding, `docs/security/reviews/2026-10-upload-sec-ap-07.md` | review says NO-GO for real data until its items close | open |

Severities are reviewers' proposals; the pentest vendor will rate independently. Open High/Critical from our own runs: none found, but only the local API was covered.

## 4. What the external pentest must still cover
- Everything on AWS staging: TLS, WAF, CloudFront, ALB, Cognito behaviour, KMS/S3/IAM policy (TT5 read-only review), worker no-egress routing.
- `apps/web`, `apps/ai-gateway`, `apps/phi-service` (never scanned by us).
- Cross-user and cross-role authz at depth, sharing-link and break-glass abuse, per-document grant scope (TT2).
- Upload attacks against real S3 (presign reuse, overwrite, scan-to-promote race) and the polyglot class (TT3).
- LLM attacks against a live model: indirect injection, cross-user retrieval, guardrail bypass, denial of wallet (TT4); our red team ran at rules level only.
- Business-logic flows, session handling, rate limits (bounded probe only, no DoS).

## 5. Retest plan
1. Owner and vendor sign the RoE and fill placeholders; devops applies staging (human) and supplies synthetic test accounts.
2. Before the test: merge #188, re-run `tests/dast` against staging, fix any Medium.
3. Vendor tests; the report is archived in the repo security folder (human merge).
4. Triage: every High/Critical fixed and retested by the vendor; Medium/Low tracked with owner and date.
5. Re-issue this pack as v0.2 with the report reference; only then can G3-P be signed and real data enter scope.

## 6. Sign-off (human only; leave empty until a person signs via a merged PR)
| Role | Name | Decision (GO / NO-GO / GO with conditions) | Conditions (owner, date) | Date | Signature |
| --- | --- | --- | --- | --- | --- |
| Security lead (approver) | | | | | |
| Project owner (RoE signatory) | | | | | |
| Pentest vendor lead (RoE signatory) | | | | | |
| REG / DPO (review) | | | | | |

## 7. Version history
| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-02 | First G3-P evidence pack (S14-T140) |
