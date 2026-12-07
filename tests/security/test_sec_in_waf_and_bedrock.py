"""SEC-IN-06 (WAF managed + rate rule on the ALB) and SEC-AR-04 (Bedrock invoke denied outside the gateway)."""

import re
from collections.abc import Callable
from pathlib import Path

import pytest

WAF = "modules/edge-security/main.tf"


def test_sec_in_06_waf_has_per_ip_rate_block_and_managed_groups(
    tf: Callable[[str, str], str],
) -> None:
    acl = tf(WAF, 'resource "aws_wafv2_web_acl" "this"')
    assert re.search(r'rate_based_statement\s*\{[^}]*aggregate_key_type\s*=\s*"IP"', acl)
    assert re.search(r'name\s*=\s*"rate-limit-per-ip"[\s\S]*?action\s*\{\s*block\s*\{\}', acl)
    text = (Path(__file__).resolve().parents[2] / "infra/terraform" / WAF).read_text()
    for group in ("AWSManagedRulesCommonRuleSet", "AWSManagedRulesSQLiRuleSet"):
        assert group in text


def test_sec_in_06_waf_is_attached_to_the_alb(tf: Callable[[str, str], str]) -> None:
    assoc = tf(WAF, 'resource "aws_wafv2_web_acl_association" "alb"')
    assert "var.alb_arn" in assoc and "aws_wafv2_web_acl.this.arn" in assoc


@pytest.mark.parametrize("env", ["staging", "prod"])
def test_sec_ar_04_every_non_gateway_role_denied_bedrock_invoke(
    tf: Callable[[str, str], str], env: str
) -> None:
    f = f"envs/{env}/services-phi-ai.tf"
    doc = tf(f, 'data "aws_iam_policy_document" "deny_bedrock"')
    assert re.search(r'effect\s*=\s*"Deny"', doc) and "bedrock:InvokeModel*" in doc
    attach = tf(f, 'resource "aws_iam_role_policy" "deny_bedrock"')
    for svc in ("api", "worker", "phi"):  # ai-gateway is deliberately absent
        assert f"{svc} =" in attach
    assert "ai_gateway" not in attach
