#!/usr/bin/env bash
# LOCAL restore rehearsal (S13-T129). NOT the AWS drill: see docs/runbooks/dr-drill.md.
# Throwaway postgres -> alembic migrate -> synthetic seed -> pg_dump -> destroy -> restore into a
# fresh container -> verify counts + alembic head + audit chain. Touches only its own containers.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IMAGE="${PG_IMAGE:-pgvector/pgvector:pg16}"
RUN="mlens-dr-$$"
SRC="$RUN-src"
DST="$RUN-restored"
WORK="$(mktemp -d)"
PW="dr_rehearsal_only"
SEED_USERS="${SEED_USERS:-50}"
SEED_AUDIT="${SEED_AUDIT:-500}"

command -v docker >/dev/null || { echo "docker not available: cannot rehearse" >&2; exit 2; }
docker info >/dev/null 2>&1 || { echo "docker daemon not reachable: cannot rehearse" >&2; exit 2; }

cleanup() { docker rm -f "$SRC" "$DST" >/dev/null 2>&1 || true; rm -rf "$WORK"; }
trap cleanup EXIT

T0=$SECONDS
step() { printf '[%4ss] %s\n' "$((SECONDS - T0))" "$*"; }

start_pg() { # name -> prints host port (random, loopback only)
  docker run -d --name "$1" -e POSTGRES_USER=medilens -e POSTGRES_PASSWORD="$PW" \
    -e POSTGRES_DB=medilens -p 127.0.0.1::5432 "$IMAGE" >/dev/null
  # the entrypoint restarts postgres once after init; wait for a real TCP query to succeed
  until docker exec "$1" psql -h 127.0.0.1 -U medilens -d medilens -Atc 'select 1' >/dev/null 2>&1; do sleep 1; done
  docker port "$1" 5432/tcp | head -1 | sed 's/.*://'
}
psql_in() { docker exec -i "$1" psql -v ON_ERROR_STOP=1 -U medilens -d medilens -Atq; }
url() { echo "postgresql+psycopg://medilens:$PW@127.0.0.1:$1/medilens"; }
counts() { # container -> users + audit rows
  psql_in "$1" <<<"select (select count(*) from identity.users) || ' ' || (select count(*) from audit.audit_events);"
}
head_rev() { psql_in "$1" <<<"select version_num from public.alembic_version;"; }
chain() { (cd "$ROOT" && DATABASE_URL="$(url "$1")" uv run --directory apps/api python -m medilens.modules.audit.infra.integrity); }

step "start source postgres ($SRC)"
SPORT=$(start_pg "$SRC")
step "alembic upgrade head"
(cd "$ROOT" && DATABASE_URL="$(url "$SPORT")" uv run --directory apps/api alembic upgrade head >/dev/null)
step "seed synthetic rows (users=$SEED_USERS audit=$SEED_AUDIT)"
psql_in "$SRC" <<SQL
insert into identity.users (external_sub) select 'synthetic-' || g from generate_series(1, $SEED_USERS) g;
insert into audit.audit_events (action, resource_type) select 'synthetic.rehearsal', 'synthetic' from generate_series(1, $SEED_AUDIT);
SQL
BEFORE_COUNTS=$(counts "$SRC"); BEFORE_HEAD=$(head_rev "$SRC")
BEFORE_CHAIN=$(chain "$SPORT")
echo "  source: counts(users audit)=$BEFORE_COUNTS alembic=$BEFORE_HEAD"
echo "  source: $BEFORE_CHAIN"

step "pg_dump (roles + custom format)"
docker exec "$SRC" pg_dumpall -U medilens --roles-only >"$WORK/roles.sql"
docker exec "$SRC" pg_dump -U medilens -Fc medilens >"$WORK/medilens.dump"
LOSS_MARK=$SECONDS
step "destroy source ($SRC) = simulated loss"
docker rm -f "$SRC" >/dev/null

step "start fresh postgres ($DST)"
DPORT=$(start_pg "$DST")
step "restore roles + pg_restore"
# the 'medilens' role already exists in the fresh cluster: that one error is expected
docker exec -i "$DST" psql -U medilens -d medilens -q <"$WORK/roles.sql" >/dev/null 2>&1 || true
docker exec -i "$DST" pg_restore -U medilens -d medilens --clean --if-exists --no-owner \
  <"$WORK/medilens.dump" >/dev/null 2>"$WORK/restore.err" \
  || { echo "pg_restore reported errors (first lines):"; head -5 "$WORK/restore.err"; }

step "verify"
AFTER_COUNTS=$(counts "$DST"); AFTER_HEAD=$(head_rev "$DST"); AFTER_CHAIN=$(chain "$DPORT")
echo "  restored: counts(users audit)=$AFTER_COUNTS alembic=$AFTER_HEAD"
echo "  restored: $AFTER_CHAIN"
RTO=$((SECONDS - LOSS_MARK))
FAIL=0
[ "$BEFORE_COUNTS" = "$AFTER_COUNTS" ] || { echo "FAIL: row counts differ"; FAIL=1; }
[ "$BEFORE_HEAD" = "$AFTER_HEAD" ] || { echo "FAIL: alembic head differs"; FAIL=1; }
[ "$BEFORE_CHAIN" = "$AFTER_CHAIN" ] || { echo "FAIL: audit chain anchor differs"; FAIL=1; }
echo "elapsed total=$((SECONDS - T0))s  loss-to-verified (local RTO analogue)=${RTO}s  rows lost (RPO analogue)=0 (dump taken after the last write)"
if [ "$FAIL" = 0 ]; then echo "REHEARSAL PASS"; else echo "REHEARSAL FAIL"; exit 1; fi
