# Regression run v2 (S24-T238)

Run on 2026-12-04 on a dev host (WSL2, Linux 6.18, Python 3.10, Docker available, so Testcontainers DB tests ran) from `origin/main` @ 90996d18d9e2f912bc6ce85ee5dd571b85c1a68d (`git merge origin/main` was a no-op right before the run). Synthetic data only. Every result is the real output of the command shown. No product file was changed by this task.

## Results

| Check | Command | Result |
| --- | --- | --- |
| Python tests | `uv run pytest -q -p no:cacheprovider --junitxml=...` (whole repo, foreground) | 1341 collected: 1332 passed, 9 skipped, 0 failed, 0 errors, 3 warnings, 301.2 s |
| Architecture | `make api-lint` | "Contracts: 12 kept, 0 broken." |
| Runbooks | `python3 tools/check_runbooks.py` | exit 0 (no output) |
| Model supply chain | `uv run python tools/model_supply_chain.py ml/registry/models.toml` | "OK 2 model entries checked" |
| Claims lint | `claims_lint.py regulatory docs/ux apps/web/messages` (paths from `make governance`) | BLOCK=0 REVIEW=3 -> PASS |
| Web tests | `pnpm --filter web test` (vitest) | 35 files passed, 248 tests passed, 6.0 s |
| Web lint | `pnpm --filter web lint` | "No ESLint warnings or errors" |

Skips (9): all need OpenCV (`cv2`), not installed on this host: collection skip of `apps/worker/tests/ocr/test_preprocess_cv.py` and 8 in `apps/worker/tests/intake/test_validate.py` ("opencv not installed"). Environment limit, not a product result. Same 9 as v1.5.

Warnings (3, none from product code): Starlette `httpx` TestClient deprecation, `testcontainers.postgres` deprecation, a pydicom VR SH length warning in `apps/worker/tests/imaging/test_series.py::test_corrupt_element_length_raises_series_error` (deliberately corrupt input).

Claims lint REVIEW items (not blocking, each is the word "diagnosis"/"chan doan" in a negation): `docs/ux/special-anatomy-spec.md:5`, `apps/web/messages/en.json:479` ("not a diagnosis" disclaimer), `apps/web/messages/vi.json:479` (VI equivalent). Need a human glance only if the lint rule requires `claims-ok` markers.

Growth since v1.5 (2e6a017): Python 1117 -> 1341 collected tests; web vitest 232 -> 248 tests.

## Not run

| Check | Why |
| --- | --- |
| Playwright e2e and axe a11y | Not run, by instruction for this task (heavy, separate). Last recorded: `docs/qa/compat-matrix.md`, `docs/qa/a11y-report.md` |
| k6 load and OWASP ZAP | Not run, by instruction; need staging. Baseline in `docs/qa/perf-report.md` |
| Real CT / GPU path | No real CT and no GPU in this environment; segmentation, meshing and registration quality not evaluated |
| Extraction quality (field F1, region accuracy) | No model predictions exist; not evaluated |
| `make lint`, `make typecheck`, data catalog, skills-check, full `make governance` | Not requested for this run (only the listed subset ran) |
| Human sign-offs (clinical safety, medical content, CT clinical validation) | Human items |

## Defects found

- S1: 0, S2: 0, S3: 0, S4: 0 (9 OpenCV skips are an environment limit).

No command failed, so no defect was raised.

## Residual risks

- CT features are behind flags that are OFF; this run shows the code paths pass tests, not that CT works in production.
- No real CT data and no GPU: imaging tests use synthetic DICOM only.
- The AppConfig sidecar is not deployed, so flag/fallback switching is tested against fakes, not the real service.
- The Not-run items above (browser e2e/a11y, load, ZAP, model quality, human sign-offs) must come from other evidence at G5.
- Carried, not re-verified: `docs/qa/a11y-report.md` row 5 (non-text contrast of `severity.mild` / `severity.reference` light below 3:1).

## Verdict for G5 input

**Green** for what ran: all automated checks passed on `90996d1`, 0 failures, 0 open S1/S2. Not asserted for the Not-run items.
