# Final regression (pre-release)

What we run before a release, how to run it, and the recorded results. A cell is filled only with a command that was actually run; everything else says "not run" and why. Synthetic data only.

## The suite

| # | Layer | Command | Detail doc |
| --- | --- | --- | --- |
| 1 | Python unit/integration (all apps + `tests/`) | `make test` (`uv run pytest`) | `docs/qa/test-strategy.md` |
| 2 | Web unit | `pnpm test` (vitest) | `docs/qa/test-strategy.md` |
| 3 | Authorisation matrix | `uv run pytest apps/api/tests/authz` | `docs/qa/authz-matrix.md` |
| 4 | E2E (Playwright) | `pnpm --filter @medilens/web e2e` | `tests/e2e/README.md`, `docs/qa/compat-matrix.md` |
| 5 | Accessibility (axe) | `tests/e2e/a11y.spec.ts` via Playwright | `docs/qa/a11y-report.md` |
| 6 | Performance smoke (k6) | `tests/load/smoke.js` | `tests/load/README.md`, `docs/qa/perf-report.md` |
| 7 | DAST baseline (ZAP, fuzz, IDOR probe) | `tests/dast/run_zap.sh`, `run_fuzz.sh` | `tests/dast/README.md` |
| 8 | Lint + architecture | `make lint`, `cd apps/api && uv run lint-imports` | `RULES.md` |
| 9 | Prod smoke (read-only, after deploy) | `python tests/smoke/prod_smoke.py --base-url <web> [--api-url <api>]` | this file |

## Running it before a release

1. Local: rows 1-3 and 8 on the release commit; all must be green.
2. Staging (needs a deployed stack and browsers): rows 4-7. Compare with the previous report in `docs/qa/` and record any regression.
3. After deploying prod: row 9. It issues GET requests only. It checks `/healthz` and `/readyz`, web `/` returns 200 with CSP, HSTS and `X-Content-Type-Options`, `/.well-known/security.txt` has a `Contact:` field, an unauthenticated `/v1` call returns 401 `application/problem+json`, and `/openapi.json` is hidden (404; the API turns docs off in prod). It exits non-zero on any failure. An optional bearer token goes in env `MEDILENS_SMOKE_TOKEN` (never printed, never a flag).
4. Feed the results to the release gate (`medilens-qc-release-gatekeeper`); a failed row blocks GO.

## Results

Recorded 2026-12-03 on a dev host (WSL2) at `origin/main` + this PR's `tests/smoke`.

| # | Result |
| --- | --- |
| 1 | `uv run pytest tests`: 122 passed. `make test` full run: failed at the pnpm step (`vitest: not found`, `node_modules` missing); its Python output was not captured, so no full-suite claim |
| 2 | not run: `pnpm test` failed to start (`node_modules` missing in this worktree, `spawn ENOENT`); no web result |
| 3 | not run (needs Docker/Testcontainers) |
| 4 | not run (needs staging / browsers) |
| 5 | not run (needs staging / browsers) |
| 6 | not run (needs staging; k6) |
| 7 | not run (needs staging; ZAP in Docker) |
| 8 | `uvx ruff check` + `ruff format --check` on `tests/smoke`: clean. `make lint`: failed at the web step (`next lint`, `node_modules` missing); not a pass |
| 9 | `uv run pytest tests/smoke`: 5 passed (stub server; pass, fail, unreachable, no `--base-url`, token not printed). Not run against any real environment |
