# Runbook: PHI cutover to `rds_phi` and the `phi_docs` CMK (ADR-0016)

| Field | Value |
| --- | --- |
| Purpose | Move existing data after the ADR-0016 Terraform change: re-encrypt the `phi` documents bucket under `phi_docs`, copy the PHI tables from the app DB into `rds_phi`, switch phi-service, revoke the old grants |
| Tools | `tools/phi_migration/reencrypt_bucket.py`, `tools/phi_migration/db_cutover.py` (both dry-run by default; `--apply` writes) |
| Environment | `staging` first, then `prod`. A human operator runs it. **The AI never runs this against AWS.** |
| Approvals | Cutover go/no-go: product owner + medilens-security-engineer. Step 7 (revoke) needs a second, separate approval by the security owner. |
| Roles | Operator (DevOps), Validator (backend), Security observer, Scribe |

Never put DSNs, passwords or object contents in tickets, chat or logs. The scripts print only table
names, counts and opaque object keys.

## Facts to confirm first (do not assume)
- **Bucket.** The documents bucket (`phi` bucket in `modules/storage`). Its default key is now `phi_docs`; old objects stay under the old `phi` CMK.
- **PHI tables.** At the time of writing the api Alembic migrations (`apps/api/migrations`) create **no** `phi` schema and **no** `medilens_phi` role in the app DB: `medilens_phi` is the IAM-auth DB user of the phi-service on `rds_phi` (Terraform). The phi-service SQL repository is still a stub (S4-T34b). So the operator must (a) list the real PHI schema and role in the app DB (`\dn`, `\du`, `\dp phi.*`), and (b) pass them as `--schema` / `--role` (defaults `phi` / `medilens_phi`). If nothing PHI exists in the app DB yet, steps 4 to 7 are a no-op: record that and stop.
- **Target schema.** `rds_phi` is created empty. Create the schema first with the phi-service migrations, or `pg_dump --schema-only --schema=<phi> | psql <target>`. The copy script refuses a missing or non-empty target table.
- **Permissions.** Re-encrypt needs `s3:GetObject*`, `s3:PutObject`, `kms:Decrypt` on the old key, `kms:GenerateDataKey`/`kms:Encrypt` on `phi_docs`. A break-glass role for the cutover only; the api/worker roles lose the old key per ADR-0016.

## Order
1. **Approve and announce.** Written go from owner + security. Take an RDS snapshot of the app DB and note the bucket's object count. (rollback anchor)
2. **Freeze writes.** Scale api and worker to 0 (or maintenance mode) so no upload or extraction write happens. phi-service stays up but receives no traffic. Wait for in-flight SQS messages and the DLQ to drain.
3. **Re-encrypt the bucket.**
   ```sh
   python tools/phi_migration/reencrypt_bucket.py --bucket <phi-bucket> --target-key-id <phi_docs key id>   # dry run
   python tools/phi_migration/reencrypt_bucket.py --bucket <phi-bucket> --target-key-id <phi_docs key id> --apply
   ```
   Exit code 1 plus a `failed=N` summary means some objects failed; fix the cause and re-run (idempotent: finished objects are skipped, so a second `--apply` must show `copied=0`). Current versions only: noncurrent versions remain under the old CMK, which is why the old key is kept until step 8.
4. **Copy the PHI tables.**
   ```sh
   export PHI_SOURCE_DSN=...   # app DB, admin user, from Secrets Manager
   export PHI_TARGET_DSN=...   # rds_phi, admin user
   python tools/phi_migration/db_cutover.py copy --schema <phi>            # dry run: tables and row counts
   python tools/phi_migration/db_cutover.py copy --schema <phi> --apply    # one transaction on the target
   ```
5. **Verify.** `python tools/phi_migration/db_cutover.py verify --schema <phi>` must print `verify OK` (exit 0). Any difference: stop, do not continue (see Rollback). Also: a sample read through phi-service (synthetic profile in staging) and a download of one document through the api.
6. **Revoke the old grants (still frozen, right after verify; security approval).** The app DB keeps no PHI path from here on (ADR-0016). REVOKE is reversible with GRANT, so do it now, while the row-count guard is still meaningful.
   ```sh
   python tools/phi_migration/db_cutover.py revoke --schema <phi> --role <role>          # dry run: prints the statements
   python tools/phi_migration/db_cutover.py revoke --schema <phi> --role <role> --apply
   ```
   `revoke` re-runs the row-count check first and refuses (exit 1) on any mismatch. Do not revoke by hand to get around it: a mismatch means stop and go to Rollback.
7. **Switch phi-service to `rds_phi` and unfreeze.** If any target table uses a sequence (PKs are UUIDv7, so normally none), reset it first: `SELECT setval(<seq>, max(<col>)) FROM <table>`. Deploy the phi-service task with `DB_HOST` = `module.rds_phi.endpoint` (already set by Terraform), scale api/worker back up, run the smoke test and `/health` checks. Writes resume here. Keep the (now ungranted) source tables for the soak period (suggested 7 days). After the soak, with a fresh snapshot and security sign-off, drop them: `DROP SCHEMA <phi> CASCADE` on the app DB (the script's `--drop-schema` works only while counts still match, i.e. inside the freeze window).
8. **Retire the old key access.** After the last noncurrent version under the old `phi` CMK is gone (lifecycle) and the soak ends, confirm with security that nothing but the PHI store uses the `phi` key (ADR-0016 follow-ups). Do not schedule key deletion from this runbook.

## Rollback
| Failed at | Action |
| --- | --- |
| Step 3 | Nothing to undo for readers: objects remain readable by principals still on the old key policy. Re-run or abandon. A copied object can be restored by copying back its previous version (`list-object-versions`) |
| Step 4 or 5 | The source tables were never modified. `TRUNCATE` the target tables (they were empty before), fix, repeat step 4. Unfreeze api/worker pointing at the old DB settings |
| Step 6 | Re-grant from the snapshot or migration (`GRANT ... TO <role>`); a dropped schema is restored only from the step-1 snapshot, so drop the schema only after the soak is signed off |
| Step 7 | Redeploy the previous phi-service task definition (old DB settings); re-grant as in the Step 6 row; the source tables are still intact. If writes already went to `rds_phi`, export them first with security approval |

## Evidence to keep
Dry-run and apply summaries (counts only), the `verify OK` output, snapshot id, approver names and times. No row or object content.
