# Dataset Card — golden-v3 v3.0.0 (stub)

| Field | Value |
| --- | --- |
| Purpose | Extraction golden set for the two new Units, respiratory and kidney_urology (S19-T184). Plan target: 200 docs per Unit, field F1 >= 0.80 |
| Tier and sources | Tier 1 synthetic; no external source. Covered by LIC-001 (MediLens synthetic records generator) |
| Licence | Own work (MediLens project), CC0 for internal use |
| Size, strata | 400 docs = 200 per Unit; text level, ~1.4 MB. Same strata as golden-v2: `lang` vi 70 % / en 30 %, `noise` clean 50 / light 35 / heavy 15 %, `layout` outpatient_form / imaging_report / lab_result. Evaluation only, no train split |
| Content | Imaging-report style statements for lungs (`lung_l/r`), kidneys (`kidney_l/r`), bladder (`bladder`) only (existing region codes); VN/EN lab panels (FEV1, FVC, FEV1/FVC, SpO2; creatinine, eGFR, urea, ACR) with the record's own reference range; procedures. LOINC hints from `loinc-labs.v1.csv` |
| Label schema | `fields` validate against `ml/schemas/{respiratory,kidney_urology}.v1.json` |
| Rules | No ICD-10, no dosing, advice, targets, stage or prognosis (BR-042); values are verbatim, no normal/abnormal label (BR-052 draft); tests enforce this |
| De-identification | n/a: fictional names, birth_year 1900-1950, every text carries `SYNTHETIC - TEST ONLY` |
| Known gaps | Template-based, not real clinical distributions; lobes, ureter, urethra have no region code yet so are not generated; `noise` is character-level, not real OCR; no human spot-check or CSO review yet |
| Allowed / prohibited uses | Allowed: internal regression and per-Unit F1, prompt A/B. Prohibited: training models scored here, clinical claims, presenting as real data |
| Regeneration | `cd ml/datasets/synth && python3 -m synth_gen.golden_v3 --out ../../eval/golden-v3 [--check]`; seed `20261203`; a test fails if the committed files differ from a rebuild |
| Scoring | `cd ml/eval/extraction && python3 -m extraction_eval run --gold ../golden-v3/gold.jsonl --pred <predictions.jsonl>`. **F1 is NOT measured**: no model predictions exist yet (needs Bedrock); without predictions the tool prints "no predictions" |
| Models using this version | none yet |
