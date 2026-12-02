# Fairness / bias and calibration check (S14-T134, plan D134)

Owner: ai-ml-engineer. Data: 100 % synthetic (golden-v2, 600 docs). **No model predictions exist
(no Bedrock run), so field F1 and ECE are not measurable.** Only the deterministic rules mapper is
scored. Nothing below is estimated.

## 1. Method

- Script: `ml/eval/fairness/run_fairness.py` (deterministic, no RNG; test:
  `ml/eval/fairness/test_run_fairness.py`).
- Metric: region accuracy of `medilens_worker.anatomy.map_region`, reusing `items()` from
  `ml/eval/anatomy/run_eval_v2.py` (gold source quote of each location -> gold `region_code`;
  perfect OCR and perfect extraction, so this isolates the mapper). 1705 located items.
- Strata taken from `gold.jsonl` `strata`: Unit, `lang` (vi/en), `noise` (clean/light/heavy), and
  the cross Unit x lang x noise (18 cells).
- Per cell: n, accuracy, 95 % Wilson interval. Max gap = best minus worst accuracy among cells
  with n >= 30 (plan: >= 30 samples per group to reveal bias). Cells with n < 30
  (`cardiology/en/heavy` n=9, `oncology/en/heavy` n=29) are listed but excluded from the gap.
- Threshold: **max gap <= 5 pp**. Justification: the plan sets no number. 5 pp is a project choice:
  small enough to matter for patients, large enough to be resolvable by cells of n ~ 100 to 800
  (Wilson half-width there is roughly 2 to 8 pp at high accuracy). To be confirmed by the CSO.
- ECE: `calibration()` in `ml/eval/extraction/extraction_eval/metrics.py` is the implementation to
  reuse; it needs predicted confidences, so per-stratum ECE is **n/m** today.

## 2. Strata: available vs required

| Plan requirement (project plan) | Available? | Gap owner |
| --- | --- | --- |
| Unit | yes (3 x 200 docs) | - |
| VI / EN | yes (70 / 30 %) | - |
| Image quality good / medium / poor | no: only character-level text noise clean/light/heavy, not photo quality | S14 data-curator (golden-v1 images + real-OCR set) |
| Printed / handwritten | no: all golden-v2 is synthetic plain text | data-curator (handwritten slice, golden-v0 has a few images only) |
| Old / new phone camera, age, sex | no | data-curator + CSO (needs consented real data) |
| Each group >= 30 samples | mostly; 2 heavy-noise EN cells are below 30 | data-curator (regenerate with more heavy EN docs) |

## 3. Results (exact script output)

Command: `uv run --project apps/worker python ml/eval/fairness/run_fairness.py`

```
threshold: max gap <= 5.0 pp, cells with n >= 30

unit
| cell | n | accuracy | 95% Wilson CI |
|---|---|---|---|
| cardiology | 380 | 1.000 | [0.990, 1.000] |
| dental | 785 | 1.000 | [0.995, 1.000] |
| oncology | 540 | 1.000 | [0.993, 1.000] |
max gap 0.00 pp (dental vs dental) -> PASS

lang
| cell | n | accuracy | 95% Wilson CI |
|---|---|---|---|
| en | 515 | 1.000 | [0.993, 1.000] |
| vi | 1190 | 1.000 | [0.997, 1.000] |
max gap 0.00 pp (vi vs vi) -> PASS

noise
| cell | n | accuracy | 95% Wilson CI |
|---|---|---|---|
| clean | 833 | 1.000 | [0.995, 1.000] |
| heavy | 237 | 1.000 | [0.984, 1.000] |
| light | 635 | 1.000 | [0.994, 1.000] |
max gap 0.00 pp (light vs light) -> PASS

unit x lang x noise
| cell | n | accuracy | 95% Wilson CI |
|---|---|---|---|
| cardiology/en/clean | 57 | 1.000 | [0.937, 1.000] |
| cardiology/en/heavy | 9 | 1.000 | [0.701, 1.000] |
| cardiology/en/light | 45 | 1.000 | [0.921, 1.000] |
| cardiology/vi/clean | 135 | 1.000 | [0.972, 1.000] |
| cardiology/vi/heavy | 40 | 1.000 | [0.912, 1.000] |
| cardiology/vi/light | 94 | 1.000 | [0.961, 1.000] |
| dental/en/clean | 118 | 1.000 | [0.968, 1.000] |
| dental/en/heavy | 37 | 1.000 | [0.906, 1.000] |
| dental/en/light | 87 | 1.000 | [0.958, 1.000] |
| dental/vi/clean | 268 | 1.000 | [0.986, 1.000] |
| dental/vi/heavy | 80 | 1.000 | [0.954, 1.000] |
| dental/vi/light | 195 | 1.000 | [0.981, 1.000] |
| oncology/en/clean | 81 | 1.000 | [0.955, 1.000] |
| oncology/en/heavy | 29 | 1.000 | [0.883, 1.000] |
| oncology/en/light | 52 | 1.000 | [0.931, 1.000] |
| oncology/vi/clean | 174 | 1.000 | [0.978, 1.000] |
| oncology/vi/heavy | 42 | 1.000 | [0.916, 1.000] |
| oncology/vi/light | 162 | 1.000 | [0.977, 1.000] |
max gap 0.00 pp (dental/vi/light vs dental/vi/light) -> PASS

ECE per stratum: n/m (no model predictions)
```

(When all cells tie, the "best vs worst" labels are just the first tied cell; the gap is 0.)

## 4. Conclusion

- On this synthetic set the mapper gap between strata is 0.00 pp (threshold 5 pp): **PASS, but
  uninformative**. After BUG-12 the synonym table was written to cover the generator's own strings,
  so accuracy is 1.000 everywhere by construction (see `eval-report-v1.md`, update after BUG-12).
- The `noise` rows are not meaningful: the mapper input is the clean gold quote, not the noisy
  `docs.jsonl` text. Wilson lower bounds (0.88 to 0.99) show only that a gap above ~12 pp is
  excluded in the smallest cells; a 5 pp gap cannot be excluded for cells under ~70 items.
- **Not measured:** field F1 per stratum, ECE per stratum, any end-to-end metric, image quality,
  handwriting, camera, age, sex. These need model predictions (Bedrock run, S13/S14 owner) and
  real-document data, so G2 fairness evidence is **not** met by this report. It only provides the
  harness: once `predictions.jsonl` exists, extend the script to feed per-stratum
  `(confidence, correct)` pairs into `calibration()` and field F1 into the same `max_gap`.
- Synthetic-only: no clinical or fairness claim may be made from these numbers.
