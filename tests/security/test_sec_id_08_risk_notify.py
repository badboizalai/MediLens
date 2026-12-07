"""SEC-ID-08 (static): Cognito risk configuration notifies on takeover risk (R17-02).

Proves the notify block is written in code, not that the account has it. Email on password/MFA
change is NOT covered: Cognito cannot send it natively (owner action in the PR).
"""

import re
from collections.abc import Callable

F = "modules/identity/main.tf"
RISK = 'resource "aws_cognito_risk_configuration" "this"'
ENVS = ("staging", "prod")


def test_risk_config_gated_on_ses_arn_and_bound_to_pool(tf: Callable[[str, str], str]) -> None:
    r = tf(F, RISK)
    assert re.search(r"count\s*=\s*var\.ses_source_arn\s*!=\s*\"\"\s*\?\s*1\s*:\s*0", r)
    assert re.search(r"user_pool_id\s*=\s*aws_cognito_user_pool\.this\.id", r)
    assert re.search(r"source_arn\s*=\s*var\.ses_source_arn", r)


def test_takeover_actions_and_notify_on_every_level(tf: Callable[[str, str], str]) -> None:
    r = tf(F, RISK)
    for level, action in (("low", "NO_ACTION"), ("medium", "MFA_REQUIRED"), ("high", "BLOCK")):
        m = re.search(rf"{level}_action \{{(.*?)\n\s*\}}", r, re.S)
        assert m, f"{level}_action missing"
        assert f'event_action = "{action}"' in m.group(1)
        assert re.search(r"notify\s*=\s*true", m.group(1))


def test_compromised_credentials_blocked(tf: Callable[[str, str], str]) -> None:
    m = re.search(r"compromised_credentials_risk_configuration \{(.*)", tf(F, RISK), re.S)
    assert m and re.search(r'event_action\s*=\s*"BLOCK"', m.group(1))


def test_ses_arn_variable_defaults_empty_and_envs_wire_it() -> None:
    from pathlib import Path

    tf_root = Path(__file__).resolve().parents[2] / "infra" / "terraform"
    v = (tf_root / "modules/identity/variables.tf").read_text()
    assert re.search(r'variable "ses_source_arn" \{.*?default\s*=\s*""', v, re.S)
    for env in ENVS:
        assert "ses_source_arn" in (tf_root / "envs" / env / "identity.tf").read_text()
