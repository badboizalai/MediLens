# tools/dr

`restore_rehearsal.sh`: **local** restore rehearsal. It is not the AWS drill (see `docs/runbooks/dr-drill.md`).

What it does: starts a throwaway `pgvector/pgvector:pg16` container (name `mlens-dr-<pid>-src`,
random loopback port), runs `alembic upgrade head`, seeds synthetic rows, `pg_dump`s (roles + custom
format), removes the container, starts a fresh one (`...-restored`), restores, and checks row
counts, alembic head and the audit chain (`medilens.modules.audit.infra.integrity`). Prints
per-step elapsed seconds; both containers and the temp dir are removed on exit (also on failure).

```
tools/dr/restore_rehearsal.sh            # needs docker + uv; ~20 s
SEED_USERS=5000 SEED_AUDIT=50000 tools/dr/restore_rehearsal.sh   # larger synthetic set
```
Exit 0 = pass, 1 = mismatch, 2 = docker unavailable. It never touches the compose stack
(`infra/docker-compose.yml`, project `medilens`) or any real data; the password is a fixed
throwaway and the port is bound to 127.0.0.1 only.
