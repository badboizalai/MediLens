# Playwright matrix run in docker, 2026-12-05 (R11-04, closes R10-D03)

Host: WSL2, 32 CPU, ~15 GB RAM shared with other agents; docker without sudo. Synthetic data, API mocked per test; no `make up`. Worktree of `origin/main` @ e9672a8.

## Command (reproducible)
```
make e2e-docker          # E2E_PROJECTS / E2E_WORKERS / E2E_PORT / E2E_PW_IMAGE overridable
```
It starts the production standalone server (`tests/e2e/serve-prod.sh 3100`) on the host with the synthetic Auth.js env from `playwright.config.ts`, then per project runs
```
docker run --rm --network host --ipc=host --user "$(id -u):$(id -g)" -e HOME=/tmp -e NODE_PATH=/work/apps/web/node_modules \
  -e E2E_BASE_URL=http://localhost:3100 -v "$PWD":/work -w /work mcr.microsoft.com/playwright:v1.55.1-noble \
  apps/web/node_modules/.bin/playwright test -c tests/e2e/playwright.config.ts --project=<p> --workers=4
```
`--user` keeps files non-root (checked: none root-owned afterwards). `NODE_PATH` is needed because `@playwright/test` is only installed under `apps/web`. Image tag must equal the `@playwright/test` version (1.55.1).

## Results (retries 0, 35 tests per project = 4 flows + 24 axe + 7 keyboard)

| project | passed | failed | time |
|---|---|---|---|
| chromium (control) | 35 | 0 | 1.0 m |
| firefox | 35 | 0 | 41.6 s |
| webkit | 35 | 0 | 1.1 m |
| android-pixel7 | 35 | 0 | 54.3 s |
| ios-iphone14 | 35 | 0 | 1.3 m |
| **total** | **175** | **0** | |

Axe: 24/24 per project, `serious/critical=0` on all 12 routes x EN/VI in every engine. R10-D01/D02 (stale copy) were already fixed on main: chromium now 35/35 (R10: 33/35).

## Earlier attempts in the same session (kept for honesty)
1. All 5 projects at once, default workers (about 5 x CPU/2, dev server on port 3000): 172/175 pass; the 3 failures were TC-E2E-01 on firefox, webkit, ios-iphone14. Re-running those two engines alone: pass.
2. Same again after the first run: 157/175, 18 failures on all engines incl. chromium, errors `page.goto: Test timeout of 60000ms` and 5 s `expect` timeouts (first-compile of dev routes). Host memory was nearly exhausted (467 MB free) with other agents running.

Triage: environment/load flake (single Next dev server compiling routes on demand + many workers + memory pressure), not an engine-specific defect: failures hit chromium too, were non-deterministic, and pass in isolation and with `--workers=4` per project. Mitigation: the make target runs one project at a time with 4 workers. No product code or test changed; no real defect found, so no regression test added.

## Not covered / follow-ups
- Dev-server flakiness under parallel load would also hit CI; a `next build && next start` webServer would be steadier (not done, config change outside this task's need).
- Linux WebKit build is not branded Safari; no real iOS/Android devices.
- Retries are 0 locally, so a single flake would show; repeat runs for a flake rate were not done beyond the three above.

## R11-D01 note
Both the Playwright `webServer` and `make e2e-docker` now run `tests/e2e/serve-prod.sh [port]`: `next build`, copy `.next/static` and `public` beside the standalone `server.js` (`output: standalone` rejects `next start`), then `node server.js`. `reuseExistingServer` is unchanged. The make readiness wait is 10 min (build included).
Verified (docker image, 4 workers): chromium 35/35 twice; firefox 35/35 once.
Known gap: webkit 20/35 (15 fail, repeatable) against the production server. The prod CSP carries `upgrade-insecure-requests` (`apps/web/next.config.headers.mjs`), so WebKit upgrades `http://localhost` scripts to https and hydration never runs ("Error performing TLS handshake"). Not a test defect; needs a product/config decision (for example omit the directive when serving plain http for e2e), so webkit stays on the dev server until then.

R11-D04: fixed. `CSP_UPGRADE_INSECURE=0` (read per request in middleware, set by `tests/e2e/serve-prod.sh`) omits `upgrade-insecure-requests`; production keeps it by default.
