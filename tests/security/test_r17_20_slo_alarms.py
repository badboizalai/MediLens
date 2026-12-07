"""R17-20: AI gateway availability and AI cost guardrail SLOs are alarmed in Terraform text only.

Not applied (human-only). Metric names come from apps/ai-gateway gateway.py emit_metrics."""

import re
from collections.abc import Callable
from pathlib import Path

OBS = "modules/observability/ai_cost.tf"
TF = Path(__file__).resolve().parents[2] / "infra/terraform"
GATEWAY = Path(__file__).resolve().parents[2] / "apps/ai-gateway/src/medilens_ai_gateway/gateway.py"


def alarm(tf: Callable[[str, str], str], name: str) -> str:
    return tf(OBS, f'resource "aws_cloudwatch_metric_alarm" "{name}"')


def test_gateway_emits_the_metrics_the_alarms_use() -> None:
    src = GATEWAY.read_text()
    for m in ("AiCostUsd", "AiProviderFailure"):
        assert re.search(rf"emit_metrics\([^)]*{m}=", src), m


def test_availability_alarm_on_provider_failure_ratio(tf: Callable[[str, str], str]) -> None:
    a = alarm(tf, "ai_gateway_availability")
    assert re.search(r'namespace\s*=\s*"MediLens/AiGateway"', a)
    assert re.search(r'metric_name\s*=\s*"AiProviderFailure"', a)
    assert re.search(r'statistic\s*=\s*"Average"', a)  # 1/0 per attempt: average = failure ratio
    assert re.search(r'comparison_operator\s*=\s*"GreaterThanThreshold"', a)
    assert "var.ai_gateway_failure_ratio_threshold" in a
    assert "aws_sns_topic.alarms.arn" in a and "local.ai_failover_runbook" in a
    assert re.search(r'treat_missing_data\s*=\s*"notBreaching"', a)


def test_cost_warning_at_80_percent_of_daily_budget(tf: Callable[[str, str], str]) -> None:
    a = alarm(tf, "ai_budget_warning")
    assert re.search(r'metric_name\s*=\s*"AiCostUsd"', a)
    assert re.search(r"threshold\s*=\s*var\.ai_daily_budget_usd\s*\*\s*0\.8", a)
    assert re.search(r"period\s*=\s*86400", a)
    assert "aws_sns_topic.alarms.arn" in a


def test_hard_budget_alarm_still_100_percent(tf: Callable[[str, str], str]) -> None:
    a = alarm(tf, "ai_daily_budget")
    assert re.search(r"threshold\s*=\s*var\.ai_daily_budget_usd\s*\n", a)


def test_runbooks_exist_and_are_referenced() -> None:
    text = (TF / OBS).read_text()
    for var in ("ai_runbook", "ai_failover_runbook"):
        path = re.search(rf'{var}\s*=\s*"([^"]+)"', text)
        assert path and (TF.parents[1] / path.group(1)).is_file(), var
