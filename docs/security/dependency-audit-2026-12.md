# Dependency audit, 2026-12-05 (R10-14)

Owner skill: medilens-security-engineer. Scope: Python (uv.lock) and JS (pnpm-lock.yaml).

## Python
- Tool: pip-audit 2.10.1 (OSV/PyPI data). pip-audit reports no severity; severity taken from OSV `database_specific.severity` per advisory id.
- Command: `uv export --all-packages --all-extras --all-groups --no-hashes --no-emit-workspace --format requirements-txt -o req.txt` then `uvx pip-audit -r req.txt --no-deps --disable-pip`.
- Counts (unique package+advisory): before Critical 5, High 38, Medium 17, Low 1 (80 raw findings, 8 packages). After: Critical 5, High 37, Medium 16, Low 1.
- Fixed: `soupsieve` 3.0.4 -> 4.1.4 (CVE-2026-126190, High; `uv lock --upgrade-package`, transitive, py>=3.11.5 only); `opentelemetry-api` 1.45.1 -> 1.46.1 (Medium).

| Package | Advisory (severity) | Fixed in | Action |
|---|---|---|---|
| pillow 10.2.0 | 4 Critical (PYSEC-2026-4330, -4332, CVE-2026-112900, CVE-2026-112393), ~29 High (e.g. PYSEC-2026-1793 fix 10.3.0; most fix 12.3.0/13.0.0) | 13.0.0 | Not fixed: `vietocr 0.3.13` requires `pillow==10.2.0` exactly (verified with `uv pip compile`). Needs dropping/replacing vietocr or a major Pillow jump. Owner decision. |
| imgaug 0.4.0 | PYSEC-2026-356 / CVE-2026-31235 (Critical) | none | Not fixed: no fixed release; pulled by paddleocr and vietocr (`ocr` extra). Owner decision (replace or drop). |
| paddlepaddle 2.6.2 | PYSEC-2026-1754, PYSEC-2026-1756 (High) | 3.0.0b0 | Not fixed: major (beta) bump of the pinned OCR engine. Owner decision. |
| protobuf 3.20.2 | PYSEC-2026-1806, PYSEC-2026-1805 (High) | 5.29.6 / 6.33.5 | Not fixed: held at 3.20.2 by paddlepaddle 2.6.2 (Windows marker pin); major bump. Owner decision. |
| soupsieve 3.0.4 | CVE-2026-126190 (High) | 4.0.0 | Fixed (4.1.4). |

Medium/Low (not fixed, tracked): gdown 4.4.0 (fix 5.2.2, major), setuptools 80.10.2 (fix 83.0.0/84.1.0, major), remaining pillow moderate/low advisories (same pin as above).
All Critical/High remaining are in the optional `ocr` extra (worker); none in the API runtime.

Tests: `uv sync` OK, `make lint` OK, `uv run pytest apps/worker/tests -q -x` passed. API tests not run (need Testcontainers; change to opentelemetry-api is a patch-level transitive bump).

### Run 11 follow-up (R11-01c)

Decided by AI under owner's full authority 2026-12-05, owner may revert.

- Counts (same commands as above, severity by the same OSV method), `origin/main` lock vs this PR: before Critical 5, High 36, Medium 17, Low 1; after Critical 1, High 0, Medium 1, Low 1.
- Eval gate: the offline bake-off (`ml/eval/ocr_bakeoff`, golden-v0 synthetic, 85 pages, CPU, no paid API) was re-run on the new stack, raw and with `--preprocess`, and compared per page with the committed results from the old stack (`results/golden-v0.json`, `results/preprocess-*-pre.json`): 170 rows each, 0 pages differ. CER is identical: raw paddle 15.63%, vietocr 4.40%; preprocess paddle 15.70%, vietocr 4.18%. The worker tests that need the `ocr` extra (`tests/ocr`, `imaging/test_burned_in.py`, `intake/test_validate.py`) were run against the new stack and pass with no skips. `uv run pytest apps/worker/tests` passes (some OCR tests skip without the extra).

| Package | Action | Evidence |
|---|---|---|
| pillow 10.2.0 | Fixed: 12.3.0 (py<3.15 on 3.10; 13.0.0 on newer Python). `override-dependencies = ["pillow>=12.3"]` (root and bake-off `pyproject.toml`) overrides vietocr's exact `==10.2.0` pin; vietocr stays. | Eval identical (above). Audit: no pillow advisories left. |
| paddlepaddle 2.6.2 | Fixed: upgraded to 3.3.1 in the worker `ocr` extra and the bake-off. | Eval identical to the digit (above). |
| protobuf 3.20.2 | Fixed: 7.36.2 (`uv lock --upgrade-package protobuf`); the old pin came only from paddlepaddle 2.6.2. | Eval identical with protobuf 7.36.2; paddle imports and runs. |
| gdown 4.4.0 | Fixed: 6.5.2 via `override-dependencies = ["gdown>=5.2.2"]` (vietocr pins 4.4.0). | VietOCR weight download is skipped when the file exists; the eval loaded cached weights, so a first-time download with gdown 6.x is not exercised. |
| imgaug 0.4.0 | Not fixed, justified (CVE-2026-31235 / PYSEC-2026-356, Critical): no fixed release. It cannot be removed: `paddleocr` imports it at runtime (with imgaug uninstalled, both engines fail with `ModuleNotFoundError: imgaug`). The flaw is in `imgaug.multicore.BackgroundAugmenter` (pickle over a multiprocessing queue), which nothing in paddleocr, vietocr or our code references; only training augmentation uses it. Residual risk: low while the `ocr` extra runs inference only on our own pipeline input. Tracked as R51. |
| setuptools 80.10.2 | Not fixed (Medium + Low): held `<81` because vietocr and paddle import `pkg_resources`, which later setuptools removes. Revisit when vietocr drops it. |

Not exercised: GPU, Windows and macOS wheels (lock resolves them; CPU Linux only was run).

## JavaScript
- Tool: pnpm 9.15.0 `pnpm audit` (npm advisory DB). Commands: `pnpm audit --json`, `pnpm audit --prod --json`.
- Counts before (all): Critical 7, High 9, Moderate 28, Low 4. Prod only: Critical 1, High 3, Moderate 6.
- Counts after (all): Critical 3, High 2, Moderate 28, Low 4. Prod only: Critical 0, High 1, Moderate 6.
- Method: direct minor/patch bumps plus `pnpm.overrides` for transitive deps (root package.json).

| Package | Advisory | Severity | Fixed in | Action |
|---|---|---|---|---|
| storybook / @storybook/* 8.4.7 | GHSA-8452-54wp-rmv6, GHSA-mjf5-7g4m-gx5w, GHSA-px85-f4q5-jh77 (High), GHSA-f2ph-cmg5-wxc8 (Critical) | High/Critical | 8.6.19 | Fixed: bumped to 8.6.19 (minor). |
| vitest 2.1.8 | GHSA-9crc-q9x8-hgqq | Critical | 2.1.9 | Fixed: 2.1.9 (and @vitest/coverage-v8). |
| cross-spawn 7.0.6 | GHSA-ghv9-86vm-4v8m (Critical), GHSA-m6qr-m48x-3xhh, GHSA-w3gc-668g-rf8f (High) | Critical/High | 7.1.1 | Fixed: override `^7.1.1`. |
| ws 8.22.0 | GHSA-37g9-w4hg-h9qr | High | 8.23.0 | Fixed: override `^8.23.0`. |
| vitest | GHSA-5xrq-8626-4rwp | Critical | 3.2.6 | Not fixed: major (2.x -> 3.x). Owner decision. |
| tinypool 1.1.1 (via vitest) | GHSA-5gmw-xhrv-c9v3, GHSA-85c8-ppgw-ccpr | Critical | 2.1.2 | Not fixed: major; resolved by the vitest major. Dev-only. |
| vite 5.4.11 (design-system) | GHSA-587h-7wmj-h5pm | High | 6.4.4 | Not fixed: major (5 -> 6). Dev-server only. |
| zod 3.24.1 (web, prod) | GHSA-mrhx-c7xc-m3w5 | High | 4.6.6 | Not fixed: major (3 -> 4), API changes. Owner decision; the only remaining prod High. |

Medium/Low (28 moderate, 4 low): not fixed, tracked.

Tests: `pnpm install --frozen-lockfile` OK, `tsc --noEmit` clean, `vitest run` 36 files / 255 tests passed (web).

## Run 11 follow-up (R11-01a): JS dev-tooling majors
- Changed: vitest 2.1.9 -> 3.2.6 and @vitest/coverage-v8 -> 3.2.6 (apps/web, packages/design-system); vite 5.4.11 -> 6.4.4 (packages/design-system). No config or test changes were needed.
- Added one override, `tinypool: ^2.1.2` (root package.json): vitest 3.2.6 still depends on tinypool ^1.1.1, which carries the two tinypool Criticals (fixed only in 2.1.2). Vitest 3 + tinypool 2 passes all tests and coverage. Drop the override once vitest ships with tinypool >= 2.1.2. No existing override became unnecessary.
- Counts before (all): Critical 3, High 2, Moderate 29, Low 4. Prod: Critical 0, High 1, Moderate 6.
- Counts after (all): Critical 0, High 1 (zod, R11-01b), Moderate 17, Low 1. Prod: unchanged (High 1 zod, Moderate 6).
- Tests: `pnpm install --frozen-lockfile` OK; `tsc --noEmit` clean; vitest web 39 files / 267 tests, design-system 1 file / 16 tests (all pass; was 36 / 255 in web at the earlier audit); `build-storybook` OK; `make lint` OK.
- Decision: decided by AI under owner's full authority 2026-12-05, owner may revert.

## Run 11 follow-up (R11-01b): zod 3.24.1 -> 4.6.7
- Changed: zod 3.24.1 -> 4.6.7 (apps/web only; no other package uses zod, no @hookform/resolvers in repo). One API fix: `z.record(z.string())` -> `z.record(z.string(), z.string())` in `lib/api/client.ts` (single-arg record removed in v4). `.uuid()`, `.default()`, `issue.message` usage needed no change; no validation behaviour changed, so no new test.
- Counts before: all 19 (1 Low, 17 Moderate, 1 High); prod 7 (6 Moderate, 1 High zod GHSA-mrhx-c7xc-m3w5). After: all 18 (1 Low, 17 Moderate, 0 High, 0 Critical); prod 6 Moderate, 0 High, 0 Critical.
- Bundle: worst route `/[locale]/(app)/documents/[id]/review` first-load 162.9 KB (R10-13) -> 174.3 KB gzip (+11.4 KB, zod 4 core is larger); within the ADR-0008 budget, `make bundle-check` exit 0. `zod/mini` not adopted (no speculative optimisation). Not reproducible; measured 237.4 KB on main, fixed to 157.9 KB by zod/mini (R11-D03, #358).
- Tests: web 39 files / 267 tests pass; `tsc --noEmit` clean; web build OK; `make lint` OK.
- Decision: decided by AI under owner's full authority 2026-12-05, owner may revert.
- CSP fix (round 2): zod 4 probes JIT with `new Function`, which the production CSP (no unsafe-eval) reports as a violation; all web imports now go through `apps/web/src/lib/zod.ts`, which sets `z.config({ jitless: true })` (test: `src/__tests__/zod-jitless.test.ts`).

## Run 12 (R12-03): scheduled `security` workflow failures
- Scheduled runs failed on 2026-11-09/16/23/30 (last: 46421840927 at 3700d2d, jobs Semgrep SAST, pnpm audit, Image scan api; its logs have expired, so the exact findings are not recoverable). Causes were fixed in later merges: R10-14 (#330 high/critical advisories), R10-10 (#341 ZAP/CSP), R11-01a/b/c (#349, #354, #355 JS and worker advisories), R11-D06 (#369).
- Fresh `workflow_dispatch` on main f77eba8 (run 47597139061): Semgrep 0 findings (141 rules, 1312 files); pip-audit api/worker/phi-service/ai-gateway "No known vulnerabilities found"; Trivy api HIGH/CRITICAL fixable: clean (exit 0); pnpm audit `--prod --audit-level high`: 8 moderate, 0 high/critical (matches local run).
- No dependency, Dockerfile or ignore change was needed, so no new ignore entry (and no expiry) exists. Residual: 8 prod Moderates, below the workflow threshold (see R11-01 sections).
- Owner action: none required. Note `sca-node` has `continue-on-error: true`, so it reports success even when it fails; make it blocking now that it is clean (workflow edit, out of scope here).
- Base images pinned by digest (R12-X03, risk R33): `python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d` (api, worker), `node:20-alpine@sha256:fb4cd12c85ee03686f6af5362a0b0d56d50c58a04632e6c0fb8363f609372293` (web); tags unchanged. Dependabot has no docker ecosystem entry (owner action).
