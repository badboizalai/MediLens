# DR drill 1: LOCAL REHEARSAL, not the AWS drill

> **LOCAL REHEARSAL — not the AWS drill.** This only proves the restore/verify procedure
> (pg_dump, restore, alembic head, audit chain) on a laptop-sized synthetic database. It says
> nothing about RDS PITR duration, S3 version restore, or the 4 h RTO target. The real drill follows
> `docs/runbooks/dr-drill.md` and is human/deploy-time (status: not yet run).

| Field | Value |
| --- | --- |
| Date | 2026-12-02 |
| Command | `tools/dr/restore_rehearsal.sh` (defaults: 50 users, 500 audit events, synthetic) |
| Environment | local Docker 29.1.3 on WSL2, image `pgvector/pgvector:pg16` |
| Result | PASS |

## Output (verbatim, `uv` venv-creation noise trimmed)
```
[   0s] start source postgres (mlens-dr-215086-src)
[   6s] alembic upgrade head
[   8s] seed synthetic rows (users=50 audit=500)
  source: counts(users audit)=50 500 alembic=0011
  source: audit chain OK: events=500 head_seq=500 head_hash=9e5902b06098d790d02a2bddf0877d2075b43d395de898939366ebc24e009451
[   9s] pg_dump (roles + custom format)
[   9s] destroy source (mlens-dr-215086-src) = simulated loss
[  10s] start fresh postgres (mlens-dr-215086-restored)
[  15s] restore roles + pg_restore
[  17s] verify
  restored: counts(users audit)=50 500 alembic=0011
  restored: audit chain OK: events=500 head_seq=500 head_hash=9e5902b06098d790d02a2bddf0877d2075b43d395de898939366ebc24e009451
elapsed total=18s  loss-to-verified (local RTO analogue)=9s  rows lost (RPO analogue)=0 (dump taken after the last write)
REHEARSAL PASS
```

## Reading it
- Counts, alembic head (`0011`) and audit chain anchor (`head_seq`, `head_hash`) are identical before and after.
- The "RPO analogue 0" is by construction (no writes between dump and loss); it is not an RPO measurement.
- Timings are for ~550 rows on one machine; do not extrapolate to RDS.

## Not covered (needs the AWS drill)
RDS `restore-db-instance-to-point-in-time`, real RTO/RPO, S3 version restore, KMS access, crypto-shred
check against the phi-service key store, cutover.
