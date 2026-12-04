# CT slice viewer

Illustration only, not a radiology read (BR-042). Behind the `ct_viewer_enabled` AppConfig flag, read at runtime from `GET /v1/flags` (off while loading or on error; no build-time env); lazy-loaded by `CtViewerLoader`. Today it draws a synthetic `SliceStack` on a 2D canvas.

## Cornerstone3D (R9-F3): deferred, not added

Decision date 2026-12-04. Not added, because the gate this task depends on does not exist.

- **No bundle-budget check in the repo.** The only "budget" is the 3D perf budget (`viewer/core3d/budget.ts`: GLB bytes, FPS). `apps/web/package.json`, the Makefile and `.github/workflows/` have no bundle-size or first-load gate. Adding a heavy dependency with nothing to measure it against is not allowed by the task's decision rule.
- **Size (npm metadata, not a build measurement; `pnpm install`/build was not run):** `@cornerstonejs/core@5.27.4` is 2.7 MB unpacked and depends on `@kitware/vtk.js@36.4.1` (13.0 MB unpacked). A DICOM image loader and web-worker setup would be needed on top. Main-bundle growth is expected to be 0 if loaded via dynamic import; the lazy chunk size is unmeasured.
- **Licences:** core MIT, vtk.js BSD-3-Clause, comlink Apache-2.0, gl-matrix MIT, loglevel MIT. All compatible. Maintenance is active (last publish 2026-12-03).
- **Scope:** BR-042 allows only stack scroll, window/level presets, zoom/pan. No measurement or annotation tools may be enabled.

### To unblock
1. Add a bundle-size check (for example `@next/bundle-analyzer` or `size-limit` in CI, owner: cloud-devops) with a main first-load limit and a separate lazy-chunk limit.
2. Then add Cornerstone3D behind a dynamic import inside `CtSliceViewer`, with a `SliceStack` adapter (S22-T211), and record main-bundle before/after and lazy-chunk numbers here.

Measured bundle sizes and Cornerstone3D lazy-chunk experiment: `docs/qa/bundle-size-2026-12.md` (script: `make bundle-size`).
