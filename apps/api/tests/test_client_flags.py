from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from medilens.core import flags
from medilens.core.errors import AppError, app_error_handler, validation_error_handler
from medilens.shared.auth import Principal, get_current_user, get_token_validator
from medilens.shared.client_flags import router


def make_client(authenticated: bool = True) -> TestClient:
    app = FastAPI()
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.include_router(router, prefix="/v1")
    app.dependency_overrides[get_token_validator] = lambda: None
    if authenticated:
        app.dependency_overrides[get_current_user] = lambda: Principal(sub="synthetic")
    return TestClient(app)


@pytest.fixture(autouse=True)
def appconfig(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(flags, "_reader", None)
    monkeypatch.setattr(flags, "get_settings", lambda: SimpleNamespace(appconfig_url="http://a/x"))


def serve(monkeypatch: pytest.MonkeyPatch, body: object) -> None:
    req = httpx.Request("GET", "http://a/x")
    monkeypatch.setattr(
        httpx, "get", lambda url, timeout: httpx.Response(200, json=body, request=req)
    )


def test_flag_on(monkeypatch: pytest.MonkeyPatch) -> None:
    serve(monkeypatch, {"ct_viewer_enabled": {"enabled": True}})
    assert make_client().get("/v1/flags").json() == {"ct_viewer": True}


def test_flag_off(monkeypatch: pytest.MonkeyPatch) -> None:
    serve(monkeypatch, {"ct_viewer_enabled": {"enabled": False}})
    assert make_client().get("/v1/flags").json() == {"ct_viewer": False}


def test_only_allowlisted_flags_are_returned(monkeypatch: pytest.MonkeyPatch) -> None:
    serve(monkeypatch, {"ct_viewer_enabled": {"enabled": True}, "ct_enabled": {"enabled": True}})
    assert make_client().get("/v1/flags").json() == {"ct_viewer": True}


def test_unreachable_appconfig_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(url: str, timeout: float) -> httpx.Response:
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx, "get", boom)
    assert make_client().get("/v1/flags").json() == {"ct_viewer": False}


def test_requires_authentication() -> None:
    assert make_client(authenticated=False).get("/v1/flags").status_code == 401


def test_local_setting_fallback_without_appconfig(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        flags, "get_settings", lambda: SimpleNamespace(appconfig_url="", ct_viewer_enabled=True)
    )
    assert make_client().get("/v1/flags").json() == {"ct_viewer": True}
