#!/usr/bin/env bash
# ZAP API scan against the local API's OpenAPI spec, authenticated via a replacer rule.
# Usage: tests/dast/run_zap.sh [BASE_URL] [OUT_DIR]   (token read from OUT_DIR/token)
set -euo pipefail
BASE=${1:-http://127.0.0.1:8011}
OUT=${2:-/tmp/medilens-dast}
HERE=$(cd "$(dirname "$0")" && pwd)
TOKEN=$(cat "$OUT/token")
mkdir -p "$OUT/zap" && chmod 777 "$OUT/zap"
cp "$HERE/zap-rules.conf" "$OUT/zap/rules.conf"
R='replacer.full_list(0)'
docker run --rm --network host -e PYTHONUNBUFFERED=1 -v "$OUT/zap:/zap/wrk:rw" zaproxy/zap-stable \
  zap-api-scan.py -t "$BASE/openapi.json" -f openapi -c rules.conf -J zap.json -r zap.html -I -d \
  -z "-Xmx1536m -config $R.description=auth -config $R.enabled=true -config $R.matchtype=REQ_HEADER \
-config $R.matchstr=Authorization -config $R.regex=false -config $R.replacement=Bearer\\ $TOKEN"
