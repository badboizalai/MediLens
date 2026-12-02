# Sprint 14 Report

Sprint dates: plan D131-D140 (dates per `MediLens_Sprint_Plan_52w.xlsx`, not re-checked in this run) | PRs checked 2026-12-02 with `gh pr view` (Run 6, AI-run sprint) | Owner: PO/PM | Status: Draft (G3 and readiness review not held)

## Goal
Close the S14 hardening scope: pentest rules of engagement, DAST fixes, fairness check, UAT, user-doc and support kits, prod Terraform code, readiness report and G3 packs, plus the Run 6 fixes for consent, auth and DSR. Met: partly. Eight of ten S14 rows have a merged PR (T131-T138). T139 (readiness report) is in open PR #186. T140 (G3 and G3-P packs) has no PR. Six of nine Run 6 fix rows are merged; #187, #188 and #189 are open.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S14-T131 | Pentest scope and rules of engagement | #163 | merged; pentest run is human |
| S14-T132 | security.txt and vulnerability disclosure policy | #161 | merged |
| S14-T133 | Fixes for DAST and authz fuzz findings, with retest | #183 | merged; BUG-17 (Medium from the retest) is open in #188 |
| S14-T134 | Per-stratum bias and calibration check on synthetic golden-v2 | #164 | merged; synthetic only, no real model run (R26, R35) |
| S14-T135 | UAT script kit | #167 | merged; sessions are human |
| S14-T136 | User guide, FAQ and API docs index, VI/EN | #168 | merged |
| S14-T137 | Support model L1/L2/L3, SLAs and macros, VI/EN | #165 | merged |
| S14-T138 | Prod environment with blue/green API and rollback plan (code only) | #169, #172 | merged; not applied to AWS |
| CONSENT-ENF | Purpose consents recorded; AI processing consent enforced | #173 | merged; DPO review pending (R29) |
| CONSENT-UI | Consent step before upload; privacy settings for export and deletion | #176 | merged |
| DSR-SHRED | Erasure crypto-shreds the phi-service profile key | #179 | merged; shredding not yet verified in staging |
| AUTH-CFG | Cognito public client without secret; access-token iss and client_id checks | #182 | merged; not deployed (R32) |
| INFRA-ENV | ECS task env names, OIDC and PHI/AI service settings | #184 | merged |
| S7-T69b | Analytics definer for cross-profile pipeline metrics | #185 | merged |
| S13-T127 (carry-over) | Clinical Safety Case draft and hazard log update | #177 | merged in Run 6, after the sprint 13 report |
| S13-T130 (carry-over) | G2-CS evidence pack | #180 | merged in Run 6, after the sprint 13 report; sign-off human |
| S12-T116 (carry-over) | k6 load tests for NFR-02/03/04, local evidence | #181 | merged |
| S12-T117 (carry-over) | ZAP DAST and schemathesis fuzz baseline | #170 | merged |
| S12-T118 (carry-over) | WCAG 2.2 AA audit fixes and axe gate | #174 | merged |
| S12-T111b / S12-T111c (carry-over) | Cognito password, MFA and lockout policy; evidence pack refresh | #162, #178 | merged |

## Not delivered / open at report time
| Item | PR | State checked 2026-12-02 |
| --- | --- | --- |
| S14-T139 release gate run and readiness report v1 | #186 | OPEN |
| CONSENT-LEGACY: explicit health-data consent before processing (HZ-021) | #187 | OPEN |
| BUG-17: app-layer ownership checks and no-BYPASSRLS startup guard | #188 | OPEN |
| COV: coverage and i18n check targets with v1 evidence | #189 | OPEN |
| S14-T140 G3 and G3-P evidence packs | none | no PR; backlog row todo |
| DSR-UI row (web screens for export and deletion) | none | backlog row todo; #176 covers export and deletion screens, so the row needs reconciling |

## Human-only open items
- Pentest execution against the agreed rules of engagement (#163 is scope only).
- D122 clinician validation: two clinicians, 100 synthetic records per question, kappa computed by people. AI records no kappa.
- D123 summative usability sessions and S14-T135 UAT sessions with participants.
- G2-CS sign-off on #180, and G3 and G3-P sign-off (no pack yet).
- AWS apply of Terraform (staging and prod), the DR restore drill, and the blue/green rollback drill in AWS.
- OTIA filing decision and the 60-day overseas-transfer assessment.
- Real-model evaluation: golden-v2 predictions and extraction_eval need provider access. All current metrics are synthetic.
- DPO sign-off on DPIA v1 and on #187. Legal review of terms, privacy notice and consent texts (#159).
- Owner decisions: MFA ON vs OPTIONAL (R31), caregiver consent (caller vs data-subject, #173 note), palette.
- CSO confirmation of the 5 pp fairness threshold (R35) and of the severity label (#160).

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.4. Only R29 was reconsidered for closure; it stays open.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R27 | Clinical validation and usability not run | 16 (red) | Unchanged | Human-run D122/D123. Owner: clinical-safety-officer, ux-ui |
| R18 | No confirmed clinician to sign G2-CS | 16 (red) | Unchanged; #177 and #180 merged as drafts only | Name the clinician before D122. Owner: clinical-safety-officer |
| R26 | AI quality metrics are synthetic-only | 16 (red) | Unchanged; #164 is synthetic | Label every metric as synthetic with n. Owner: ai-ml |
| R29 | Processing without enforced purpose consent | 15 (red) | Status: mitigated by code (#173, #176); not closed | Merge #187, then DPO sign-off. Owner: regulatory-privacy-officer, backend |
| R02 | Health-data leak | 15 (red) | Status: DAST fixes #183 merged; BUG-17 #188 open | Merge #188 with its retest. Owner: security |
| R30 | DSR erasure leaves PHI recoverable | 15 (red) | Status: DSR-SHRED #179 merged | Verify shredding in staging before any deletion claim. Owner: backend, security |
| R32 | Cognito token and client config weaknesses | 15 (red) | Status: AUTH-CFG #182 and INFRA-ENV #184 merged | Verify before first staging login. Owner: security |
| R28 | Terraform not applied | 12 | Status: prod code #169, #172 merged; not applied | Human-run plan review before apply. Owner: cloud-devops |
| R34 | Gate evidence cites work that is not merged | 6 | Status: this report checked each PR with `gh pr view` | Keep checking before any gate pack cites a PR. Owner: product-manager |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 8 of 10 S14 rows merged (T131-T138); T139 PR open; T140 no PR | S13: 7 of 9 | n/a |
| Merged PRs, S14 scope | 9 (#161, #163, #164, #165, #167, #168, #169, #172, #183) | S13: 8 | n/a |
| Run 6 PR range #147-#189 | 39 merged, 4 open (#186-#189) | n/a | n/a |
| Review rounds per PR | n/m | n/a | n/a |
| Velocity (rolling 3) | n/a | n/a | n/a |
| Open S1/S2 bugs | n/m (no bug query run for this report) | S13: n/m | 0 |
| Cloud + LLM cost (USD) | n/a (no AWS run, no LLM run) | n/a | n/a |
| Cohen's kappa, clinicians | n/m (D122 is human-only; not run) | n/a | kappa >= 0.8 (R20 threshold) |
| Usability task success | n/m (D123 is human-only; not run) | n/a | per summative plan |
| Load test results | n/m here; local evidence is in #181 | n/a | NFR-02/03/04 per plan |

## Retro
Not held. AI-run sprint, no team retrospective.

Proposed carry-over actions for the next planning, for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Review and merge or close #186, #187, #188, #189; DPO review of #187 | PO/PM, security, regulatory-privacy-officer | S15 planning |
| Create the S14-T140 G3 and G3-P packs, marked NOT READY where human items remain | qc-release | S15 planning |
| Reconcile the DSR-UI row with CONSENT-UI #176 | PO/PM, frontend | S15 planning |
| Schedule D122 and D123 with named people | PO/PM, clinical-safety-officer | before D122 |
| Record owner decisions: MFA, caregiver consent, palette | PO | before AWS apply |

## Learned
- The tracker lagged GitHub. Several rows still said "todo" or "in-progress" after their PRs merged, and the batch lines list launched work. This report uses the backlog table and `gh pr view` only.
- "Closed by code" is not "closed". R29 has two merged PRs, but #187 is open and DPO sign-off is missing, so it stays open.
- Gate packs and kits are not sign-offs. #177, #180 and #186 are evidence for humans to review.
