# ADR-0008: Web bundle-size budget and lazy-chunk rule

- **Status:** Accepted (decided by AI under the owner's full authority 2026-12-05, owner may revert)
- **Date:** 2026-12-05
- **Deciders:** Solution Architect + Frontend Engineer (AI, R11-02); owner may revert
- **Related:** plan §18.4 (performance budgets), plan §16 fitness functions; BR-042; ADR-0007 (ADR-020, CT imaging); R10-13 (`docs/qa/bundle-size-2026-12.md`); R11-03 (Cornerstone3D slice viewer)

## Context
- Plan §18.4 sets "initial JS (app route) ≤ 200 KB gzip; viewer chunk loaded separately ≤ 350 KB gzip" and wants CI to block PRs over budget. No gate exists yet.
- R10-13 measured the production build with `tools/web/bundle_size.py` (gzip level 9, 1 KB = 1000 B, page + ancestor layouts, Next runtime files excluded as in Next's own report). Worst route: `/[locale]/(app)/documents/[id]/review` at **162.9 KB gzip** first-load. The shared floor is ~104 KB. Largest lazy chunk: three.js at **95.5 KB gzip** (body viewer, three + drei together 174.2 KB).
- R11-03 wants Cornerstone3D in the CT slice viewer (v2). Measured in R10-13 as a dynamic import: largest chunk 689 KB gzip; all new lazy JS 791 KB (core) or **869 KB** gzip (core + dicom-image-loader); plus 5 codec `.wasm` files, **670 KB** gzip total, fetched only for matching transfer syntaxes. First-load grew by at most 0.6 KB (chunk-id map). This is far above the plan's 350 KB viewer-chunk figure, so it needs an explicit decision, not a silent exception.
- Team is one person; the mechanism must be the existing stdlib script, not a new dependency.

## Options considered
1. **First-load 170 KB.** +7.1 KB (4 %) headroom. Catches mid-size additions early, but normal feature growth trips it every few PRs and turns budget bumps into routine.
2. **First-load 180 KB.** +17.1 KB (10 %) headroom. Absorbs a few sprints of growth; still fails if any lazy library becomes eager (three.js alone is +95 KB, Cornerstone +690 KB).
3. **First-load 200 KB (the plan ceiling as is).** +37.1 KB (23 %). Only catches big mistakes; lets ~37 KB of drift in unnoticed.
4. **No lazy-chunk cap** (first-load only, the simplest). Cheap, but a lazy chunk can grow without limit; Cornerstone would arrive with no number attached.
5. **One lazy cap for everything, high enough for Cornerstone (~1000 KB).** No exception list, but makes the cap meaningless for every other chunk.
6. **Default lazy cap + named, budgeted exception groups.** One small option pair in the script (`--max-lazy-kb`, `--lazy-allow GLOB=KB`). Each exception is visible in the Makefile and this ADR.
7. **size-limit (npm) as in plan §18.4.** A new dev dependency with its own config and metric; the script already measures what we need with the stdlib.

## Decision
Options 2 + 6, enforced by `make bundle-check` (`tools/web/bundle_size.py`, same metric as R10-13):

| Budget | Number (gzip, KB = 1000 B) | Today on main |
| --- | --- | --- |
| (a) First-load JS, every route | **≤ 180 KB** | 162.9 KB worst (review) |
| (b) Each lazy chunk (default) | **≤ 150 KB** | 95.5 KB largest (three.js) |
| (c) CT viewer exception group: lazy chunks matching `static/chunks/cornerstone*` | sum **≤ 1000 KB** JS; exempt from (b) | none (0 KB) |
| (d) CT codec `.wasm` (on-demand, `static/media`) | sum **≤ 700 KB**, measured in the PR (not script-gated) | none |

"Today on main" re-measured at `e9672a8` with `make bundle-check` (exit 0); the gate fails with exit 1 when a budget is exceeded (`tools/tests/test_bundle_size.py`).

Rules for the CT exception (c), binding on R11-03 and later CT work:
- The chunks must be emitted with the `cornerstone` name prefix (e.g. a `splitChunks` cache group `name: 'cornerstone'`, async only). Unnamed chunks fall under the 150 KB default and fail: the safe default.
- Loaded only on the CT viewer route through `next/dynamic(..., { ssr: false })` / `import()`, never from a shared layout.
- Main bundle unchanged: every route's first-load may grow by **≤ 1 KB** gzip versus the pre-change build (chunk-id map only); the PR shows before/after `make bundle-size` output. If Cornerstone became eager, (a) fails by ~5x anyway.
- 1000 KB = the 869 KB bare-import measurement + ~15 % for a real viewport setup and the non-measuring tools (window/level, pan, zoom, scroll; no measurement tools per BR-042). If the real integration needs more, R11-03 stops and reports; the group budget is raised only by amending this ADR.

Why 180: it is the balanced value from R10-13, stays below the plan's 200 KB ceiling (which remains the hard ceiling), and leaves room for ordinary growth without letting any library-sized mistake through. Why 150: 1.5x today's largest lazy chunk, and under the plan's 350 KB body-viewer figure, so the three.js viewer (174 KB in two chunks) keeps its plan budget too.

## Consequences
- Positive: one command, one metric, stdlib only; Cornerstone has explicit numbers before it lands; any lazy-to-eager mistake fails first-load.
- Negative / trade-offs: our metric is not Next's printed "First Load JS" (different gzip level, layouts counted); always compare with the same tool. Exceptions match by file-name glob, so the CT chunk name becomes part of the contract. `.wasm` codecs are not script-gated (manual measurement in the PR). The CT group (1000 KB) is well above the plan's 350 KB viewer-chunk line; this ADR is the record of that deviation for the v2 CT viewer only.
- Follow-up tasks: CI step running `make bundle-check` after the web build (separate PR, owner merges: it edits `.github/workflows/`); R11-03 adds the `cornerstone` chunk naming; reconcile plan §18.4 and `medilens-frontend-engineer/references/performance-budgets.md` (they still say size-limit) with this ADR.

## Exit strategy
The gate is a Makefile line and an optional script flag; removing or retuning it costs minutes. Moving to size-limit later means porting four numbers.

## Revisit when
- Any route passes 172 KB first-load (within ~5 % of the budget), or a PR needs a budget raise.
- Next.js major upgrade or a switch away from webpack (chunk naming and manifests change).
- The CT viewer integration (R11-03) is measured with real usage.
- RUM data (LCP/INP p75) shows the budget is too loose or too tight for real devices.
