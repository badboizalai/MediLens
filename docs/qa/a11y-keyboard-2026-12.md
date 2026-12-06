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
