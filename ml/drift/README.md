# Weekly AI drift job (S24-T235)

```
python3 ml/drift/drift_job.py ml/drift/fixtures/drift_alert.json --out report.md   # exit 1 = alert
```

Input JSON (aggregates only, no PHI or text): `baseline` and `current`, each with `window`, `docs`,
`rates` (`escalation_rate_tier_s`, `escalation_rate_tier_m`, `mean_confidence`, `schema_failure_rate`,
`user_correction_rate`, `tokens_per_doc`) and `distributions` (`page_class`, `region_code` as
category to count). A missing signal is itself an alert. JSON only; CSV export is not supported yet.

Output: markdown report (numbers and fixed signal names only; category labels are never printed) and
exit code 1 when any alert fires, so a scheduler can page. Thresholds are constants at the top of
`drift_job.py`. Fixtures are synthetic. Details and runbook: `docs/mlops/drift.md`.
