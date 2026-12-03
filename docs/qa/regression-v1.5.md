# Regression run v1.5 (S20-T197)

Run on 2026-12-04 on a dev host (WSL2, Linux 6.18, Python 3.10, Docker available, so Testcontainers DB tests ran) from `origin/main` @ 2e6a017eb982fb92fac6606d04aecba794c19d4b (after #270), fresh worktree, `pnpm install --frozen-lockfile` first. Synthetic data only. Every result is the real output of the command shown. No product file was changed by this task.

## Results

| Check | Command | Result |
| --- | --- | --- |
| Install | `pnpm install --frozen-lockfile` | OK |
| Python lint | `uv run ruff check . && uv run ruff format --check .` | exit 0: "All checks passed!", 898 files already formatted (ruff warns rule UP038 was removed; harmless) |
| Python tests | `uv run pytest` (whole repo) | 1108 passed, 9 skipped, 0 failed, 2 warnings, 356.8 s (1117 collected) |
| Architecture | `make api-lint` | 12 contracts kept, 0 broken |
| Data catalog | `uv run python tools/check_data_catalog.py` | 198 migration columns checked, 0 problem(s) |
| Runbooks | `python3 tools/check_runbooks.py` | exit 0 (no output) |
| Skills | `make skills-check` | 0 problem(s), 23 skills, catalog regenerated with no diff |
| Claims lint | `claims_lint.py` on `docs/release-notes/v1.5.{en,vi}.md`, `docs/user-guide/digital-import.{en,vi}.md` | BLOCK=0 REVIEW=0, PASS |
| Web lint | `pnpm lint` | "No ESLint warnings or errors" |
| Web typecheck | `pnpm typecheck` | exit 0 (web, api-client, design-system, anatomy-assets) |
| Web tests | `pnpm test` | design-system 1 file / 16 tests passed; web vitest 33 files / 232 tests passed (4.0 s) |

Skips (9): all need OpenCV (`cv2`), not installed on this host: `apps/worker/tests/ocr/test_preprocess_cv.py` and 8 in `apps/worker/tests/intake/test_validate.py`. Environment limit, not a product result.

Notes: `pnpm lint` prints a Next.js warning about multiple lockfiles (worktree artefact, not a repo defect). The first full pytest run printed no summary line (repo config is already quiet); the counts above come from a second run with `--junitxml`, which matches the first (exit 0).

## v1.5 scope trace

Counts are collected tests in the named file(s), all passed, 0 skipped.

| v1.5 item | Covering tests | Result |
| --- | --- | --- |
| Digital import: text-layer PDF | `apps/worker/tests/test_importers_pdf_text.py` | 17 passed |
| Digital import: DOCX | `apps/worker/tests/test_importers_docx.py` | 21 passed |
| Digital import: FHIR Bundle | `apps/worker/tests/test_importers_fhir.py` | 15 passed |
| Digital import pipeline routing | `apps/worker/tests/test_digital_import.py` | 18 passed |
| Hidden-text fix (#263) | `test_importers_pdf_text.py` (`_hidden_run`, render modes), `test_importers_docx.py::test_hidden_runs_never_reach_output` (vanish, specVanish, webHidden) | passed |
| Source-conflict merge | `apps/api/tests/clinical/test_source_merge.py` | 5 passed |
| Anatomy templates (male/female/child, special anatomy) | `apps/worker/tests/anatomy/test_anatomy.py` + `apps/api/tests/patient/test_anatomy.py` (84 together), `apps/api/tests/patient/test_special_anatomy_set.py` | 84 + 30 passed |
| Donation: consent | `apps/api/tests/dsr/test_consents.py`, `apps/api/tests/document/test_ai_consent.py` | 12 + 7 passed |
| Donation: pipeline and de-id fixes (#260, #270 KEEP allow patterns, mandatory name check) | `ml/donation/tests/test_donation.py` (e.g. `test_keep_value_outside_allow_pattern_dropped`, `test_keep_string_with_free_text_is_dropped`, `test_scan_catches_planted_phone_email_name_id`) | 89 passed |
| Donation: definer with consent snapshot (#267) | `apps/api/tests/db/test_donation_definer.py` (Testcontainers Postgres, incl. migration down/up) | 6 passed |
| New Units: respiratory, kidney_urology | `apps/worker/tests/extraction/test_units_respiratory_kidney.py`, `tests/assets/test_unit_configs.py` | 6 + 6 passed |
| Cascade | `apps/ai-gateway/tests/test_cascade.py` | 15 passed |
| Fallback | `apps/ai-gateway/tests/test_fallback.py` | 5 passed |
| Authorization on endpoints | `apps/api/tests/authz/test_route_matrix.py` | 3 passed |

Related but outside the v1.5 list: DICOM de-identification `apps/worker/tests/imaging/test_deid.py` (20 passed; v2 CT work, #266).

## Not run

| Check | Why |
| --- | --- |
| Playwright e2e and axe a11y (`make e2e`) | Not run here. Chromium libraries are not installed on this host. Last recorded results: `docs/qa/compat-matrix.md`, `docs/qa/a11y-report.md` |
| k6 load (`make load`) and OWASP ZAP | Not run here. Need a staging environment; baseline in `docs/qa/perf-report.md` |
| Real extraction quality (field F1, region accuracy) | No model predictions exist; not evaluated |
| Manual review of `docs/release-notes/v1.5.*` content | Only the automated claims lint ran; clinical-safety and medical-content sign-off are human items |

## Defects found

Severity per `docs/qa/test-strategy.md` section 9.

- S1: 0
- S2: 0
- S3: 0
- S4: 0 (the 9 OpenCV skips are an environment limit; the Next.js multi-lockfile warning is a worktree artefact)

No command failed, so no new defect was raised. Carried from earlier reports and not re-verified: `docs/qa/a11y-report.md` row 5 (non-text contrast of `severity.mild` and `severity.reference` light below 3:1, moderate, needs CSO and designer sign-off).

## Verdict for G5 input

**Green** for everything that could run on this host: all automated checks passed on `2e6a017`, every v1.5 scope item maps to passing tests, 0 open S1/S2. This is not asserted for the Not-run items (Playwright/axe, k6, ZAP, model quality, human content and safety sign-off), which G5 must take from other evidence.
