# Runbook: disaster-recovery drill 2 (v1.5 / v2 additions)

| Field | Value |
| --- | --- |
| Purpose | Extend drill 1 to the v1.5/v2 additions: CT objects, imaging storage (ADR-0007), AppConfig flags, GPU worker, donation data |
| Targets | Same as `dr-drill.md`: RTO <= 4 h; RPO <= 5 min (RDS PITR); S3 objects: RPO = last good version. Per-scenario targets below are proposed; a human confirms them. |
| Cadence | Quarterly (see `docs/operations/slo.md`) and before enabling `ct_enabled` in prod |
| Owner role | medilens-sre-operations; support: medilens-cloud-devops-engineer, medilens-medical-imaging-engineer, medilens-mlops-engineer, medilens-security-engineer |
| Environment | `staging` only, synthetic data only. No prod step in this runbook. The real drill is human/deploy-time. |
| Status | Not run. Results go in `docs/operations/dr-drill-2.md` (see Results below, empty). |

Roles, safety rules (read-only on the source, create-new only, one scoped cleanup) and Part A
(RDS PITR) are the same as drill 1: follow `docs/runbooks/dr-drill.md`. This runbook only adds deltas.

## Scope deltas vs drill 1
| Area | Drill 1 | Drill 2 adds |
| --- | --- | --- |
| Database | PITR, audit chain | Same PITR (scenario 1) plus v1.5/v2 tables: donation consent/records, CT study/series rows |
| Objects | phi/assets bucket versions | De-identified CT bucket (ADR-0007: S3 is the system of record; the Orthanc index is not yet in scope, see Risks) |
| Config | none | AppConfig `feature-flags` bad-flag rollback |
| Queues | jobs DLQ (`dlq-not-empty.md`) | Redrive of `ct_intake` jobs |
| Compute | ECS API/worker | GPU worker stuck at scale-to-zero (`docs/mlops/gpu-serving.md`) |
| Data classes | PHI | Donated data (consent-bound; a withdrawal must survive a restore) |

## Preconditions
- [ ] All drill 1 preconditions (change ticket, window, DR role with MFA, CloudTrail, KMS grants, scribe).
- [ ] Target is `staging`. If a component is not deployed there (the gpu-worker module is `enabled = false` by default), mark that scenario "N/A, not deployed" and record it; do not fake it.
- [ ] Only synthetic CT objects (generated test series) and synthetic donation records; no real DICOM, no real consent records.
- [ ] CT bucket versioning is `Enabled` (scenario 2, step 1).
- [ ] Names below are placeholders. Confirm real names from Terraform outputs first. `ct_intake` is a job type on the jobs queue; Terraform has no dedicated queue for it at the time of writing (VERIFY).
```
export AWS_REGION=ap-southeast-1 ENV=staging
CTB=<staging-ct-deid-bucket>  JOBSDLQ=medilens-$ENV-jobs-dlq
APP=medilens-$ENV  GPU=<gpu-worker name, module var.name>
```

## Scenario 1: RDS PITR restore (new tables)
Run Part A steps 1-6 of `dr-drill.md` unchanged (new instance, source untouched). In step 6 add:
- Row counts for the v1.5/v2 tables. Table names are not fixed here; list them first:
  `select table_schema, table_name from information_schema.tables where table_schema not in ('pg_catalog','information_schema') order by 1,2;`
  then count the donation and CT tables and compare source vs restored (restored may lag by the RPO).
- Donation withdrawal check: a donation withdrawn before the restore point must still be marked
  withdrawn on the restored side. A lost withdrawal is a FAIL (in a real event, a privacy incident: notify security and privacy roles).
- Alembic head equals the deployed release (as in drill 1).

## Scenario 2: S3 CT bucket object restore (versioning)
Same method as drill 1 Part B, on the CT bucket and a synthetic key `K=drill/<yyyymmdd>/synthetic-ct.dcm`.
1. Versioning: `aws s3api get-bucket-versioning --bucket $CTB` (expect `Status: Enabled`).
2. Lifecycle (read-only): `aws s3api get-bucket-lifecycle-configuration --bucket $CTB`; record whether quarantine/raw prefixes expire as ADR-0007 requires.
3. Put a synthetic object twice (v1, v2), then add a delete marker: `aws s3api delete-object --bucket $CTB --key "$K"` (staging, synthetic key only).
4. List: `aws s3api list-object-versions --bucket $CTB --prefix "$K" --query '[Versions[].[VersionId,IsLatest],DeleteMarkers[].[VersionId,IsLatest]]'`
5. Restore v1 by copy (the marker stays as history):
   ```
   aws s3api copy-object --bucket $CTB --key "$K" --copy-source "$CTB/$K?versionId=<V1>" \
     --server-side-encryption aws:kms --ssekms-key-id <ct-cmk-arn>
   ```
6. Validate: `aws s3api head-object --bucket $CTB --key "$K"` shows `ServerSideEncryption=aws:kms`; SHA-256 of the restored bytes equals the hash recorded when v1 was written (hash on the DR host, delete the scratch file).
7. Cleanup: delete only the synthetic key versions you created, by `VersionId`. A full erase of versions is a DSR activity, not part of the drill.

## Scenario 3: AppConfig bad flag rollback
1. Record state: `aws appconfig list-applications` (find `$APP`), then `aws appconfig list-deployments --application-id <app-id> --environment-id <env-id> --max-results 3`.
2. In staging only, flip `ct_enabled` to `true` through the normal PR/CI path (`docs/operations/feature-flags.md`); nobody edits AppConfig by hand outside CI. Mark the deploy start.
3. Confirm the API picks it up (60 s cache plus the linear deploy step).
4. Roll back while in progress: `aws appconfig stop-deployment --application-id <app-id> --environment-id <env-id> --deployment-number <n>`; or revert the PR and redeploy.
5. Validate from a staging task: `curl http://localhost:2772/applications/$APP/environments/staging/configurations/feature-flags` shows `ct_enabled` false. Record the time taken.
6. Fail-safe: stop the AppConfig sidecar on one staging task only; the API must behave as flags off (no CT endpoints enabled), per the reader's fallback to settings defaults.

## Scenario 4: SQS DLQ redrive for ct_intake jobs
1. Inject: force the staging worker CT handler to fail (ticketed, staging-only env override), enqueue 3 synthetic `ct_intake` jobs (ids only, no pixel data) until they reach `max_receive_count`.
2. Detect: `medilens-$ENV-jobs-dlq-not-empty` fires. Triage per `docs/runbooks/dlq-not-empty.md`.
3. Remove the override, then redrive: `aws sqs start-message-move-task --source-arn <jobs-dlq-arn>`; poll `aws sqs list-message-move-tasks --source-arn <jobs-dlq-arn>`.
4. Validate: DLQ depth 0, the 3 jobs reach a final status, outputs deterministic with no duplicates in the output prefix (handlers are idempotent).

## Scenario 5: GPU worker stuck at scale-to-zero
Design reference `docs/mlops/gpu-serving.md`: ASG min 0, a backlog alarm scales out, an idle alarm scales in. Run only if the gpu-worker module is deployed in staging.
1. Baseline: `aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names $GPU --query 'AutoScalingGroups[0].[MinSize,DesiredCapacity,Instances[].LifecycleState]'`; `aws ecs describe-services --cluster $GPU --services $GPU --query 'services[0].[desiredCount,runningCount]'`
2. Enqueue one synthetic segmentation job; the `$GPU-backlog` alarm should raise desired above 0.
3. If the service stays at 0 or no instance joins (Spot capacity or quota): `aws cloudwatch describe-alarms --alarm-names $GPU-backlog $GPU-idle --query 'MetricAlarms[].[AlarmName,StateValue]'` and `aws autoscaling describe-scaling-activities --auto-scaling-group-name $GPU --max-items 5`.
4. Mitigation (staging): `aws ecs update-service --cluster $GPU --service $GPU --desired-count 1`. An on-demand fallback is a decision to record, not a drill action.
5. Validate: the job completes, output exists under `output/<study_id>/<model_version>/`, then the idle alarm returns desired and the ASG to 0 (record the time). Cold start should be within the 3-8 min design range.
6. Confirm the user-facing state stayed "processing" (not failed) and the DLQ stayed empty.

## Timing sheet (fill during the drill, UTC)
| Mark | Event | Time | Elapsed |
| --- | --- | --- | --- |
| T0 | Incident declared | | 0 |
| T1 | Scenario 1: restore issued / available / validated (reuse drill 1 T2-T5) | | |
| T2 | Scenario 2: delete marker put, then v1 restored and hash matched | | |
| T3 | Scenario 3: bad flag deployed, then flag confirmed off after rollback | | |
| T4 | Scenario 4: DLQ alarm fired, then DLQ depth 0 and jobs final | | |
| T5 | Scenario 5: backlog, instance up, job done, back to 0 | | |

- RTO measured (DB) = drill 1 T5 - T0. RPO measured = T0 - restore point used.
- Proposed per-scenario targets: CT object restore <= 30 min; flag rollback <= 10 min; DLQ redrive to clean <= 60 min; GPU cold start 3-8 min.

## Pass criteria
- DB: all drill 1 criteria, plus donation withdrawals preserved and Alembic head correct.
- CT S3: restored object hash matches, SSE-KMS present, lifecycle rules recorded.
- Flags: flag reads off within target after rollback; fail-safe (sidecar down = off) confirmed.
- DLQ: alarm fired, redrive cleaned the DLQ, no duplicate outputs.
- GPU: scaled out on backlog and back to 0 when idle, or "N/A, not deployed" recorded with an owner and date.
- No prod, no real data, no credentials in the evidence.

## Rollback / cleanup
Drill 1 Rollback applies to the DB instance (disable deletion protection, confirm, delete `$DST` only). Also: remove synthetic CT keys, restore the flag to its prior value, remove the scenario 4 env override, set the GPU service desired count back to 0.

## Evidence to collect
Drill 1 evidence list, plus: `list-object-versions` and `head-object` for the CT key, AppConfig deployment numbers and `stop-deployment` output, DLQ depth before/after, `describe-scaling-activities` excerpt, alarm state history, CloudTrail event ids, findings with owners.

## Risks and open items
- Orthanc (ADR-0007 is Proposed) and its index DB are not covered until deployed; add a scenario then.
- Donation/CT table names, the CT bucket name and the `ct_intake` queue are unconfirmed (VERIFY in Terraform and app code).
- `docs/mlops/` has no drift doc, so there is no drift/model-registry restore scenario yet.

## Results (human run; leave empty until the drill is done)
| Field | Value |
| --- | --- |
| Date / change ticket | |
| Participants | |
| RTO / RPO measured | |
| Scenario outcomes (1-5) | |
| Findings and actions | |

## Related
`docs/runbooks/dr-drill.md`, `docs/runbooks/game-day.md`, `docs/runbooks/dlq-not-empty.md`, `docs/operations/feature-flags.md`, `docs/mlops/gpu-serving.md`, `docs/architecture/adr/0007-imaging-storage.md`.
