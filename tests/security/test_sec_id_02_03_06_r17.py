"""SEC-ID-02/03/06 (R17-05): no path around the Cognito hosted UI where password policy, MFA and lockout live.

Static Terraform text, not applied. Lockout counting, breached-password blocking and MFA prompting are
Cognito runtime behaviour and cannot be exercised in this repo.
"""

import re
from collections.abc import Callable

F = "modules/identity/main.tf"
CLIENT = 'resource "aws_cognito_user_pool_client" "web"'


def test_client_has_no_direct_password_auth_flow(tf: Callable[[str, str], str]) -> None:
    flows = re.search(r"explicit_auth_flows\s*=\s*\[([^\]]*)\]", tf(F, CLIENT))
    assert flows, "explicit_auth_flows must be explicit"
    # Any USER_PASSWORD/SRP/ADMIN/CUSTOM flow would let a client skip the hosted UI (MFA, lockout, policy).
    assert re.findall(r"ALLOW_\w+", flows.group(1)) == ["ALLOW_REFRESH_TOKEN_AUTH"]
