# edge-security

WAFv2 (REGIONAL) web ACL on the ALB, plus account-level detective controls: Security Hub (AWS FSBP + CIS 1.4.0), GuardDuty (S3 protection) and an AWS Config recorder. Plan D115.

- Web ACL rules: rate-based per IP (`rate_limit`, default 2000 / 5 min), then AWS managed Common, KnownBadInputs, SQLi and IpReputation groups.
- WAF logs go to a KMS-encrypted log group (`aws-waf-logs-*`, `log_retention_days`); `authorization` and `cookie` headers are redacted.
- Config delivers to a dedicated bucket (public access blocked, versioned, SSE-S3, lifecycle expiry, TLS-only). Only one recorder exists per region per account; import an existing one if present.
- Security Hub, GuardDuty and Config are account-wide: apply once per account/region.

## Deploy-time checks (human, not claimed here)
- Security Hub security score is at least 90% after the first full evaluation (allow about 24 h); triage failed FSBP/CIS controls.
- Review WAF sampled requests/logs for false positives before relying on blocking.

Never run `terraform apply` from an agent session.
