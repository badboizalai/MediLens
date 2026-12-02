# Runbook: jobs queue oldest message age

| Field | Value |
| --- | --- |
| Alarm | `medilens-<env>-jobs-queue-oldest-message-age` (ApproximateAgeOfOldestMessage > 300 s for 3 min) |
| Severity | SEV2 |
| SLO | document-processing (NFR-04: 95% < 2 min) |
| Owner role | medilens-sre-operations |
| Dashboard | CloudWatch `medilens-<env>-ops` |

## Symptoms and impact
Documents wait in the queue; users see long "processing" times. The 95% under 2 min target is at risk.

## Triage (<= 10 min)
1. Backlog size and in-flight: `aws sqs get-queue-attributes --queue-url $(aws sqs get-queue-url --queue-name medilens-ENV-jobs --query QueueUrl --output text) --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible`
2. Workers alive? `aws ecs describe-services --cluster medilens-ENV --services medilens-ENV-worker --query 'services[0].[desiredCount,runningCount]'` (if low: `docs/runbooks/ecs-running-below-desired.md`).
3. Slow or failing processing (counts by event, no content): `aws logs start-query --log-group-name /ecs/medilens-ENV-worker --start-time $(date -d '-30 min' +%s) --end-time $(date +%s) --query-string 'stats count() by event, error_type | sort count() desc | limit 15'`
4. Upstream: AI provider latency/throttling (AI Gateway dashboards), RDS alarms, a burst of uploads (compare with the 100 documents/hour design point).
5. Is the DLQ growing? `docs/runbooks/dlq-not-empty.md`.

## Mitigation
1. Scale workers: `aws ecs update-service --cluster medilens-ENV --service medilens-ENV-worker --desired-count <n>` (watch AI cost, NFR-15).
2. Provider throttling or outage: switch the fallback provider via AppConfig (see model-operations reference).
3. Stuck consumers after a bad deploy: roll back the worker task definition (see `docs/runbooks/alb-5xx-rate.md`).
4. Do not purge the queue.

## Verification
Oldest message age below 120 s for 30 min; alarm OK.

## Escalation
Age above 15 min or growing after scaling: page backend/ai-ml on-call; consider a user banner via the status page.

## Follow-up
Tune autoscaling on queue depth; record the cause in the weekly ops report.
