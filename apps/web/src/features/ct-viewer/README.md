# CT slice viewer

Illustration only, not a radiology read (BR-042). Behind the `ct_viewer_enabled` AppConfig flag, read at runtime from `GET /v1/flags` (off while loading or on error; no build-time env); lazy-loaded by `CtViewerLoader`. Today it draws a synthetic `SliceStack` on a 2D canvas.

## Cornerstone3D (R11-03): lazy chunk, flag stays OFF

Decided by AI under the owner's full authority 2026-12-05, owner may revert. `@cornerstonejs/core@5.28.0` only (no tools package: no measurement/annotation possible, BR-042; no dicom-image-loader yet, so no codec wasm).

- Reached only through `import('@cornerstonejs/core')` in `cornerstone.ts`, called by `CtViewerLoader` (itself `next/dynamic`, ssr off, behind the flag). Flag OFF: nothing is fetched.
- `next.config.mjs` has a `cornerstone` splitChunks cache group (async only), so chunks match `static/chunks/cornerstone*` (ADR-0008 group). Do not add a `webpackChunkName` comment: it produced an empty `cornerstone` chunk with the code left in `230.*`.
- Measured (`make bundle-size`, gzip): `cornerstone.*.js` 576.4 KB (2092 KB raw), budget 1000; codec wasm 0 KB, budget 700; remaining vtk/dcmjs split chunk `60.*` 113.3 KB (under the 150 KB default). Every route's first-load grew 0.25 to 0.45 KB (limit 1 KB).
- Pixels are still the synthetic stack; the real DICOM source and a Cornerstone-backed `SliceStack` are a later task.
- Pre-existing, not from this change: `make bundle-check` already fails on origin/main (first-load 210 to 238 KB vs 180 KB on 10 routes, cause not investigated, likely the R11-01 dependency upgrades), the lazy/group checks pass.

Measured bundle sizes and Cornerstone3D lazy-chunk experiment: `docs/qa/bundle-size-2026-12.md` (script: `make bundle-size`).
