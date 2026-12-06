# identity (Cognito user pool)

User pool + public PKCE app client (authorization code only, no secret, no implicit/password flows).
Outputs: `issuer_url` (= `AUTH_OIDC_ISSUER` and the API's expected `iss`), `client_id` (`AUTH_OIDC_CLIENT_ID`), `user_pool_id`.

## Requirement mapping
| SEC | Control | Note |
|---|---|---|
| SEC-ID-02 | `minimum_length = 12`, no expiry/history configured; advanced security `ENFORCED` | Cognito has no native breached-password list. Compromised-credential detection (Plus tier) is the closest control; a full NIST list check is a gap. |
| SEC-ID-03 | `mfa_configuration = "ON"`, TOTP only | ON covers Clinician, Admin and Patient (stricter than "patient when sharing is on"). `OPTIONAL` cannot enforce per role. |
| SEC-ID-06 | Cognito built-in lockout (temporary, after repeated failures) + adaptive authentication | Per-IP rate limits and CAPTCHA after 3 failures are NOT in Cognito: handle in `edge-security` (WAF rate rules / CAPTCHA). Exact lockout threshold is Cognito-managed; verify it. |

## Deploy-time checks (human)
- Plus tier is billed per MAU; confirm cost approval.
- `callback_urls` must exactly equal `<web-origin>/api/auth/callback/oidc`; no wildcards.
- Enrol a test user: TOTP is required at first sign-in; repeated bad passwords trigger lockout.
- Web config passes `clientSecret`; for this public client leave `AUTH_OIDC_CLIENT_SECRET` unset and confirm Auth.js uses token endpoint auth `none`.
- Cognito access tokens carry `client_id` (no `aud`); id tokens carry `aud`. Confirm the API's audience check matches the token type it receives.
- Keep `deletion_protection` on; disable only via a reviewed change.

## SEC-ID-08 (new device/country email)
- `aws_cognito_risk_configuration` notifies on low/medium/high takeover risk (low: allow, medium: `MFA_REQUIRED`, high: `BLOCK`) and blocks compromised credentials. Created only when `ses_source_arn` is set; empty (default) skips it, so envs without a verified SES identity keep applying.
- Owner action: verify an SES identity (and leave sandbox) in the pool's region, then set `ses_source_arn` (and `risk_email_from`) in staging/prod tfvars.
- Not covered: email on password or MFA change. Cognito does not send it; it needs an app-side mailer (SES send on password/MFA events, template, rate limit, privacy review) and is deliberately not built.
