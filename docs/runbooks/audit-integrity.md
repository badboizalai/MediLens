# Runbook: audit log integrity (SEC-AR-05)

## What it is
Every row in `audit.audit_events` is hash-chained (migration `0011`): `seq` is a gap-free global
order, `prev_hash` is the previous row's `hash`, and
`hash = sha256(canonical JSON of prev_hash, seq, id, at, action, resource_type, resource_id, ip, user_agent, deleted_at)`.
A `BEFORE INSERT` trigger fills these columns for every writer, under a transaction-scoped advisory
lock, so concurrent writers cannot fork the chain.

`actor_id` is deliberately **not** hashed: `identity.erase_user` must pseudonymise it for erasure
requests (Law 91/2025). Only `dsr_definer` may update it; `app_rw`/`app_ro` cannot update or delete
audit rows at all.

## Daily job
```
DATABASE_URL=<read-only URL, app_ro is enough> \
  uv run --directory apps/api python -m medilens.modules.audit.infra.integrity
```
- Exit `0`, prints `audit chain OK: events=N head_seq=S head_hash=H`. Keep this line (log
  retention): it is the anchor for the next run.
- Exit `1`, prints `audit chain BROKEN at seq=S reason=R`. **This is the alarm.**
Output holds only sequence numbers, reasons and hashes; no PHI.

## What the alarm means
| reason | meaning |
| --- | --- |
| `hash_mismatch` | Row `S` was changed after it was written (a hashed field was edited). |
| `prev_hash_mismatch` | The row before `S` was deleted, or edited and re-hashed. |
| `seq_gap` | Rows were removed and the rest re-chained without renumbering. |

Also treat it as an alarm when `head_seq` or `head_hash` today is lower than, or differs at the
same seq from, yesterday's anchor: the chain cannot see a truncated tail by itself.

## What to do
1. Treat as a suspected security incident (SEV2): page security-engineer, open an incident ticket.
   Do not "fix" the rows; the evidence is the broken state.
2. Snapshot the database (RDS manual snapshot) and keep the job output.
3. Find the change: review DB audit / CloudTrail for sessions using `migrator` or a superuser around
   the event time of row `S`; compare with the last good backup (`SELECT ... WHERE seq = S`).
4. If writes by an unknown principal are confirmed, follow the breach procedure (72-hour notice).
5. Close only after the root cause is known; record it in the post-mortem.

## Limits
- Anyone able to rewrite every row after `S` and recompute hashes can only be caught by the anchor
  comparison above (later: export the daily head to S3 Object Lock).
- The job scans the whole table; switch to verifying from the last anchor when it gets slow.
- All audit writers are serialised until commit; keep audit inserts at the end of transactions.
