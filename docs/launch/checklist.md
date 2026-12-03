# Launch checklist v1.0

> Owner skill: medilens-product-manager (coordination). Evidence owners as listed per item. Task S16-T151. Version 0.1, 2026-12-03.
>
> **Status: nothing has launched.** Every box is unchecked. A box is ticked only by the owner named on the row, and only when the linked evidence is on `main` and the human approver has signed. AI agents prepare evidence and never tick a human gate (RULES A3, `docs/gates/README.md`).
>
> Links marked **(pending)** point to artefacts that do not exist on `main` yet.

## Current position

- Release gate: `NO-GO` (exit 1, 14 of 21 checks FAIL). See [readiness-v1.md](../qa/readiness-v1.md).
- Gate packs: G2-CS, G3 and G3-P are "Not ready" in their packs. G0-R and G1-D are "not yet ready" in the gate index. G4 has no pack.
- Nothing is deployed to staging or prod. Terraform has not been applied (see [G3-P](../gates/G3-P.md)).

## 1. Gates and release evidence

| Done | Item | Owner role | Evidence | Status |
| --- | --- | --- | --- | --- |
| [ ] | G0-R regulatory decision record current for this scope | medilens-regulatory-privacy-officer | [G0-R.md](../gates/G0-R.md), [RDR-001](../../regulatory/RDR-001.md) | Open: scope re-check not recorded |
| [ ] | G1-D data licence gate for datasets and models in release | medilens-data-curator | [G1-D.md](../gates/G1-D.md) | Open |
| [ ] | G2 feature complete | medilens-product-manager, medilens-qc-release-gatekeeper | [G2.md](../gates/G2.md) | Open |
| [ ] | G2-CS clinical safety case signed by the CSO (0 unacceptable residual risk) | medilens-clinical-safety-officer (human) | [G2-CS.md](../gates/G2-CS.md) | Open: CSC unsigned, validation not run |
| [ ] | G3 production readiness | medilens-product-manager, medilens-qc-release-gatekeeper | [G3.md](../gates/G3.md) | Open |
| [ ] | G3-P external pentest, no open High/Critical | medilens-security-engineer (human approver) | [G3-P.md](../gates/G3-P.md), [pentest-RoE](../security/pentest-RoE.md) | Open: RoE unsigned, no vendor |
| [ ] | G4 gate pack | medilens-qc-release-gatekeeper | docs/gates/G4.md (pending) | Open: no pack on `main` |
| [ ] | `release_gate.py` returns GO | medilens-qc-release-gatekeeper | [readiness-v1.md](../qa/readiness-v1.md) | NO-GO on 2026-12-03 |
| [ ] | Claims lint passes on all patient-facing and launch text | medilens-regulatory-privacy-officer | [claims-review.md](../../regulatory/claims-review.md), `make governance` | Lint runs on this PR; launch copy review pending |
| [ ] | Release notes for v1.0 (user-facing, VI/EN) | medilens-technical-writer | docs/release-notes/v1.0.md (pending). Internal notes only: [internal-S06-S11.md](../release-notes/internal-S06-S11.md) | Open |
| [ ] | Rollback and canary plan for v1.0 | medilens-cloud-devops-engineer, medilens-sre-operations | [rollback.md](../runbooks/rollback.md), [canary-release-v1.md](../runbooks/canary-release-v1.md) | Kit only; no canary run, not rehearsed for v1.0 |

## 2. Infrastructure and secrets

| Done | Item | Owner role | Evidence | Status |
| --- | --- | --- | --- | --- |
| [ ] | Prod Terraform plan reviewed by a second person (no apply from a laptop) | medilens-cloud-devops-engineer | [infra/terraform/envs/prod](../../infra/terraform/envs/prod/), [infra README](../../infra/terraform/README.md) | Open: no plan output attached |
| [ ] | Prod DB login is a plain `app_rw` member (no `rolsuper`/`rolbypassrls`) | medilens-cloud-devops-engineer | BUG-17 fix [PR #188](https://github.com/badboizalai/MediLens/pull/188) (open) | Open: fix not merged |
| [ ] | Secrets created out-of-band in Secrets Manager (values never in Terraform) | medilens-cloud-devops-engineer | [services-phi-ai.tf](../../infra/terraform/envs/prod/services-phi-ai.tf) | Open: no secret created |
| [ ] | KMS keys and PHI CMK in place; encryption verified | medilens-security-engineer | [security.tf](../../infra/terraform/envs/prod/security.tf) | Open |
| [ ] | Staging deploy and smoke test green before prod | medilens-cloud-devops-engineer | [deploy-staging.yml](../../.github/workflows/deploy-staging.yml) | Open: staging never applied |

## 3. Feature flags

| Done | Item | Owner role | Evidence | Status |
| --- | --- | --- | --- | --- |
| [ ] | AppConfig flags reviewed for launch values (`beta_invite_only`, `ai_fallback_provider`, `viewer_3d_enabled`) | medilens-cloud-devops-engineer, medilens-product-manager | [feature-flags.md](../operations/feature-flags.md), [appconfig.tf](../../infra/terraform/envs/prod/appconfig.tf) | Open: flags defined in Terraform; launch values not reviewed |
| [ ] | Kill switch for the AI pipeline (`ai_fallback_provider`) tested | medilens-mlops-engineer | [feature-flags.md](../operations/feature-flags.md) | Open: not tested |
| [ ] | Cost budget and alert set for prod | medilens-cloud-devops-engineer | [budget.tf](../../infra/terraform/envs/prod/budget.tf), [feature-flags.md](../operations/feature-flags.md) | Open: not applied |

## 4. Observability, alarms and on-call

| Done | Item | Owner role | Evidence | Status |
| --- | --- | --- | --- | --- |
| [ ] | SLOs and burn-rate alarms deployed to prod | medilens-sre-operations | [slo.md](../operations/slo.md) | Defined; not deployed |
| [ ] | Alarm runbooks exist for each alarm | medilens-sre-operations | [docs/runbooks](../runbooks/) (ALB, RDS, ECS, DLQ, queue age, SLO burn) | Exist; untested in prod |
| [ ] | Alarm topic subscribed by on-call (`alert_email` confirmed) | medilens-sre-operations | [slo.md](../operations/slo.md) | Open |
| [ ] | 48-hour launch watch staffed (two named people per shift) | medilens-sre-operations | [launch-watch-48h.md](../runbooks/launch-watch-48h.md) | Kit only; nothing observed |
| [ ] | On-call rota named (L1, L2, L3) | medilens-support-success, medilens-sre-operations | [oncall.md](../operations/oncall.md), [support plan](../support/plan.md) | Open: template, names are placeholders |
| [ ] | SEV levels and incident command agreed | medilens-sre-operations | [IR plan](../security/IR-plan.md), [support plan](../support/plan.md) | Open: tabletop not run |

## 5. DR and rollback drill

| Done | Item | Owner role | Evidence | Status |
| --- | --- | --- | --- | --- |
| [ ] | Local restore rehearsal recorded | medilens-sre-operations | [dr-drill-1.md](../operations/dr-drill-1.md) | Done locally (not AWS) |
| [ ] | AWS DR drill on staging (RTO <= 4 h, RPO <= 5 min) recorded | medilens-sre-operations | [dr-drill.md](../runbooks/dr-drill.md), results in docs/operations/dr-drill-2.md (pending) | Open: human, not run |
| [ ] | Rollback drill on staging (blue/green switch back, target < 10 min) | medilens-cloud-devops-engineer | [rollback.md](../runbooks/rollback.md), [canary-release-v1.md](../runbooks/canary-release-v1.md), [bluegreen.tf](../../infra/terraform/envs/prod/bluegreen.tf) | Open: not run |

## 6. Support and communication

| Done | Item | Owner role | Evidence | Status |
| --- | --- | --- | --- | --- |
| [ ] | Support macros VI/EN approved (medical macros reviewed by CSO) | medilens-support-success, medilens-clinical-safety-officer | [macros.md](../support/macros.md) | Draft; placeholders open |
| [ ] | Hypercare triage rules agreed (L1/L2/L3, safety routing) | medilens-support-success | [hypercare-triage.md](../support/hypercare-triage.md) | Draft |
| [ ] | Safety feedback triage routed to CSO | medilens-support-success | [safety-feedback-triage.md](../support/safety-feedback-triage.md) | Draft |
| [ ] | Status page live with URL | medilens-sre-operations | [support plan](../support/plan.md) (`<STATUS_PAGE_URL>` placeholder) | Open |
| [ ] | Comms plan approved | medilens-product-manager, medilens-regulatory-privacy-officer | [comms-plan.md](comms-plan.md) | Draft |

## 7. Legal, privacy and claims

| Done | Item | Owner role | Evidence | Status |
| --- | --- | --- | --- | --- |
| [ ] | Terms of use signed off by legal and DPO | medilens-regulatory-privacy-officer | [terms.md](../../regulatory/legal/terms.md) | DRAFT |
| [ ] | Privacy notice signed off | medilens-regulatory-privacy-officer | [privacy-notice.md](../../regulatory/legal/privacy-notice.md) | DRAFT |
| [ ] | Purpose-based consent texts signed off | medilens-regulatory-privacy-officer | [consent.md](../../regulatory/legal/consent.md) | DRAFT |
| [ ] | Beta participant consent signed (VI and EN) | medilens-regulatory-privacy-officer | [VI](../../regulatory/legal/beta-participant-consent.vi.md), [EN](../../regulatory/legal/beta-participant-consent.en.md) | DRAFT |
| [ ] | DPIA v1 accepted; overseas-transfer assessment decided | medilens-regulatory-privacy-officer | [DPIA-v1](../../regulatory/privacy/DPIA-v1.md), [OTIA-decision](../../regulatory/privacy/OTIA-decision.md) | Open |
| [ ] | Claims review: patient-facing copy makes no medical assessment, treatment, medicine or outcome claim (BR-042) | medilens-regulatory-privacy-officer | [claims-review.md](../../regulatory/claims-review.md), [forbidden-claims.md](../../regulatory/forbidden-claims.md) | Fixes F1-F5 merged; CSO wording pending |
| [ ] | Medical content approved (20 KnowledgeArticles, oncology wording) | medilens-clinical-safety-officer (human) | [G2-CS.md](../gates/G2-CS.md) row 8-9 | Open: all draft |

## Sign-off

Checklist owner: PENDING (to be recorded by the owner in the Go/No-Go meeting, [go-no-go-v1.md](../gates/go-no-go-v1.md)). Nothing in this file is a decision.
