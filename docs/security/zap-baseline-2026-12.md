# OWASP ZAP baseline, 2026-12-05 (R10-10)

Owner skill: medilens-security-engineer. Local stack only; synthetic/empty DB, no auth tokens.
Raw reports kept outside the repo (`/tmp/claude-1000/zap`), not committed.

## Setup
- ZAP 2.17.1 (`ghcr.io/zaproxy/zaproxy:stable`, image `sha256:d0fa70b1d435`), `--network host`.
- API: Postgres + SeaweedFS from `tests/load/docker-compose.k6.yml` (project `medilens-zap`), `alembic upgrade head`, `uv run uvicorn medilens.main:app --host 127.0.0.1 --port 8000` (`env=local`, so `/docs` and `/openapi.json` are served).
- Web: `pnpm --filter @medilens/web build && pnpm --filter @medilens/web start` (production build, port 3000, headers from `apps/web/next.config.headers.mjs`).

| Target | Command | URLs |
|---|---|---|
| Web | `zap-baseline.py -t http://localhost:3000 -J web.json -r web.html -I` | 21 |
| API | `zap-baseline.py -t http://localhost:8000 -J api.json -r api.html -I` | 3 |
| API OpenAPI | `zap-api-scan.py -t http://localhost:8000/openapi.json -f openapi -J apiscan.json -r apiscan.html -I` | 141 (49 imported) |
| Swagger UI | `zap-baseline.py -t http://localhost:8000/docs -J docs.json -r docs.html -I` | 5 |

`zap-api-scan.py` also runs active rules; it was pointed at localhost only and unauthenticated (protected routes return 401).

## Counts (alert types, by risk)
| Target | Before H/M/L/I | After H/M/L/I |
|---|---|---|
| Web | 0 / 3 / 3 / 4 | unchanged (no web change) |
| API baseline | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1 |
| API OpenAPI scan | 0 / 0 / 0 / 2 | 0 / 0 / 0 / 2 |
| Swagger UI `/docs` | 0 / 2 / 4 / 2 | 0 / 3 / 4 / 2 |

`/docs` went from "no CSP" (10038) to a restrictive CSP that ZAP still rates Medium for `'unsafe-inline'` (10055 script + style). Real exposure is lower; see the fix below.

## Triage
| Id | Name | Risk (conf.) | URLs | Verdict |
|---|---|---|---|---|
| 10202 | Absence of Anti-CSRF Tokens | Medium (Low) | 4 | False positive. The form is the sign-in/sign-out Next.js Server Action (`apps/web/src/app/[locale]/_header.tsx`). Next 15 only runs actions on POST and rejects a mismatched `Origin`/`Host`; bound args are encrypted. |
| 10055 | CSP: script-src unsafe-inline (web) | Medium (High) | 3 | True positive, accepted for now. Documented shortcut in `apps/web/next.config.headers.mjs` (lines 2-3): Next's inline bootstrap needs it without nonces. The fix (nonce CSP set in `apps/web/src/middleware.ts`) is outside this task's paths. Follow-up below. React escapes output, so this only loses defence in depth. |
| 10055 | CSP: style-src unsafe-inline (web) | Medium (High) | 2 | Accepted. React `style` attributes and the `ThemeStyle` `<style>` tag need it; nonces do not cover style attributes. Style injection cannot run script. |
| 10038 | CSP Header Not Set (`/docs`) | Medium (High) | 1 | True positive, non-prod only (`docs_enabled` is false in prod, `apps/api/src/medilens/core/config.py:42`). **Fixed** (see below). |
| 90003 | Sub Resource Integrity Attribute Missing (`/docs`) | Medium (High) | 1 | Accepted, non-prod only. FastAPI's Swagger page loads `swagger-ui-dist@5` from jsDelivr and has no SRI option. The new CSP keeps scripts to that CDN and `connect-src 'self'`. |
| 10055 | CSP unsafe-inline (`/docs`, after fix) | Medium (High) | 1 | Accepted, non-prod only. FastAPI's inline `SwaggerUIBundle(...)` bootstrap needs it. |
| 10010 | Cookie No HttpOnly Flag | Low | 3 | Accepted. `NEXT_LOCALE` (next-intl) holds only `vi`/`en`. |
| 90004 | COEP missing (web, `/docs`) | Low | 4+1 | Accepted. `require-corp` would block presigned S3 images/GLBs that send no CORP. |
| 90004 | CORP missing on `/_next/static/*` | Low | 5 | Accepted: public static bundles. Optional hardening: add `Cross-Origin-Resource-Policy: same-origin` to `buildSecurityHeaders`. |
| 90004 | COOP missing (`/docs`) | Low | 1 | Accepted, non-prod Swagger page. |
| 10017 | Cross-Domain JS Source File Inclusion (`/docs`) | Low | 1 | Accepted, same as 90003. |
| 10063 | Permissions Policy Not Set (`/docs`) | Low | 1 | Accepted, non-prod Swagger page. Web sets it. |
| 10019 | Content-Type Header Missing | Info | 2 | Accepted: empty-body 307 locale redirect. |
| 10049 | Non-Storable / Storable Content | Info | 4+5 (web), 3 / 5 (API) | Intended: API and HTML are `no-store`; hashed `/_next/static` assets are immutable. |
| 10031 | User Controllable HTML Attribute | Info (Low) | 3 | False positive: Server Action hidden fields echo their own values. See the `[locale]` note below. |
| 10109 | Modern Web Application | Info | 1 | Informational. |
| 100000 | Client Error response code | Info | 135 | Expected: unauthenticated scan gets 401/404/422. |

### Local-http items checked against production config
- HSTS: sent by both apps even on http (`next.config.headers.mjs`, `SecurityHeadersMiddleware` in `apps/api/src/medilens/core/middleware.py`). The ALB serves only TLS 1.2/1.3 on 443 and redirects 80 to 443 (`infra/terraform/modules/alb/main.tf`, listeners `https` and `http_redirect`).
- Cookie `Secure` (10011) passed only because ZAP checks it over https. Auth.js adds `Secure` and the `__Secure-` prefix on https. `NEXT_LOCALE` has no `Secure` flag, but it is not sensitive (Low, see above).
- The web CSP `connect-src` had no API origin because the build ran without `NEXT_PUBLIC_API_BASE_URL`. ZAP verdicts do not change.

## Fixes
- API `/docs` and `/openapi.json` now send `Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data: https://fastapi.tiangolo.com; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'` (`apps/api/src/medilens/core/middleware.py`). Test: `apps/api/tests/test_security_headers.py::test_docs_get_restrictive_csp`. Checked by loading `/docs` in headless Chromium (Playwright 1.55.1 container): 36 operations rendered, 0 console/CSP errors.

## Remaining / follow-ups
- Web nonce-based CSP (drops script `'unsafe-inline'`): set the CSP with a per-request nonce in `apps/web/src/middleware.ts`. Pages using the nonce must render dynamically. Frontend + security task.
- `[locale]` segment is not validated: `/robots.txt` and `/sitemap.xml` render the app with `<html lang="robots.txt">` (the middleware matcher skips dotted paths). React escapes it, so not XSS. Call `notFound()` for unsupported locales. Frontend task (Info).
- Owner decision: whether staging should serve `/docs` publicly. Staging has docs on (`env != "prod"`). Restrict with WAF/IP allowlist or turn docs on only for `local`/`dev`.

## Caveats
- Baseline = passive scan plus a traditional spider. Only 21 web URLs and 3 API URLs were reached; authenticated pages and endpoints were not crawled (no login context).
- The OpenAPI scan ran active rules unauthenticated, so it only exercised 401/validation paths.
- This is not a penetration test. Gate G3-P still needs the human pentest (`docs/security/pentest-RoE.md`, `pentest-scope-v2.md`).
