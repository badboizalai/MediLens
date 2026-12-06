"""SEC-AI-08: the ai-gateway log group (holds redacted prompt/response lines) keeps <= 30 days.

Static text check of Terraform; nothing is applied.
"""

import re
from pathlib import Path

import pytest

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"
MAX_DAYS = 30


def _module_default() -> int:
    text = (TF / "modules/ecs-service/variables.tf").read_text()
    block = re.search(r'variable "log_retention_days" \{(.*?)\n\}', text, re.S).group(1)
    return int(re.search(r"default\s*=\s*(\d+)", block).group(1))


@pytest.mark.parametrize("env", ["staging", "prod"])
def test_ai_gateway_log_retention_within_30_days(env: str) -> None:
    text = (TF / f"envs/{env}/services-phi-ai.tf").read_text()
    block = re.search(r'module "ai_gateway" \{(.*?)\n\}', text, re.S).group(1)
    m = re.search(r"log_retention_days\s*=\s*(\d+)", block)
    days = int(m.group(1)) if m else _module_default()
    # 0 means never-expire in CloudWatch, so it must be rejected too
    assert 1 <= days <= MAX_DAYS, f"{env} ai-gateway logs kept {days} d (not in 1..{MAX_DAYS})"
    # the log group must actually take the value from the variable
    assert (
        "retention_in_days = var.log_retention_days"
        in (TF / "modules/ecs-service/main.tf").read_text()
    )
