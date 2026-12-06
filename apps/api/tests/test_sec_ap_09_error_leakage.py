"""SEC-AP-09 (no stack traces, no PHI in errors or error logs) beyond the app-error and 500 cases.

Synthetic strings only. Covers framework 404/405, malformed JSON, and the server-side log of a 500.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from medilens.core.config import Settings
from medilens.main import create_app
from pydantic import BaseModel
from structlog.testing import capture_logs

SECRET = "Nguyen Van Test 0900000000"
LEAKS = ("Traceback", 'File "', "RuntimeError", "sqlalchemy", "SELECT ", "starlette", SECRET)


class Body(BaseModel):
    full_name: str


@pytest.fixture
def app() -> FastAPI:
    app = create_app(Settings(env="local"))

    @app.post("/t/body")
    def post(b: Body) -> None: ...

    @app.get("/t/boom")
    def boom() -> None:
        raise RuntimeError(f"cannot load patient {SECRET}")

    return app


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


def _assert_clean_problem(r) -> None:  # type: ignore[no-untyped-def]
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["traceId"] and body["status"] == r.status_code
    for leak in LEAKS:
        assert leak not in r.text, leak


def test_sec_ap_09_unknown_route_and_wrong_method_are_clean_problems(client: TestClient) -> None:
    _assert_clean_problem(client.get("/v1/nope-does-not-exist"))
    _assert_clean_problem(client.put("/t/boom"))  # 405


def test_sec_ap_09_malformed_json_does_not_echo_the_body(client: TestClient) -> None:
    r = client.post(
        "/t/body",
        content=f'{{"full_name": "{SECRET}"'.encode(),
        headers={"content-type": "application/json"},
    )
    assert r.status_code == 400
    _assert_clean_problem(r)


def test_sec_ap_09_unhandled_error_log_carries_the_type_not_the_message(client: TestClient) -> None:
    with capture_logs() as logs:
        r = client.get("/t/boom")
    assert r.status_code == 500
    errors = [e for e in logs if e["event"] == "unhandled_error"]
    assert errors, "the 500 must be logged"
    assert SECRET not in repr(errors)  # exception message may hold PHI; log type only
