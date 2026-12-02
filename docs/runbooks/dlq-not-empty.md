# Runbook: DLQ not empty

| Field | Value |
| --- | --- |
| Alarms | `medilens-<env>-jobs-dlq-not-empty`, `medilens-<env>-api-events-dlq-not-empty` (visible messages > 0) |
| Severity | SEV3 (ticket); SEV2 if depth grows or documents are stuck for users |
| SLO | pipeline-durability (NFR-06, NFR-04) |
| Owner role | medilens-sre-operations; fixes: medilens-backend-engineer |
| Dashboard | CloudWatch `medilens-<env>-ops` |

## Symptoms and impact
Messages exhausted their retries. jobs DLQ: documents did not finish processing. api-events DLQ: worker results were not applied, so a document may stay in `processing` in the UI. Messages carry ids only (ADR-0005, no PHI); keep it that way.
Set `Q` to `medilens-ENV-jobs-dlq` or `medilens-ENV-api-events-dlq`.

## Triage (<= 15 min)
1. Depth: `aws sqs get-queue-attributes --queue-url $(aws sqs get-queue-url --queue-name Q --query QueueUrl --output text) --attribute-names ApproximateNumberOfMessages`
2. Peek one message without deleting (ids only; do not paste the body into tickets beyond the job/document id): `aws sqs receive-message --queue-url <url> --max-number-of-messages 1 --visibility-timeout 0`
3. Find the failure by job id (never by patient fields): `aws logs start-query --log-group-name /ecs/medilens-ENV-worker --start-time $(date -d '-6 hours' +%s) --end-time $(date +%s) --query-string 'fields @timestamp, event, error_type | filter job_id="<job-id>" | sort @timestamp asc'` (use `/ecs/medilens-ENV-api` for the events DLQ).
4. Classify: poison input (corrupt/rejected file), bug after a deploy, or dependency outage (AI provider, RDS, KMS).

## Mitigation
1. Dependency outage or fixed bug: redrive once the cause is fixed: `aws sqs start-message-move-task --source-arn <dlq-arn>` (destination defaults to the original source queue). Watch the DLQ and the queue age alarm.
2. Poison message: mark the document failed through the application path (support tooling or backend ticket) so the user sees a clear status; then purge only that message with its receipt handle: `aws sqs delete-message --queue-url <dlq-url> --receipt-handle <handle>`. Never purge the whole DLQ without a recorded decision.
3. Do not edit message bodies by hand.

## Verification
DLQ depth 0 and affected documents reach a final status. Alarm back to OK.

## Escalation
More than 10 messages or growing: SEV2, page backend on-call. Messages that appear to contain record content: medilens-security-engineer now (possible PHI exposure).

## Follow-up
Backend ticket with the failing job ids and error type; add a regression test; update this runbook.
