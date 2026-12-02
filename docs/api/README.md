# MediLens API docs index

This page explains how to use the MediLens API and where to find the contract. It does not list endpoints: the OpenAPI spec generated from the code is the single source of truth, so this page cannot drift from it.

## Where the spec is
- **OpenAPI JSON:** `GET /openapi.json` on the API host. Served when docs are enabled for the environment (local, dev, staging). It is **off in production**, so for production use the spec from the release that is deployed.
- **Interactive docs:** `GET /docs` (Swagger UI), with the same switch as the spec.
- **Generated TypeScript client:** `make api-client` regenerates it from the running API (see the `Makefile`). The web app uses this client, so a change to the spec shows up there as a type change.
- **Tags:** endpoints are grouped by module tag. The `ops` tag holds the liveness and readiness probes (`/healthz`, which is not versioned).

To explore locally: `make up`, then `make api-dev`, then open `/docs`.

## Versioning
- Business endpoints live under the **`/v1`** prefix. Use it in every call.
- Read the spec from the same release you call. Do not assume an endpoint from an older release still exists.

## Authentication and authorization
- Every business endpoint needs a bearer token: `Authorization: Bearer <access token>`. Tokens are issued by the identity provider (Keycloak locally, Cognito in cloud).
- Browsers never call the API directly. The web app's server (the BFF) holds the session and sends the token. See `docs/architecture/auth.md`.
- A missing or invalid token returns **401**. A valid token without the needed role or ownership returns **403** or **404**. Ownership failures return **404** so that the existence of another user's record is not revealed.
- Access to a shared record is granted only by an active share. It ends when the share expires or is revoked.

## Errors (Problem Details)
Errors use RFC 9457 Problem Details with the media type `application/problem+json`.

Fields in every error body:
- `type`: a URI built from the error slug. Match on it, not on the text.
- `title`: a short, fixed title for the error class.
- `status`: the HTTP status code.
- `detail`: a human-readable message. Do not parse it, and do not show it to patients without review, since it is written for developers.
- `instance`: the request path.
- `traceId`: the request id. Quote it when you report a problem to support.

Validation errors also include an `errors` list with the fields that failed.

Error messages never say why a token was rejected.

## Pagination
List endpoints use **cursor pagination**:
- Query parameters: `cursor` (an id from the previous page, omitted for the first page) and `limit` (1 to 100, default 50).
- Response: the items plus `next_cursor`. A `null` value means there are no more pages.
- Do not build your own offsets or assume a fixed page order beyond what the spec states.

## Idempotency and concurrency
- The CORS policy accepts the `Idempotency-Key` header, but the v1 endpoints do not yet read it as a general retry guard. Do not assume that a repeated `POST` is safe.
- Where an operation is designed to be repeated, the spec says so. For example, erasing a user's data (`DELETE /v1/me`) is idempotent: a repeat returns the original receipt.
- `ETag` and `If-Match` are allowed by CORS. Check each endpoint's description in the spec before using them.

## Data protection in API use
- Your integration is handling health data (PHI). Do not put PHI or PII in URLs, query strings, logs, error reports or analytics.
- Export and erasure responses contain PHI. Store them only where your policy allows.
- Examples and test data must be synthetic (for example `Nguyen Van Test`, birth year 1900). Never copy real records into examples or tickets.
- Output is illustrative and never a diagnosis, dose or prognosis (BR-042). Do not build features that present API data as medical advice. <!-- claims-ok -->

## Related docs
- Architecture and auth: `docs/architecture/auth.md`, `docs/architecture/SAD.md`
- Business rules and glossary: `docs/brd/business-rules.md`, `docs/brd/glossary-vi-en.md`
- User guide (patient-facing): `docs/user-guide/user-guide.en.md`, `docs/user-guide/user-guide.vi.md`
