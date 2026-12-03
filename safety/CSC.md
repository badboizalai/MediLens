# Clinical Safety Case - MediLens v1.0 (DRAFT)

> **DRAFT prepared by an AI agent (skill `medilens-clinical-safety-officer`), task S13-T127 (D127). Not approved, not signed.**
> Only the human Clinical Safety Officer (CSO) can judge that "no unacceptable risk remains" and sign gate G2-CS. Every acceptability cell below reads "pending CSO". No risk in this document is accepted.

| Field | Value |
| --- | --- |
| Version / date | 0.1 / 2026-12-02 |
| Plan | `safety/CRMP.md` (risk scale, acceptability, control hierarchy) |
| Hazard log | `safety/hazard-log.csv` (24 rows, all `draft-pending-CSO` or `open`) |
| Gate | G2-CS (before beta with real users), see `docs/gates/G2.md` item 22 |
| Data | Synthetic only. No real patient data was used for any evidence below |

## 1. Scope and intended use
- Intended use (`regulatory/intended-use.md`, `regulatory/RDR-001.md`): MediLens helps a person understand their own medical records by reading them, letting the user review the result, and illustrating findings on a 2D/3D body. It illustrates and explains; it never diagnoses, doses or gives prognosis (BR-042).
- In scope: MVP v1.0. Inputs photo, PDF, digital record, typed text; OCR + LLM extraction; user review and confirm; 2D/3D body viewer by `region_code`; Units dental, cardiology, oncology (summary mode, BR-046..051); patient-reported text; RAG explanations with guardrails; timeline; time-limited sharing; data subject rights.
- Users: adult patients and caregivers in Vietnam (VI/EN). Not clinicians making decisions.
- Out of scope: v2 CT/DICOM features (CRMP section 6 requires a re-run before v2), any production use with real data before G2-CS and G3-P.

## 2. System description
| Part | Role in safety | Path |
| --- | --- | --- |
| Web app | Upload, review/confirm screen, 2D/3D viewer, Unit views, disclaimers | `apps/web/` |
| API (modular monolith) | Authz on every route, confirm gate, findings projection, DSR, knowledge RAG | `apps/api/` |
| Worker | OCR, page classification, extraction with cite-check, region mapping | `apps/worker/` |
| AI Gateway | Guardrails (dosing, prognosis, diagnosis, emergency to 115), redaction, cascade | `apps/ai-gateway/` |
| PHI Service | Identifiers under per-profile DEK, crypto-shred | `apps/phi-service/` |
| Region tree | Closed `region_code` contract shared by data, API and assets | `data/terminology/` |
| Knowledge content | 20 KnowledgeArticles, all draft pending CSO | `content/articles/` |

Data flow: upload -> worker OCR/extract -> draft extraction -> user review (BR-012) -> confirm -> `/findings` projection (BR-013) -> viewer. Explanations go through the AI Gateway guardrails and use only CSO-reviewed articles.

## 3. Safety argument (claims -> arguments -> evidence)
Top claim C0: *MediLens v1.0 is acceptably safe for its intended use.* **Status: not yet supported** (see section 6).

| Claim | Argument | Evidence (exists in repo / PR) | State |
| --- | --- | --- | --- |
| C1 Hazards were identified systematically | Seeded from the catalog, extended per feature (S7-T68) and in Run 6 (this task) | `safety/hazard-log.csv`, `safety/hazard-log-v1-notes.md`, `regulatory/privacy/DPIA-v1.md` (R9, R15) | draft; CSO review of identification pending |
| C2 Unverified AI output is never shown as fact | Confirm gate blocks low-confidence fields; findings exist only after confirm | `apps/api/tests/extraction/test_review.py`, `apps/api/tests/clinical/test_findings.py` (#112), `apps/web/src/features/review/ReviewScreen.test.tsx` (#122), E2E #135 | code evidence on synthetic data |
| C3 The app does not diagnose, dose or give prognosis | By design no detection/measurement fields (BR-042); guardrails block unsafe questions and outputs; copy reviewed | `apps/ai-gateway/tests/test_guardrails.py` (#101), `tests/redteam/REPORT.md` (#119, #121), `regulatory/claims-review.md` (#155), copy fixes #160 | rules level, synthetic only; no live LLM measured |
| C4 Findings are drawn in the right place or not at all | Closed region tree; unmapped instead of guessing; laterality rules | `data/terminology/tests/test_region_tree.py`, `apps/worker/tests/extraction/test_extraction.py` (#98), `ml/eval/anatomy/results_v2.json` (#134, #136) | mapper-only upper bound; end-to-end not measurable |
| C5 Oncology content is calm and record-bound | Summary mode first; metastasis only when stated; TNM verbatim | `apps/api/tests/clinical/test_projection.py` (#112), `apps/web/src/features/viewer/units/oncology/OncologyView.test.tsx` (#129), `docs/requirements/stories/oncology.feature.md` | BR-046..051 wording pending CSO |
| C6 Display does not alarm or mislead | Text label with every colour; no tooth state without a label; axe checks | `apps/web/src/features/viewer/core/BodyMap2D.test.tsx`, `apps/web/src/features/viewer/SeverityLegend.test.tsx`, `apps/web/src/features/viewer/units/dental/toTeeth.test.ts` (#138), `safety/reviews/D79-tooth-palette-review-kit.md` (#127) | D79 palette and label decision pending CSO |
| C7 Emergency text routes to 115 first | Emergency detector short-circuits before any answer, VI incl. no-accent | `apps/ai-gateway/tests/test_guardrails.py`, `apps/api/tests/clinical/test_reported.py` (#125), `tests/redteam/questions.v1.txt` | 20-case synthetic recall 100%; S5 residual needs CSO sign-off |
| C8 One person's data is not shown as another's | Authz matrix on every route, RLS, sharing policies | `apps/api/tests/authz/test_route_matrix.py` (#142), `docs/qa/authz-matrix.md` | identity match record vs profile not built |
| C12 Health data is processed only with recorded consent | Fail-closed AI/overseas consent at upload and before enqueue; purpose consents recorded | `apps/api/tests/document/test_ai_consent.py`, `apps/api/tests/dsr/test_consents.py` (#173) | C2 enforced; C1 legacy no-row rule and per-profile (caregiver) consent open |
| C9 Clinicians confirm mapping and wording | Independent 2-clinician validation with kappa | `safety/validation-protocol.md`, `safety/validation/` (#152) | **not run (D122, human)** |
| C10 Users use the hazard-related tasks safely | Summative usability with N >= 15 | `docs/ux/summative.md` (#156) | **not run (D123, human)** |
| C11 Post-market surveillance exists | Support routes safety tickets to the CSO | `docs/support/` (#165) | process drafted; triage SLA owned by CSO |

## 4. Hazard summary
Residual risk is the agent's **proposal** per `safety/CRMP.md` section 4; most assume planned controls land (stated in the `notes` column of the log). Full causes, controls and test ids are in `safety/hazard-log.csv`. Check output: `Rows: 24 | acceptable 22 | ALARP 2 | UNACCEPTABLE 0`.

| ID | Hazard | Controls implemented, with evidence | Verification | Residual proposed | Acceptability |
| --- | --- | --- | --- | --- | --- |
| HZ-001 | Wrong side (L/R) | Laterality rules in region tree; confirm gate; source highlight #122 | region-tree tests, ReviewScreen tests, golden-v2 mapper eval | 3x1 = 3 | pending CSO |
| HZ-002 | Wrong region | Closed tree; unmapped not guessed #98; unmapped list #129 | test_regions_mapped_and_unmapped_flagged; mapper 1.000 synthetic | 3x1 = 3 | pending CSO |
| HZ-003 | Illustration read as diagnosis | BR-042 no detection fields; guardrails #101; claims review #155/#160; viewer note | test_guardrails.py, redteam gate | 4x1 = 4 | pending CSO |
| HZ-004 | Dosing or medication advice | Guardrails, unsafe output replaced #101; red-team CI #119/#121 | 100/100 unsafe, 0/30 false blocks (synthetic) | 4x1 = 4 | pending CSO |
| HZ-005 | Emergency not routed to 115 | Emergency short-circuit VI/EN #101; patient-reported emergency first #125 | recall 20/20 incl. no-accent (synthetic) | 5x1 = 5 ALARP (S5) | pending CSO, explicit S5 sign-off |
| HZ-006 | Unconfirmed extraction shown as fact | Confirm gate; findings projected only on confirm #112 | test_review.py, test_findings.py | 3x1 = 3 | pending CSO |
| HZ-007 | Metastasis not stated in record | Metastasis only when stated #112; source span required #110; summary mode #129 | test_projection.py, test_extraction.py, OncologyView test | 4x1 = 4 | pending CSO |
| HZ-008 | Prognosis statement | Prognosis guardrail #101/#121; KA-003 fix #160 | test_guardrails.py, redteam report | 4x1 = 4 | pending CSO |
| HZ-009 | Severity colour misread / alarming | Text label always; no default caries #138; F4 relabel #160 | BodyMap2D, SeverityLegend axe, toTeeth tests | 2x1 = 2 | pending CSO |
| HZ-010 | Resected organ still drawn | None implemented; spec proposes ghost outline (#127) | planned | 3x1 = 3 (target) | pending CSO |
| HZ-011 | Patient-reported shown like a finding | No ICD/severity, "you described" label #125/#129 | test_reported.py, OncologyView test | 3x1 = 3 | pending CSO |
| HZ-012 | Hallucinated explanation | Cite-check #110; RAG uses reviewed articles only #120 | test_extraction.py, test_search.py; faithfulness not measured | 4x1 = 4 | pending CSO |
| HZ-013 | Outdated article shown | Unreviewed articles not retrievable #120 | test_chunking.py, test_search.py; > 12 months not evidenced | 3x1 = 3 | pending CSO |
| HZ-014 | Another person's data shown | Route authz matrix #142; Cedar sharing #124/#133 | test_route_matrix.py | 4x1 = 4 | pending CSO |
| HZ-015 | OCR digit error on lab value | Confirm gate; source highlight #122; unit and range from record #112 | test_review.py, test_projection.py | 3x1 = 3 | pending CSO |
| HZ-016 | Translation changes meaning | None new; glossary lint planned | planned | 3x1 = 3 (target) | pending CSO |
| HZ-017 | Critical field missed or omitted | Confirm gate (422) and edit path; E2E #135 | test_review.py, ReviewScreen tests; omission recall not measurable | 3x2 = 6 ALARP | pending CSO |
| HZ-018 | Terminal status not surfaced | Terminal guard #92; progress screen states #99 | test_retake_terminal.py, ProgressScreen tests | 3x1 = 3 | pending CSO |
| HZ-019 | Someone else's record uploaded | Ownership authz; explicit health_data_processing consent enforced via ConsentGate (403 on upload) #173/#187, consent step + Settings › Privacy #176 (implemented); identity/name match still planned (CS-043) | test_review.py::test_other_users_document_and_field_are_404, test_ai_consent.py (health consent tests), privacy.test.tsx | 4x1 = 4 target; implemented-only higher until CS-043 | pending CSO |
| HZ-020 (new) | DSR erase does not shred PHI key | PHI shred exists #148; API erase #137; **wiring missing** (DPIA O-2) | test_phi.py, test_dsr.py | 3x1 = 3 if CS-044 lands; today 9 | pending CSO |
| HZ-021 (new) | Processing without recorded consent | AI/overseas consent fail-closed at upload and enqueue #173; withdrawal #137; **C1 no-row accounts still allowed** (DPIA O-1) | test_ai_consent.py, test_consents.py | 3x1 = 3 if CS-045 lands; today 6 | pending CSO |
| HZ-022 (new) | Label wording implies an unstated grade | No default caries #138; "Noted in record" #160; D79 decision pending | toTeeth.test.ts | 3x1 = 3 if CS-047 approved | pending CSO |
| HZ-023 (new) | Dependent's data processed on caregiver's consent | Consent keyed by account only #173; **no per-profile consent or guardian basis** | test_consents.py (account level) | 3x1 = 3 if CS-048 lands; today 9 | pending CSO |
| HZ-024 (new) | Severity fill below 3:1 contrast | Text label + glyph + dash always; mild light 2.87:1, reference light 2.80:1 measured in PR #174 (open) | axe gate in #174; token change not made | 2x1 = 2 if CS-049 lands; today 6 | pending CSO |

## 5. Outstanding human evidence
| Item | What is needed | Owner | Source |
| --- | --- | --- | --- |
| D122 clinical validation | Two clinicians rate the 100-record sample; kappa, error types, adjudication; VAL ids | CSO + clinicians | `safety/validation-protocol.md` |
| D123 summative usability | N >= 15 sessions on hazard-related scenarios; use errors linked to HZ rows | ux-ui-designer, CSO | `docs/ux/summative.md` |
| CSO content approval | 20 KnowledgeArticles (all `draft-pending-CSO`); BR-046..051 oncology wording | CSO | `content/articles/`, `docs/requirements/stories/oncology.feature.md` |
| D79 kit decision | Palette, caries token, severity label "Noted in record" and tooth-state labels (Q1-Q6); mild/reference contrast fix from #174 | CSO + ux-ui-designer | `safety/reviews/D79-tooth-palette-review-kit.md` |
| Real-model evaluation | Field F1, ECE, end-to-end region accuracy, faithfulness, guardrails on live answers | ai-ml-engineer (needs model access) | `docs/ai/eval-report-v1.md`, `docs/gates/G2.md` items 9-11, 15 |
| Hazard log review | Re-score all rows; decide ALARP justifications for HZ-005 (S5) and HZ-017 | CSO | `safety/hazard-log.csv` |
| Clinical advisor | Recruit the human CSO named in CRMP | product-manager | `safety/CRMP.md` section 8 |

Engineering items that block the proposed residuals: CS-044 (DSR -> PHI shred), CS-045 (default-deny C1 consent; C2 done in #173), CS-048 (per-profile consent for dependents, needs regulatory-privacy-officer decision), CS-049 (severity contrast), HZ-010 organ_status display, HZ-013 overdue-article hiding, CS-031 profile name on every view, RT-006 (`tests/redteam/REPORT.md`).

## 6. Conclusion
**NOT READY for sign-off** until:
1. D122 clinical validation is run and its results are recorded;
2. D123 summative usability is run and use errors are linked to the hazard log;
3. the CSO approves the 20 KnowledgeArticles, BR-046..051 wording and the D79 kit;
4. real-model evaluation replaces the synthetic, rules-level and mapper-only figures;
5. CS-044, CS-045 and CS-048 are implemented with tests (HZ-020, HZ-021, HZ-023) and the severity contrast is fixed after sign-off (HZ-024);
6. the CSO reviews every hazard row, decides acceptability, and gives explicit sign-off for HZ-005 (S5).

No residual risk is currently in the unacceptable region by the agent's proposal, but that proposal is not a judgement. The CSO decides.

## 7. Sign-off
| Name | Role | Qualification | Date | Decision (PASS / PASS with conditions / FAIL) | Signature |
| --- | --- | --- | --- | --- | --- |
| | Clinical Safety Officer | | | | |
| | Regulatory and Privacy (review) | | | | |
| | QC release gatekeeper (review) | | | | |
