# Prompt extract-ct-v1 (S23-T225)

CT radiology-report extraction (v2 CT feature). Files: `system.txt`, `extract.user.txt` (placeholders `{region_codes}`, `{schema_json}`, `{examples}`, `{document_text}`), `examples/ct.txt`.

- Schema: `ml/schemas/ct_report.v1.json`. Region codes come from `data/terminology/region-tree.v1.yaml` (same codes as `totalseg-region-map.v1.csv`); the caller injects them.
- BR-042: text only. No diagnosis, severity, prognosis or measurement handling; sizes are copied as quoted text. Provenance is always `report`.
- Eval: `ml/eval/golden-ct` (synthetic, offline, stub predictor). Promotion needs a real-model run plus clinical-safety-officer review.
