# Annotation pilot kit (S20-T194)

Measures inter-annotator agreement for the guide in `data/annotation-guide.md` (S20-T193, section 7). Items must be synthetic or de-identified only. Never put patient text in these files.

## Protocol

1. **Calibration**: all annotators label the same 20 items. The lead reviews differences; the guide becomes v1.1.
2. **Pilot**: 100 items. Two annotators label the double-labelled share (at least 10%, target 15%) **blind**, each in their own Label Studio account.
3. **Export** one row per (item, label type) to CSV, with columns:

   `item_id,label_type,annotator_a,annotator_b`

   Label types: `page_class` (the 9 classes), `region_code` (tree code or `null`), `laterality`; add `condition`, `icd10`, `loinc`, `fdi` as needed. Leave a label blank if that annotator did not label the item.
4. **Measure**: `python tools/annotation/kappa.py <file>`. Output per label type: n, kappa, observed/expected agreement, confusion counts, items excluded because only one annotator labelled them. Exit code 0 only if every label type has kappa >= 0.8.
5. **Act**: a label type below 0.8 means the guide is unclear. Fix the rule, re-calibrate, re-label that type. Adjudication owners are in guide section 7.

## Edge cases of the script

- Items labelled by one annotator only are listed and excluded.
- If both annotators used one single identical label for all items (expected agreement = 1), kappa is 0/0, so it is reported as undefined and counted as **not a pass**: the sample has no variety to prove agreement. Add more varied items.
- A label type with no double-labelled items is also not a pass.

## Files

- `synthetic-double-labelled.csv`: fake demo set (100 items x 3 label types), made by `generate_synthetic.py` (seed 194).
- `results.md`: script output on that set, marked SYNTHETIC DEMO.
