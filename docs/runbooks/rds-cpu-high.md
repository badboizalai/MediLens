# Runbook: RDS CPU high

| Field | Value |
| --- | --- |
| Alarm | `medilens-<env>-rds-cpu-high` (CPUUtilization > 80% for 15 min) |
| Severity | SEV3; SEV2 if latency or 5xx alarms also fire |
| SLO | api-latency (NFR-02) |
| Owner role | medilens-sre-operations; queries: medilens-backend-engineer |
| Dashboard | CloudWatch `medilens-<env>-ops` |

## Symptoms and impact
Slow API responses and slow workers; connection exhaustion in the worst case.

## Triage (<= 15 min)
1. Trend: `aws cloudwatch get-metric-statistics --namespace AWS/RDS --metric-name CPUUtilization --dimensions Name=DBInstanceIdentifier,Value=medilens-ENV --start-time $(date -u -d '-3 hours' +%FT%TZ) --end-time $(date -u +%FT%TZ) --period 300 --statistics Average Maximum`
2. Connections: same command with `--metric-name DatabaseConnections`.
3. Top SQL via Performance Insights (metrics only, statements are normalised; do not export parameter values): `aws pi get-resource-metrics --service-type RDS --identifier <db-resource-id> --metric-queries '[{"Metric":"db.load.avg","GroupBy":{"Group":"db.sql_tokenized","Limit":5}}]' --start-time $(date -u -d '-1 hour' +%FT%TZ) --end-time $(date -u +%FT%TZ) --period-in-seconds 60` (resource id: `aws rds describe-db-instances --db-instance-identifier medilens-ENV --query 'DBInstances[0].DbiResourceId'`).
4. Correlate with a deploy, migration or an upload burst.

## Mitigation
1. Heavy migration or batch job: pause it.
2. Runaway query: ask backend to fix; as a last resort terminate the session via the DB admin path (break-glass, recorded).
3. Sustained load: scale the instance class through a Terraform PR (normal change; emergency if SEV2). Reduce worker concurrency meanwhile (`aws ecs update-service ... --desired-count <n>`).

## Verification
CPU below 60% for 30 min; latency alarm OK.

## Escalation
CPU at 100% with errors: SEV2, page backend on-call and cloud-devops.

## Follow-up
Index/query ticket; capacity review in the monthly report.
