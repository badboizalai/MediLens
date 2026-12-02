#!/usr/bin/env bash
# schemathesis fuzz of the local API, authenticated as a synthetic user. 25 examples per operation.
# Usage: tests/dast/run_fuzz.sh [BASE_URL] [OUT_DIR]   (token read from OUT_DIR/token)
set -euo pipefail
BASE=${1:-http://127.0.0.1:8011}
OUT=${2:-/tmp/medilens-dast}
mkdir -p "$OUT/schemathesis"
uvx --from schemathesis==4.34.4 schemathesis run "$BASE/openapi.json" \
  --url "$BASE" --checks all --max-examples 25 --seed 117 --workers 1 \
  -H "Authorization: Bearer $(cat "$OUT/token")" \
  --report junit --report-dir "$OUT/schemathesis"
