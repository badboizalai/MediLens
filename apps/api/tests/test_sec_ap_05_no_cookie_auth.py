"""SEC-AP-05 (CSRF): the API authenticates by Bearer header only, so it never sets or reads cookies.

If a cookie ever carried a session here, ambient credentials would return and SameSite + CSRF tokens
(the SEC-AP-05 statement) would be needed. This test fails first, forcing that design review.
Also SEC-DP-01: HSTS is at least one year on every response.
"""

import re

from fastapi.testclient import TestClient
from medilens.core.config import Settings
from medilens.main import create_app


def _client() -> TestClient:
    return TestClient(create_app(Settings(cors_origins=["https://app.example"])))


def test_sec_ap_05_no_set_cookie_on_any_response_class() -> None:
    c = _client()
    responses = [
        c.get("/healthz"),
        c.get("/v1/me"),  # 401
        c.get("/nope"),  # 404
        c.options(
            "/v1/documents",
            headers={"Origin": "https://app.example", "Access-Control-Request-Method": "POST"},
        ),
    ]
    for r in responses:
        assert "set-cookie" not in r.headers, r.url


def test_sec_ap_05_cookie_header_does_not_authenticate() -> None:
    r = _client().get("/v1/me", headers={"Cookie": "session=abc; access_token=abc"})
    assert r.status_code == 401


def test_sec_dp_01_hsts_is_at_least_one_year() -> None:
    hsts = _client().get("/healthz").headers["strict-transport-security"]
    m = re.search(r"max-age=(\d+)", hsts)
    assert m and int(m.group(1)) >= 365 * 24 * 3600
