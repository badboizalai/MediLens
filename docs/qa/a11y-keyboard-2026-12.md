# Keyboard and screen-reader pass: body viewer and review screen (R13-09)

Spec: `tests/e2e/viewer-review-a11y.spec.ts` (10 tests, chromium, workers=2, API route-mocked, axe-core 4.x tags wcag2a/aa, 21a/aa, 22aa).
Run: `make e2e-docker E2E_PROJECTS=chromium E2E_WORKERS=2` (official `mcr.microsoft.com/playwright:v1.55.1-noble`, prod build served on a local port).
Limit: real screen readers (NVDA, VoiceOver) were not run. "Announced" means the accessible name or an `aria-live` region in the DOM. Do the manual SR pass before G4.

## Covered
| Check | Result |
|---|---|
| 2D map: every region reachable by Tab, name = label + severity, visible focus ring (2.1.1, 2.4.7, 4.1.2) | pass |
| 2D map: Front/Back toggle by Enter and Space, `aria-pressed` (2.1.1) | pass |
| 2D map: focused region shows tooltip text (1.4.13) | pass |
| 3D alternative list: every region a named button; Enter/Space select; live region announces; Escape clears, focus stays (2.1.1, 4.1.3, 2.4.3) | pass |
| 3D: camera buttons named | pass |
| 3D: Clear selection keeps focus in the viewer (2.4.3) | FAIL before, pass after fix |
| BR-042 note visible on both viewers | pass |
| Review: edit, confirm field, confirm document by keyboard; remaining count announced (`aria-live`) (2.1.1, 4.1.3) | pass |
| Review: empty value gives `role=alert`, `aria-invalid`, `aria-describedby` (3.3.1) | pass |
| axe serious/critical on 2D, 3D, review pages | 0 before, 0 after |

## Findings
1. Clear selection button unmounted when pressed, so focus fell to `<body>` (WCAG 2.2 SC 2.4.3 Focus Order). Fixed in `BodyViewer3D.tsx`: focus moves to the selected region button. Caught by the e2e test and a new vitest case.
2. Not defects, only test mistakes corrected: the region tooltip is not linked by `aria-describedby`, but the region's `aria-label` already carries the full name, so no gap. The review progress text and confirm button labels differ from my first guesses.

## Not covered or gaps
- The review screen has edit and confirm only; there is no accept/reject per finding to test.
- Escape-closes-dialog: the viewers have no modal dialog; Escape clearing a selection is covered. No dialog exists on these pages.
- Firefox, WebKit and mobile projects were not run (host RAM); the repo-wide matrix is in `e2e-matrix-run-2026-12.md`.

Counts: before 7 passed, 3 failed (1 product defect, 2 test errors); after 10 passed. axe serious/critical: 0.

## Run 15 (R15-04): Firefox and WebKit

Specs: `tests/e2e/viewer-review-a11y.spec.ts` (now 11 tests) and `tests/e2e/a11y.spec.ts` (31 tests: axe on 16 pages x en/vi, keyboard no-trap on 6 pages). Projects `firefox` and `webkit` already existed in `playwright.config.ts`; no config change.
Image: `mcr.microsoft.com/playwright:v1.55.1-noble` (equals `@playwright/test` 1.55.1). Browsers inside: Firefox build 1490, WebKit build 2203 (chromium 1193). Prod build served on the host (`bash tests/e2e/serve-prod.sh 3155`, synthetic Auth.js env), containers named `r1504-<project>` and removed by `--rm`.
Command, per project `p`:
`docker run --rm --name r1504-$p --network host --ipc=host --user "$(id -u):$(id -g)" -e HOME=/tmp -e NODE_PATH=/work/apps/web/node_modules -e E2E_BASE_URL=http://localhost:3155 -v "$PWD":/work -w /work mcr.microsoft.com/playwright:v1.55.1-noble apps/web/node_modules/.bin/playwright test -c tests/e2e/playwright.config.ts --project=$p --workers=2 tests/e2e/viewer-review-a11y.spec.ts tests/e2e/a11y.spec.ts`

| Browser | viewer-review-a11y | a11y (axe + keyboard) | axe serious/critical | Result |
|---|---|---|---|---|
| chromium | 10 pass, 1 skipped (fallback test, WebGL present) | 31 pass | 0 | 41 pass |
| webkit | 10 pass, 1 skipped (same) | 31 pass | 0 | 41 pass |
| firefox | 7 pass, 3 skipped (3D list tests), fallback test pass | 31 pass | 0 | 39 pass, 3 skipped |

First Firefox run (before the spec change): 2 failures, both in the 3D accessible-alternative tests (`Liver.*moderate` button not found). Cause: headless Firefox in the docker image cannot create a WebGL context (`AllowWebgl2:false`, `FEATURE_FAILURE_WEBGL_EXHAUSTED_DRIVERS`). The viewer did the right thing: it fell back to the 2D map and showed "Switched to the 2D map because the 3D view could not load." So this is an environment limit, not a product defect; no `apps/web` change.
Handling: the 3D list tests skip only on Firefox when `canvas.getContext('webgl2')` is unavailable (a missing WebGL on chromium/webkit fails) (reason documented in the spec), and a new test asserts the fallback (notice visible, 2D region `heart` named "Heart ... mild"). Assertions of the 3D tests are unchanged.

### Honest gaps
- The 3D accessible-alternative list (Enter/Space select, live region, Escape, Clear selection focus) is NOT verified on Firefox: it needs WebGL. Run it on Firefox with a WebGL-capable browser (a headed desktop run or a CI runner with software GL) before G4.
- WebKit here is Playwright's Linux build, not Safari on macOS/iOS: Tab-key focus defaults for links and buttons (System Settings "Keyboard navigation") are not exercised. Real Safari and VoiceOver/NVDA were not run.
- Mobile projects (android-pixel7, ios-iphone14) were not run.
- CI does not run these specs on Firefox/WebKit. Owner action: add `firefox` and `webkit` to the e2e job matrix (workflows are out of scope for this task).
