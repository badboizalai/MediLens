"""BUG-17: outside ENV=local the API refuses a DB login that bypasses RLS."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from medilens.core.config import Settings
from medilens.core.db import assert_rls_enforced, make_engine
from sqlalchemy import make_url, text


def test_superuser_login_is_refused_outside_local(pg_url: str) -> None:
    engine = make_engine(pg_url)  # the Testcontainers login is a superuser
    try:
        assert_rls_enforced(engine, "local")  # local dev unaffected
        for env in ("dev", "staging", "prod"):
            with pytest.raises(RuntimeError, match="BYPASSRLS"):
                assert_rls_enforced(engine, env)
    finally:
        engine.dispose()


def test_bypassrls_login_is_refused_and_plain_login_is_accepted(pg_url: str) -> None:
    admin = make_engine(pg_url)
    plain, bypass = f"plain_{uuid4().hex[:8]}", f"bypass_{uuid4().hex[:8]}"
    with admin.begin() as c:
        c.execute(text(f"CREATE ROLE {plain} LOGIN PASSWORD 'synthetic'"))
        c.execute(text(f"CREATE ROLE {bypass} LOGIN BYPASSRLS PASSWORD 'synthetic'"))
    admin.dispose()
    for role, refused in ((plain, False), (bypass, True)):
        url = make_url(pg_url).set(username=role, password="synthetic")
        engine = make_engine(url.render_as_string(hide_password=False))
        try:
            if refused:
                with pytest.raises(RuntimeError):
                    assert_rls_enforced(engine, "prod")
            else:
                assert_rls_enforced(engine, "prod")
        finally:
            engine.dispose()


def test_app_does_not_start_in_prod_as_superuser(
    pg_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from medilens.main import create_app

    monkeypatch.setenv("DATABASE_URL", pg_url)
    monkeypatch.setenv("MEDILENS_OIDC_ISSUER", "https://issuer.example.test")
    monkeypatch.setenv("MEDILENS_OIDC_CLIENT_IDS", '["synthetic-client"]')
    with pytest.raises(RuntimeError, match="BYPASSRLS"):
        with TestClient(create_app(Settings(env="prod"))):
            pass
