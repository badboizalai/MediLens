# Dead-code / duplication audit (R11-09), 2026-12-05

Scope: `apps/*/src` (api, worker, ai-gateway, phi-service, web), `packages/*/src`, `tools/`.
Method (decided by AI under owner's full authority 2026-12-05, owner may revert): repo-wide
word-count scripts over all tracked files (py/ts/tsx/md/yml/toml/json/sh/Makefile) for
(a) top-level def/class/export names, (b) module/file basenames, (c) the same as (a) but
counting only non-test files, (d) declared dependencies. No vulture/knip installed.

## Deleted

None. Every candidate either has a reference (route decorator, test, doc, import) or is a
documented planned stub. Rule applied: "when in doubt, keep it and list it".

## Kept, with reason

| Candidate | Why kept |
|---|---|
| FastAPI handlers in `modules/*/api/router.py`, `fhir_router.py` (e.g. `get_document`, `export_me`) | Referenced only by their `@router.*` decorator (framework registration), not dead. |
| `shared/client_flags.py::get_flags` | Route; router imported in `main.py`, tested in `tests/test_client_flags.py`. |
| `phi-service/repository.py::SqlSubjectRepository` | Zero references, but documented stub for S4-T34b (`apps/phi-service/README.md:26`). |
| worker `imaging/register.py` (`fit_rigid`, `fit_affine`, `fit_tps`, `common_landmarks`), `landmarks.py::organ_landmarks`, `segment.py` (`StubSegmenter`, `TotalSegmentatorCli`), `synthetic.py::make_ct_series`, `pipeline/state.py::next_status` | Referenced only by tests; v2 CT pipeline library code not yet wired. Not provably unused. |
| `*.stories.tsx` exports (`AllLevels`, `Untitled`, `Multiple`) | Storybook discovers exports by convention. |
| `apps/web/.../svg-raw.d.ts`, `packages/design-system/src/vitest-axe.d.ts` | Ambient type declarations, no imports by design. |
| Next.js `page/layout/route/not-found/error/loading`, `middleware.ts`, `i18n.ts` | Framework conventions. |

No whole module/file under `apps/*/src`, `packages/*/src` or `tools/` is unreferenced.

## Unused dependencies (not edited: other workers own manifests)

Candidates only; verify before removing.
- `apps/web/package.json`: `zustand` (no import anywhere; named in stack docs, maybe planned), devDeps `@types/node`, `@types/three`, `@vitest/coverage-v8`, `eslint-config-next` (tooling/implicit, likely needed: keep).
- `apps/worker/pyproject.toml`: `dramatiq[redis]` and `pydantic` have no import in `apps/worker`; `uvicorn` in api/ai-gateway/phi-service is a runtime server (Dockerfile/CMD), keep.
- `ml/eval/ocr_bakeoff/pyproject.toml` heavy deps are loaded lazily; out of scope.
- False positive: `pyyaml` (imported as `yaml`, used).

## Duplication findings (not fixed)

None trivial and local were found by this pass; no jscpd/pylint-duplicate tool is installed.
Follow-up: run a real clone detector (`jscpd`) across `modules/*/infra` repositories and web `features/*` once tooling is allowed.
