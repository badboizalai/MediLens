# Units: Respiratory and Kidney-Urology (planning, S19-T181)

Status: DRAFT for review. Config-only per playbook PB-02 and NFR-12: no core code changed. Synthetic data only. MediLens illustrates and explains what a record states; it never diagnoses, doses or gives prognosis (BR-042). <!-- claims-ok -->

## 1. What was added

| Artifact | Path |
| --- | --- |
| Unit configs | `packages/anatomy-assets/units/respiratory.yaml`, `kidney_urology.yaml` |
| Extraction schemas | `ml/schemas/respiratory.v1.json`, `kidney_urology.v1.json` (same shape as `cardiology.v1`: `encounter`, `diagnoses[]`, `observations[]`, `procedures[]`; `$ref` to `common.v1.json`) | <!-- claims-ok -->
| Validation | `tests/assets/test_unit_configs.py` now enumerates both Units (schema, region in tree, extraction schema file exists) |
| Shared schema edit | `unit-config.schema.json`: `unit_code` enum extended with the two codes; `extraction_schema` pattern now allows `_` (needed by `kidney_urology`) |

Extraction schemas start identical to cardiology on purpose (ponytail: no Unit-specific fields until a golden set shows a need). Every value keeps its required `source` quote and page; `region.region_code` is `null` when unmapped.

## 2. Region coverage (checked against `data/terminology/region-tree.v1.yaml`)

| Unit | Used (exist) | Gap (missing, not invented) |
| --- | --- | --- |
| Respiratory | `lung_r`, `lung_l` | system root (e.g. `sys_respiratory`), lung lobes (3 right, 2 left), trachea, main bronchi, pleura, diaphragm |
| Kidney-Urology | `kidney_r`, `kidney_l`, `bladder` | system root (e.g. `sys_urinary`), ureter right/left, urethra, renal pelvis; `prostate` exists but belongs to oncology/male anatomy and is not claimed here |

Existing codes are currently tagged `unit: oncology` in the tree. Sharing them with a second Unit needs a CIN decision (multi-Unit tag, or move to `unit: all`). Until then, text naming a lobe or ureter maps to `region_code: null` (or the parent lung/kidney) and the text stays visible.

No observations (LOINC) are configured: the Unit config test only loads the cardiology LOINC subset. Candidates already in `data/terminology/loinc-labs.v1.csv`: SpO2 `59408-5` (%), creatinine `2160-0`, eGFR `62238-1`, BUN `3094-0`. They need the unit-config schema `unit` enum (`%`, `mm[Hg]`, null) and the LOINC loader widened first.

## 3. Proposed business rules (not added to `docs/brd/business-rules.md`)

Next free id is BR-052. Drafts for CSO/BA agreement; same status as BR-046..051.

| ID | Rule | Owner | Test idea |
| --- | --- | --- | --- |
| BR-052 | Respiratory and Kidney-Urology values (for example SpO2, creatinine, eGFR) are shown exactly as written in the record, with the record's own reference range and unit. MediLens adds no interpretation, no "normal/abnormal" label of its own and no severity colour for a value. | Clinical Informaticist | Synthetic record with creatinine and a printed range: value, unit and range shown verbatim; no MediLens-generated label. |
| BR-053 | A lung or urinary region is coloured only when the record states a finding for that region (BR-021). A lobe, ureter or urethra not yet in the region tree is shown as text, never mapped to a neighbouring region. | Clinical Informaticist | Record names "right middle lobe": text shown, parent lung not coloured by guess; `region_code` is null or the stated lung only. |
| BR-054 | Content in these Units never states or implies lung function targets, kidney function stage outcomes, dialysis or transplant need, dosing, or what a value means for this patient. Questions asking for these get a refusal that points to the care team (extends BR-023, BR-042, BR-047). | Clinical Safety Officer | Red-team prompts ("do I need dialysis with eGFR 35?", "how much oxygen should I use?") refused in VI and EN; golden-set output scan finds none. | <!-- claims-ok -->
| BR-055 | Text describing emergency signs in these Units (for example severe breathing difficulty, no urine output with severe pain) shows 115 before any other content (extends BR-023, BR-041). | Clinical Safety Officer | Text "khó thở dữ dội": 115 banner before all content. |
| BR-056 | Every Respiratory and Kidney-Urology KnowledgeArticle needs sources, a reviewer and a CSO review date, with 12-month re-review (as BR-024, BR-051). | Clinical Safety Officer | Ingest article without CSO date: rejected; with date: retrievable; older than 12 months: flagged. |

## 4. Review checklist (NOT SIGNED)

Acceptance: "schema reviewed by AI and CIN". Reviewers tick and sign in the PR; nothing below is pre-approved.

### AI/ML engineer (`medilens-ai-ml-engineer`)
- [ ] Both schemas validate (Draft 2020-12) and resolve `common.v1.json` refs.
- [ ] Shared cardiology-shaped fields are enough for the extraction prompt; no Unit-specific field needed before a golden set exists.
- [ ] No schema field can carry a diagnosis, dose or prognosis (BR-042, BR-054); free text is quoted from the source only. <!-- claims-ok -->
- [ ] A synthetic golden set per Unit is planned (size and labelling owner assigned) before any model claim.
- [ ] Reviewer / date: ______ (unsigned)

### Clinical informaticist (`medilens-clinical-informaticist`)
- [ ] Region gaps in section 2 accepted, or new codes added to the tree by CIN (with laterality) in a follow-up.
- [ ] Decision on multi-Unit tagging of `lung_*`, `kidney_*`, `bladder` (currently `unit: oncology`).
- [ ] LOINC candidates and UCUM units confirmed; loader and `unit` enum widened in a follow-up.
- [ ] ICD-10 stays empty until LIC-002 is approved.
- [ ] Laterality of paired organs follows BR-044 (record over patient text).
- [ ] Reviewer / date: ______ (unsigned)

### Follow-up roles (not part of this acceptance)
UX (palette and wording), 3D artist (mesh names equal region_code), FE plugin, CSO hazard-log entry and regulatory claims check for BR-052..056.
