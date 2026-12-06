"""SEC-ID-04 (RS256/ES256 only) and SEC-AP-09 (401 does not say why): R13-04. Local keys, no network."""

import base64
import json
import time
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from medilens.core.errors import AppError, app_error_handler
from medilens.modules.identity.api.router import router
from medilens.modules.identity.application.token_validator import TokenValidator, ValidatorConfig
from medilens.modules.identity.infra.jwks import CachedJwks
from medilens.shared import auth as deps

ISS, AUD = "https://idp.test/realms/medilens", "medilens-api"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _claims(**over: Any) -> dict[str, Any]:
    now = int(time.time())
    return {"sub": "user-1", "iss": ISS, "aud": AUD, "iat": now, "exp": now + 300, **over}


def _b64(obj: dict[str, Any]) -> str:
    return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=").decode()


@pytest.fixture
def client() -> TestClient:
    pub = jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key(), as_dict=True)
    doc = {"keys": [{**pub, "kid": "k1", "use": "sig", "alg": "RS256"}]}
    jwks = CachedJwks("https://idp.test/jwks", min_refresh=0, fetch=lambda _u: doc)
    app = FastAPI()
    app.add_exception_handler(AppError, app_error_handler)
    app.include_router(router, prefix="/v1")
    validator = TokenValidator(ValidatorConfig(issuer=ISS, audience=AUD), jwks.get_key)
    app.dependency_overrides[deps.get_token_validator] = lambda: validator
    return TestClient(app)


def _get(client: TestClient, tok: str) -> Any:
    return client.get("/v1/me", headers={"Authorization": f"Bearer {tok}"})


def test_sec_id_04_rs256_token_is_the_accepted_baseline(client: TestClient) -> None:
    tok = jwt.encode(_claims(), KEY, "RS256", {"kid": "k1"})
    assert _get(client, tok).status_code == 200


def test_sec_id_04_alg_none_is_rejected(client: TestClient) -> None:
    unsigned = f"{_b64({'alg': 'none', 'kid': 'k1'})}.{_b64(_claims())}."
    assert _get(client, unsigned).status_code == 401


def test_sec_id_04_hmac_signed_token_is_rejected(client: TestClient) -> None:
    # alg-confusion family: a symmetric alg must never be accepted for an asymmetric issuer
    tok = jwt.encode(_claims(), "x" * 32, "HS256", {"kid": "k1"})
    assert _get(client, tok).status_code == 401


def test_sec_id_04_token_without_kid_is_rejected(client: TestClient) -> None:
    assert _get(client, jwt.encode(_claims(), KEY, "RS256")).status_code == 401


def test_sec_ap_09_401_gives_the_same_generic_answer_for_every_failure(
    client: TestClient,
) -> None:
    no_exp = {k: v for k, v in _claims().items() if k != "exp"}
    toks = [
        jwt.encode(_claims(exp=int(time.time()) - 3600), KEY, "RS256", {"kid": "k1"}),  # expired
        jwt.encode(no_exp, KEY, "RS256", {"kid": "k1"}),  # missing exp
        jwt.encode(_claims(), KEY, "RS256", {"kid": "nope"}),  # unknown kid
        jwt.encode(_claims(iss="https://evil.test"), KEY, "RS256", {"kid": "k1"}),
        jwt.encode(_claims(exp=int(time.time()) + 3600), KEY, "RS256", {"kid": "k1"}),  # too long
        jwt.encode(
            {k: v for k, v in _claims().items() if k != "iat"}, KEY, "RS256", {"kid": "k1"}
        ),  # missing iat
    ]
    details = set()
    for t in toks:
        r = _get(client, t)
        assert r.status_code == 401
        for hint in ("Signature", "PyJWT", "Traceback", "kid", "iss"):
            assert hint not in r.text, hint
        details.add(r.json()["detail"])
    assert len(details) == 1  # no oracle for which check failed


def test_sec_id_04_token_lifetime_is_capped_at_15_minutes(client: TestClient) -> None:
    now = int(time.time())
    ok = _claims(iat=now, exp=now + 900)
    long = _claims(iat=now, exp=now + 901)
    assert _get(client, jwt.encode(ok, KEY, "RS256", {"kid": "k1"})).status_code == 200
    assert _get(client, jwt.encode(long, KEY, "RS256", {"kid": "k1"})).status_code == 401
