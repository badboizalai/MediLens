# Web bundle size, 2026-12-05 [R10-13]

Purpose: give the owner measured numbers to pick a bundle-size gate, and the honest cost of Cornerstone3D (deferred in R9-F3 / #293 for lack of a gate). No gate is wired; no CI workflow was added.

## Setup

- Measured commit: `386462e` (origin/main at the time; the script lands on top of it, app code unchanged).
- Node v22.22.1, Next.js 15.5.28, React 19.0.0, `pnpm --filter @medilens/web build` (production, no env overrides needed).
- Tool: `python3 tools/web/bundle_size.py` (also `make bundle-size`), options `--json` and `--max-first-load-kb N` (exit 1 if any route's gzip first-load exceeds N KB).
- Method: first-load JS of a route = union of JS files in `.next/app-build-manifest.json` for the page and all its ancestor layouts (CSS excluded, each file counted once). Raw = bytes on disk; gzip = `gzip` level 9 (Python stdlib). 1 KB = 1000 B.
- "Lazy" chunk = a file in `.next/static/chunks` not referenced by any route entry and not a Next runtime file (framework/main/polyfills/webpack), i.e. loaded on demand via `import()`.
- Our numbers are not identical to the table `next build` prints (Next: `/[locale]/documents/[id]/review` 158 kB, shared 103 kB; here 162.9 KB): different gzip level and layouts are explicitly included. Use one tool consistently when gating.

## Per-route first-load JS (baseline)

| Route | raw KB | gzip KB |
|---|---:|---:|
| /[locale]/(app)/documents/[id]/review | 548.6 | 162.9 |
| /[locale]/(app)/profiles/[id]/sharing | 555.0 | 162.7 |
| /[locale]/(app)/shared/[shareId] | 555.0 | 162.7 |
| /[locale]/(app)/profiles/[id]/body | 554.9 | 162.5 |
| /[locale]/(app)/profiles/[id]/timeline | 554.9 | 162.5 |
| /[locale]/(app)/profiles/[id]/dental | 550.1 | 156.0 |
| /[locale]/(app)/documents/[id]/progress | 522.4 | 153.3 |
| /[locale]/(app)/upload | 494.3 | 144.9 |
| /[locale]/(app)/settings/privacy | 490.7 | 143.6 |
| /[locale]/(app)/dashboard | 371.4 | 111.5 |
| /[locale]/(auth)/sign-in | 371.3 | 111.4 |
| /[locale]/(app)/ct-viewer | 367.7 | 109.7 |
| /[locale]/(public) | 367.4 | 109.6 |
| /_not-found | 353.8 | 103.8 |

The ~104 KB gzip floor (`/_not-found`) is shared by every route; it is the webpack runtime plus two shared chunks (46.4 and 54.2 KB gzip). Framework, main and polyfills are not in these manifests, as in Next's own report.

## Largest chunks (baseline)

| Chunk | raw KB | gzip KB | Kind |
|---|---:|---:|---|
| 1ea0f737 | 362.8 | 95.5 | lazy (three.js; loaded by the 3D viewer dynamic import) |
| bf06e590 | 333.5 | 78.7 | lazy (three/drei) |
| framework | 181.6 | 57.2 | eager (Next runtime) |
| ae04e37b | 173.0 | 54.2 | eager, shared |
| 221 | 173.7 | 46.4 | eager, shared |
| 335 | 128.6 | 39.9 | lazy |
| main | 128.3 | 37.0 | eager (Next runtime) |
| polyfills | 112.6 | 39.4 | eager (Next runtime) |
| 55aa6788 | 109.7 | 33.9 | lazy |
| 268 | 61.7 | 14.8 | eager, route-shared |

Lazy chunk contents other than the two three.js chunks were not attributed to a library.

## Cornerstone3D experiment (not committed)

Temporary change in the worktree, fully reverted before commit (package.json, lockfile, app code, `next.config.mjs` all restored; `git diff origin/main --stat` shows only the script, its test, docs, Makefile target, README line). A throwaway client component did `import('@cornerstonejs/core')` (and in the second run also `import('@cornerstonejs/dicom-image-loader')`) and was mounted via `next/dynamic({ ssr: false })` in `CtViewerLoader`.

Versions: `@cornerstonejs/core@5.28.0`, `@cornerstonejs/dicom-image-loader@5.28.0` (latest at measurement; the #293 README cited 5.27.4 from npm metadata).

| Run | New lazy chunks | New lazy raw | New lazy gzip | First-load change |
|---|---:|---:|---:|---|
| core only | 5 (largest: 2,498,550 B raw / 689,373 B gzip) | 2,817,338 B (2.82 MB) | 791,209 B (791 KB) | +0.3 to +0.4 KB gzip on every route (webpack chunk map), ct-viewer 109.7 -> 110.1 |
| core + dicom-image-loader | 11 (largest: 2,503,699 B raw / 692,656 B gzip) | 3,112,973 B (3.11 MB) | 868,518 B (869 KB) | ct-viewer 109.7 -> 110.3; /_not-found 103.8 -> 104.4 |

Additional with the image loader: 5 codec `.wasm` files in `static/media` (JPEG-XL 1.09 MB, OpenJPH 0.30 MB, OpenJPEG 0.26 MB, libjpeg-turbo 0.18 MB, CharLS 0.15 MB): 1,977,016 B raw / 669,503 B gzip in total, fetched only when a matching transfer syntax is decoded (not measured at runtime).

Findings:
- Dynamic import keeps the main bundle flat: the only first-load growth is the chunk-id map (<= 0.6 KB gzip), confirming the README expectation.
- `@cornerstonejs/dicom-image-loader@5.28.0` does not build under Next 15 webpack as-is: `codec-charls` requires Node `fs` ("Module not found: Can't resolve 'fs'"). It built after adding `resolve.fallback = { fs: false, path: false }` in `next.config.mjs` (temporary, reverted). A real integration needs that config (and a CSP/`worker-src` check for the decoder workers) as a deliberate change.
- Not measured: runtime transfer on a real device, vtk.js tree-shaking with a real viewport setup, web-worker bundles beyond what webpack emitted as chunks. Real usage (rendering engine, tools) will pull more than a bare import.

## Candidate gate values (owner decides)

> **Decision (R11-02, 2026-12-05, decided by AI under the owner's full authority, owner may revert):** first-load ≤ 180 KB gzip per route, each lazy chunk ≤ 150 KB gzip, CT viewer exception group `static/chunks/cornerstone*` ≤ 1000 KB gzip JS (+ codec `.wasm` ≤ 700 KB gzip, measured in the PR). Enforced by `make bundle-check`. See [ADR-0008](../architecture/adr/0008-bundle-size-budget.md).

Current worst route is 162.9 KB gzip (review). A gate on `--max-first-load-kb` applies to every route, so the worst route sets the floor.

| Candidate | Headroom over worst route | Trade-off |
|---|---|---|
| 170 KB | +7.1 KB (4%) | Tight: catches a new mid-size dependency on any heavy route, but routine feature growth will trip it often and force budget bumps. |
| 180 KB | +17.1 KB (10%) | Balanced: absorbs normal growth for a few sprints; still fails if a lazy import is accidentally made eager (three.js alone is +95 KB gzip). |
| 200 KB | +37.1 KB (23%) | Loose: guards only against big mistakes; a 3D/CT library imported statically (Cornerstone core alone ~690 KB gzip) is caught by all three. |

Separate lazy-chunk limit: the script reports lazy chunks but `--max-first-load-kb` gates only first-load. If the owner wants a lazy cap, the baseline largest lazy chunk is 95.5 KB gzip; the Cornerstone chunk (689 KB gzip) would need an explicit exception or its own budget.

## R11-D03: first-load regression from zod 4 (2026-12-06)

`make bundle-check` failed on main (10 routes, worst `/[locale]/(app)/documents/[id]/review` 237.4 KB gzip vs 180 KB budget).

Bisect (same tool, same metric, `pnpm -C apps/web build` then `make bundle-check`):

| Commit | Worst route (review) | Eager zod chunk |
|---|---|---|
| `3ba5213` (before #354, zod 3.24.1) | 162.9 KB | none (zod ~ a few KB inside shared chunks) |
| `cb35ff7` / main (#354, zod 4.6.7 classic) | 237.4 KB (+74.5) | `379-*.js`, 393 KB raw / 88.6 KB gzip, whole classic zod incl. all locales and JSON-schema code |
| this fix (zod 4 `zod/v4/mini`, tree-shaken) | 157.9 KB | none |

Root cause: #354 (`import { z } from 'zod'` via `lib/zod.ts`). Zod 4 classic is not tree-shaken by webpack (every schema method, 40+ locales, toJSONSchema), and every route that imports the API client loads it eagerly. The figure 174.3 KB recorded in #354 was not reproducible (not a script or environment difference: the script and Next build output agree, Next itself prints 232 kB for review). Measured: not a nonce-CSP (#342/#344), vitest/vite (#349) or ADR (#351) effect; `3ba5213` still gives 162.9 KB.

Fix: web schemas use `zod/v4/mini` (same validation, functional API: `z.uuid()`, `z.nullable(x)`, `.check(z.minLength(..))`). Two traps found by experiment: any side effect or `config` import inside the module that re-exports `z` (`lib/zod.ts`) or from the zod barrel brings the whole library back (231 KB), so `lib/zod.ts` stays a pure re-export and the CSP `jitless` flag is set in `src/instrumentation-client.ts` (Next runs it in the browser before app code), writing zod's global config object directly. Budgets unchanged.
