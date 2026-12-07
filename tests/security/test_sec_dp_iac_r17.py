"""R17-10: static IaC gaps for SEC-DP-02 (EBS default CMK), SEC-DP-04 (Access Analyzer, Config rules),
SEC-IN-06 (WAF log redaction). Terraform text only: not applied, account side is human-only."""

import re
from collections.abc import Callable

import pytest

EDGE = "modules/edge-security/main.tf"


@pytest.mark.parametrize("env", ["staging", "prod"])
def test_sec_dp_02_ebs_encrypted_by_default_with_the_cmk(
    tf: Callable[[str, str], str], env: str
) -> None:
    f = f"envs/{env}/security.tf"
    assert re.search(
        r"enabled\s*=\s*true", tf(f, 'resource "aws_ebs_encryption_by_default" "this"')
    )
    key = tf(f, 'resource "aws_ebs_default_kms_key" "this"')
    assert re.search(r"key_arn\s*=\s*aws_kms_key\.data\.arn", key)


def test_sec_dp_04_access_analyzer_account_scope(tf: Callable[[str, str], str]) -> None:
    a = tf(EDGE, 'resource "aws_accessanalyzer_analyzer" "this"')
    assert re.search(r'type\s*=\s*"ACCOUNT"', a)


@pytest.mark.parametrize(
    ("name", "source"),
    [
        ("encrypted_volumes", "ENCRYPTED_VOLUMES"),
        ("s3_public_read", "S3_BUCKET_PUBLIC_READ_PROHIBITED"),
        ("s3_public_write", "S3_BUCKET_PUBLIC_WRITE_PROHIBITED"),
    ],
)
def test_sec_dp_config_managed_rules(tf: Callable[[str, str], str], name: str, source: str) -> None:
    r = tf(EDGE, f'resource "aws_config_config_rule" "{name}"')
    assert re.search(rf'source_identifier\s*=\s*"{source}"', r)
    assert "aws_config_configuration_recorder_status.this" in r


def test_sec_in_06_waf_logs_redact_phi_carrying_request_parts(
    tf: Callable[[str, str], str],
) -> None:
    log = tf(EDGE, 'resource "aws_wafv2_web_acl_logging_configuration" "this"')
    assert "aws_wafv2_web_acl.this.arn" in log and "aws_cloudwatch_log_group.waf.arn" in log
    for part in (
        'single_header {\n      name = "authorization"',
        'name = "cookie"',
        "query_string {}",
    ):
        assert part in log, part
    grp = tf(EDGE, 'resource "aws_cloudwatch_log_group" "waf"')
    assert "var.kms_key_arn" in grp and 'name              = "aws-waf-logs-' in grp
