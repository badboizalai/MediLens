# Runbook: audit log integrity (SEC-AR-05)

## What it is
Every row in `audit.audit_events` is hash-chained (migration `0011`): `seq` is a gap-free global
order, `prev_hash` is the previous row's `hash`, and
`hash = sha256(canonical JSON of prev_hash, seq, id, at, action, resource_type, resource_id, ip, user_agent, deleted_at)`.
A `BEFORE INSERT` trigger fills these columns for every writer, under a transaction-scoped advisory
lock, so concurrent writers cannot fork the chain. Every `seq` is also claimed in
`audit.audit_seq` (primary key, migration `0013`): the table is partitioned, so this side table is
the global unique index. A writer that reads a stale head (e.g. a `REPEATABLE READ` transaction)
fails with a unique/serialisation error instead of forking the chain; retry it in `READ COMMITTED`.

`actor_id` is deliberately **not** hashed: `identity.erase_user` must pseudonymise it for erasure
requests (Law 91/2025). Only `dsr_definer` may update it; `app_rw`/`app_ro` cannot update or delete
audit rows at all.

## Daily job
```
ENV=<staging|prod> DATABASE_URL=<read-only URL, app_ro is enough> \
  MEDILENS_AUDIT_ANCHOR_BUCKET=<storage module output bucket_names["audit"]> \
  uv run --directory apps/api python -m medilens.modules.audit.infra.integrity
```
1. Refuses to start (exception) outside `ENV=local` when the DB login is a superuser or has
   `BYPASSRLS`, or when `MEDILENS_AUDIT_ANCHOR_BUCKET` is unset. Use `app_ro`.
2. Verifies the whole chain, then compares the newest anchor in the bucket with the chain: the
   row at the anchored `seq` must still exist with the anchored hash.
3. Only if both pass, writes today's anchor `audit-anchors/YYYY-MM-DD.json`
   (`{date, seq, head_hash}`, UTC day) with `If-None-Match: *`; a second run the same day keeps
   the first anchor. The bucket is S3 Object Lock, COMPLIANCE mode (`infra/terraform/modules/storage`,
   default 400 days): nobody, root included, can change or delete an anchor before it expires.

- Exit `0`, prints `audit chain OK: events=N head_seq=S head_hash=H anchor=written|kept|off`.
- Exit `1`, prints `audit chain BROKEN at seq=S reason=R` or
  `audit chain BROKEN: anchor D seq=S does not match the chain`. **This is the alarm.**
Output holds only sequence numbers, reasons and hashes; no PHI.

## Schedule and alarm (Terraform)
`infra/terraform/envs/{staging,prod}/audit-integrity.tf`: EventBridge rule `<env>-audit-integrity-daily`
(`cron(15 18 * * ? *)` = 18:15 UTC, 01:15 Vietnam) starts a one-off Fargate task `<env>-audit-integrity`
(api image, command above, app subnets, api security group, its own task role: S3 list/get/put on `audit-anchors/` + the audit CMK only, no PHI key; logs in the api log group,
stream prefix `audit-integrity`). The rule's role may only `ecs:RunTask` on that task family in this
cluster and `iam:PassRole` that task role and its execution role (not the api roles).
Rule `<env>-audit-integrity-failed` matches the task stopping with a non-zero exit or
`TaskFailedToStart`; alarm `<env>-audit-integrity-failed` (AWS/Events `TriggeredRules`) notifies the
existing alarm SNS topic. A run that never starts at all (rule disabled) raises no alarm: check that
a run exists in the ECS stopped-task list or that `audit-anchors/<today>.json` is in the bucket.
Failure: read the task log, then follow "What to do" below (a non-zero exit with a stack trace, e.g.
DB unreachable, is an ops fault first; `audit chain BROKEN` is a security incident).

## What the alarm means
| reason | meaning |
| --- | --- |
| `hash_mismatch` | Row `S` was changed after it was written (a hashed field was edited). |
| `prev_hash_mismatch` | The row before `S` was deleted, or edited and re-hashed. |
| `seq_gap` | Rows were removed and the rest re-chained without renumbering. |
| anchor does not match | The tail was truncated below the anchored seq, or rows up to it were rewritten and the whole chain re-hashed. Compare with older anchors to bound the time window. |

## What to do
1. Treat as a suspected security incident (SEV2): page security-engineer, open an incident ticket.
   Do not "fix" the rows; the evidence is the broken state.
2. Snapshot the database (RDS manual snapshot) and keep the job output.
3. Find the change: review DB audit / CloudTrail for sessions using `migrator` or a superuser around
   the event time of row `S`; compare with the last good backup (`SELECT ... WHERE seq = S`).
4. If writes by an unknown principal are confirmed, follow the breach procedure (72-hour notice).
5. Close only after the root cause is known; record it in the post-mortem.

## Limits
- Rows written after the last anchor are only protected by the chain itself until the next
  daily anchor; a tamper of that window that re-hashes the tail is not detectable.
- Only the newest anchor is compared each run; older anchors stay in the bucket for forensics.
- The job scans the whole table; switch to verifying from the last anchor when it gets slow.
- All audit writers are serialised until commit; keep audit inserts at the end of transactions.
- Failure events (task stopped non-zero or never started) are also recorded in the log group `/aws/events/<env>-audit-integrity-failed`.

## Owner action
- Before the first live run: create the `app_ro` login, store its SQLAlchemy URL in Secrets Manager and set `audit_integrity_database_url_secret_arn` in the env tfvars.
