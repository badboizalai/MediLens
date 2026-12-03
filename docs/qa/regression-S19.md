# Regression run S19 (T189)

Run on 2026-12-03 on a dev host (WSL2, Linux 6.18, Python 3.10, Docker available) from `origin/main` @ 7979cb1 (after #232), fresh worktree, `pnpm install --frozen-lockfile` first. Synthetic data only. Every result below is the real output of the command shown; nothing is inferred. No product file was changed by this task.

## Results

| Check | Command | Result |
| --- | --- | --- |
| Install | `pnpm install --frozen-lockfile` | OK (lockfile up to date) |
| Lint | `make lint` | exit 0: ruff "All checks passed!", 851 files already formatted, web ESLint "No ESLint warnings or errors", skills-check "0 problem(s)", 23 skills |
| Tests | `make test` | exit 0: Python `uv run pytest` 906 passed, 9 skipped, 2 warnings (260 s); design-system 1 file / 16 tests passed; web vitest 31 files / 136 tests passed |
| i18n | `make i18n-check` | RESULT: PASS (3 WARN: identical VI/EN strings `upload.size`, `viewer.item`, `viewerSpecial.deviceItem`; they are pure placeholders, not missing translations) |
| Migrations | `cd apps/api && uv run alembic heads` | single head `0014 (head)` |
| Architecture | `cd apps/api && uv run lint-imports` | 12 contracts kept, 0 broken |
| Worker extraction, all 5 Units (dental, cardiology, oncology, respiratory, kidney_urology) | `uv run --project apps/worker pytest apps/worker/tests/extraction -v` | 50 passed (`test_extraction`, `test_prompt_v2`, `test_export`, `test_units_respiratory_kidney` 6 tests) |
| Eval harness tests | `cd ml/eval/extraction && uv run --no-project --with pytest pytest -q` | 15 passed |
| Eval golden-v2 | `python3 -m extraction_eval run --gold ../golden-v2/gold.jsonl --pred <empty file>` | exit 0, prints exactly `no predictions for 600 gold docs in ../golden-v2/gold.jsonl: F1 not computed (no model results yet)` |
| Eval golden-v3 | same with `../golden-v3/gold.jsonl` | exit 0, prints exactly `no predictions for 400 gold docs in ../golden-v3/gold.jsonl: F1 not computed (no model results yet)` |
| Eval golden-v1 (reference) | `python3 -m extraction_eval run --out-dir <tmp>` | ran, scoring the seeded baseline; baseline is NOT a model result (`ml/eval/extraction/README.md`), so no quality figure is quoted |
| Data catalog | `python3 tools/check_data_catalog.py` | 198 migration columns checked, 0 problem(s) |
| Governance | `make governance` | exit 0, PASS: skills 0 problems; contracts ok; skill script tests 90 passed, 1 skipped; hazard check and licence register pass; claims lint BLOCK=0 REVIEW=1 (`docs/ux/special-anatomy-spec.md:5` word "diagnosis", to be marked claims-ok if it quotes a record field) |

Skips (9): all need OpenCV (`cv2`), not installed on this host: `apps/worker/tests/ocr/test_preprocess_cv.py` and 8 in `apps/worker/tests/intake/test_validate.py`. Environment limit, not a product result.

Notes: the eval harness has no per-Unit "no predictions" mode; v2 (600 docs) and v3 (400 docs) report F1 as not computed because no model predictions exist yet. Licence register WARNs (LIC-010..013 "unclear, ask Regulatory", share-alike) are existing human items.

## Not run

| Check | Why |
| --- | --- |
| Playwright e2e and axe a11y (`make e2e`) | Chromium libraries missing on this host (`libnspr4`, `libnss3`, `libasound`; needs `sudo npx playwright install-deps chromium`). Last recorded green run: `docs/qa/compat-matrix.md`; a11y status: `docs/qa/a11y-report.md` |
| k6 load (`make load`) and OWASP ZAP | Need a staging environment; baseline in `docs/qa/perf-report.md` |
| Real extraction quality (field F1, region accuracy) | No model predictions exist yet; thresholds in `ml/eval/extraction/thresholds.json` not evaluated |

## Open defects

Severity per `docs/qa/test-strategy.md` section 9.

- Open S1: 0
- Open S2: 0

No command failed, so no new defect was raised by this run. Not re-verified here (carried from earlier reports): `docs/qa/a11y-report.md` row 5, non-text contrast of `severity.mild` and `severity.reference` light below 3:1, rated moderate (not S1/S2), needs CSO and designer sign-off.

Acceptance "0 open S1/S2" holds for everything that could run on this host; it is not asserted for the Not-run items above.
