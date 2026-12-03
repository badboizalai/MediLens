# GPU serving for CT segmentation (S22-T213)

Scope: run TotalSegmentator on **de-identified** CT series, scale to zero when idle. Design only; the module `infra/terraform/modules/gpu-worker/` is disabled by default (`enabled = false`) and wired into no environment. Nothing here has been planned or applied against AWS. Output is an illustration aid (BR-042): no detection, measurement or diagnosis.

## Constraints
- Region: ap-southeast-1 (Singapore). GPU instance families and Spot capacity there: **VERIFY** (instance offerings, quotas for G/VT Spot vCPUs, ECS GPU AMI) before any apply.
- No PHI leaves the region. The worker only sees the de-id bucket prefix (`<deid_prefix>/input/`, `/output/`); DICOM de-identification (PS3.15) runs earlier. No PHI bucket access, no internet beyond AWS endpoints.
- Jobs are rare and bursty (a few studies per day at v2 launch), so idle cost dominates over per-study compute.

## Options compared

| | A. ECS on GPU EC2 capacity provider (Spot, min 0) | B. AWS Batch GPU on Spot | C. SageMaker async inference (scale to 0) |
| --- | --- | --- | --- |
| Cold start | 3-8 min (instance boot, GPU AMI, image pull) | Similar to A, plus scheduler delay | Several minutes from 0, managed |
| Idle cost | 0 (ASG min 0, service 0) | 0 | 0 compute; endpoint config only |
| Spot interruption | Task stops, SQS message reappears after visibility timeout | Job retry strategy re-runs | Managed instances are On-Demand priced; no Spot for endpoints |
| Fit with our stack | Same ECS, SQS, Terraform patterns as the API and worker | New service and a second queueing model next to SQS | New serving contract (model artefact, inference container, S3 async I/O) |
| Control of image and PHI boundary | Full | Full | Full, but more managed surface to review |
| Ops burden | Low: one more ECS service | Medium: compute env, queue, job defs | Low ops, higher unit price and lock-in |

**Pick: A, ECS on GPU EC2 capacity provider with Spot, min 0.** Reasons:
1. Cold start of minutes is acceptable: CT 3D is an asynchronous, non-urgent flow with a "processing" state in the document state machine.
2. Lowest cost per study: Spot, and no idle charge. SageMaker has no Spot path for endpoints, so its unit price is higher for the same GPU-seconds.
3. Reuses what the team already runs (ECS, SQS, the sqs module with DLQ, Terraform conventions, queue alarms). Batch would add a second orchestration model for little gain at this volume.
4. Revisit B if volume grows to hundreds of studies per day and we want array jobs; revisit C if we need a managed model registry/endpoint story.

## Flow and failure handling
1. API enqueues `{study_id, input_key, schema_version}` on the segmentation SQS queue (ids only, no pixel data).
2. Backlog alarm (visible + in-flight > 0) sets service desired count to `max_instances`; ECS managed scaling launches a Spot GPU instance.
3. Worker long-polls, reads the de-id input, runs TotalSegmentator, writes masks/meshes to `output/`, then deletes the message.
4. After `scale_in_idle_periods` empty 5-minute periods, desired count goes to 0 and the capacity provider drains the ASG to 0.

Spot interruption: the instance is drained (`ECS_ENABLE_SPOT_INSTANCE_DRAINING`), the message is not deleted, and SQS redelivers it after the visibility timeout. Therefore:
- The handler must be **idempotent**: output key is deterministic (`output/<study_id>/<model_version>/...`); a rerun overwrites with identical content; downstream registration upserts by `(study_id, model_version)`.
- Visibility timeout must exceed the p95 job time (extend with `ChangeMessageVisibility` for long jobs); `max_receive_count` then DLQ, which already pages (`dlq_depth` alarm in the sqs module).
- Delete the message only after the output is fully written.

## Security (reviewer: security)
- Private subnets, no public IP, no ingress, egress 443 only (use VPC endpoints for SQS/S3/ECR/logs/KMS; NAT only if endpoints are missing).
- Task role: SQS consume on one queue, `s3:GetObject` on `<prefix>/input/*`, `s3:PutObject` on `<prefix>/output/*`, `s3:ListBucket` conditioned on the prefix, KMS on the queue and de-id keys only. No `PutMetricData`: metrics go out as EMF log lines (CloudWatch Logs).
- Logs: CloudWatch log group encrypted with a CMK, retention variable. The worker logs ids and timings only, never DICOM tags or filenames from the source.
- IMDSv2 required, EBS encrypted, image pinned by digest from private ECR.

## Cost per study

Placeholders only; fill from the AWS pricing page and measurements for the chosen instance and region (no prices are asserted here).

```
cost_per_study = (T_gpu_s / 3600) * P_spot_hr
               + (T_boot_s / 3600) * P_spot_hr * (1 / N_batch)   # cold start amortised over studies served per boot
               + C_storage_transfer                              # S3 requests, EBS, endpoints/NAT per study
               + C_logs                                          # CloudWatch ingest per study
```
- `T_gpu_s`: wall-clock seconds from message receive to delete, per study.
- `T_boot_s`: instance launch to first message received.
- `N_batch`: studies processed per boot (queue-drained average).
- `P_spot_hr`: realised Spot price for the instance type (use the Cost Explorer average, not the list price).

Measurement: the worker emits a CloudWatch EMF line to namespace `MediLens/GpuWorker`, dimension `Service=gpu-worker`, metrics `GpuSeconds` (per study), `BootSeconds` (per boot), `StudiesPerBoot`, `Interrupted` (0/1). Metric math `cost_per_study_usd = GpuSeconds/3600 * P_spot_hr + ...` uses `P_spot_hr` as a dashboard parameter; the monthly check compares it to Cost Explorer (tag filter on the module's `tags`). This extends the existing dashboard (`docs/mlops/cost-dashboard.md`); alarm thresholds are a follow-up once real data exists.

## Not done here
- No env wiring, no apply, no worker code emitting the metrics, no VPC endpoint changes.
- ap-southeast-1 GPU Spot availability, quotas and AMI path: VERIFY.
- Dashboard and budget alarm for GPU spend: follow-up with SRE.
