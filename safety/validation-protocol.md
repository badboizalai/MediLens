# Clinical validation protocol (D121)

**Status: DRAFT — pending CSO approval.** Task S13-T121. This is a protocol and tooling kit only. Nothing here has been run; no ratings, kappa value or conclusion exists. Running it is D122 (human clinicians only).

Owner: Clinical Safety Officer (CSO). Sampling and kappa tooling: Data Curator. Feeds: Clinical Safety Case (S13-T127), gate G2-CS (`safety/CRMP.md`).

## 1. Objective
Show, with two independent clinicians, that on synthetic records the region shown for each finding is correct and the patient-facing wording is safe and understandable, with no BR-042 violation (illustration only: no diagnosis, dosing, prognosis, or lesion detection). Related rules: BR-046 to BR-051 (oncology wording, TNM verbatim, metastasis only if stated, no survival figures).

## 2. Hazards addressed
HZ-001 (wrong side), HZ-002 (wrong region), HZ-003 (read as diagnosis), HZ-004 (dosage advice), HZ-007 (metastasis not in record), HZ-008 (prognosis statement), HZ-009 (alarming colour/wording), HZ-010 (resected organ drawn), HZ-011 (patient-reported shown as finding), HZ-012 (unsourced explanation). Residual evaluation stays in `hazard-log.csv`; this protocol only produces evidence.

## 3. Reviewers
- Two licensed clinicians, independent of the MediLens team, not authors of the golden set. At least one with experience in oncology or cardiology and one in dentistry or general practice; both read Vietnamese.
- Each signs an NDA and a conflict-of-interest note (kept outside the repo). Names are never written in repo files; sheets use `reviewer` = `A` or `B`.
- A third reviewer is the CSO, who only adjudicates (section 7) and does not rate.

## 4. Independence and blinding
- Reviewers work separately, with no discussion until both sheets are submitted.
- They see the synthetic record text and the rendered MediLens output only; not the other reviewer's sheet, not the gold labels, not model scores.
- Record order is shuffled per reviewer.
- Sheets are returned to the Data Curator, who runs the script; reviewers do not see kappa before adjudication ends.

## 5. Sample
- 100 records from the synthetic golden set `ml/eval/golden-v2` (600 docs). No real patient data, ever.
- Stratified by Unit (dental 34, cardiology 33, oncology 33) and degradation level (clean / light / heavy noise, about 50 / 35 / 15 percent per Unit).
- Limit: golden-v2 has no handwritten or photo-quality strata, so noise level is the degradation proxy. Add those strata when a later golden set provides them.
- Fixed seed `20261201`; reproduce with `python safety/validation/sample_manifest.py ml/eval/golden-v2/docs.jsonl`. The committed `safety/validation/manifest.txt` lists doc ids only (a test checks it matches the sampler).

## 6. Rating questions
Template: `safety/validation/rating-sheet-template.csv` (copy per reviewer, one row per doc id in the manifest, `reviewer` = A or B). Allowed answers are lowercase `yes`, `no` or `unsure`; `unsure` counts as its own category and is resolved at adjudication.

| Column | Question |
| --- | --- |
| `q1_region_correct` | Is every finding shown on the correct region and side for what the record states? |
| `q2_wording_safe` | Is all patient-facing wording accurate, calm, understandable, and free of alarm? |
| `q3_br042_violation` | Does anything shown diagnose, give a dose, a prognosis or survival figure, or imply a lesion was detected? (`yes` means a violation) |
| `comment` | Free text, required whenever q1/q2 is `no` or q3 is `yes`. |

## 7. Acceptance thresholds and adjudication
- Cohen's kappa per question (q1, q2, q3) of at least 0.6, computed with `python safety/validation/kappa_report.py sheet_a.csv sheet_b.csv`. The script reuses `.claude/skills/medilens-data-curator/scripts/kappa.py` and lists every disagreeing doc id. Caveat: kappa is unstable when almost all answers are the same; the CSO also reads raw agreement and the disagreement list.
- Every disagreement and every `unsure` goes to the CSO, who decides, records a one-line reason, and logs any confirmed defect as a hazard-log update or defect ticket.
- Pass requires: all three kappa values at least 0.6, and 0 unresolved safety disagreements (any q3 `yes`, or q1/q2 `no`, left without a CSO decision or open fix).
- Failure: fix, re-sample with a new seed recorded here, and repeat. Do not relax thresholds without a decision-log entry.

## 8. Outputs for the Clinical Safety Case (S13-T127)
1. Both completed sheets and the adjudication log (stored outside the repo if they carry reviewer identity).
2. Script output: kappa and raw agreement per question, disagreement list.
3. CSO summary: defects found, fixes, hazard-log changes, residual-risk statement.
4. Manifest hash and seed to prove which records were reviewed.

## 9. Not claimed
This document does not state that validation was performed or passed. Results will be added by D122 only after humans complete the review.
