"""R16-06: static checks of the AWS Backup vault access policy template (ADR-0010 follow-up).

Renders policy.json.tftpl with dummy values; proves the policy text, not the deployed vault.
"""

import json
import re
from pathlib import Path

MOD = Path(__file__).resolve().parents[2] / "infra" / "terraform" / "modules" / "backup-vault"
COPY = "backup:CopyIntoBackupVault"
DESTRUCTIVE = {
    "backup:DeleteRecoveryPoint",
    "backup:DeleteBackupVaultAccessPolicy",
    "backup:UpdateRecoveryPointLifecycle",
    "backup:PutBackupVaultAccessPolicy",
}


def _raw() -> str:
    return (MOD / "policy.json.tftpl").read_text()


def _policy() -> dict:
    dummy = {
        "source_principals": '["arn:aws:iam::111111111111:root"]',
        "exempt_arns": '["arn:aws:iam::222222222222:role/break-glass"]',
        "vault_arn": '"arn:aws:backup:ap-southeast-1:222222222222:backup-vault:v"',
    }
    return json.loads(re.sub(r"\$\{(\w+)\}", lambda m: dummy[m.group(1)], _raw()))


def _actions(s: dict) -> set[str]:
    a = s["Action"]
    return {a} if isinstance(a, str) else set(a)


def test_no_allow_with_wildcard_principal_and_no_condition() -> None:
    allows = [s for s in _policy()["Statement"] if s["Effect"] == "Allow"]
    assert allows  # parser sanity
    for s in allows:
        assert '"*"' not in json.dumps(s["Principal"]) or s.get("Condition"), s["Sid"]


def test_copy_statement_allows_only_copy_into_vault() -> None:
    allows = [s for s in _policy()["Statement"] if s["Effect"] == "Allow"]
    assert len(allows) == 1
    assert _actions(allows[0]) == {COPY}
    assert allows[0]["Resource"] != "*"  # scoped to the vault


def test_copy_principals_come_from_the_source_variable() -> None:
    (principal,) = re.findall(r'"Effect":\s*"Allow".*?"Principal":\s*(\{.*?\})', _raw(), re.S)
    assert "${source_principals}" in principal


def test_destructive_actions_denied_for_all_but_break_glass() -> None:
    (d,) = [
        s for s in _policy()["Statement"] if s["Effect"] == "Deny" and DESTRUCTIVE <= _actions(s)
    ]
    assert d["Principal"] in ("*", {"AWS": "*"})
    assert set(d["Condition"]) == {"ArnNotEquals"}
    assert set(d["Condition"]["ArnNotEquals"]) == {"aws:PrincipalArn"}
    assert "${exempt_arns}" in _raw()


def test_variables_validated_and_resources_tagged() -> None:
    v = (MOD / "variables.tf").read_text()
    assert "length(var.source_account_ids) > 0" in v
    assert "^[0-9]{12}$" in v
    m = (MOD / "main.tf").read_text()
    assert 'resource "aws_backup_vault" "this"' in m and "var.kms_key_arn" in m
    assert 'resource "aws_backup_vault_policy" "this"' in m
    assert re.search(r"tags\s*=\s*var\.tags", m)
