#!/usr/bin/env bash
# Build apps/web and serve the standalone production server (R11-D01). Usage: serve-prod.sh [port]
set -euo pipefail
cd "$(dirname "$0")/../../apps/web"
pnpm build
s=$(dirname "$(find .next/standalone -name server.js -not -path '*/node_modules/*' | head -1)")
# output: 'standalone' rejects `next start`; copy static assets next to server.js, as the Dockerfile does.
mkdir -p "$s/.next"
cp -r .next/static "$s/.next/"
[ ! -d public ] || cp -r public "$s/"
# Plain-http local serving: drop upgrade-insecure-requests (read per request by middleware) or WebKit never hydrates.
CSP_UPGRADE_INSECURE=0 PORT=${1:-3000} HOSTNAME=localhost exec node "$s/server.js"
