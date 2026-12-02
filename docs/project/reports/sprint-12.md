# Sprint 12 Report

Sprint dates: plan D111-D120 (2027-03-31 to 2027-04-13, two-week cadence after sprint 11; confirm against `MediLens_Sprint_Plan_52w.xlsx`) | PRs merged 2026-12-02 (Run 6, AI-run sprint) | Owner: PO/PM | Status: Draft (review D120 not held)

## Goal
P3 hardening for security and operations: evidence pack, PHI and AI gateway split, per-profile encryption keys with crypto-shredding, hash-chained audit log, edge security and SLO/alarm code (all Terraform, nothing applied). Met: partly. 7 of 10 backlog rows have a merged PR. The load, DAST and WCAG evidence (T116-T118) has no PR, and the DSR and consent-enforcement work that depends on the new key store is still open.

## Delivered items
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S12-T111 | Security evidence pack: ASVS L2 mapped to SEC-xx | #150 | merged |
| S12-T112 | PHI Service and AI Gateway as separate ECS services, own IAM roles (Terraform, not applied) | #147 | merged |
| S12-T113 | Per-profile DEK envelope encryption and crypto-shredding (phi-service) | #148 | merged; DSR does not call it yet (DSR-SHRED) |
| S12-T114 | Hash-chained audit log and integrity job | #158 | merged |
| S12-T115 | WAF, Security Hub, GuardDuty and Config for staging (Terraform, not applied) | #149 | merged |
| S12-T119 | SLOs, alarms, dashboard and one runbook per alarm | #151 | merged; burn-rate alarms are policy-only until prod (S14-T138) |
| S12-T111b | Cognito user pool: password >= 12, MFA, lockout (Terraform, not applied) | #162 | merged; MFA ON vs OPTIONAL decision open |
| BUG-16 | Patch fixable HIGH OS CVEs in api image (Trivy failed every PR) | #153 | merged |

## Not delivered / carried over
- S12-T116 k6 load tests (NFR-02/03/04) and local run evidence: no PR found on GitHub. Run 6 state lists it as merged; this is not confirmed. Carry over to S14.
- S12-T117 ZAP DAST config and schemathesis fuzz: no PR found. Carry over; S14-T133 depends on it.
- S12-T118 WCAG 2.2 AA audit and fixes: no PR found. Carry over.
- S12-T111c refresh of the evidence pack after S12/S13 merges: not started.
- CONSENT-ENF (purpose consents and enforced AI/overseas consent, migration 0012): in progress, no PR. Gap recorded in DPIA v1 (#159).
- DSR-SHRED (DSR erase calls phi-service key deletion): todo. Until it lands, erasure does not make PHI unrecoverable. See R30.
- AUTH-CFG (web public PKCE client without secret; API checks iss/client_id for Cognito): todo. See R32.
- DSR-UI (web screens for export, deletion, consent withdrawal): todo.
- Run 6 state file batch notes say #153-#164 included CONSENT-ENF, S12-T117, S12-T118 and S14-T135/T136. GitHub shows no such PRs in that range, so the state file needs reconciling (owner: PO/PM, next run).
- Terraform follow-ups from reviews, to resolve before any apply: ports 8001/8002 and DB user `medilens_phi` are assumptions (#147); ECR layer pulls need S3 gateway prefix-list egress on all task SGs (#147); ALB `waf_web_acl_arn` path unused (#149); burn-rate alarms policy-only (#151); anchor the audit head in S3 Object Lock (#158).

## Human-only open items
- Decide MFA ON for all users (current code) vs OPTIONAL (SEC-ID-03 minimum) before the Cognito apply (#162). Owner decision, not AI.
- Terraform apply for staging: not done. Needs human review of the plan, approval in CI, and deployment grants. No AWS apply has run.
- External pentest and RoE signature (D131, S14-T131 scope only). Not started.
- Real security contact and domain for security.txt (#161, S14 item merged in run 6).
- Legal and DPO review of anything in the consent and DPIA chain (S13-T124).

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.3.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R02 | Health-data leak (IDOR, misconfig, secrets) | 15 (red) | Evidence pack, DEK, WAF/GuardDuty code merged; nothing applied, DAST not run | Run DAST (S12-T117 carry-over); human review before apply. Owner: security |
| R30 | DSR erasure does not shred PHI key | 15 (red) | New | DSR-SHRED before any deletion claim is shown. Owner: backend + security |
| R32 | Auth config for Cognito tokens (client secret in public client, missing iss/client_id checks) | 15 (red) | New | AUTH-CFG before first staging login. Owner: security + frontend |
| R31 | MFA policy decision pending | 9 | New | Owner decides ON vs OPTIONAL before apply. Owner: security, PO |
| R28 | Terraform written, not applied, assumptions unverified | 12 | New | Close the review follow-ups before the first apply. Owner: cloud-devops |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 7 of 10 backlog rows have a merged PR (T111, T111b, T112, T113, T114, T115, T119); T116, T117, T118 have none | S11: 9 of 9 build rows | n/a |
| Merged PRs in sprint | 8 (#147, #148, #149, #150, #151, #153, #158, #162) | n/a (sprint 11 report does not record a PR count) | n/a |
| Review rounds per PR | n/m (run 6 state "Rounds" column is empty for these rows) | n/a | n/a |
| Velocity (rolling 3) | n/a | n/a | n/a |
| Open S1/S2 bugs | n/m (no bug query run for this report); BUG-16 fixed in #153 | S11: S1 0, S2 1 | 0 |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective.

Proposed carry-over actions for the next planning, for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Reconcile the run 6 state file with GitHub PRs (T116-T118, CONSENT-ENF, S14-T135/T136 status) | PO/PM | before next run |
| Schedule DSR-SHRED and AUTH-CFG ahead of any staging login or deletion feature | Backend + security | S13 planning |
| Record the MFA ON vs OPTIONAL decision in the decision log | PO + security | before Cognito apply |

## Learned
- A merged PR count is not a delivery count. Two batch notes in the run 6 state did not match GitHub, so reports must check `gh pr list`.
- Keeping Terraform changes as code only (no apply) kept review simple, but the assumptions in the reviews need to be closed before the first apply.
