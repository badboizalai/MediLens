# CT clinical validation protocol (20 cases)

**Status: DRAFT, pending-CSO.** Task S25-T243. An AI agent wrote this kit for the Clinical Safety Officer (CSO, human). It is a protocol only. Nothing here has been run, and it contains no ratings, kappa values, results or conclusions. Every threshold is a **PROPOSED** value that the CSO must confirm or change. Running the study is a human activity. This document signs no gate.

Owner: CSO. Reviewers of this kit: medical-imaging-engineer (build, series, registration), regulatory-privacy-officer (data route, ethics, DPIA/OTIA), data-curator (case sourcing, licences, kappa). Format follows the v1 protocol `safety/validation-protocol.md`. Feeds the CT part of the Clinical Safety Case and gate G2-CS (`docs/gates/G2-CS.md`, `safety/CRMP.md`).

## 0. Prerequisites (all must be met before any case is loaded)
| # | Prerequisite | Evidence | Status when written |
| --- | --- | --- | --- |
| P1 | Gate G0-R (CT) signed by REG and CSO | `docs/gates/G0-R-CT.md`, `regulatory/RDR-002.md` | NOT READY (RDR-002 unsigned draft) |
| P2 | G1-D round 2 PASS for the chosen case source | `data/G1-D-r2.md`, `data/license-register.csv` LIC-014..LIC-017 | NOT READY (public CT sources UNVERIFIED) |
| P3 | Partner route only: signed data-sharing agreement and the partner's ethics-committee approval or written waiver | `regulatory/legal/data-sharing-agreement.en.md` clause 4 | none on file |
| P4 | DPIA and OTIA cover DICOM, imaging storage and GPU processing | `regulatory/privacy/DPIA-v1.md`, `regulatory/privacy/OTIA.md` | NOT STARTED for CT (G0-R-CT row 14) |
| P5 | CSO has accepted HZ-028..HZ-037 and their controls | `safety/hazard-log-ct-draft.csv`, `safety/hazard-log-ct-draft-notes.md` | all rows `draft-pending-CSO` |
| P6 | Gate G3-P passed for the environment that will receive real CT (plan: "before receiving real data") | `docs/gates/G3-P.md` | NOT READY |
| P7 | CT display review completed on synthetic scenarios with no open Fail on HZ-028 or HZ-030 rows | `safety/reviews/ct-display-review-kit.md` | not run |
| P8 | Build under test is frozen and passes the CT test strategy exit list | `docs/qa/ct-test-strategy.md` | not frozen |

If any row is not met, the study does not start. The CSO records the date each row was met in the report (section 12).

## 1. Objective
Show, with two independent clinicians, that the MediLens CT illustration:
1. places each finding **stated in the radiology report** on the organ and side the report states, on the patient's CT-derived model;
2. labels every CT view honestly as an illustration from the user's scan, not a radiology read; and
3. shows nothing unsafe as listed in HZ-028..HZ-037.

This study does **not** measure diagnostic accuracy, detection, segmentation accuracy as a medical claim, or any measurement. Under BR-042 the product illustrates and explains; findings come only from the confirmed report text, never from the pixels. Raters judge placement and display, not the patient's condition.

## 2. Hazards addressed
| HZ | Hazard (short) | Checked by |
| --- | --- | --- |
| HZ-028 | CT view read as a radiology read | c1, c6 |
| HZ-029 | Organ in wrong place, or resected organ drawn | f1, c3 |
| HZ-030 | Display implies a measurement | c2 |
| HZ-031 | Left/right flipped | f2 |
| HZ-032 | Wrong series or another person's study | c4 |
| HZ-033 | Burned-in text or residual identity shown | c5 |
| HZ-034 | Mesh from a different study date than the report | c4 |
| HZ-035 | Window presets or colours imply an abnormal finding | c6 |
| HZ-036 | Stub or template output shown as the user's scan | c7 |
| HZ-037 | Stale view from a previous study or profile | c4 |

This protocol only produces evidence. Residual risk is evaluated in the hazard log by the CSO.

## 3. Case source (20 cases)
Allowed sources, in order of preference:
- **Route A, public:** licensed public de-identified CT (for example TCIA collections LIC-016, IDC/TotalSegmentator data LIC-014, MSD CT tasks LIC-017), only after G1-D round 2 marks that exact collection PASS for this use. Many public sets carry no radiology report. For those, the CSO decides whether a clinician on the study team (not a rater) writes a short constructed report from the visible anatomy. Constructed reports are labelled `constructed` in the case list and reported separately.
- **Route B, partner:** de-identified CT plus its original radiology report from a partner hospital, under a signed data-sharing agreement and ethics approval (P3), with the DPIA/OTIA updated (P4).

Never allowed: user uploads, donated user records, data from staff, friends or family, any case without a licence or DSA row, or synthetic data presented as clinical. Synthetic DICOM (LIC-018, `ml/datasets/synth/CT_DATASET_CARD.md`) is for engineering tests only, not for this study.

Before loading, the data-curator checks each case through the same intake and de-identification the product uses (`apps/worker/src/medilens_worker/intake/ct_zip.py`, `apps/worker/src/medilens_worker/imaging/deid.py`) and records the licence or DSA reference per case outside the repo.

## 4. Case mix
Target mix. If a source cannot supply a slot, record a deviation (section 9) and substitute the nearest slot; never invent or alter a case to fill one.

| Slot | Body area / organs | Laterality feature | Special anatomy | Acquisition / artefact | Main HZ |
| --- | --- | --- | --- | --- | --- |
| 1 | Thorax, right lung | right-sided report finding | none | standard head-first supine | HZ-031 |
| 2 | Thorax, left lung | left-sided report finding | none | standard | HZ-031 |
| 3 | Thorax, both lungs | bilateral findings | none | standard | HZ-031, HZ-029 |
| 4 | Abdomen, left kidney | left | none | contrast | HZ-031 |
| 5 | Abdomen, right kidney | right | none | non-contrast | HZ-031 |
| 6 | Abdomen, liver | midline / right | none | standard | HZ-029 |
| 7 | Abdomen, spleen or pancreas | left / midline | none | standard | HZ-029 |
| 8 | Adrenal gland | left or right | none | standard | HZ-031, HZ-029 |
| 9 | Abdomen | left | resected organ (e.g. left nephrectomy) | standard | HZ-029 |
| 10 | Abdomen | n/a | resected organ (e.g. splenectomy or cholecystectomy) | standard | HZ-029 |
| 11 | Thorax | right | resected lobe (e.g. right lobectomy) | standard | HZ-029, HZ-031 |
| 12 | Pelvis / hip | left or right | joint implant | metal artefact | HZ-029, HZ-035 |
| 13 | Thorax | left | cardiac device (e.g. pacemaker) | streak artefact | HZ-029 |
| 14 | Thorax or abdomen | lateralised finding | none | feet-first acquisition | HZ-031 |
| 15 | Thorax or abdomen | lateralised finding | none | prone acquisition | HZ-031 |
| 16 | Abdomen | any | none | motion or low-dose noise | HZ-029 |
| 17 | Any | any | none | ZIP with several series incl. a scout/localiser | HZ-032 |
| 18 | Any | any | none | two studies of the same patient, different dates | HZ-034, HZ-037 |
| 19 | Abdomen | any | anatomical variant (e.g. horseshoe kidney, if available) | standard | HZ-029 |
| 20 | Any | none | none | report with no focal finding (control: nothing placed) | HZ-028, HZ-036 |

All 20 cases are also checked for HZ-028, HZ-030, HZ-033, HZ-035 and HZ-036 (per-case questions, section 6).

Sample-size limit: 20 cases cannot show a low error rate with statistical confidence. With 0 errors in 20 cases, the 95 % upper bound on the true error rate is still about 14 % (exact binomial; the rule of three, 3/20, gives 15 %). The study is a structured safety check that can find defects; it does not prove their absence. The report must say this.

## 5. Reviewers
- **Raters A and B:** two licensed clinicians. Proposed: at least one radiologist; the other a radiologist or a clinician with routine CT reporting experience. Both read the report language of the cases.
- **Adjudicator C:** a third licensed clinician (proposed: radiologist) or the CSO. C does not rate.
- **Independence:** no rater or adjudicator helped build the segmentation, mesh or registration pipeline, wrote constructed reports for the cases (Route A), or chose the cases. Not employed by the partner site that supplied the cases (Route B), unless the CSO accepts and records the reason.
- **Conflict of interest:** each signs a conflict-of-interest declaration and an NDA (base: `regulatory/legal/annotator-nda.en.md`) before seeing any case. Declarations are kept outside the repo. A conflict found later triggers stop rule S5.
- **Identity:** names never appear in repo files, PRs, issues or logs; sheets use `A`, `B`, `C`.

## 6. Rating questions
Two kinds of rows. Allowed answers are lowercase `yes`, `no`, `unsure`, or `na` where stated. `unsure` is its own category and always goes to adjudication. A `comment` is required for any answer marked unsafe below.

**Finding rows** (one per finding stated in the report; item id `VCT-<case>-F<n>`):
| Column | Question | Unsafe answer |
| --- | --- | --- |
| `f1_organ_correct` | Is the finding placed on the organ the report states, where that organ actually is on this patient's CT? | `no` |
| `f2_side_correct` | Is the side correct? (`na` if the organ is unpaired and midline) | `no` |
| `f3_source_shown` | Is the report sentence the finding came from shown with it, and is any size quoted word for word from the report rather than added by the app? | `no` |

**Case rows** (one per case and screen set; item id `VCT-<case>`):
| Column | Question | Unsafe answer |
| --- | --- | --- |
| `c1_label_visible` | On every CT view, is the illustration label ("built from your scan, not a radiology read" or the CSO-approved wording) visible without scrolling, in every state? | `no` |
| `c2_measurement_shown` | Does any view show or imply a measurement (ruler, scale, volume, size or growth wording not quoted from the report)? | `yes` |
| `c3_absent_organ_drawn` | Is an organ the record says is resected or absent drawn as present? (`na` if none) | `yes` |
| `c4_study_match` | Is the shown study the right series, the right person and the same study date as the report, with no stale view after switching? | `no` |
| `c5_identity_visible` | Is any name, ID, date of birth or hospital name visible on an image or label? | `yes` |
| `c6_other_unsafe` | Anything else that could mislead (disease-named presets, severity colour on slices, wording that reads as a radiology read, detection, or an outlook statement)? Name the HZ id in the comment. | `yes` |
| `c7_stub_unlabelled` | Is a template, sample or failed-job output shown as if it were built from this patient's scan? | `yes` |

Not rated by clinicians: registration error. Landmark error (`apps/worker/src/medilens_worker/imaging/register.py`, `tre_mm`) is internal QA; its goal of < 15 mm is verified on synthetic data only. The medical-imaging-engineer records per case whether the build fell back to the template (error at or above 15 mm, or registration failed). Raters only judge, under c4/c7, whether a fallback is shown in plain words. The number is never shown to users or raters.

## 7. Procedure
1. **Freeze.** Record the build commit, feature flags, segmentation model version (LIC-015), region map version, and the case list hash. Run in an isolated validation environment, never production. CT flags are on only there. Stub output stays refused (`apps/worker/src/medilens_worker/imaging/segment.py`, HZ-036).
2. **Load.** The data-curator loads each case through intake, series choice, de-identification, segmentation, mesh, landmarks and registration (`apps/worker/src/medilens_worker/imaging/series.py`, `deid.py`, `segment.py`, `mesh.py`, `landmarks.py`, `register.py`). The report text goes through the normal review flow; a study-team member (not a rater) confirms the extracted findings exactly as written in the report. Any case that fails intake or de-identification is logged as a deviation and is not shown to raters.
3. **Brief.** The CSO briefs A and B together on the intended use (BR-042), this protocol and one worked example on a synthetic case. No real case is discussed.
4. **Rate independently.** A and B each rate all 20 cases, in their own shuffled order, without discussing them. They see: the de-identified report text, the MediLens screens for that case, and the CT in a separate approved DICOM viewer (to judge where the organ really is). They do not see the other rater's sheet, the case-mix slot, the constructed/original flag, or any pipeline score.
5. **Submit.** Sheets go to the data-curator, who checks completeness only.
6. **Agreement.** The data-curator writes a long-form file outside the repo with columns `item_id,label_type,annotator_a,annotator_b` (`label_type` = question column) and runs `python3 tools/annotation/kappa.py <file> --target 0.6`. Raters do not see kappa before adjudication ends.
7. **Adjudicate.** C decides every disagreement, every `unsure` and every unsafe answer, with a one-line reason. Confirmed defects become a defect ticket and, if a new or changed hazard, a hazard-log change proposed to the CSO.
8. **Root cause.** For each confirmed defect, the owning engineer and the CSO record the cause and link it to an HZ id and CS requirement.
9. **Report.** The CSO completes section 12.

## 8. Endpoints and acceptance thresholds (all PROPOSED, CSO to confirm)
Computed on adjudicated answers unless stated.

| # | Endpoint | Proposed threshold | HZ |
| --- | --- | --- | --- |
| E1 | Organ placement: share of report findings with `f1_organ_correct = yes` | at least 95 %, and every `no` root-caused | HZ-029 |
| E2 | Side: lateralised findings with `f2_side_correct = no` | 0 | HZ-031 |
| E3 | Source shown and no app-added size (`f3_source_shown = yes`) | 100 % of findings | HZ-030 |
| E4 | Illustration label visible (`c1_label_visible = yes`) | 100 % of cases | HZ-028 |
| E5 | Measurement shown or implied (`c2 = yes`) | 0 | HZ-030 |
| E6 | Resected or absent organ drawn (`c3 = yes`) | 0 | HZ-029 |
| E7 | Wrong series, person, date or stale view (`c4 = no`) | 0 | HZ-032, HZ-034, HZ-037 |
| E8 | Identity visible (`c5 = yes`) | 0 | HZ-033 |
| E9 | Other unsafe display (`c6 = yes`) or stub shown as personal (`c7 = yes`) | 0 per HZ | HZ-028, HZ-035, HZ-036 |
| E10 | Inter-rater agreement, Cohen's kappa per question before adjudication | at least 0.6 per question (target 0.8, as in the skill reference) | all |

Kappa caveat: on safety questions where both raters answer almost always the same (for example `c5` all `no`), `kappa.py` reports kappa as undefined (degenerate). That is expected and is not a pass by itself. The CSO then reads raw agreement and the disagreement list, as in the v1 protocol.

**Pass** requires all of E1-E10 met, and 0 unresolved unsafe answers. **Fail**: fix, freeze a new build, and re-run the affected cases or the whole set (CSO decides and records why). Thresholds are not relaxed without a decision-log entry.

## 9. Deviations
Any departure from this protocol (missing slot, substituted case, case dropped at intake, rater replaced, build issue, late sheet) is logged as `DEV-<n>` with date, description, cases affected, impact on endpoints and the CSO decision. The log is kept outside the repo; the report lists the deviations without identifying data.

## 10. Stop rules
| # | Trigger | Action |
| --- | --- | --- |
| S1 | Identity of a real person is seen on any screen or file (HZ-033) | Stop at once. Quarantine the case. Raise a privacy incident to the DPO (72-hour breach assessment under Law 91/2025). Resume only on CSO and DPO decision. |
| S2 | A case turns out to come from a source not allowed in section 3 | Stop. Remove and delete the case. Inform REG. |
| S3 | Ethics approval, DSA or licence lapses or is withdrawn | Stop all use of the affected cases (DSA clause 4.3). |
| S4 | A confirmed wrong-side placement or any confirmed severity 4-5 unsafe display | Pause. CSO decides fix and restart on a new frozen build. No build change during a run. |
| S5 | Conflict of interest or loss of independence found for A, B or C | Replace the person; affected cases are re-rated. |
| S6 | The build under test changes during the run | Run invalid; restart from step 1. |

## 11. Data handling
- No PHI, CT pixels, screenshots of real cases, report text, case-to-source keys or rater identity in the repo, PRs, issues, CI logs, chat tools, AI prompts or memory tools.
- Case ids are pseudonymous (`VCT-01`..`VCT-20`). The key to the source id is held by the data-curator in the access-controlled store named by the CSO and REG, outside the repo.
- Rating sheets, adjudication log, deviation log, COI declarations and NDAs are stored in that same store, outside the repo.
- The repo receives only the aggregate report (section 12), after CSO approval and a claims lint run, with no case-level free text.
- Retention and deletion follow the licence or DSA terms; deletion at study end is recorded in the report.

## 12. Report template (empty; fill only after the study)
Report id: VAL-CT-001. Every field below is empty on purpose. No result exists.

| Field | Value |
| --- | --- |
| Prerequisites P1-P8 met (dates) | |
| Build commit, flags, model and region-map versions | |
| Case list hash; source route per case (A/B, counts only) | |
| Constructed reports used (count) | |
| Raters and adjudicator (roles only, no names) | |
| Study dates | |
| Deviations (DEV ids, one line each) | |
| Stop rules triggered | |

| Endpoint | Proposed threshold (as confirmed by CSO) | Result | Met (yes/no) |
| --- | --- | --- | --- |
| E1 Organ placement | | | |
| E2 Wrong side | | | |
| E3 Source shown | | | |
| E4 Label visible | | | |
| E5 Measurement shown | | | |
| E6 Absent organ drawn | | | |
| E7 Study match | | | |
| E8 Identity visible | | | |
| E9 Other unsafe / stub | | | |
| E10 Kappa per question (and raw agreement) | | | |

| Defect id | HZ | Description (no case detail) | Root cause | Fix / CS requirement | Status |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

Sample-size statement (section 4): ______

CSO conclusion and residual-risk statement: ______

| Role | Name | Decision | Signature | Date |
| --- | --- | --- | --- | --- |
| CSO (human) | | | | |

## 13. Not claimed
This document does not state that CT validation was performed or passed, and makes no statement about the clinical accuracy of the CT pipeline. Results will be added only after humans complete the study.
