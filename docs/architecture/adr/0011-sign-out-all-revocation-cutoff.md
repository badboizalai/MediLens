# ADR 0011: Sign out all devices via per-user token cutoff

Status: accepted (decided by AI under owner's full authority 2026-12-05, owner may revert). Control: SEC-ID-07.

## Context
Cognito `AdminUserGlobalSignOut` revokes refresh tokens only. Access tokens stay valid until `exp` (<= 15 min, SEC-ID-04), so the API must also reject them.

## Decision
- `POST /v1/me/sessions/revoke` (caller only, no parameters) stores a per-user cutoff `T` and calls the IdP behind the `SessionRevoker` port. `TokenValidator` rejects any token with `iat <= T`.
- The cutoff lives in Redis (`RedisRevocationStore`, key TTL = max token lifetime + 60 s), shared by all API tasks. Default backend is `memory` (single task / local / tests only); set `MEDILENS_OIDC_REVOCATION_BACKEND=redis` in any multi-task deployment (owner action).
- Cutoff is written before the IdP call: access tokens die even if the IdP call fails (502, retry is safe). A Redis write error propagates (no false "signed out").
- Redis read error fails OPEN (logged): refresh tokens are already revoked, residual exposure <= 15 min. Revisit if availability of Redis is trusted enough to fail closed.
- Granularity is 1 second (`iat` is an integer): a token issued in the same second as the sign-out is also rejected.

## Not built
Sessions list (needs product decision on device naming/retention of device metadata; Cognito does not list sessions). Owner action.
