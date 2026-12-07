"""R17-23: sign-out-all-devices IAM + pool id, and a read-only DB login for the integrity job."""

import re
from pathlib import Path

import pytest

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"
ENVS = ["staging", "prod"]


def _read(env: str, name: str) -> str:
    return (TF / "envs" / env / name).read_text()


@pytest.mark.parametrize("env", ENVS)
def test_api_gets_pool_id_and_exact_signout_permission(env: str) -> None:
    t = _read(env, "services.tf")
    assert re.search(r"MEDILENS_OIDC_USER_POOL_ID\s*=\s*module\.identity\.user_pool_id", t)
    doc = re.search(r'"api_task" \{\n(.*?)\n\}\n', t, re.S)
    assert doc
    assert re.search(
        r'actions\s*=\s*\["cognito-idp:AdminUserGlobalSignOut"\]\s*'
        r"resources\s*=\s*\[module\.identity\.user_pool_arn\]",
        doc.group(1),
    ), "exact action on the pool ARN, no wildcard"
    assert "cognito-idp:*" not in t


@pytest.mark.parametrize("env", ENVS)
def test_integrity_job_has_own_readonly_database_secret(env: str) -> None:
    t = _read(env, "audit-integrity.tf")
    assert re.search(
        r'secrets\s*=\s*\[\{ name = "DATABASE_URL", '
        r"valueFrom = var\.audit_integrity_database_url_secret_arn \}\]",
        t,
    )
    assert "REDIS_URL" not in t
    assert "api_database_url_secret_arn" not in t
    pol = re.search(r'"audit_integrity_execution_secret" \{\n(.*?)\n\}\n', t, re.S)
    assert pol
    assert re.search(
        r'actions\s*=\s*\["secretsmanager:GetSecretValue"\]\s*'
        r"resources\s*=\s*\[var\.audit_integrity_database_url_secret_arn\]",
        pol.group(1),
    )
    att = re.search(
        r'resource "aws_iam_role_policy" "audit_integrity_execution_secret" \{\n(.*?)\n\}\n',
        t,
        re.S,
    )
    assert att
    assert "role   = aws_iam_role.audit_integrity_execution.id" in att.group(1)
    # the api execution role must not carry the integrity secret grant
    assert "module.api.execution_role_name" not in t
    assert 'variable "audit_integrity_database_url_secret_arn"' in _read(env, "services.tf")


def test_prod_tfvars_example_lists_integrity_secret() -> None:
    assert "audit_integrity_database_url_secret_arn" in _read("prod", "terraform.tfvars.example")
