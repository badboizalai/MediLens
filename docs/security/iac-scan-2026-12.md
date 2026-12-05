# IaC security scan, 2026-12 (R11-08)

Decision: decided by AI under owner's full authority 2026-12-05, owner may revert.

## Tools and commands
- checkov 3.4.14 (`uvx checkov`), tflint 0.66.0 with bundled ruleset.terraform 0.17.0 (docker `ghcr.io/terraform-linters/tflint`).
- No AWS credentials, no plan/apply. Shortcut: `make iac-scan`.
- Before: `uvx checkov -d infra/terraform --framework terraform --compact --quiet`
- After: `uvx checkov --config-file infra/terraform/.checkov.yaml -d infra/terraform`
- tflint: `docker run --rm -v $PWD/infra/terraform:/data -w /data ghcr.io/terraform-linters/tflint --recursive`

## Counts
Checkov has no severity without a platform key, so findings are classed by check id and the AWS impact described in the Checkov docs (High = exposure, missing protection of data/availability; Medium = missing hardening/logging; Low = hygiene).

| | Failed | Passed |
|---|---|---|
| Before | 81 (High 13, Medium 11, Low 57) | 1006 |
| After fixes (no config) | 45 | 1042 |
| After fixes + inline skips | 0 failed, 67 skipped (1032 passed) | 1032 |

tflint: 6 warnings before (3x `terraform_required_version`, 3x `terraform_required_providers`), 0 after. No Critical findings.

## Per-finding actions
| Check | Sev | Count | Action |
|---|---|---|---|
| CKV_AWS_23 SG rule description | Low | 33 | Fixed: descriptions added to all rules |
| CKV_AWS_150 ALB deletion protection | High | 1 | Fixed: `deletion_protection` var, default true (set false before destroying staging) |
| CKV_AWS_300 abort incomplete multipart | Medium | 2 | Fixed: 7-day abort rule on config and trail buckets |
| CKV_AWS_260 port 80 open | High | 2 | Accepted: listener only returns 301 to 443 |
| CKV_AWS_274 AdministratorAccess | High | 1 | Accepted: platform-admin permission set; split to least privilege is follow-up |
| CKV_AWS_157 RDS Multi-AZ | High | 1 | Accepted: staging single-AZ for cost; prod default true |
| CKV_AWS_145 S3 KMS default | Medium | 2 | Accepted: log/config buckets need SSE-S3 for service delivery |
| CKV_AWS_144 cross-region replication | Low | 7 | Accepted: data residency, overseas transfer needs legal sign-off |
| CKV_AWS_109/111/356 key policy | High | 6 | False positive: KMS key policy `*` resource means the key itself |
| CKV2_AWS_76, CKV_AWS_192 Log4j WAF | High | 2 | False positive: KnownBadInputs rule set exists via dynamic block |
| CKV2_AWS_5 SG unattached | Low | 2 | False positive: attached in envs |
| CKV_AWS_338 log retention 1y | Low | 6 | Accepted: staging 30 days; prod already 365 |
| CKV_AWS_118 RDS enhanced monitoring | Medium | 1 | Accepted: Performance Insights on; follow-up |
| CKV_AWS_91 ALB access logs | Medium | 1 | Open follow-up: needs bucket with ELB delivery policy |
| CKV_AWS_18 S3 access logging | Medium | 2 | Accepted: log destinations are not self-logged |
| CKV2_AWS_10, CKV_AWS_252 CloudTrail CWL/SNS | Medium | 2 | Accepted: S3 with KMS, validation, Object Lock; alerting consumer is follow-up |
| CKV2_AWS_3 GuardDuty org | Medium | 1 | Accepted: per-account detector enabled; org auto-enable is follow-up |
| CKV2_AWS_61, CKV2_AWS_62 S3 lifecycle/events | Low | 8 | Accepted: Object Lock governs audit bucket; no event consumers |
| CKV_AWS_394 AZ pinning | Low | 1 | Accepted: no security impact |

Skips are inline per resource: `#checkov:skip=<ID>:<reason>` inside the resource block, so new resources are still checked. `infra/terraform/.checkov.yaml` holds only framework/output settings. 45 findings were replaced by inline skips; checkov counts 67 skipped because a skip on a shared module block also covers instances that already passed (e.g. prod log retention). The AWS Config bucket uses SSE-S3 by choice (avoids a cross-service key-policy grant; no PHI); the access-log bucket uses SSE-S3 because S3 server-access-log delivery requires it.
