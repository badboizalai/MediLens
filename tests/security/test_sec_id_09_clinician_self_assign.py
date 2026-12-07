"""SEC-ID-09 (partial): a self-registered Cognito user cannot give themselves a clinician role.

Static Terraform checks (no AWS). Roles reach the API only via `cognito:groups`, and group
membership is admin-only in Cognito; user-writable custom attributes would be a bypass.
"""

import re
from collections.abc import Callable
from pathlib import Path

POOL = 'resource "aws_cognito_user_pool" "this"'
CLIENT = 'resource "aws_cognito_user_pool_client" "web"'
F = "modules/identity/main.tf"
MODULE = Path(__file__).resolve().parents[2] / "infra" / "terraform" / "modules" / "identity"


def test_no_user_writable_attribute_can_carry_a_role(tf: Callable[[str, str], str]) -> None:
    assert "schema" not in tf(F, POOL)  # no custom attributes on the pool
    client = tf(F, CLIENT)
    assert "write_attributes" not in client or "custom:" not in client


def test_identity_module_declares_no_self_service_group_or_trigger() -> None:
    text = "".join(p.read_text() for p in MODULE.glob("*.tf"))
    assert "aws_cognito_user_group" not in text  # groups are assigned by an admin outside Terraform
    assert not re.search(r"lambda_config|pre_token_generation|post_confirmation", text)
