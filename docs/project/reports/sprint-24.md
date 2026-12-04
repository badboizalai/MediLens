# Sprint 24 Report

Sprint dates: plan weeks 47-48 (`docs/plan/project-plan.en.md`, sprint table row S24: "Distillation + model cost optimisation") | PRs checked 2026-12-04 with `gh pr list --state merged --search "merged:>=2026-12-04"` and `gh pr view` (Run 9, AI-run sprint) | Owner: PO/PM | Status: Draft (7 of 8 tracker rows merged; S24-T238 not started; no model served, no LLM traffic)

## Goal
Prepare distillation and model cost optimisation: distillation skeleton with a synthetic dry run, LLM serving and shadow-mode design, self-host vs API break-even model, bake-off harness, weekly drift job, model supply-chain checks, and the AI Impact Assessment draft. Met: yes for the design and tooling scope. All seven planned deliverables are merged. No model was trained, served or compared on real data.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S24-T231 | Distillation pipeline skeleton with synthetic dry run (stub model) | #295 | merged |
| S24-T232 | LLM serving and shadow-mode design; Terraform module with `enabled = false` | #301 | merged; not applied |
| S24-T233 | Self-host vs API break-even cost model | #284 | merged; cost inputs are the model's own assumptions, not measured spend |
| S24-T234 | Quarterly model bake-off harness | #297 | merged; not run |
| S24-T235 | Weekly AI drift job | #294 | merged; no production traffic to drift-check |
| S24-T236 | Model supply-chain checks (source, hash, licence) | #288 | merged |
| S24-T237 | AI Impact Assessment draft | #290 | merged; draft, not approved |

## Not delivered / carried over
- S24-T238 regression on main (v2 code), `docs/qa/regression-S24.md`: todo, not started. Planned as a late item.
- Bake-off run and break-even numbers on real traffic: not done, no real traffic exists yet.

## Human-only open items
- Review and sign-off of the AI Impact Assessment draft (S24-T237) by the regulatory and privacy owner.
- Licence and supply-chain decision on any model weights before use (see S22 carry-over on the TotalSegmentator licence, LIC-015).
- Any decision to apply the LLM serving Terraform module: CI and owner approval required (RULES C5).
- Quarterly bake-off run and any model promotion: human decision.

## Top risks
Taken from [risk-register.md](../risk-register.md).

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R46 | Hidden-text routing raises OCR cost | 9 | Carried from S22; not measured in S24 | Owner: ai-ml-engineer, mlops-engineer |
| R28 | Terraform written but not applied | 12 | S24-T232 adds another module as code only | Human-run plan review before any apply. Owner: cloud-devops-engineer |
| R45 | TotalSegmentator weights licence (LIC-015) unverified | 12 | Carried from S22; supply-chain checks (#288) do not resolve it | Owner: regulatory-privacy-officer, data-curator |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 7 of 8 tracker rows merged (T238 not started) | S23: 7 of 8 | n/a |
| Merged PRs, sprint-tagged | 7 (#284, #288, #290, #294, #295, #297, #301) | S23: 7 | n/a |
| Self-host vs API break-even | n/m (model built; no measured inputs) | n/a | n/a |
| Bake-off result | n/m (harness not run) | n/a | n/a |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective. The retro is a human activity and did not happen.

## Learned
- Design, tooling and drafts are cheap to merge. The evidence for cost and quality still needs real runs.
- Keep serving and infra modules disabled until the shadow-mode plan is reviewed.
