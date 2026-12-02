# apps/phi-service
Isolated PHI store/service (level A) with key hierarchy (SEC-AR). Owner: medilens-security-engineer.

Stores direct identifiers (display name, birth date/year, phone, email) apart from clinical data and
issues an opaque `subject_key` (the Identity Link). Each field is AES-256-GCM encrypted under the
owning **profile's data key (DEK)**: one DEK per `profile_id`, stored only wrapped by a KEK
(envelope encryption, AAD = `profile_id`) in a key store kept apart from the ciphertext rows.
Field AAD binds ciphertext to `subject_key` and field name.

Crypto-shredding (SEC-AR-06 / SEC-DP-08): destroying a profile's wrapped DEK makes every copy of
its ciphertext unreadable, including backups of the data rows. It is idempotent and tombstoned, so a
shredded profile never gets a fresh DEK. Reads then return `410 profile data key destroyed`.

| Endpoint | Purpose |
|---|---|
| `POST /v1/subjects` | create (body needs `profile_id`), returns `subject_key`; 410 if shredded |
| `GET /v1/subjects/{key}` | decrypt and return identifiers; 410 if the profile was shredded |
| `DELETE /v1/subjects/{key}` | delete one subject row |
| `DELETE /v1/profiles/{profile_id}/key` | crypto-shred the profile DEK (idempotent, always 204) |

Config (env): `PHI_SERVICE_TOKEN` (shared bearer for service-to-service auth; **temporary**, to be
replaced by mTLS/IAM), `PHI_KEK_B64` (base64 32-byte local-dev KEK; cloud uses KMS via another
`Encryptor`). Unset token denies everything; unset KEK uses an ephemeral key.

Audit: one log line per access with `subject_key`/`profile_id` and outcome only, never PHI values.
SQL repository is a stub: TODO S4-T34b. Tests: `uv run pytest apps/phi-service -q`.
