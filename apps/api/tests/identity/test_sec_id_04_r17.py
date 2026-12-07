"""SEC-ID-04 (R17-05): a refresh token (or any non-access token) is never accepted as a bearer."""

import time
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from medilens.modules.identity.application.token_validator import TokenValidator, ValidatorConfig
from medilens.shared.auth import InvalidToken

ISS, AUD, CID = "https://idp.test/realms/medilens", "medilens-api", "web-1"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _tok(**over: Any) -> str:
    now = int(time.time())
    claims = {"sub": "u1", "iss": ISS, "aud": AUD, "client_id": CID, "iat": now, "exp": now + 300}
    return jwt.encode({**claims, **over}, KEY, "RS256", {"kid": "k1"})


@pytest.mark.parametrize("client_ids", [(), (CID,)], ids=["audience-profile", "cognito-profile"])
@pytest.mark.parametrize("use", ["refresh", "id", "bogus"])
def test_non_access_token_use_is_rejected(client_ids: tuple[str, ...], use: str) -> None:
    v = TokenValidator(
        ValidatorConfig(issuer=ISS, audience=AUD, client_ids=client_ids),
        lambda _k: KEY.public_key(),
    )
    with pytest.raises(InvalidToken):
        v.validate(_tok(token_use=use))


@pytest.mark.parametrize("client_ids", [(), (CID,)], ids=["audience-profile", "cognito-profile"])
def test_access_token_control_is_accepted(client_ids: tuple[str, ...]) -> None:
    v = TokenValidator(
        ValidatorConfig(issuer=ISS, audience=AUD, client_ids=client_ids),
        lambda _k: KEY.public_key(),
    )
    assert v.validate(_tok(token_use="access")).sub == "u1"
