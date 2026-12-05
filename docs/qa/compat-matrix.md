# Compatibility matrix (NFR-17)

NFR-17: last 2 versions of Chrome, Safari, Firefox, Edge; iOS 16+, Android 10+ (plan section 16.1). Playwright projects in `tests/e2e/playwright.config.ts` approximate this with engines and device profiles. Status below comes from the R11-04 run (Playwright 1.55.1, API mocked with `page.route`, synthetic data). Edge is covered by the Chromium engine, not run as a branded browser.

| Project | Engine / profile | Result (35 tests: 4 flow + 24 axe + 7 keyboard) |
| --- | --- | --- |
| chromium | Desktop Chrome | 35/35 pass |
| firefox | Desktop Firefox | 35/35 pass |
| webkit | Desktop Safari | 35/35 pass |
| android-pixel7 | Pixel 7 (Chromium emulation) | 35/35 pass |
| ios-iphone14 | iPhone 14 (WebKit emulation) | 35/35 pass |

Run R11-04 (2026-12-05): `make e2e-docker` = Playwright 1.55.1 in `mcr.microsoft.com/playwright:v1.55.1-noble`, one project at a time, `--workers=4`, retries 0, API mocked, synthetic data. Details and the earlier flaky run: `e2e-matrix-run-2026-12.md`. The earlier "WebKit not run" status (missing host libs) is resolved by the image.

## Flows
- TC-E2E-01: PNG upload, progress to ready, review; confirm button disabled while a low-confidence field is unchecked (BR-012); stale-client confirm returns 422 with `field_ids` and the UI lists them; confirm succeeds on retry.
- TC-E2E-02: another user's document id returns 404; review and progress show a neutral not-found/error state, no fields, no "ready" link.
- TC-E2E-03: unsupported file type and server-rejected document both show guidance and an "Upload again" path.

## How to run
```
pnpm install
make e2e-docker                                        # all 5 projects in the official Playwright image; no sudo, no host browsers
# or on a host that has the browsers/libs:
npx --yes playwright install chromium firefox webkit   # browsers, once
make e2e                                               # all projects; starts the web dev server itself
pnpm --filter @medilens/web e2e --project=firefox      # one project
E2E_BASE_URL=https://staging.example pnpm --filter @medilens/web e2e   # skip own server
```
The config sets a synthetic `AUTH_SECRET` and dummy OIDC values; the session is a minted Auth.js JWT (`tests/e2e/fixtures/session.ts`). The API is fully mocked (`fixtures/api.ts`), so no backend is needed.

## Gaps
- WebKit engine runs in the Linux image (WebKitGTK-based Playwright build), not branded Safari on macOS/iOS.
- Branded Edge and Safari, real iOS 16 / Android 10 devices, and "last 2 versions" are not covered; consider BrowserStack before beta.
- API is mocked, so contract drift is caught only by the API contract tests, not here.
- CI wiring (not done, no workflow changes in this PR): a job running `pnpm install --frozen-lockfile`, `npx playwright install --with-deps chromium firefox webkit`, `make e2e`, uploading the HTML report and traces on failure.
