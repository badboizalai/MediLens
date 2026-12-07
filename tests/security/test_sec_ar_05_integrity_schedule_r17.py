"""R17-13: SEC-AR-05 daily audit-integrity run is scheduled in Terraform (static text only, not applied)."""

import re
from collections.abc import Callable
from pathlib import Path

import pytest

ENVS = ["staging", "prod"]


def _f(env: str) -> str:
    return f"envs/{env}/audit-integrity.tf"


@pytest.mark.parametrize("env", ENVS)
def test_daily_schedule_runs_integrity_command_in_private_subnets(
    tf: Callable[[str, str], str], env: str
) -> None:
    rule = tf(_f(env), 'resource "aws_cloudwatch_event_rule" "audit_integrity"')
    assert re.search(r'schedule_expression\s*=\s*"cron\(\d+ \d+ \* \* \? \*\)"', rule)  # daily
    task = tf(_f(env), 'resource "aws_ecs_task_definition" "audit_integrity"')
    assert '"medilens.modules.audit.infra.integrity"' in task
    assert "var.api_image" in task
    assert "MEDILENS_AUDIT_ANCHOR_BUCKET" in task
    assert "task_role_arn            = aws_iam_role.audit_integrity_task.arn" in task
    assert "execution_role_arn       = aws_iam_role.audit_integrity_execution.arn" in task
    assert "module.api.task_role_arn" not in task and "module.api.execution_role_arn" not in task
    target = tf(_f(env), 'resource "aws_cloudwatch_event_target" "audit_integrity"')
    assert "module.network.app_subnet_ids" in target
    assert "module.network.app_security_group_id" in target
    assert re.search(r"assign_public_ip\s*=\s*false", target)
    assert re.search(r'launch_type\s*=\s*"FARGATE"', target)


@pytest.mark.parametrize("env", ENVS)
def test_events_role_is_least_privilege(tf: Callable[[str, str], str], env: str) -> None:
    pol = tf(_f(env), 'data "aws_iam_policy_document" "audit_integrity_start"')
    stmts = re.findall(r"statement \{(.*?)\n  \}", pol, re.S)
    assert len(stmts) == 2
    run, passrole = stmts
    assert 'actions   = ["ecs:RunTask"]' in run
    assert "aws_ecs_task_definition.audit_integrity.arn_without_revision" in run
    assert "ecs:cluster" in run
    assert 'actions   = ["iam:PassRole"]' in passrole
    assert re.search(
        r"resources = \[aws_iam_role\.audit_integrity_task\.arn, "
        r"aws_iam_role\.audit_integrity_execution\.arn\]",
        passrole,
    )
    assert "ecs-tasks.amazonaws.com" in passrole
    assert not re.search(r'resources\s*=\s*\["\*"\]', pol)


@pytest.mark.parametrize("env", ENVS)
def test_failed_run_alarms_through_existing_topic(tf: Callable[[str, str], str], env: str) -> None:
    rule = tf(_f(env), 'resource "aws_cloudwatch_event_rule" "audit_integrity_failed"')
    assert "anything-but" in rule
    assert "TaskFailedToStart" in rule
    assert "STOPPED" in rule
    alarm = tf(_f(env), 'resource "aws_cloudwatch_metric_alarm" "audit_integrity_failed"')
    assert "module.observability.alarm_topic_arn" in alarm
    assert "aws_cloudwatch_event_rule.audit_integrity_failed.name" in alarm


@pytest.mark.parametrize("env", ENVS)
def test_failure_rule_has_scoped_log_target(tf: Callable[[str, str], str], env: str) -> None:
    tgt = tf(_f(env), 'resource "aws_cloudwatch_event_target" "audit_integrity_failed"')
    assert "aws_cloudwatch_event_rule.audit_integrity_failed.name" in tgt
    assert "aws_cloudwatch_log_group.audit_integrity_failed.arn" in tgt
    lg = tf(_f(env), 'resource "aws_cloudwatch_log_group" "audit_integrity_failed"')
    assert "kms_key_id" in lg and "retention_in_days" in lg
    pol = tf(_f(env), 'data "aws_iam_policy_document" "audit_integrity_failed_logs"')
    assert "aws_cloudwatch_log_group.audit_integrity_failed.arn" in pol
    assert not re.search(r'resources\s*=\s*\[[^\]]*"\*"', pol)
    rp = tf(_f(env), 'resource "aws_cloudwatch_log_resource_policy" "audit_integrity_failed"')
    assert "audit_integrity_failed_logs" in rp


@pytest.mark.parametrize("env", ENVS)
def test_task_role_is_dedicated_and_scoped_to_audit_anchor(
    tf: Callable[[str, str], str], env: str
) -> None:
    """R17-25: not the api role; no PHI key; no "*"; the audit key is granted to the new role only."""
    pol = tf(_f(env), 'data "aws_iam_policy_document" "audit_integrity_task"')
    assert "*" not in re.sub(r'/audit-anchors/\*"', "", pol)
    assert 'kms_key_arns["audit"]' in pol and "phi" not in pol
    assert 'bucket_arns["audit"]' in pol
    acts = set(re.findall(r'"((?:s3|kms):[A-Za-z*]+)"', pol))
    assert acts == {
        "s3:ListBucket",
        "s3:GetObject",
        "s3:PutObject",
        "kms:Decrypt",
        "kms:GenerateDataKey",
    }
    attach = tf(_f(env), 'resource "aws_iam_role_policy" "audit_integrity_task"')
    assert "aws_iam_role.audit_integrity_task.id" in attach
    storage = (
        Path(__file__).resolve().parents[2] / f"infra/terraform/envs/{env}/storage.tf"
    ).read_text()
    assert "audit_role_arns      = [aws_iam_role.audit_integrity_task.arn]" in storage
