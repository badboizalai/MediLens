# Gate G5-H - Hypercare exit: evidence pack

> Draft prepared by AI (owner skill: medilens-qc-release-gatekeeper; reviewers: support-success, sre-operations, clinical-safety-officer, product-manager). **AI does not sign gates** (RULES A3, [README](README.md)). Version 0.1, 2026-12-03. Task S18-T180 (D180). This pack summarises evidence for the gate owners. It is not an exit decision.

**Criterion (plan workbook, sheet Gates, row G5-H):** "No new S1/S2 for 2 weeks, SLOs met, support backlog stable". Expected evidence: hypercare report (`docs/support/hypercare-report.md`, task D179). Timing: 4 weeks after launch (plan section 22.4). **Approver:** SUP + SRE (workbook). [Support plan](../support/plan.md) section 6 expands the exit criteria (14 days with no new S1/S2, SLOs met for 14 days, S3 backlog not growing, no open safety class A/B items, KB covers the top 10 questions) and says QC approves. PM to confirm which approver list applies.

## Decision

**NOT READY — AI prepares evidence only; G5-H is signed by the owner.**

v1.0 has not launched. No G4 sign-off, no prod canary, no 48-hour watch and no day of hypercare have happened ([G4.md](G4.md): NOT READY). No real tickets, S1/S2 counts, SLO measurements or post-launch safety reports exist, so none of the G5-H criteria can be met. The S17/S18 v1.5 engineering work is merged but has never met production users. It is listed below as "built, pending launch data" and does not count toward this gate.

Status vocabulary (same as [G4.md](G4.md)): `MET` (evidence on `main` and approved), `NOT MET` (no evidence, or evidence shows failure), `HUMAN-PENDING` (only a person or a live prod system can produce the evidence; nothing recorded yet). In the [README](README.md) vocabulary, `HUMAN-PENDING` counts as `not met`. Links marked "(pending)" do not exist on `main`.

## 1. G5-H criteria
| # | Criterion | Evidence | Status | Owner |
| --- | --- | --- | --- | --- |
| 1 | Launch happened and hypercare ran 4 weeks | [G4.md](G4.md) NOT READY; [launch-watch-48h.md](../runbooks/launch-watch-48h.md) KIT, "nothing has been observed yet"; [hypercare-triage.md](../support/hypercare-triage.md) KIT, "no day has been run" | NOT MET | PM + SRE + support |
| 2 | No new S1/S2 for 14 consecutive days | no hypercare daily logs, no ticket system data; S1/S2 definitions only in [safety-feedback-triage.md](../support/safety-feedback-triage.md) section 4 | NOT MET (no data) | support |
| 3 | SLOs met for 14 days in prod | [slo.md](../operations/slo.md) defines targets, not deployed; [error-budget-review-1.md](../operations/error-budget-review-1.md) is "LOCAL / SYNTHETIC — NOT PRODUCTION" (one local k6 run, no SLO result) | NOT MET (no prod data) | SRE |
| 4 | Support backlog stable (open S3 not growing week over week) | [support plan](../support/plan.md) section 6 defines the measure; no tickets exist | NOT MET (no data) | support |
| 5 | Hypercare report filed | `docs/support/hypercare-report.md` (pending), task D179 | NOT MET | support |
| 6 | CSO review of post-launch safety reports; no open safety class A/B items | [safety-feedback-triage.md](../support/safety-feedback-triage.md) DRAFT for CSO review; no `SF-` reports exist; [hazard-log.csv](../../safety/hazard-log.csv): 24 rows, 22 `draft-pending-CSO`, 2 `open` (HZ-010, HZ-016), no post-launch entries | HUMAN-PENDING | CSO |
| 7 | KB covers the top 10 user questions | [macros.md](../support/macros.md) (kit); top-10 list needs real tickets | HUMAN-PENDING | support + TW |
| 8 | On-call rota named and alarms live during hypercare | [oncall.md](../operations/oncall.md) template with placeholders; alarms not applied | HUMAN-PENDING | SRE |
| 9 | Claims lint 0 BLOCK on this pack | `claims_lint.py docs/gates/G5-H.md` PASS (section 5) | MET (this file only) | REG |

Counts: MET 1 (9), NOT MET 5 (1-5), HUMAN-PENDING 3 (6-8).

## 2. v1.5 engineering deliverables: built, pending launch data
Merged to `main`; none has run in prod or produced user data. They feed G5 (release v1.5, S20), not G5-H.

| Area | PRs | Evidence | State |
| --- | --- | --- | --- |
| Digital import (text-layer PDF, DOCX, FHIR R4, routing past OCR/LLM, upload accept) | #200, #196, #206, #218, #229, #232 | `apps/worker/src/medilens_worker/importers/`, [intake/digital.py](../../apps/worker/src/medilens_worker/intake/digital.py) | built, pending launch data |
| Source-conflict merge with mismatch warning | #210 | `apps/api/src/medilens/modules/clinical/` | built, pending launch data |
| AI cost dashboard and daily budget alarm | #213 | [cost-dashboard.md](../mlops/cost-dashboard.md), [ai-cost-daily-budget.md](../runbooks/ai-cost-daily-budget.md) | built, pending launch data |
| Special anatomy (spec, templates, profile organ status/devices, viewer) | #207, #208, #220, #228 | [special-anatomy-spec.md](../ux/special-anatomy-spec.md) | built, pending launch data |
| Special-anatomy test set (30 synthetic cases) | #236 | open PR | pending owner merge |
| Opt-in data donation (consent, withdrawal, pipeline) | #215, #225 | [donation-pipeline.md](../../data/donation-pipeline.md) DRAFT, "not approved for real data" | built, pending launch data |
| CSO review kit for special-anatomy displays | #235 | `safety/reviews/special-anatomy-kit.md` (pending) | pending owner merge |

## 3. What must happen first (in order)
1. Pass G4 ([G4.md](G4.md) section 2): upstream gates signed, release gate GO, beta run, Go/No-Go minuted.
2. Run the prod canary to 100% and the [48-hour launch watch](../runbooks/launch-watch-48h.md); name the on-call rota and subscribe alarms.
3. Run hypercare for 4 weeks per [hypercare-triage.md](../support/hypercare-triage.md), with a daily log each business day.
4. CSO triages every post-launch safety report per [safety-feedback-triage.md](../support/safety-feedback-triage.md) and updates the hazard log.
5. SRE measures the [SLOs](../operations/slo.md) on prod and runs a real error-budget review.
6. Support writes `docs/support/hypercare-report.md` with the S1/S2 history, SLO attainment, backlog trend and top-10 questions.
7. QC re-issues this pack (v0.2+) with that evidence; the approvers sign section 6.

## 4. Human-only items
| Item | Who | State |
| --- | --- | --- |
| Launch (G4) | PM + QC | not signed |
| Hypercare operation and daily logs | support lead, SRE | not started |
| Post-launch safety report review | CSO | no reports exist |
| Hypercare report | support | not written |
| G5-H sign-off | SUP + SRE (workbook); QC (support plan) | not signed |

## 5. Verification
Every relative link in this pack was checked with `ls` on a branch cut from `origin/main` (2026-12-03); missing targets are written in code style and marked "(pending)". PR states were read with `gh pr view` at writing time (#236 and #235 OPEN, the rest MERGED). Claims lint and pre-commit output is in the PR body.

## 6. Sign-off (human only; leave empty until a person signs via a merged PR)
| Role | Name | Decision (EXIT / NOT YET / EXIT with conditions) | Conditions (owner, date) | Date | Signature |
| --- | --- | --- | --- | --- | --- |
| Support lead | | | | | |
| SRE | | | | | |
| QC | | | | | |
| CSO (review) | | | | | |

## 7. Version history
| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-03 | First G5-H evidence pack (S18-T180): NOT READY |
