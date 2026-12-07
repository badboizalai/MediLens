# Mutation testing of security-critical code (R13-02, 2026-12)

Goal: find assertions that do not actually protect authorization, RLS scoping, PII redaction,
log scrubbing and the consent gate, then add behavioural tests that kill the survivors.
Tool: `mutmut` 3.x, run locally via `uv run --with mutmut` (not a project dependency; its config
lives in a scratch directory outside the repo). Synthetic data only.

## Results

Counts are mutants (mutmut function-level mutations; module-level regex constants are not mutated).

| Target (file :: function) | Mutants | Before: killed / survived / no tests | After: killed / survived |
| --- | ---: | --- | --- |
| `ai-gateway/redaction.py` :: `redact` | 36 | 22 / 9 / 0 (+5 timeout) | 33 / 3 (equivalent) |
| `api/shared/auth.py` :: `get_current_user`, `require_role`, `Principal.has_role` | 37 | 17 / 20 / 0 | 35 / 2 (equivalent) |
| `api/core/logging.py` :: `drop_phi`, `_scrub` | 8 | 7 / 1 / 0 | 8 / 0 |
| `api/core/db.py` :: `scope_to_profiles` | 16 | 15 / 1 / 0 | 16 / 0 |
| `api/core/db.py` :: `assert_rls_enforced` | 16 | 0 / 0 / 16 | 16 / 0 |
| `api/modules/admin/api/router.py` :: `require_admin`, `admin_role` | 14 | 8 / 6 / 0 | 14 / 0 |
| `api/modules/document/application/service.py` :: `UploadService._require_consents`, `_scope`, `get` (consent gate, ownership) | 21 | 17 / 4 / 0 | 21 / 0 |
| `api/modules/sharing/application/service.py` :: `SharingService` ownership/grantee checks (`_owner`, `create`, `list_shares`, `revoke`, `_permitted_grant`, `get_share`, `read_findings`) | 149 | 130 / 19 / 0 | 149 / 0 |
| **API subtotal** | **261** | **194 / 51 / 16** | **259 / 2** |

No mutant timed out in the API run; the 5 gateway timeouts (counter mutants in `redact`) became kills.
"No tests" for `assert_rls_enforced` only means the baseline test selection did not include
`test_rls_role_guard.py` / `test_entrypoint_rls_guard.py`; the new unit tests pin it directly.

New tests: `apps/ai-gateway/tests/test_mutation_redaction.py` (7) and
`apps/api/tests/shared/test_mutation_security.py` (60, pure fakes, no DB).

## Equivalent survivors (not killable by behaviour)

| Mutant | Why equivalent |
| --- | --- |
| `get_current_user`: header key `"authorization"` -> `"AUTHORIZATION"` | Starlette header lookup is case-insensitive. |
| `get_current_user`: `.get("authorization", "")` -> default `"XXXX"` | A missing header yields scheme `XXXX`, which is not `bearer`: same 401 and message. |
| `redact`: `group_only and m.lastindex` -> `or` | Group-only patterns always capture; the others have no capturing group, so `lastindex` is `None` for them. |
| `redact`: `m.group(1)[e - base:]` and `e + base` in the group-only branch | Every group-only pattern ends with its capture group, so the suffix after the value is always `""`. A future pattern with trailing text needs its own test. |

## Run 15 (R15-03, 2026-12-06, main e6c0044)

Re-ran the same tool and config as above on current main (after #413 and #419).

| Target | Mutants | Before (R13 end state) killed / survived | After killed / survived |
| --- | ---: | --- | --- |
| `ai-gateway/redaction.py` :: `redact` | 36 | 33 / 3 | 36 / 0 |
| API security targets (6 files, unchanged selection) | 261 | 259 / 2 | 259 / 2 (both equivalent) |

The API survivor set did not change: `auth.py` was not touched by Run 14, and the other targets
still die. The three `redact` survivors (`..._15`, `..._26`, `..._27`) were equivalent only for the
shipped patterns, so they are now killed by two tests that inject a synthetic pattern with
`monkeypatch` in `apps/ai-gateway/tests/test_mutation_redaction.py`:

| Mutant | Killed by |
| --- | --- |
| `redact__mutmut_15` (`group_only and m.lastindex` -> `or`) | `test_non_group_only_pattern_replaces_the_whole_match_even_with_a_group` |
| `redact__mutmut_26` (`m.group(0)[e - base:]` -> `m.group(1)[...]`) and `redact__mutmut_27` (`e - base` -> `e + base`) | `test_group_only_pattern_keeps_text_after_the_captured_value` |

Remaining equivalent survivors (API, `shared/auth.py::get_current_user`), no test added:

| Mutant | Why equivalent |
| --- | --- |
| `get_current_user__mutmut_9` (`"authorization"` -> `"AUTHORIZATION"`) | Starlette `Request.headers` is case-insensitive; the real request cannot tell. |
| `get_current_user__mutmut_10` (default `""` -> `"XXXX"`) | A missing header gives scheme `XXXX`, which is not `bearer`: same 401 and message. |

Commands: as under "How to reproduce" (gateway: `--max-children 8`, 36 mutants in seconds; API
"after" selection, about 20 s of mutation after stats). Scratch copies lived outside the repo and
no mutmut cache is committed. No production defect found.

## How to reproduce

Scratch dir (outside the repo) = copy of `apps/api` (`src`, `tests`, `migrations`, `alembic.ini`) plus
`data/terminology` one level above; `setup.cfg`:

```
[mutmut]
source_paths=src/medilens
only_mutate=
	src/medilens/shared/auth.py
	src/medilens/core/logging.py
	src/medilens/core/db.py
	src/medilens/modules/admin/api/router.py
	src/medilens/modules/document/application/service.py
	src/medilens/modules/sharing/application/service.py
pytest_add_cli_args=
	-p
	no:cacheprovider
	--import-mode=importlib
pytest_add_cli_args_test_selection=
	tests/test_middleware.py
	tests/identity
	tests/authz
	tests/document/test_ai_consent.py
	tests/document/test_ownership_without_rls.py
	tests/sharing
	tests/db/test_rls_and_migration.py
	tests/shared/test_mutation_security.py   # "after" only
also_copy=
	migrations
	alembic.ini
```

Functions outside the target list were excluded by appending `# pragma: no mutate` to every line of
their body in the scratch copy. Command (PyPI deps in an ephemeral env so the repo's editable
install does not shadow `mutants/src`; run twice if the first stats pass fails to collect):

```
PYTHONPATH=$PWD/mutants/src uv run --no-project --python 3.10 --with mutmut --with pytest \
  --with fastapi --with pydantic --with pydantic-settings --with sqlalchemy --with alembic \
  --with "psycopg[binary]" --with redis --with boto3 --with structlog --with "PyJWT[crypto]" \
  --with pyyaml --with cedarpy --with httpx --with "testcontainers[postgres]" \
  mutmut run --max-children 6
```

Gateway: same pattern with `source_paths=src/medilens_ai_gateway`, `only_mutate=.../redaction.py`,
`also_copy=config`, tests `test_gateway.py test_cascade.py test_guardrails.py` (+ the new file for
"after"), `--max-children 8`. Wall time: API baseline about 11 minutes, "after" about 1 minute.

## Defects

None found: every survivor was a missing assertion, not a code bug.
