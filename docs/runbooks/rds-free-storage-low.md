# Runbook: RDS free storage low

| Field | Value |
| --- | --- |
| Alarm | `medilens-<env>-rds-free-storage-low` (FreeStorageSpace below threshold, default 5 GiB) |
| Severity | SEV3; SEV2 below 1 GiB |
| SLO | pipeline-durability (NFR-06, NFR-07) |
| Owner role | medilens-sre-operations |
| Dashboard | CloudWatch `medilens-<env>-ops` |

## Symptoms and impact
When storage is full the database stops accepting writes: uploads and pipeline results fail. Storage autoscaling (`max_allocated_storage`) may already be growing the volume; this alarm means headroom is shrinking.

## Triage (<= 15 min)
1. Current state: `aws rds describe-db-instances --db-instance-identifier medilens-ENV --query 'DBInstances[0].[AllocatedStorage,MaxAllocatedStorage,DBInstanceStatus]'`
2. Free space trend: `aws cloudwatch get-metric-statistics --namespace AWS/RDS --metric-name FreeStorageSpace --dimensions Name=DBInstanceIdentifier,Value=medilens-ENV --start-time $(date -u -d '-24 hours' +%FT%TZ) --end-time $(date -u +%FT%TZ) --period 3600 --statistics Minimum`
3. Growth source: WAL/replication slots or logs (`aws cloudwatch get-metric-statistics ... --metric-name TransactionLogsDiskUsage`), a large table (ask backend for relation sizes: `SELECT relname, pg_total_relation_size(oid) FROM pg_class ORDER BY 2 DESC LIMIT 10;` returns names and sizes only), or a runaway job (audit/outbox backlog).

## Mitigation
1. If autoscaling is at its ceiling, raise `max_allocated_storage` or `allocated_storage` via a Terraform PR (emergency change if below 1 GiB; storage cannot shrink later).
2. Outbox/audit backlog: clear the consumer stall first (see `docs/runbooks/dlq-not-empty.md`).
3. Never delete rows or drop tables to free space without a recorded decision from the backend owner and, for audit data, the security officer.

## Verification
Free space above 2x threshold and trend flat; alarm OK.

## Escalation
Below 1 GiB or instance status `storage-full`: SEV1/SEV2 and page cloud-devops. Restore plans follow `.claude/skills/medilens-sre-operations/references/dr-plan.md`.

## Follow-up
Capacity forecast in the monthly report; retention policy review with data-engineer.
