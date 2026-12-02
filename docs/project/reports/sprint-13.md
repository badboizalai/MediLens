# Sprint 13 Report

Sprint dates: plan D121-D130 (2027-04-14 to 2027-04-27, two-week cadence after sprint 12; confirm against `MediLens_Sprint_Plan_52w.xlsx`) | PRs merged 2026-12-02 (Run 6, AI-run sprint) | Owner: PO/PM | Status: Draft (G2-CS review D130 not held)

## Goal
Clinical validation, summative usability and regulatory kits ready for human-run sessions: validation protocol, usability script, terms, privacy notice, consent drafts, DPIA v1, OTIA draft, claims review, incident response and DR drill. Met: partly. Seven of nine rows have a merged PR. The kits are drafts and every measured result is still human-only. The Clinical Safety Case draft (T127) and the G2-CS evidence pack (T130) were not delivered.

## Delivered items
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S13-T121 | Clinical validation protocol kit (2 clinicians x 100 synthetic, kappa) | #152 | merged; kappa not run (D122 human) |
| S13-T123 | Summative usability script kit (use-error scenarios) | #156 | merged; sessions not run (D123 human) |
| S13-T124 | Terms, privacy notice, purpose-based consent drafts, DPIA v1 | #159 | merged; legal review human; consent enforcement gap (see R29) |
| S13-T125 | OTIA dossier draft | #154 | merged; filing human |
| S13-T126 | Claims review of landing, store, prompts and emails | #155 | merged |
| CLAIMS-FIX | Copy fixes F1-F5 from the S13-T126 review | #160 | merged |
| S13-T128 | Incident Response Plan and tabletop script (public PHI bucket scenario) | #157 | merged; tabletop not run |
| S13-T129 | DR drill runbook and local restore rehearsal script | #166 | merged; local only, no AWS drill |

Note: Run 6 also merged S14 items #161 (S14-T132), #163 (S14-T131), #164 (S14-T134) and #165 (S14-T137). They are reported in sprint 14, not here.

## Not delivered / carried over
- S13-T127 Clinical Safety Case draft and hazard log update: no PR found. Run 6 state lists it as todo. Carry over. It is an opus task in the state file.
- S13-T130 G2-CS evidence pack: no PR. Depends on T127 and on human items, so it can only be "NOT READY" for now. Carry over.
- CONSENT-ENF (purpose consents and AI/overseas enforcement): in progress, no PR. Carried from S12. DPIA v1 names it as a gap.
- S14-T135 UAT script kit: PR #167 is open, not merged. Run 6 state says merged; this needs reconciling.

## Human-only open items
- D122 clinical validation run: two clinicians, 100 synthetic records per question, kappa computed by people. The CSO checklist must require n=100 per question (run 6 follow-up on #152). AI must not record any kappa.
- D123 summative usability sessions with participants. AI prepared the script only.
- D130 G2-CS sign-off. Human gate, AI prepares evidence only.
- CSO sign of hazard rows marked `draft-pending-CSO`, and CSO confirmation of the severity label "Noted in record / Da ghi trong ho so" (#160).
- Legal review of terms, privacy notice and consent texts (#159). DPO review of DPIA v1.
- OTIA filing decision and the 60-day overseas-transfer assessment. Filing is human, not AI.
- Staff tabletop for the incident response plan (#157). DR restore drill in AWS (#166), with deletion protection disabled first.

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.3.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R27 | Clinical validation and usability not run | 16 (red) | New | Human-run D122/D123 with the kits; no AI-reported results. Owner: clinical-safety-officer, ux-ui |
| R18 | No confirmed clinician to sign G2-CS | 16 (red) | Raised 12 to 16; the S04 trigger has passed with no advisor record | Name the clinician and the CSO before D122. Owner: clinical-safety-officer |
| R26 | AI quality metrics are synthetic-only | 16 (red) | New | Label every metric as synthetic with n; run golden-v2 when provider access exists. Owner: ai-ml |
| R29 | Processing without enforced purpose consent | 15 (red) | New | Merge CONSENT-ENF; block AI calls without consent. Owner: regulatory-privacy-officer, backend |
| R23 | Overseas processing without OTIA or consent | 10 | Note: OTIA draft #154 | OTIA filing decision human. Owner: regulatory-privacy-officer |
| R01 | Users read illustrations as diagnosis | 15 (red) | Note: claims review #155 and fixes #160 merged; claims_lint not run in this report | Human review of copy. Owner: qc, ux-ui |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 7 of 9 planned rows have a merged PR (T121, T123, T124, T125, T126, T128, T129); T127 and T130 have none | S12: 7 of 10 | n/a |
| Merged PRs in sprint | 8 (#152, #154, #155, #156, #157, #159, #160, #166) | S12: 8 | n/a |
| Review rounds per PR | n/m | n/a | n/a |
| Velocity (rolling 3) | n/a | n/a | n/a |
| Open S1/S2 bugs | n/m (no bug query run for this report) | S12: n/m | 0 |
| Cloud + LLM cost (USD) | n/a (no AWS run, no LLM run) | n/a | n/a |
| Cohen's kappa, clinicians | n/m (D122 is human-only; not run) | n/a | kappa >= 0.8 (R20 threshold) |
| Usability task success | n/m (D123 is human-only; not run) | n/a | per summative plan |

## Retro
Not held. AI-run sprint, no team retrospective.

Proposed carry-over actions for the next planning, for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Write the Clinical Safety Case draft (T127) and the G2-CS pack shell (T130), marked NOT READY | clinical-safety-officer, QC | S14 planning |
| Schedule the D122 clinician sessions and D123 usability sessions, with named people | PO/PM, clinical-safety-officer | before D122 |
| Reconcile PR #167 (S14-T135) and the run 6 state file | PO/PM | before next run |

## Learned
- Kits are not evidence. The reports count them as delivered drafts only, and every result line stays n/m until a human has run the session.
- Legal, filing and sign-off steps are separate from drafting. The drafts (#154, #159) need owners who can act on them.
