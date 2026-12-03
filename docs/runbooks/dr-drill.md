# Runbook: disaster-recovery drill (RDS PITR + S3 version restore)

| Field | Value |
| --- | --- |
| Purpose | Prove we can rebuild the database and object data from backups and measure RTO/RPO |
| Targets | RTO <= 4 h; RPO <= 5 min for the database (RDS PITR granularity); S3 objects: RPO = last good version |
| Cadence | Quarterly, and before go-live (see `docs/operations/slo.md`) |
| Owner role | medilens-sre-operations; support: medilens-cloud-devops-engineer, medilens-security-engineer |
| Environment | `staging` first; `prod` only with change approval. The real drill is human/deploy-time. |
| Rehearsal | `tools/dr/restore_rehearsal.sh` (local only; record in `docs/operations/dr-drill-N.md`) |

Every step below only **reads** the source or **creates new** resources. Nothing deletes, modifies
or reboots the source instance or bucket; the source keeps serving traffic. The single delete is
the cleanup of the drill instance (Rollback). Use staging/synthetic data; never copy restored data
to a laptop.

## Roles
| Role | Does |
| --- | --- |
| Drill lead (SRE) | Runs the timing sheet, makes go/no-go calls |
| Operator (DevOps) | Runs the AWS CLI steps |
| Validator (backend) | Runs the validation queries and the audit chain verify |
| Scribe | Fills the timing sheet and evidence list |
| Security observer | Checks the crypto-shred and access items, approves cleanup |

## Preconditions
- [ ] Change ticket approved (normal change), drill window announced, on-call informed.
- [ ] Operator has the DR role for the account (MFA); CloudTrail is on.
- [ ] Source instance has `BackupRetentionPeriod >= 1` (module default 14 days) and a recent `LatestRestorableTime` (step 1).
- [ ] Versioning is `Enabled` on the phi/assets buckets (step 8).
- [ ] KMS CMKs (`kms/phi`, `kms/app`) are enabled; the DR role may `kms:Decrypt` and `kms:CreateGrant`.
- [ ] A subnet group, security group and parameter group exist for the restored instance.
- [ ] Scribe has a UTC clock and the timing sheet below open.

## Part A: database (RDS point-in-time restore into a NEW instance)
Example variables (adjust per environment):
```
export AWS_REGION=ap-southeast-1 ENV=staging
SRC=medilens-$ENV                         # source, never modified
DST=medilens-$ENV-dr-$(date -u +%Y%m%d)   # new instance
```
1. **T0: declare the simulated incident** and note the UTC time. Read the restore window and settings:
   `aws rds describe-db-instances --db-instance-identifier $SRC --query 'DBInstances[0].[BackupRetentionPeriod,LatestRestorableTime,DBSubnetGroup.DBSubnetGroupName,VpcSecurityGroups[].VpcSecurityGroupId,DBParameterGroups[0].DBParameterGroupName,KmsKeyId]'`
2. **Choose the restore point** `RP` (UTC, inside the window): e.g. "5 minutes before T0" for a
   corruption scenario, or `--use-latest-restorable-time` for a loss scenario.
3. **Start the restore into a new instance** (record the time it is issued):
   ```
   aws rds restore-db-instance-to-point-in-time \
     --source-db-instance-identifier $SRC --target-db-instance-identifier $DST \
     --restore-time "$RP" \
     --db-subnet-group-name <subnet-group> --vpc-security-group-ids <sg-id> \
     --db-parameter-group-name <parameter-group> --no-publicly-accessible \
     --deletion-protection --copy-tags-to-snapshot
   ```
   For the loss scenario replace `--restore-time "$RP"` with `--use-latest-restorable-time`.
   Encryption and the KMS key carry over from the source.
4. **Wait for available** (record the time; this is usually the largest RTO component and grows with data size):
   `aws rds wait db-instance-available --db-instance-identifier $DST`
5. **Read the endpoint:** `aws rds describe-db-instances --db-instance-identifier $DST --query 'DBInstances[0].Endpoint.Address' --output text`
   Credentials come from Secrets Manager; never paste them in tickets or shell history.
6. **Validate** (read-only role over the VPC/SSM tunnel; compare with the source; the restored side may be behind by up to the RPO):
   - Row counts:
     ```
     select 'users', count(*) from identity.users
     union all select 'profiles', count(*) from identity.patient_profiles
     union all select 'documents', count(*) from clinical.documents
     union all select 'audit_events', count(*) from audit.audit_events;
     ```
   - Alembic head equals the deployed release: `select version_num from public.alembic_version;`
     (expected value: `uv run --directory apps/api alembic heads` on the deployed tag).
   - Audit chain (SELECT only; see `docs/runbooks/audit-integrity.md`):
     ```
     DATABASE_URL=<restored read-only URL> \
       uv run --directory apps/api python -m medilens.modules.audit.infra.integrity
     ```
     Expect exit 0 and `audit chain OK: events=N head_seq=S head_hash=H`. The restored `head_seq`
     must be >= the last daily anchor taken before the restore point, and the hash at that seq must equal
     the anchor. Exit 1 means the restore is not trustworthy: stop and escalate (SEV2).
   - Smoke: run a **staging copy** of the API task (not the live one) against the restored endpoint; call `/health` and one authorised read.
7. **Cutover (real incident only; in a drill record "cutover simulated").** Update the DB endpoint
   secret/parameter, force a new ECS deployment, watch the alarms (`docs/runbooks/alb-5xx-rate.md`).
   Note the time these steps would take.

### Crypto-shredded profiles stay unreadable
Erased profiles are shredded by destroying the per-profile key in the phi-service key store, not by
rewriting backups (`docs/security/evidence-pack.md` SEC-DP-08, SEC-AR-06). A restore brings back old
ciphertext rows but **must not** bring back destroyed keys:
- The phi-service key store is not part of the RDS restore. Never restore a key-store snapshot or
  key backup older than the latest erasure; never cancel a scheduled KMS key deletion or re-import
  key material as part of the drill.
- Check: pick 2-3 synthetic profiles erased before the restore point (from the DSR log,
  `docs/data/dsr-store-inventory.md`) and confirm the phi-service read against the restored data
  fails as "key destroyed"/unreadable. Any readable shredded profile is a SEV1 privacy incident.
- After a real restore, re-apply every erasure (DSR) made after the restore point and log it.

## Part B: S3 object version restore
Versioning is on (`modules/storage`). Noncurrent versions are kept 90 days for phi/assets and 1 day
for quarantine, so only phi/assets objects are recoverable after a few days. Restore by **copying** an
old version over the key; this creates a new current version and deletes nothing.
```
B=<phi-or-assets-bucket> K=<synthetic/test/object-key>
```
8. Check versioning: `aws s3api get-bucket-versioning --bucket $B` (expect `Status: Enabled`).
9. **Overwritten object:** list versions, pick the `VersionId` to recover:
   `aws s3api list-object-versions --bucket $B --prefix "$K" --query 'Versions[].[VersionId,LastModified,IsLatest,Size]' --output table`
10. **Deleted object:** the newest entry is a delete marker; confirm with
    `aws s3api list-object-versions --bucket $B --prefix "$K" --query 'DeleteMarkers[].[VersionId,IsLatest]'`.
    Recover by copying the last good version (step 11); the marker stays as history. (Deleting the
    marker also works but is a delete call: real incident with approval only, not in the drill.)
11. **Restore** (SSE-KMS is enforced by the bucket policy):
    ```
    aws s3api copy-object --bucket $B --key "$K" \
      --copy-source "$B/$K?versionId=<VERSION_ID>" \
      --server-side-encryption aws:kms --ssekms-key-id <phi-cmk-arn>
    ```
    Objects over 5 GB need a multipart copy (not expected here).
12. **Validate:** `aws s3api head-object --bucket $B --key "$K"` (size, `ServerSideEncryption=aws:kms`);
    compare the SHA-256 with `clinical.documents.sha256` for that `storage_key` (hash on the DR host,
    delete the scratch file).

## Timing sheet (fill during the drill, UTC)
| Mark | Event | Time | Elapsed from T0 |
| --- | --- | --- | --- |
| T0 | Incident declared | | 0 |
| T1 | Restore point chosen | | |
| T2 | `restore-db-instance-to-point-in-time` issued | | |
| T3 | Instance `available` | | |
| T4 | Validation done (counts, alembic, audit chain, crypto-shred check) | | |
| T5 | Smoke test OK / cutover done (or simulated) | | |
| T6 | S3 version restored and validated | | |

- **RTO measured** = T5 - T0 (target <= 4 h). Also report T3 - T2 (pure restore time).
- **RPO measured** = T0 - restore point actually used (target <= 5 min for latest-time restore); S3: time since the last good version.
- Pass = RTO <= 4 h, audit chain OK, alembic head correct, crypto-shred check passes, S3 hash matches.

## Rollback
The source was never touched, so rollback = stop using the restored instance.
1. If cutover was done: set the endpoint secret back to `$SRC`, force a new ECS deployment, confirm alarms are green.
2. After the security observer approves, remove the drill instance (the only delete in this runbook,
   targeting `$DST` only; check the identifier is not `$SRC` first). The drill instance was created with
   `--deletion-protection`, so the order is fixed: disable deletion protection first, confirm it is off,
   then delete.
   ```
   aws rds modify-db-instance --db-instance-identifier $DST --no-deletion-protection --apply-immediately
   aws rds describe-db-instances --db-instance-identifier $DST --query 'DBInstances[0].DeletionProtection' --output text   # expect False
   aws rds delete-db-instance --db-instance-identifier $DST --skip-final-snapshot
   ```
   Do not run `delete-db-instance` while the describe still returns `True`: RDS rejects the delete.
   Record the modify and delete CloudTrail event ids in the evidence list.
3. Remove any scratch objects under the synthetic test key.

## Evidence to collect (attach to `docs/operations/dr-drill-N.md`)
- Change ticket id and the filled timing sheet.
- CLI outputs for steps 1, 3 and 4 (instance ids, restore time; no credentials).
- Validation output: row counts source vs restored, alembic version, the audit integrity line.
- Crypto-shred check result (synthetic or pseudonymous profile ids only).
- S3 `list-object-versions` and `head-object` excerpts, hash comparison result.
- CloudTrail event ids for the restore calls; cleanup confirmation.
- Findings and actions (too slow, missing permissions) with owners.

## Related
`docs/runbooks/audit-integrity.md`, `docs/runbooks/rds-free-storage-low.md`, `docs/operations/slo.md`, `tools/dr/README.md`.
