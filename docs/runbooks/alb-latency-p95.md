# Runbook: ALB latency p95

| Field | Value |
| --- | --- |
| Alarm | `medilens-<env>-alb-latency-p95` (p95 TargetResponseTime above threshold, default 0.6 s, for 10 min) |
| Severity | SEV3 (ticket); page if p95 > 2 s |
| SLO | api-latency (NFR-02: read p95 <= 300 ms) |
| Owner role | medilens-sre-operations; slow queries: medilens-backend-engineer |
| Dashboard | CloudWatch `medilens-<env>-ops` |

## Symptoms and impact
Pages load slowly; uploads and the viewer feel sluggish. No data loss.

## Triage (<= 5 min)
1. Recent deploy or traffic spike? `aws ecs describe-services --cluster medilens-ENV --services medilens-ENV-api --query 'services[0].deployments'`; check RequestCount on the dashboard.
2. API CPU/memory: `aws cloudwatch get-metric-statistics --namespace AWS/ECS --metric-name CPUUtilization --dimensions Name=ClusterName,Value=medilens-ENV Name=ServiceName,Value=medilens-ENV-api --start-time $(date -u -d '-1 hour' +%FT%TZ) --end-time $(date -u +%FT%TZ) --period 300 --statistics Average`
3. Database: `docs/runbooks/rds-cpu-high.md`. Top slow endpoints (route names only):
   `aws logs start-query --log-group-name /ecs/medilens-ENV-api --start-time $(date -d '-30 min' +%s) --end-time $(date +%s) --query-string 'stats pct(duration_ms,95) as p95, count() by route | sort p95 desc | limit 10'`

## Mitigation
1. Scale the API: `aws ecs update-service --cluster medilens-ENV --service medilens-ENV-api --desired-count <n>`.
2. Rollback a regressing deploy (see `docs/runbooks/alb-5xx-rate.md`).
3. Slow query: open a backend ticket with the route and query shape (no parameters, no data).

## Verification
p95 below threshold for 30 min.

## Escalation
p95 above 2 s for 30 min: SEV2 and page backend on-call.

## Follow-up
Add or fix indexes/caching; re-run the k6 read-latency test.
