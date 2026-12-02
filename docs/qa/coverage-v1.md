# Coverage and i18n evidence v1 (COV)

Evidence for release-gate checks RG-04 (coverage) and RG-21 (i18n), S14-T139 readiness #186.
Reproduce with `make coverage` and `make i18n-check` (synthetic data only). Numbers below are pasted from a real run.

## Results vs RULES C4

| Scope | Measured | C4 threshold | Verdict |
|---|---|---|---|
| API overall (`apps/api`, line coverage, 253 tests) | 95% (2614 stmts, 139 missed) | >= 70% | PASS |
| API domain layers (`*/domain/*`, aggregated) | 98.1% (424/432 stmts) | >= 85% | PASS |
| Web overall (vitest v8, lines, 113 tests) | 76.08% stmts / 87.74% branch / 78.53% funcs | >= 70% | PASS |
| i18n VI/EN parity (325 keys each) | RESULT: PASS, 2 WARN | no missing keys/placeholders | PASS |

Scope caveats: the API run covers `apps/api` tests only (not top-level `tests/`); coverage.py default is line coverage (no branch). The web figure includes config files at 0% (`next.config.mjs`, tailwind config, `i18n.ts`, `middleware.ts`, `layout.tsx`, `_header.tsx`), which pulls the total down. A web "domain" layer is not separately defined, so only the overall threshold is assessed there.

## Command output (trimmed)

```
$ make coverage
TOTAL                                    2614    139    95%
253 passed, 2 warnings in 235.28s (0:03:55)
API domain layers: 424/432 = 98.1%
 Test Files  26 passed (26)
      Tests  113 passed (113)
All files          |   76.08 |    87.74 |   78.53 |   76.08 |

$ make i18n-check
apps/web/messages/vi.json: 325 keys · apps/web/messages/en.json: 325 keys
WARN  identical in both locales (untranslated?): upload.size = '{mb} MB'
WARN  identical in both locales (untranslated?): viewer.item = '{region}: {severity}'
RESULT: PASS
```

The two WARNs are placeholder-only strings that legitimately match across locales.

## Lowest-covered domain modules (follow-ups)

| File | Coverage | Stmts |
|---|---|---|
| `modules/knowledge/domain/models.py` | 96.2% | 78 |
| `modules/clinical/domain/models.py` | 96.6% | 147 |

All other domain files are 100%. Lowest non-domain files (not blocking C4):

- `modules/knowledge/ingest.py` 0% (20 stmts)
- `modules/document/infra/s3_storage.py` 59.3% (81)
- `shared/outbox_relay.py` 66.7% (45)
- `modules/identity/infra/service_token.py` 79.7% (69)
- Web: `next.config.mjs`, `tailwind.config.ts`, `i18n.ts`, `middleware.ts`, `[locale]/layout.tsx`, `_header.tsx` at 0%.

## Dependencies added (dev only)

- `pytest-cov>=5` (apps/api dev group): measures API coverage; no stdlib equivalent.
- `@vitest/coverage-v8@2.1.8` (apps/web devDependency): pinned to the installed vitest 2.1.8, required for `vitest --coverage`.
