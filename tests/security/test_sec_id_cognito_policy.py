"""SEC-ID-01/02/03/04/06: the Cognito pool and web client are written as the requirement says."""

import re
from collections.abc import Callable

POOL = 'resource "aws_cognito_user_pool" "this"'
CLIENT = 'resource "aws_cognito_user_pool_client" "web"'
F = "modules/identity/main.tf"


def _int(pattern: str, text: str) -> int:
    m = re.search(pattern, text)
    assert m, pattern
    return int(m.group(1))


def test_sec_id_01_code_flow_only_public_client(tf: Callable[[str, str], str]) -> None:
    c = tf(F, CLIENT)
    assert re.search(r'allowed_oauth_flows\s*=\s*\["code"\]', c)  # no implicit
    assert "implicit" not in c
    assert re.search(r"generate_secret\s*=\s*false", c)  # public client, PKCE


def test_sec_id_02_password_min_length_12_and_no_forced_rotation(
    tf: Callable[[str, str], str],
) -> None:
    pool = tf(F, POOL)
    assert _int(r"minimum_length\s*=\s*(\d+)", pool) >= 12
    # NIST 800-63B: no expiry/history knob may appear in the policy
    assert "password_history" not in pool and "expir" not in pool.lower()


def test_sec_id_02_06_advanced_security_enforced(tf: Callable[[str, str], str]) -> None:
    assert re.search(r'advanced_security_mode\s*=\s*"ENFORCED"', tf(F, POOL))


def test_sec_id_03_mfa_on_totp_only(tf: Callable[[str, str], str]) -> None:
    pool = tf(F, POOL)
    assert re.search(r"mfa_configuration\s*=\s*var\.mfa_configuration", pool)
    assert re.search(
        r'default\s*=\s*"ON"', tf("modules/identity/variables.tf", 'variable "mfa_configuration"')
    )
    assert "sms_configuration" not in pool  # SMS MFA (SIM-swap) not configured
    assert re.search(r"software_token_mfa_configuration\s*\{\s*enabled\s*=\s*true", pool)


def test_sec_id_04_access_token_lifetime_at_most_15_minutes(
    tf: Callable[[str, str], str],
) -> None:
    c = tf(F, CLIENT)
    assert _int(r"access_token_validity\s*=\s*(\d+)", c) <= 15
    assert re.search(r'access_token\s*=\s*"minutes"', c)
    assert re.search(r"enable_token_revocation\s*=\s*true", c)
