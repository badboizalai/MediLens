# WCAG 2.2 AA audit (S12-T118)

Scope: web app routes home, sign-in, dashboard, upload, progress, review, body viewer (3D + 2D fallback), dental odontogram, timeline, sharing, shared view, privacy settings; EN and VI. Method: automated axe-core 4.14 (tags wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa) in Playwright chromium with the mocked API (`tests/e2e/a11y.spec.ts`, TC-A11Y-01/02), plus the manual checklist below. Synthetic data only. Not tested with a real screen reader (see Open).

Note: `/settings/privacy` is now in `ROUTES` (R7-F3); its axe result is pending a browser run and is not in the table below.

## Automated result (real output)

| | serious/critical |
|---|---|
| Before fixes (22 route x locale runs) | 22 x `document-title` (every page) + 2 x `color-contrast` (shared view watermark) |
| After fixes | 0 on all 22 runs (`AXE <route> <locale>: total=0 serious/critical=0`), 0 total violations of any impact |

Keyboard spec (TC-A11Y-02): 7 passed (upload, review, body viewer, dental, timeline, sharing, shared view).

## Findings

| # | Criterion | Page | Severity | Status |
|---|---|---|---|---|
| 1 | 2.4.2 Page Titled | all | serious | Fixed: `generateMetadata` in `[locale]/layout.tsx` (title "MediLens"). |
| 2 | 2.4.2 Page Titled (descriptive per page) | all | minor | Fixed (R7-F3): per-page `generateMetadata`, template `<Page> · MediLens`; asserted in `tests/e2e/a11y.spec.ts` and `page-titles.test.ts`. |
| 3 | 1.4.3 Contrast | shared view | serious (axe) | Not a defect: the share watermark is aria-hidden, decorative, 25% opacity, click-through; the visible banner carries the same text. Excluded in the gate with a code comment. |
| 4 | 2.4.11 Focus Not Obscured | review | moderate | Fixed: sticky action bar could cover a focused field; `scroll-padding-bottom: 6rem` on `html`. |
| 5 | 1.4.11 Non-text contrast | viewer, tokens | moderate | Open: `severity.mild` light (2.87:1 on surface) and `severity.reference` light vs surfaceMuted (2.80:1) are below 3:1. Not the only cue (label + glyph + dash pattern), so not serious; the palette is clinically reviewed, so a change needs CSO + designer sign-off. Suggested: darken mild light to about #8F7508. |
| 6 | 1.4.3 / 1.4.11 | tokens | minor | Open: `brand.border` (1.45:1) is decorative separation only; inputs rely on text and layout, not on the border alone. Review when inputs get a boundary-only design. |
| 7 | 2.4.7 Focus Visible | all | n/a | Pass: TC-A11Y-02 asserts an outline or ring on every tab stop. |
| 8 | 2.1.2 No Keyboard Trap | all | n/a | Pass: tabbing completes without revisiting an element. |
| 9 | 2.5.8 Target Size | all | n/a | Pass: axe `target-size` is in the gate; controls use `min-h-target` (24px token, 44px primary). |
| 10 | 2.5.7 Dragging Movements | upload, 3D viewer | n/a | Pass: Dropzone drag-and-drop is an enhancement over a native file input; 3D orbit drag has rotate/zoom/reset buttons and keys (`BodyViewer3D`). |

## Manual checklist

- Keyboard path upload -> review -> viewer -> share: file input (label) -> Upload button; review fields and Confirm are native controls in DOM order; viewer: region toggles/buttons then viewer toolbar; share: form then list. No trap (TC-A11Y-02). Esc clears 3D selection.
- 3D canvas: `role="img"` with a text name, five labelled buttons plus arrow/zoom keys; auto-fallback to the 2D body map when WebGL is missing or FPS is low; list of regions as buttons (`aria-pressed`).
- Screen-reader semantics: 2D regions are focusable `role="img"` with `aria-label` "region, severity" (plus "stated in the record" for spread); tooltip on focus; severity badges and legend always pair glyph and word (BR-020); patient-reported regions use a different fill and dash pattern.
- Dental odontogram: covered by axe and a text list of findings per tooth.
- Contrast of the severity palette: computed below (WCAG relative luminance). Severity colour is used as a fill and always accompanied by text.
- Target size 24px: token `a11y.minTarget`; axe `target-size` clean.
- Dragging alternatives: see finding 10.

## Contrast ratios (computed)

| token | mode | vs surface | vs surfaceMuted | text 4.5 | graphic 3.0 |
|---|---|---|---|---|---|
| severity.monitor #2E7D32 | light | 5.13 | 4.73 | pass | pass |
| severity.monitor #66BB6A | dark | 7.83 | 7.32 | pass | pass |
| severity.mild #B7950B | light | 2.87 | 2.65 | FAIL | FAIL |
| severity.mild #F4D03F | dark | 12.29 | 11.48 | pass | pass |
| severity.moderate #D35400 | light | 4.17 | 3.85 | FAIL | pass |
| severity.moderate #F39C12 | dark | 8.44 | 7.89 | pass | pass |
| severity.severe #C0392B | light | 5.44 | 5.02 | pass | pass |
| severity.severe #E74C3C | dark | 4.85 | 4.53 | pass | pass |
| severity.spread #7D3C98 | light | 7.07 | 6.52 | pass | pass |
| severity.spread #BB8FCE | dark | 6.99 | 6.53 | pass | pass |
| severity.reference #8C959F | light | 3.04 | 2.80 | FAIL | FAIL |
| severity.reference #6E7681 | dark | 4.03 | 3.77 | FAIL | pass |
| feedback.info #0969DA | light | 5.19 | 4.79 | pass | pass |
| feedback.info #4493F8 | dark | 5.97 | 5.58 | pass | pass |
| feedback.success #1A7F37 | light | 5.08 | 4.69 | pass | pass |
| feedback.success #3FB950 | dark | 7.29 | 6.81 | pass | pass |
| feedback.warning #9A6700 | light | 4.87 | 4.49 | FAIL | pass |
| feedback.warning #D29922 | dark | 7.33 | 6.85 | pass | pass |
| feedback.danger #CF222E | light | 5.36 | 4.94 | pass | pass |
| feedback.danger #F85149 | dark | 5.52 | 5.16 | pass | pass |
| feedback.lowConfidence #FFF8C5 | light | 1.08 | 1.01 | FAIL | FAIL |
| feedback.lowConfidence #3B2E00 | dark | 1.39 | 1.30 | FAIL | FAIL |
| brand.primary #1F6FEB | light | 4.63 | 4.28 | FAIL | pass |
| brand.primary #58A6FF | dark | 7.33 | 6.85 | pass | pass |
| brand.text #1B1F24 | light | 16.56 | 15.29 | pass | pass |
| brand.text #E6EDF3 | dark | 15.67 | 14.64 | pass | pass |
| brand.textMuted #57606A | light | 6.39 | 5.90 | pass | pass |
| brand.textMuted #9DA7B3 | dark | 7.59 | 7.09 | pass | pass |
| brand.border #D0D7DE | light | 1.45 | 1.34 | FAIL | FAIL |
| brand.border #30363D | dark | 1.52 | 1.42 | FAIL | FAIL |
text on lowConfidence light 15.37
text on lowConfidence dark 11.27

## Open / not covered

- No real screen reader run (NVDA/VoiceOver/TalkBack); names/roles verified via axe and the accessibility tree only.
- Only chromium; webkit/firefox not run (host limits).
- 3D scene content itself (WebGL canvas) is not inspectable by axe; the text alternatives above are.
- Reflow/zoom 400% and text spacing (1.4.10, 1.4.12) were not measured.
