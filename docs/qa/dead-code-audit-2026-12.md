# Dead-code / duplication audit (R11-09), 2026-12-05

Scope: `apps/*/src` (api, worker, ai-gateway, phi-service, web), `packages/*/src`, `tools/`.
Method (decided by AI under owner's full authority 2026-12-05, owner may revert): repo-wide
word-count scripts over all tracked files (py/ts/tsx/md/yml/toml/json/sh/Makefile) for
(a) top-level def/class/export names, (b) module/file basenames, (c) the same as (a) but
counting only non-test files, (d) declared dependencies. No vulture/knip installed.

## Deleted (code)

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

## Round 2: tool evidence

`uvx vulture apps/*/src tools --min-confidence 80` (4 hits, all kept):
- `importers/docx.py:38` `pubid`: parameter of the `ET.TreeBuilder.doctype` override; signature is fixed by the stdlib.
- `tools/sre/test_alert_e2e_test.py` `AlarmTypes`, `AlarmName`, `StateReason`: parameters of a fake boto3 CloudWatch client; names must match the real API.

`pnpm dlx jscpd apps/web/src packages/*/src --min-tokens 70`: 5 clones, 0.62% of tokens. Four are
test boilerplate (imports and mock setup in `UploadScreen`, `privacy`, `SharingScreens`,
`TimelineScreen` tests); one is a 7-line request-type shape shared by `lib/api/findings.ts` and
`lib/api/shares.ts`. Kept: below the extraction threshold, abstraction would cost more than it saves.

## Unused dependencies

- Removed (re-grepped, no import in `apps/worker`): `dramatiq[redis]`, `pydantic` from `apps/worker/pyproject.toml`; `uv.lock` regenerated.
- `zustand` (web): no import anywhere. Removal deferred to after R11-03 (another open PR owns the JS lockfile).
- web devDeps `@types/node`, `@types/three`, `@vitest/coverage-v8`, `eslint-config-next`: tooling, keep.
- `uvicorn` in api/ai-gateway/phi-service: runtime server, keep. `pyyaml` is used (imported as `yaml`).
- `ml/eval/ocr_bakeoff/pyproject.toml`: lazy heavy deps, out of scope.
