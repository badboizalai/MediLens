# Gate G2-CS - Clinical safety: evidence pack

> Draft prepared by AI (owner skill: medilens-qc-release-gatekeeper; with medilens-clinical-safety-officer). **AI does not sign gates.** Version 0.1, 2026-12-02. Task S13-T130 (D130). This pack is an **evidence summary for the CSO**, not a GO.

**Criterion (plan, G2-CS, before beta):** "No 'unacceptable' risk left in the hazard log; Clinical Safety Case signed" (`docs/plan/project-plan.en.md`). CRMP section 6 adds, before G2-CS: clinical validation with clinicians, `hazard_risk_check.py` output, residual evaluation (`safety/CRMP.md`). **Approver:** the human Clinical Safety Officer (CSO). The CSO role is still `<TBD clinical advisor>` (`safety/CRMP.md` section 8).

## Recommendation: NOT READY
Evidence is mostly synthetic, rules-level or mapper-only. No clinician has validated anything, no usability session has run, and the CSO has not reviewed any hazard row. Blocking list:
1. D122 clinical validation not run (kappa).
2. D123 summative usability not run.
3. CSO review of the hazard log and the Clinical Safety Case (CSC) not done; the CSC is an unmerged draft (PR #177).
4. CSO approval pending for 20 KnowledgeArticles, oncology BR-046..051 wording, the D79 kit, severity labels and palette contrast (HZ-022, HZ-024).
5. Caregiver consent decision (HZ-023) and engineering controls CS-044, CS-045, CS-048, CS-049 not landed (DSR shredding is PR #179, open).
6. Explicit CSO sign-off of the S5 residual (HZ-005) and ALARP rationale (HZ-017).
7. Real-model evaluation absent (no LLM run; see `docs/gates/G2.md` items 9-11, 15).

Status vocabulary: `met`, `partial`, `human-only` (only a person can decide), `not met`. Evidence in an open PR is at best `partial` (`docs/gates/README.md`). Merged PRs: `https://github.com/badboizalai/MediLens/pull/<n>`.

## 1. Checklist
| # | Criterion | Evidence | Status | Owner |
| --- | --- | --- | --- | --- |
| 1 | Clinical Risk Management Plan exists (roles, scales, acceptability) | `safety/CRMP.md`; approval table unsigned, clinician review of scoring open | partial | CSO |
| 2 | Hazard log complete and scored | `safety/hazard-log.csv` (19 rows on main; HZ-020..024 and `safety/hazard-log-v1-notes.md` update only in PR #177, open) | partial | CSO |
| 3 | `hazard_risk_check.py` run, 0 unacceptable residual | `.claude/skills/medilens-clinical-safety-officer/scripts/hazard_risk_check.py`; residuals are the AI's proposal (CRMP s4), 2 ALARP (HZ-005 S5, HZ-017); CSC reports 24 rows, 22 acceptable, 2 ALARP (PR #177) | partial | CSO |
| 4 | CSO reviewed every hazard row and judged acceptability | all rows `draft-pending-CSO` or `open` | human-only | CSO |
| 5 | Clinical Safety Case signed by the CSO | CSC draft (`safety/CSC.md`, PR #177, open); sign-off table empty | human-only | CSO |
| 6 | Clinical validation with 2 clinicians, kappa (D122) | `safety/validation-protocol.md`, `safety/validation/kappa_report.py`, `safety/validation/rating-sheet-template.csv` (#152): kit only, not run | human-only | CSO + clinicians |
| 7 | Summative usability N >= 15 on hazard tasks (D123) | `docs/ux/summative.md`, `docs/ux/usability-test-script.md` (#156): kit only, not run | human-only | UX + CSO |
| 8 | CSO approval of 20 KnowledgeArticles | `content/articles/` (#111), all `draft-pending-CSO` | human-only | CSO |
| 9 | CSO approval of oncology BR-046..051 wording | `docs/requirements/stories/oncology.feature.md` (#107), UI in #129; wording pending | human-only | CSO |
| 10 | D79 tooth/palette kit decision (Q1-Q6) | `safety/reviews/D79-tooth-palette-review-kit.md` (#127) | human-only | CSO + UX |
| 11 | Severity labels (HZ-022 "Noted in record") decided | #160 applied copy; D79 decision pending | human-only | CSO |
| 12 | Palette contrast >= 3:1 (HZ-024) | `docs/qa/a11y-report.md` (#174): mild light 2.87:1, reference light 2.80:1 measured, token fix not made; text label, glyph and dash always shown | human-only (decision) + not met (token) | CSO + frontend |
| 13 | Caregiver / dependent consent decision (HZ-023) | consent is per account only (#173, #176); no per-profile basis; needs regulatory decision (CS-048) | human-only | DPO + CSO |
| 14 | Claims review of patient-facing copy; fixes applied | `regulatory/claims-review.md` (#155), fixes F1-F5 (#160); `make governance` claims lint | met (CSO wording still pending) | Regulatory |
| 15 | No diagnosis/dose/prognosis; emergency to 115 | `tests/redteam/REPORT.md` (100/100 unsafe, 0/30 false blocks, rules level), `apps/ai-gateway/tests/test_guardrails.py` (#101, #119, #121) | partial (synthetic, no live LLM) | AI-ML |
| 16 | Unconfirmed data never shown as fact | `apps/api/tests/extraction/test_review.py`, `apps/api/tests/clinical/test_findings.py` (#112), `apps/web/src/features/review/ReviewScreen.test.tsx` (#122) | met (code, synthetic) | Backend |
| 17 | Region accuracy / omission measured end to end | `ml/eval/anatomy/results_v2.json` mapper only 1.000 (#136); `docs/ai/eval-report-v1.md`; omission recall not measurable | partial | AI-ML |
| 18 | Fairness / eval reports available | `docs/ai/fairness-report.md`, `docs/ai/eval-report-v1.md` (synthetic only, no model run) | partial | AI-ML |
| 19 | Consent enforced before AI processing | `apps/api/tests/document/test_ai_consent.py`, `apps/api/tests/dsr/test_consents.py` (#173), UI #176; legacy no-row accounts still allowed (CS-045, HZ-021) | partial | Backend |
| 20 | DSR erase shreds the PHI key (HZ-020, CS-044) | PHI shred #148, API erase #137; wiring in PR #179 (open) | partial | Backend |
| 21 | Authorization matrix, no cross-profile exposure (HZ-014) | `docs/qa/authz-matrix.md`, `apps/api/tests/authz/test_route_matrix.py` (#142, #175) | met | QA |
| 22 | Accessibility audit | `docs/qa/a11y-report.md` (#174), axe gate | partial (contrast item 12) | Frontend |
| 23 | Post-market safety-report routing to CSO | `docs/support/` (#165); triage SLA owned by CSO | partial | Support + CSO |
| 24 | Real-model evaluation (F1, ECE, faithfulness, live guardrails) | none; Bedrock access needed | not met | AI-ML |
| 25 | Clinical advisor recruited | CRMP shows `<TBD clinical advisor>` | human-only | PM |
| 26 | Regulatory/privacy review of CSC; QC review | CSC sign-off table (PR #177), both rows empty | human-only | REG, QC |

Counts (26 rows): met 3 (14, 16, 21), partial 10 (1, 2, 3, 15, 17, 18, 19, 20, 22, 23), human-only 12 (4-13, 25, 26; row 12 also has an open token fix), not met 1 (24). `safety/CSC.md` exists only on PR #177 (not on main); every other cited path exists on main.

## 2. Human-only items for the CSO
| Item | What is needed | Source |
| --- | --- | --- |
| D122 | Run clinician rating of the 100-record sample; kappa, error types, adjudication | `safety/validation-protocol.md` |
| D123 | N >= 15 sessions; link use errors to HZ rows | `docs/ux/summative.md` |
| Hazard log + CSC | Review every row, decide acceptability, sign or reject the CSC | `safety/hazard-log.csv`, PR #177 |
| KnowledgeArticles | Approve or reject 20 articles and disclaimers | `content/articles/` |
| Oncology | Approve BR-046..051 wording | `docs/requirements/stories/oncology.feature.md` |
| D79 kit | Palette, caries token, severity label, tooth-state labels | `safety/reviews/D79-tooth-palette-review-kit.md` |
| HZ-022 / HZ-024 | Label wording and severity palette contrast decision | `docs/qa/a11y-report.md` |
| HZ-023 | Caregiver consent basis (with DPO) | `regulatory/privacy/DPIA-v1.md` |
| HZ-005 / HZ-017 | Explicit S5 sign-off; ALARP justification | `safety/hazard-log.csv` |

## 3. Sign-off (human only; leave empty until a person signs via a merged PR)
| Role | Name | Decision (GO / NO-GO / GO with conditions) | Conditions (owner, date) | Date | Signature |
| --- | --- | --- | --- | --- | --- |
| CSO | | | | | |
| REG (review) | | | | | |
| QC (review) | | | | | |

## 4. Version history
| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-02 | First G2-CS evidence pack (S13-T130) |
