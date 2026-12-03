# Sprint 20 Report

Sprint dates: plan weeks 39-40 (`docs/plan/project-plan.en.md`, sprint table row S20: "Annotation, data partnership, release v1.5", gate G5) | PRs checked 2026-12-04 with `gh pr list --state merged --search "merged:>=2026-12-03"` and `gh pr view` (Run 8, AI-run sprint) | Owner: PO/PM | Status: Draft (G5 pack merged as #276, NOT READY; no human gate signed)

## Goal
Prepare v1.5 (digital import, data donation groundwork, annotation and partnership kits) and its release evidence: annotation guideline and pilot-labelling kit, data-sharing template, learning curve, v1.5 security review, release notes, canary plan, and the G5 evidence pack. Met: partly. Eight of nine tracker rows are merged. The regression run (T197) is still in progress. The G5 evidence pack (T200, #276) is merged and marked NOT READY. No human-only item was done, so the release itself is not ready.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S20-T192 | Data-sharing agreement template and partner ethics requirements (draft for DPO) | #248 | merged |
| S20-T193 | Annotation guideline v1 and annotator NDA and pay template | #249 | merged |
| S20-T194 | Pilot-labelling kit and Cohen's kappa script on a synthetic double-labelled set | #254 | merged |
| S20-T195 | Page-classifier learning curve at 10/25/50/100% on synthetic data | #247 | merged |
| S20-T196 | v1.5 security review (import, donation) and threat-model update | #253 | merged |
| S20-T198 | v1.5 release notes VI/EN and digital-import user guide | #251 | merged |
| S20-T199 | v1.5 canary release plan (runbook only, nothing deployed) | #250 | merged |
| S20-T200 | G5 (v1.5) evidence pack, NOT READY; V15-01..04 marked Fixed in the re-issued security review | #276 | merged; gate not signed |

Carried into the sprint by R8 fixes (merged, see Run 8 tracker): R8-F3 hidden-text import drop (#263), R8-F4 donation de-id (#260), R8-F5 donation read definer (#267), R8-F6 donation KEEP residuals (#270).

## Not delivered / carried over
- S20-T197 v1.5 regression on main: in progress, no PR recorded. Heavy run, delayed by usage limits (see Run 8 log).
- S20-T200 G5 evidence pack (NOT READY): PR #276 is merged. The pack is evidence only; the gate is not signed and the release is not ready.
- Donation free text is off by default (R8-F4), so the v1.5 donation path is narrower than the v1.5 plan text. Confirm with the PO before release notes claim it.

## Human-only open items
- D191 partner outreach: no partner has been contacted; the DSA template is a draft for the DPO.
- D193 annotator recruiting: not started. The NDA and pay template are drafts; the pay figure needs a human decision.
- D194 real pilot labelling and kappa: not run. The kit used synthetic double-labelled data only, so no kappa figure is a clinical or annotator result (R20, R27).
- D199 real canary release: not run. The canary plan is a runbook only.
- G5 gate sign-off (QC/release gatekeeper and product owner): not signed. The pack is NOT READY.
- CSO, DPO and legal sign-offs on the v1.5 wording and the DSA template.
- Retro: not held. Demo recording: not made.

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.6.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R07 | Breach of Law 91/2025 / Decree 356/2025 | 15 | Status note only | DPO review of DSA template (#248) and v1.5 consent text. Owner: regulatory-privacy-officer |
| R20 | Annotation agreement too low | 9 | Status note only | Real pilot labelling is human-only. Owner: data-curator |
| R23 | Overseas processing without OTIA or consent | 10 | Status note only | Filing decision is human. Owner: regulatory-privacy-officer |
| R26 | AI quality metrics are synthetic-only | 16 (red) | Unchanged | Every learning-curve figure is synthetic, n stated. Owner: ai-ml |
| R29 | Processing without enforced purpose consent | 15 (red) | Unchanged | DPO sign-off on #187 still not in repo. Owner: regulatory-privacy-officer |
| R37 | Donation free text keeps names | 15 (red) | Status note: free text off by default (#260) | Keep free text off until NER redaction exists. Owner: regulatory-privacy-officer |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 8 of 9 tracker rows merged (T197 in progress) | S19: 5 of 6 | n/a |
| Merged PRs, sprint-tagged | 8 (#247, #248, #249, #250, #251, #253, #254, #276) | S19: 5 | n/a |
| Synthetic learning-curve point | Measured on synthetic data only; no real-data figure | n/a | n/m |
| Pilot kappa (real labellers) | n/m (not run) | n/a | 0.8 (R20) |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective. The retro is a human activity and did not happen.

Proposed carry-over actions for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Decide whether T197 regression runs before the G5 sign-off | product-manager | S21 planning |
| Record the G5 gate decision on the merged pack (#276, NOT READY) | qc-release-gatekeeper, PO | before v1.5 release |
| Name the partner-outreach owner (D191) | PO, regulatory-privacy-officer | S21 |
| Set the annotator pay figure and recruit (D193) | data-curator | S21 |

## Learned
- The tracker row status can lag GitHub. R8-F1 and S21-T206b were marked changes-requested in the tracker but were merged on 2026-12-03. Always check `gh pr view` before a report cites a PR.
- Synthetic kits (kappa script, learning curve) are useful for tooling but are not evidence for the real pilot. Keep the label on every figure.
