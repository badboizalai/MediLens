#!/usr/bin/env bash
# schemathesis fuzz of the local API, authenticated as one synthetic actor. 25 examples per operation.
# Usage: tests/dast/run_fuzz.sh [BASE_URL] [OUT_DIR] [ACTOR]   ACTOR = a (default) | b | admin
# Token: OUT_DIR/token_ACTOR. If seed.py wrote OUT_DIR/fuzz-ACTOR.toml, path ids are pinned to it.
set -euo pipefail
BASE=${1:-http://127.0.0.1:8011}
OUT=${2:-/tmp/medilens-dast}
ACTOR=${3:-a}
CFG=()
[[ -f "$OUT/fuzz-$ACTOR.toml" ]] && CFG=(--config-file "$OUT/fuzz-$ACTOR.toml")
mkdir -p "$OUT/schemathesis-$ACTOR"
uvx --from schemathesis==4.34.4 schemathesis "${CFG[@]}" run "$BASE/openapi.json" \
  --url "$BASE" --checks all --max-examples 25 --seed 117 --workers 1 \
  -H "Authorization: Bearer $(cat "$OUT/token_$ACTOR")" \
  --report junit --report-dir "$OUT/schemathesis-$ACTOR"
