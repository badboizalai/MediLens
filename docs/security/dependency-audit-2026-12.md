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
- Bundle: worst route `/[locale]/(app)/documents/[id]/review` first-load 162.9 KB (R10-13) -> 174.3 KB gzip (+11.4 KB, zod 4 core is larger); within the ADR-0008 budget, `make bundle-check` exit 0. `zod/mini` not adopted (no speculative optimisation).
- Tests: web 39 files / 267 tests pass; `tsc --noEmit` clean; web build OK; `make lint` OK.
- Decision: decided by AI under owner's full authority 2026-12-05, owner may revert.
- CSP fix (round 2): zod 4 probes JIT with `new Function`, which the production CSP (no unsafe-eval) reports as a violation; all web imports now go through `apps/web/src/lib/zod.ts`, which sets `z.config({ jitless: true })` (test: `src/__tests__/zod-jitless.test.ts`).
