# ADR-0016: phi-service owns the PHI database and the PHI CMK (SEC-AR-01)

- **Status:** AI decision under owner authority 2026-12-07; owner may revert
- **Date:** 2026-12-07
- **Deciders:** Solution Architect + Cloud/DevOps Engineer (AI, R18-02); security review by Opus
- **Related:** SEC-AR-01, finding F7 in `docs/security/sec-traceability.md`, ADR-0002, ADR-0005

## Context
SEC-AR-01 says only the PHI service touches the PHI store. Before this ADR the api and worker task roles were in `phi_role_arns` (so they were principals on the PHI CMK), and phi-service shared one RDS (`aws_security_group.db`) with api and worker. The "phi" CMK also encrypted the `phi` S3 bucket (documents, pages, extraction results) that api and worker read and write directly, so the key could not simply be taken away from them.

## Decision
1. **Separate PHI RDS.** New `module "rds_phi"` and `aws_security_group.phi_db` in `envs/{staging,prod}/services-phi-ai.tf`. Exactly one ingress rule (5432 from `aws_security_group.internal["phi-service"]`); the phi-service egress rule targets this SG. The existing `aws_security_group.db` / `module "rds"` stays the app DB for api and worker and no longer has a phi-service rule. Alternative considered: one RDS with separate databases and SG rules; rejected because a security group is per instance, so the network path could not be restricted. The PHI RDS is encrypted with the PHI CMK. Prod keeps the same class, 35-day backups and deletion protection as the app DB.
2. **PHI CMK = phi-service only.** `phi_role_arns` is `[module.phi_service.task_role_arn]` in staging/prod (a placeholder phi-service role in dev). To keep api/worker working on the documents bucket, `modules/storage` gets a fifth key `phi_docs` (new var `phi_docs_role_arns` = api + worker); the `phi` bucket now uses `phi_docs`, and the `phi` key encrypts only the PHI store. api/worker IAM statements and `PHI_KMS_KEY_ID` point at `phi_docs`. The `phi` key policy has no api/worker principal.
3. **DSR shredding runs through phi-service.** `apps/api/.../identity/infra/phi_key_shredder.py` already calls `DELETE /v1/profiles/{id}/key` over HTTP; no api/worker code uses the PHI CMK or the PHI DB directly (grep of `apps/api/src` and `apps/worker/src`: the only KMS use is the documents-bucket key via `PHI_KMS_KEY_ID`). No app code change is needed.

## Consequences
- Static Terraform only (`fmt`, `validate`); nothing was planned or applied. `tests/security/test_sec_ar_r17.py` now passes (strict xfail removed) and also asserts api/worker SGs and roles have no path to `phi_db` or the `phi` key.
- Applying this to an existing environment is a data migration, not an in-place change: a new PHI RDS is created empty, and objects already in the `phi` bucket are encrypted under the old key (now `phi` bucket default is `phi_docs`; old objects keep decrypting only for principals on the old key policy). Owner follow-up: plan the cutover (re-encrypt or re-copy bucket objects, restore PHI DB data from the app DB snapshot into `rds_phi`).
- Cost: a second RDS instance per env (the dominant cost); owner may downsize `rds_phi` in staging.
- Follow-ups (not done here, no app code touched):
  - `apps/phi-service`: its DB settings must read `DB_HOST` for the PHI instance (env already points to `module.rds_phi.endpoint`); the SQL repository is still a stub (S4-T34b).
  - `apps/api/alembic` / `apps/api/src/medilens/modules/*/infra`: remove any `medilens_phi` role/grants from the app DB migrations once data lives in `rds_phi`.
  - `apps/worker/src/medilens_worker/main.py` and `storage/__init__.py`: `PHI_KMS_KEY_ID` is now the documents key; consider renaming to `DOCS_KMS_KEY_ID` for clarity.
  - Alarms in `observability.tf` cover only the app DB; add a PHI RDS alarm set.
