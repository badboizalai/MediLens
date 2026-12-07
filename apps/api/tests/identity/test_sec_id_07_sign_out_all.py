"""SEC-ID-07: sign out all devices. Fake IdP port + in-memory revocation store, no network/DB."""

import time
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from medilens.core.errors import AppError, app_error_handler
from medilens.modules.identity.api import router as r
from medilens.modules.identity.application.session_service import SessionService
from medilens.modules.identity.application.token_validator import TokenValidator, ValidatorConfig
from medilens.modules.identity.infra.jwks import CachedJwks
from medilens.modules.identity.infra.revocation import InMemoryRevocationStore
from medilens.shared import auth as deps

ISS, AUD = "https://idp.test/realms/medilens", "medilens-api"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def token(sub: str = "alice", iat_offset: int = 0) -> str:
    now = int(time.time()) + iat_offset
    claims: dict[str, Any] = {"sub": sub, "iss": ISS, "aud": AUD, "iat": now, "exp": now + 300}
    return jwt.encode(claims, KEY, "RS256", {"kid": "k1"})


def bearer(t: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {t}"}


def _jwk() -> dict[str, Any]:
    d = jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key(), as_dict=True)
    return {**d, "kid": "k1", "use": "sig", "alg": "RS256"}


class FakeRevoker:
    def __init__(self, fail: bool = False) -> None:
        self.calls: list[str] = []
        self.fail = fail

    def global_sign_out(self, sub: str) -> None:
        if self.fail:
            raise RuntimeError("idp down")
        self.calls.append(sub)


class FakeRepo:
    def __init__(self) -> None:
        self.events: list[tuple[Any, str]] = []

    def resolve(self, subject: str) -> str | None:
        return f"uuid-{subject}"

    def audit(self, actor_id: Any, action: str, resource_id: Any) -> None:
        self.events.append((actor_id, action))

    def commit(self) -> None: ...


class Env:
    def __init__(self, fail: bool = False) -> None:
        self.store = InMemoryRevocationStore()
        self.revoker = FakeRevoker(fail)
        self.repo = FakeRepo()
        jwks = CachedJwks("u", min_refresh=0, fetch=lambda _u: {"keys": [_jwk()]})
        validator = TokenValidator(
            ValidatorConfig(issuer=ISS, audience=AUD), jwks.get_key, self.store.revoked_after
        )
        app = FastAPI()
        app.add_exception_handler(AppError, app_error_handler)
        app.include_router(r.router, prefix="/v1")
        app.dependency_overrides[deps.get_token_validator] = lambda: validator
        app.dependency_overrides[r.get_session_service] = lambda: SessionService(
            self.repo,  # type: ignore[arg-type]
            self.revoker,
            self.store,
        )
        self.client = TestClient(app)


def test_requires_authentication() -> None:
    e = Env()
    assert e.client.post("/v1/me/sessions/revoke").status_code == 401
    assert e.revoker.calls == []


def test_revokes_only_the_callers_own_sessions_and_audits() -> None:
    e = Env()
    assert (
        e.client.post("/v1/me/sessions/revoke", headers=bearer(token("alice"))).status_code == 204
    )
    assert e.revoker.calls == ["alice"]  # subject comes from the token, never from the request
    assert e.repo.events == [("uuid-alice", "auth.sign_out_all")]
    assert e.client.get("/v1/me", headers=bearer(token("bob"))).status_code == 200


def test_endpoint_has_no_way_to_target_another_user() -> None:
    e = Env()
    resp = e.client.post(
        "/v1/me/sessions/revoke?sub=bob", headers=bearer(token("alice")), json={"sub": "bob"}
    )
    assert resp.status_code == 204
    assert e.revoker.calls == ["alice"]


def test_access_token_issued_before_revocation_is_rejected_afterwards() -> None:
    e = Env()
    old = token("alice", iat_offset=-5)
    assert e.client.get("/v1/me", headers=bearer(old)).status_code == 200
    e.client.post("/v1/me/sessions/revoke", headers=bearer(old))
    assert e.client.get("/v1/me", headers=bearer(old)).status_code == 401
    fresh = token("alice", iat_offset=5)  # a later sign-in works
    assert e.client.get("/v1/me", headers=bearer(fresh)).status_code == 200


def test_idp_failure_is_502_but_access_tokens_are_already_cut_off() -> None:
    e = Env(fail=True)
    t = token("alice", iat_offset=-5)
    assert e.client.post("/v1/me/sessions/revoke", headers=bearer(t)).status_code == 502
    assert e.client.get("/v1/me", headers=bearer(t)).status_code == 401


@pytest.mark.parametrize("sub", ["alice", "bob"])
def test_revocation_is_per_user(sub: str) -> None:
    e = Env()
    e.store.revoke("alice", int(time.time()) + 100)
    expected = 401 if sub == "alice" else 200
    assert e.client.get("/v1/me", headers=bearer(token(sub))).status_code == expected
