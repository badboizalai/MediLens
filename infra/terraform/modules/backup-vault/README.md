# backup-vault

Destination AWS Backup vault for cross-account copies (ADR-0010: the snapshot-sharing SCP does not
cover AWS Backup copy, so the vault access policy does).

- Allow `backup:CopyIntoBackupVault` only from `source_account_ids` (explicit, validated, no default).
- Deny `DeleteRecoveryPoint`, `DeleteBackupVaultAccessPolicy`, `UpdateRecoveryPointLifecycle` for all
  principals except the vault account root user and optional `break_glass_role_arn`.
- Vault Lock is intentionally not included (irreversible once the cooling-off ends); owner decision.

Not wired into any env. Owner: pick the backup/DR account, supply real account ids, apply via CI.
Static test: `tests/security/test_sec_backup_vault_policy.py`.
