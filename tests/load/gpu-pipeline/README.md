# GPU CT pipeline load test (S25-T244)

Models queue -> segmentation worker -> mesh with a fake scale-to-zero worker pool (stdlib, seeded, synthetic: no DICOM, no GPU).
Reports p50/p95 end-to-end latency, max queue depth, cold-start count, and pass/fail against SLO targets.

```
python3 tests/load/gpu-pipeline/gpu_load.py --jobs 50 --rate-per-min 2 --service-s 240 --cold-start-s 300 --seed 1
uv run pytest tests/load/gpu-pipeline -q
```

Exit code 1 when an SLO fails. Flags: `--workers`, `--idle-s` (scale-in delay), `--slo-p95-s`, `--slo-cold-start-s`, `--slo-queue-depth`.

## SLO targets (assumptions)
`docs/mlops/gpu-serving.md` gives cold start 3-8 min and calls CT 3D asynchronous and non-urgent, but states no end-to-end SLO. Defaults (p95 <= 30 min, cold start <= 8 min, queue depth <= 50) are placeholders to confirm with SRE/mlops.

## Staging (not automated)
The model is local only; `boto3` is not a dependency of this folder, so staging is manual:
1. Enqueue N synthetic `{study_id, input_key, schema_version}` messages (ids only) on the staging segmentation queue: `aws sqs send-message-batch`, at the target rate.
2. Watch `ApproximateNumberOfMessagesVisible` (max queue depth) and `BootSeconds` / `GpuSeconds` in `MediLens/GpuWorker` (cold starts, service time).
3. Take enqueue-to-`output/` object time per study as end-to-end latency; compare to the same SLO flags.
4. Use only synthetic inputs; scale-to-zero must be confirmed first (idle >= `scale_in_idle_periods` x 5 min).
