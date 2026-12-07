"""SEC-ID-04 (static): Cognito refresh-token rotation is enabled on the web client (R17-14).

Proves the block is written in code, not that the account has it. Needs AWS provider >= 5.98.
"""

import re
from collections.abc import Callable
from pathlib import Path

CLIENT = 'resource "aws_cognito_user_pool_client" "web"'
VERSIONS = Path(__file__).resolve().parents[2] / "infra/terraform/modules/identity/versions.tf"


def test_rotation_enabled_with_small_grace(tf: Callable[[str, str], str]) -> None:
    m = re.search(
        r"refresh_token_rotation \{(.*?)\n\s*\}", tf("modules/identity/main.tf", CLIENT), re.S
    )
    assert m, "refresh_token_rotation block missing"
    assert re.search(r'feature\s*=\s*"ENABLED"', m.group(1))
    g = re.search(r"retry_grace_period_seconds\s*=\s*(\d+)", m.group(1))
    assert g and 0 < int(g.group(1)) <= 60


def test_identity_module_requires_provider_with_rotation() -> None:
    m = re.search(r'version\s*=\s*"~>\s*5\.(\d+)', VERSIONS.read_text())
    assert m and int(m.group(1)) >= 98  # refresh_token_rotation first appears in 5.98.0
