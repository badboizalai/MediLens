# Annotation Guideline: record extraction v1

Owner: `medilens-data-curator` · Reviewers: `medilens-clinical-informaticist` (codes, region_code), `medilens-regulatory-privacy-officer` (privacy rules) · Task: S20-T193 · Pilot that measures it: S20-T194.

## 1. Purpose and scope

You turn the text of a medical record page into the same structured JSON the MediLens extractor produces. Your labels become the reference ("gold") answers for training and evaluating the OCR + LLM pipeline.

You label five things:
1. **Page class**: what kind of page it is.
2. **Extracted fields**: values the record states, each with the page and the exact quote.
3. **ICD-10 / LOINC / FDI codes**: printed on the record, or looked up from the project lists in section 3.4.
4. **region_code**: where in the body a finding sits, from the region tree.
5. **Flags**: your uncertainty and problems (section 6).

Input is **synthetic or de-identified only**. Every name you see should look like `Nguyen Van Test`, with birth year 1900. If you see anything that looks like a real person, stop and go to section 9.

**What you never do.** You copy what the record states. You never add a diagnosis, a severity, a stage, a drug dose, a treatment or an outlook that the record does not write. If you think the record is clinically wrong, label what it says and add a `comment`. MediLens illustrates records. It never diagnoses, doses or predicts (BR-042), and the labels must not teach it to. <!-- claims-ok -->

## 2. Label schema (source of truth)

The schema is the extraction JSON Schema in `ml/schemas/` (Draft 2020-12, see `ml/schemas/README.md`). Do not invent fields. Any schema change means a new `*.v2.json` and a new version of this guide.

| File | Unit | Top-level fields (required in bold) |
| --- | --- | --- |
| `ml/schemas/common.v1.json` | shared | `Source`, `StringField`, `NumberField`, `DateField`, `Encounter`, `Region` |
| `ml/schemas/dental.v1.json` | dental | **`encounter`**, `dentition`, **`teeth[]`**, `periodontal[]` |
| `ml/schemas/cardiology.v1.json` | cardiology | **`encounter`**, **`diagnoses[]`**, `observations[]`, `procedures[]` | <!-- claims-ok -->
| `ml/schemas/oncology.v1.json` | oncology | **`encounter`**, **`primary`**, `tnm`, `nodes[]`, `metastases[]`, `treatments[]` |
| `ml/schemas/respiratory.v1.json`, `ml/schemas/kidney_urology.v1.json` | respiratory, kidney | same shape as cardiology |

Building blocks (from `common.v1.json`):
- `StringField` / `NumberField` / `DateField` = `{value, confidence, source}`. `NumberField` also has `unit`. `value` may be `null`.
- `source` = `{page, quote, bbox?}`. `page` starts at 1. `quote` is the **exact** text from the page (max 300 chars, typos included). `bbox` is optional, normalised `[x0,y0,x1,y1]` in 0..1 with the origin top-left. Draw it in the tool when the page is an image.
- `Region` = `{region_code, confidence}`. `region_code` is a code from `data/terminology/region-tree.v1.yaml`, or `null` when unmapped.
- `confidence`: put `1.0` when you are sure, and `0.5` when you raise the `unsure` flag. Use no other values; the model learns calibration from the pilot, not from you.
- Region confidence and the 0.6 threshold (BR-015): a region with `confidence` below 0.6 is treated as `unmapped`, so `0.5` means "do not show this region". If the region is certainly true and only the side is unclear, use the nearest true parent with `1.0` and let `side_unknown` carry the doubt.

Enums you will pick from:
- `laterality`: `left`, `right`, `bilateral`, `midline`, `unknown` (the patient's own side).
- `severity`: `monitor`, `mild`, `moderate`, `severe`, `null`.
- dental `condition`: `caries`, `missing`, `filling`, `crown`, `implant`, `root_canal`, `pulpitis`, `periapical_lesion`, `impacted`, `fracture`, `other`. `surfaces[]`: `O`, `M`, `D`, `B`, `L`. `dentition`: `permanent`, `deciduous`, `mixed`, `unknown`.
- oncology `metastases[].stated_as`: `confirmed`, `suspected`. `treatments[].type`: `surgery`, `chemotherapy`, `radiotherapy`, `immunotherapy`, `targeted`, `hormonal`, `other`.

Page classes come from `apps/worker/src/medilens_worker/classify/page_types.py` (9 types): `discharge_summary`, `outpatient_form`, `lab_result`, `pathology_report`, `imaging_report`, `dental_record`, `prescription`, `order_form`, `other`. `unknown` is a pipeline sentinel and annotators never pick it. A page you cannot read is `other` + the `unreadable` flag.

## 3. Decision rules

### 3.1 General
1. **Record only.** Label a value only if it is written on the page. If it is not there, leave the field out, or set `value: null` when the parent object needs it.
2. **One quote per value.** The `quote` must be found character-for-character on the page you cite. Do not fix spelling and do not translate.
3. **Normalise only the format.** Dates go to `YYYY-MM-DD`. Numbers use `.` as the decimal point (`5,6` → `5.6`). Units are copied as written (`mmol/l`). Do not convert units.
4. **Every finding, once.** If one finding appears on several pages, label it on the page where it is stated most fully and cite that page.
5. **Page class = the main purpose of the page.** The title in the first lines usually decides it. A lab table inside a discharge summary is still `discharge_summary`.

### 3.2 Severity, stage, histology
6. Fill `severity` only when the record uses a severity word ("nhẹ" = mild, "vừa" = moderate, "nặng" = severe, "theo dõi" = monitor). Otherwise use `null`. Never infer it from a lab value or an image.
7. Copy TNM, stage, grade and histology exactly (`T2N1M0`, `IIB`). Do not derive a stage from the T/N/M values.
8. `metastases[]` only when the record says metastasis ("di căn", "metastasis") (BR-021). "Nghi di căn" / "suspicious for metastasis" = `stated_as: suspected`. "Possible spread" written as education or as a differential is not a metastasis.

### 3.3 region_code and laterality
9. Use the most specific code in the region tree that the record supports. Do not go more specific than the text: "u phổi phải" → `lung_r`, not `lung_r_upper`.
10. Never invent a code. If the record names a place that has no code in the tree, set `region_code: null` and flag `unmapped` (BR-015: unmapped, never guessed).
11. Teeth are `tooth_<FDI>` (e.g. `tooth_36`). Deciduous teeth use quadrants 5–8 (`tooth_75`).
12. Laterality is the **patient's** side, and only when stated. "P" / "phải" = right, "T" / "trái" = left, "hai bên" = bilateral.

### 3.4 Codes
13. **ICD-10** (Vietnam MoH edition): if a code is printed next to the diagnosis, copy it into `icd10_candidates` with `score: 1.0`. If none is printed, you may add one only when the diagnosis text matches a single ICD-10 title with no doubt. Then use `score: 0.9` and the `code_lookup` flag. All looked-up codes go to the clinical informaticist in adjudication. If there is any doubt, leave the list empty. <!-- claims-ok -->
14. **LOINC**: set `loinc_hint` only from `data/terminology/loinc-labs.v1.csv` or `data/terminology/loinc-cardiology.v1.csv`, by matching the test name to an alias and checking that the unit fits the `ucum_unit`. If nothing matches, use `null`. Do not search outside these files.
15. **FDI**: copy the tooth number into `teeth[].fdi`. If the record uses another notation (Palmer, "răng 6 hàm dưới trái"), convert it with `data/terminology/fdi.csv` and keep the original text as the `quote`. If the arch or side is missing, see 4.1.

### 3.5 Negation and time
16. **Negated findings are not labelled.** "Không thấy sỏi thận" or "no pleural effusion" creates no `diagnoses[]` entry. Raise the `negation_skipped` flag on that text span so the pilot can count it. <!-- claims-ok -->
17. **Current versus history.** Label diagnoses of the current encounter. Lines under "Tiền sử" / "Past history" are not labelled as current diagnoses. Flag them `historical` and keep the quote. Exception: anatomy state that is still true (resected organ, implant, extracted tooth) is labelled, e.g. a dental `missing` or `implant`. <!-- claims-ok -->
18. **Treatments are copied, not judged.** `treatments[]` records what the page says was done or planned, with its date. You never add a drug name, dose or schedule to any field. Prescription pages get a page class only; their content is not extracted in v1.

## 4. Edge cases

### 4.1 Laterality unknown
- Organ with sided codes and no side stated ("u thận", "kidney mass"): `laterality: unknown`, `region_code` = the nearest unsided parent that is true (`organs`), plus the flag `side_unknown`. Do not choose a side.
- Tooth with no arch or side ("sâu răng 6"): `fdi.value: null`, `quote: "sâu răng 6"`, `region_code: null`, flags `side_unknown` and `unsure`.

### 4.2 Precision
The viewer distinguishes `exact`, `segment`, `organ`, `system` and `body_part` precision. You express it through the code you choose (rule 9). "Hẹp động mạch vành" with no vessel → `coronary_arteries`, not `cor_lad`. "Tổn thương xương" with no bone → `bone_sites`.

### 4.3 Negations and hedges
- "Không loại trừ…" / "cannot exclude…" is not a finding. Flag it `unsure` with a comment and do not create an entry.
- "Theo dõi…" / "follow-up for…" next to a diagnosis keeps the diagnosis, with `severity: monitor` only if the word applies to it. <!-- claims-ok -->

### 4.4 Historical versus current
- "Đã cắt túi mật 2010": label it as a procedure or state, with the date if the schema has a date field. It is not a current diagnosis. <!-- claims-ok -->
- If the same condition is in both the history and the current diagnosis, label the current one only. <!-- claims-ok -->

### 4.5 Unreadable
- Text you cannot read (blur, handwriting, cut-off edge): do not guess letters. Use `value: null`, put the readable part in the quote, and flag `unreadable`.
- A whole page unreadable: page class `other` + `unreadable`, and no fields.

### 4.6 Conflicting statements
If two lines on the same record disagree (e.g. left versus right), label the one in the conclusion or diagnosis section, flag `conflict`, and quote both in the `comment`. <!-- claims-ok -->

### 4.7 Abbreviations
Expand only with `data/terminology/abbreviations.v1.yaml`. An abbreviation not in that list is copied as written and flagged `unsure`.

## 5. Worked examples (synthetic)

All examples are fictional. Patient: **Nguyen Van Test**, born 1900.

**E1, lab page (cardiology).** Page 1 text: `PHIẾU KẾT QUẢ XÉT NGHIỆM · Họ tên: Nguyen Van Test · Glucose: 5,6 mmol/L (3,9 - 6,4)`
- Page class `lab_result`.
- `observations[0]`: `name {value:"Glucose", quote:"Glucose"}`, `value {value:5.6, unit:"mmol/L", quote:"5,6 mmol/L"}`, `reference_range {value:"3,9 - 6,4"}`, `loinc_hint: "15074-8"` (alias `glucose`, unit mmol/L).
- No severity and no comment on whether the value is normal: you do not interpret.

**E2, dental record.** Text: `Răng 36: sâu mặt nhai, đã trám. Răng 48: mọc ngầm.`
- `teeth[0]`: `fdi "36"`, `condition: filling`, `surfaces: ["O"]`, `region tooth_36`. Note that "sâu" is the history of the tooth, and the current state is the filling. If the record says "sâu" only, the condition is `caries`.
- `teeth[1]`: `fdi "48"`, `condition: impacted`, `region tooth_48`.
- Page class `dental_record`, `dentition: permanent` (only because 36 and 48 are permanent teeth; otherwise `unknown`).

**E3, ICD-10 printed.** Text: `Chẩn đoán: Tăng huyết áp vô căn (I10)` → `diagnoses[0].text "Tăng huyết áp vô căn"`, `icd10_candidates [{code:"I10", score:1.0}]`, `region_code: null` (no anatomical site stated; flag `unmapped`). <!-- claims-ok -->

**E4, ICD-10 not printed.** Text: `Chẩn đoán: Tăng huyết áp nguyên phát` → `icd10_candidates [{code:"I10", score:0.9}]` (I10 has no subcodes) + flag `code_lookup`. If unsure of the code family, leave the list empty. <!-- claims-ok -->

**E5, negation.** Text: `Siêu âm: không thấy sỏi thận hai bên.` → page class `imaging_report`, **no** diagnosis entry, and the flag `negation_skipped` on "không thấy sỏi thận hai bên". <!-- claims-ok -->

**E6, side unknown.** Text: `Kết luận: nang thận, kích thước 12 mm.` → `diagnoses[0]` with `laterality: unknown`, `region {region_code:"organs", confidence:1.0}`, flag `side_unknown` (no `unsure`: the organ is certain, only the side is not). Never `kidney_r` or `kidney_l`. <!-- claims-ok -->

**E7, oncology.** Text: `GPB: Carcinoma tuyến vú trái, T2N1M0, giai đoạn IIB. Nghi di căn gan.`
- `primary.site "vú trái"`, `laterality: left`, `histology "Carcinoma tuyến"`, `region breast_l`.
- `tnm {t:"T2", n:"N1", m:"M0", stage:"IIB"}`, all copied.
- `metastases[0] {site:"gan", stated_as: suspected, region liver}`. Do not change M0 because of the suspected metastasis; the conflict is the clinician's question, so flag `conflict`.
- Page class `pathology_report`.

**E8, history.** Text: `Tiền sử: nhồi máu cơ tim 1995. Lý do vào viện: đau ngực.` → nothing in `diagnoses[]` for 1995 (flag `historical`). "Đau ngực" is a symptom, not a stated diagnosis, so it gets no entry. <!-- claims-ok -->

**E9, unreadable.** A handwritten value: `Creatinin: 1,? mg/dL` → `value: null`, `quote: "Creatinin: 1,?"`, flag `unreadable`.

**E10, precision.** Text: `Hẹp 70% động mạch liên thất trước` → `region cor_lad` (exact). Text: `Bệnh mạch vành` → `coronary_arteries`.

**Counter-examples (wrong).**
- C1: adding `severity: severe` because a creatinine looks high. The record did not say it. Remove it.
- C2: `region_code: "lung"`. That code is not in the tree. Use `lung_r` / `lung_l` if a side is stated, otherwise `organs` + `side_unknown`.
- C3: a quote reworded as "glucose is 5.6". The quote must be the exact page text.
- C4: adding "metformin 500 mg" from a prescription page to any field. Dosing is out of scope. <!-- claims-ok -->

## 6. Flags and uncertainty

Flags are annotator metadata stored next to the JSON in the tool. They are not part of the extraction schema.

| Flag | Use when |
| --- | --- |
| `unsure` | you are not confident. Set confidence 0.5 and write one line in `comment` |
| `unreadable` | the text cannot be read |
| `unmapped` | no region_code fits (value `null`) |
| `side_unknown` | laterality is not stated |
| `code_lookup` | the ICD-10 code was looked up, not printed |
| `negation_skipped` | a negated finding was intentionally not labelled |
| `historical` | a past-history line was intentionally not labelled |
| `conflict` | the record contradicts itself |
| `real_identifier` | something looks like real personal data. **Stop** (section 9) |

Prefer `unsure` over a guess. A flagged item costs one adjudication; a confident wrong label poisons the gold set.

## 7. Quality protocol

- **Calibration**: before production, all annotators label the same 20 items. The lead reviews the differences with the group, and the guide becomes v1.1.
- **Production**: batches of 50 items. **15% of every batch is double-labelled**, rounded up (8 of 50 items), by two annotators working blind (minimum 10%, within the 10–20% range).
- **Agreement target: Cohen's kappa ≥ 0.8**, measured per label type (page class, `condition`/diagnosis presence, `region_code`, `laterality`, code fields) on the double-labelled items. Compute it with `python .claude/skills/medilens-data-curator/scripts/kappa.py labels.csv --a annotator_a --b annotator_b`. The pilot S20-T194 measures this. A label type below 0.8 means the guide is unclear: fix the rule, re-calibrate, and re-label that type. <!-- claims-ok -->
- **Adjudication**: weekly. The lead decides format disagreements; the clinical informaticist decides code and region_code disagreements; a clinician (via `medilens-clinical-safety-officer`) decides medical meaning. Each resolved case becomes a worked example in the next guide version.
- **Per-annotator audit**: the lead spot-checks 5% of single-labelled items. An annotator above 10% audit errors on two batches is re-trained before labelling again.

## 8. Escalation

| Question | Goes to |
| --- | --- |
| ICD-10/LOINC/FDI choice, missing region_code, laterality rule | `medilens-clinical-informaticist` |
| What the record medically means; anything that looks unsafe | clinician / `medilens-clinical-safety-officer` |
| Possible real data, privacy, a lost device | lead + `medilens-regulatory-privacy-officer` **the same day** |
| Tool or schema problem | annotation lead (`medilens-data-curator`) |

Raise escalations in the tool comment thread on the item, not in chat apps or e-mail with copied text.

## 9. Privacy rules (binding, see the annotator agreement)

1. Work only inside the project's Label Studio, with your own account. Never share accounts.
2. **No copying data out**: no screenshots, photos of the screen, copy-paste into other apps, AI chatbots, notes or messages. You have no export rights.
3. **No personal devices**: work only on the device the project issues or approves. No phones.
4. Never try to find out who a record is about, even if it seems easy.
5. **Real identifier found** (a real-looking name, ID number, phone or address): stop working on the item, flag `real_identifier`, do not copy or describe the value anywhere, and tell the lead the same day. The item is pulled and checked as a possible incident.
6. When your engagement ends, you lose access, and any approved materials are returned or destroyed (see the agreement).

Agreement template: `regulatory/legal/annotator-nda.en.md` / `regulatory/legal/annotator-nda.vi.md`.

## 10. Change log

| Version | Date | Change |
| --- | --- | --- |
| v1 | 2026-12-03 | First version (S20-T193). The S20-T194 pilot will produce v1.1. |
