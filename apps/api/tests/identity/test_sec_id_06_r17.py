"""SEC-ID-02/06 (R17-05): sign-in lives in Cognito, so the API must expose no credential endpoint.

If the API grew a login/password route, Cognito lockout, breached-password and MFA checks would not cover it.
"""

import re

from medilens.main import create_app


def test_api_exposes_no_credential_endpoint() -> None:
    paths = create_app().openapi()["paths"]
    bad = [p for p in paths if re.search(r"login|signin|sign-in|password|credential|mfa", p, re.I)]
    assert bad == []


def test_openapi_is_a_real_surface() -> None:  # guards the test above against an empty app
    assert len(create_app().openapi()["paths"]) > 10
