# ADR-0010: Snapshot-sharing SCP and worker egress allowlist (F5)

- **Status:** AI-decided under owner's full authority 2026-12-06, owner may revert
- **Date:** 2026-12-06
- **Deciders:** Security Engineer + Cloud/DevOps Engineer (AI, R15-01)
- **Related:** finding F5 in `docs/security/sec-traceability.md`; SEC-DP-07, SEC-AR-03, SEC-AP-06

## Decision
1. **SEC-DP-07.** New SCP `infra/terraform/org/scp/deny-snapshot-sharing.json` denies `rds:ModifyDBSnapshotAttribute`, `rds:ModifyDBClusterSnapshotAttribute`, `ec2:ModifySnapshotAttribute`, `ec2:ModifyImageAttribute`. Sharing is the only way a snapshot reaches another account; the copy then runs in the destination account where our SCPs do not apply, so denying the share is the control. Attached to all three OUs like the other SCPs (simplest wiring; no workload needs sharing). Alternative considered: prod OU only, which needs a separate attachment path for no benefit.
2. **SEC-AR-03.** Already true in code (`aws_route_table.worker` has no `aws_route`); only a static test was added.
3. **SEC-AP-06.** The worker SG has no inline rules, so Terraform strips the default allow-all. Added two explicit egress rules in `modules/network`: tcp 443 to the vpce SG and tcp 443 to the S3 gateway prefix list. Env-level rules (database, etc.) stay in `envs/*`.

## Consequences
- Break-glass snapshot sharing needs an SCP change by the owner.
- Tests are static text checks; they do not prove the applied account state (no plan/apply was run).
