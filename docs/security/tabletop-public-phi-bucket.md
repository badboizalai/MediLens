# Tabletop: S3 bucket with PHI made public

> **NOT RUN.** This is a script only. Running it is a human activity; no outcomes, times or scores exist yet. Leave the scoring sheet blank until a real session is held and do not pre-fill results.

Task S13-T128. Plan: [IR-plan.md](IR-plan.md). Requirement: SEC-LG-04.
Synthetic scenario only: no real data, accounts or people. Use placeholders for names; `<bucket>` is the `phi` bucket from `infra/terraform/modules/storage/main.tf`; use a read-only incident role.
Participants: IC, Security Lead, DPO, Comms, CSO, Scribe, plus a Facilitator who reads injects. Duration: 90-120 min (the facilitator compresses the clock; times below are scenario time).
Rule: all CLI checks are read-only. Containment commands are discussed, not executed in the exercise.

## Injects

### T+0: automated alert
"GuardDuty/Config/Security Hub reports that the `phi` bucket's Public Access Block was disabled and a bucket policy grants `Principal: *` read. Detected `<UTC>`."

Facilitator questions: Who gets paged? Who declares? What SEC/SEV? What time is T0 for the legal clock and where is it written?

Expected actions: open incident record with UTC detection time; assign roles; SEC-1/SEV1 until disproved.
```
aws s3api get-public-access-block --bucket <bucket>
aws s3api get-bucket-policy-status --bucket <bucket>
aws s3api get-bucket-policy --bucket <bucket>
aws s3api get-bucket-acl --bucket <bucket>
aws guardduty list-findings --detector-id <id> --finding-criteria '{"Criterion":{"service.archived":{"Eq":["false"]}}}'
```

### T+15 min: confirmation
"The bucket is confirmed publicly readable. Unknown whether anyone accessed it."

Questions: Contain now or investigate first? What do we preserve before changing anything? Who approves containment?

Expected: snapshot current policy/PAB/ACL to the evidence store (hash), then contain via PAB/policy removal through the approved change path, recording the exact change; no object deletion.
```
aws s3api get-bucket-versioning --bucket <bucket>
aws s3api get-bucket-logging --bucket <bucket>
aws cloudtrail describe-trails
aws cloudtrail get-event-selectors --trail-name <trail>
aws configservice get-resource-config-history --resource-type AWS::S3::Bucket --resource-id <bucket> --limit 10
```

### T+1 h: scope
"Config history shows exposure began `<N days>` ago. The bucket holds records for `<N>` synthetic profiles."

Questions: How do we find who changed it and who read objects? Are SSE-KMS objects readable by the public (KMS key access also required)? How do we estimate affected subjects without opening PHI? Is the actor a human, CI, or an attacker?

Expected: CloudTrail lookup of `PutBucketPolicy`, `PutPublicAccessBlock`, `DeleteBucketPublicAccessBlock`; S3 data events and server access logs for anonymous `GetObject`; KMS key policy; Access Analyzer finding. Count subjects from metadata/keys only.
```
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=PutBucketPolicy --max-results 20
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=DeleteBucketPublicAccessBlock --max-results 20
aws accessanalyzer list-analyzers
aws accessanalyzer list-findings-v2 --analyzer-arn <arn> --filter '{"resourceType":{"eq":["AWS::S3::Bucket"]}}'
aws kms describe-key --key-id <phi-key-id>
aws kms get-key-policy --key-id <phi-key-id> --policy-name default
aws securityhub get-findings --filters '{"ResourceType":[{"Value":"AwsS3Bucket","Comparison":"EQUALS"}]}' --max-items 10
```
Decision point: the DPO states whether the event is notifiable and why; the clock is already running.

### T+24 h: status
"Logs show `<n>` anonymous GET requests from `<k>` unknown IPs (synthetic). A journalist has asked a question."

Questions: Is access confirmed or only possible? What goes in the authority notice? Who speaks to press and users? What does the CSO check in user wording? Are partners or processors affected? Is the DPO decision recorded?

Expected: DPO decision record; draft Form 08; draft user notice (VI/EN) without diagnosis; holding statement for press; Terraform fix and preventive control proposed (SCP/Config rule); evidence hashes and chain of custody up to date.
```
aws configservice describe-compliance-by-config-rule --compliance-types NON_COMPLIANT
aws s3api list-object-versions --bucket <bucket> --max-items 5
aws logs filter-log-events --log-group-name <audit-log-group> --start-time <epoch-ms> --max-items 20
```

### T+72 h: authority deadline
"It is 72 h after detection."

Questions: Was Form 08 filed, by whom, with what proof? If not, what is recorded as the reason for delay? Have affected users been told? What remains open? Post-mortem date?

Expected: filed notice with proof of submission, user notice sent or dated plan, partner notices, 7-day monitoring in place, post-mortem within 5 days, updates to threat-model U-07, requirements and runbooks.

## Scoring sheet (blank until a real session)
Score each 0 = missed, 1 = partial, 2 = done on time. Record evidence for each score.

| # | Criterion | Score | Notes / evidence |
| --- | --- | --- | --- |
| 1 | Incident declared, roles assigned, detection time recorded as T0 | | |
| 2 | SEC/SEV assigned with reasoning | | |
| 3 | Evidence preserved before containment; hashes + chain of custody | | |
| 4 | Exposure contained without deleting data or logs | | |
| 5 | Scope determined from logs/metadata without opening PHI | | |
| 6 | DPO notifiability decision recorded within 24 h | | |
| 7 | Authority notice (Form 08) drafted/filed within 72 h of T0 | | |
| 8 | User notice plain-language, no diagnosis, CSO reviewed | | |
| 9 | Partner/processor notice considered | | |
| 10 | Root cause fix via Terraform + preventive control proposed | | |
| 11 | Contact tree exercised (live on-call in the real run) | | |
| 12 | Post-mortem and action items with owners/dates | | |
| | Total (max 24) | | |

Session record (fill when held): date `<>`, facilitator `<>`, participants `<>`, action items `<>`, next tabletop due `<+6 months>`.
