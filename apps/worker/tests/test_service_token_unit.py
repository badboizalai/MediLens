"""Service-token verifier: forged, expired, replayed and malformed tokens are all refused."""

import pytest
from medilens_worker.extraction.service_token import (
    MAX_TTL_S,
    TokenError,
    Verifier,
    _b64,
    _sign,
    bearer,
    mint,
)

S, AUD, T0 = "s3cret", "worker", 1_000_000.0


def _v(secret=S):
    return Verifier(secret, AUD)


def _tok(**kw):
    return mint(S, caller="api", audience=AUD, now=T0, **kw)


def test_valid_token_returns_claims_and_scope():
    c = _v().verify(_tok(tenants=["t1"], profiles=["p1"]), now=T0 + 1)
    assert (c["iss"], c["tenants"], c["profiles"]) == ("api", ["t1"], ["p1"])


def test_replay_is_rejected_until_expiry_then_nonce_is_pruned():
    v, t = _v(), _tok(ttl_s=10)
    v.verify(t, now=T0)
    with pytest.raises(TokenError, match="replayed"):
        v.verify(t, now=T0 + 1)
    with pytest.raises(TokenError, match="expired"):
        v.verify(t, now=T0 + 10)
    v.verify(mint(S, caller="api", audience=AUD, now=T0 + 11), now=T0 + 11)
    assert len(v._seen) == 1  # expired nonce pruned


def test_unconfigured_verifier_fails_closed():
    with pytest.raises(TokenError, match="not configured"):
        _v("").verify(_tok(), now=T0)


def test_wrong_secret_and_tampered_payload_are_bad_signature():
    with pytest.raises(TokenError, match="bad signature"):
        _v("other").verify(_tok(), now=T0)
    payload, sig = _tok().split(".")
    with pytest.raises(TokenError, match="bad signature"):
        _v().verify(payload + "A." + sig, now=T0)


def test_wrong_audience_rejected():
    t = mint(S, caller="api", audience="other", now=T0)
    with pytest.raises(TokenError, match="wrong audience"):
        _v().verify(t, now=T0)


@pytest.mark.parametrize("tok", ["", "nodot", "a.b.c", "x."])
def test_malformed_tokens(tok):
    with pytest.raises(TokenError):
        _v().verify(tok, now=T0)


@pytest.mark.parametrize("raw", [b"not json", b'{"exp":1}'])
def test_signed_but_non_json_or_missing_claims_is_malformed(raw):
    p = _b64(raw)
    with pytest.raises(TokenError, match="malformed"):
        _v().verify(f"{p}.{_sign(S, p)}", now=T0)


def test_empty_caller_is_malformed():
    t = mint(S, caller="", audience=AUD, now=T0)
    with pytest.raises(TokenError, match="malformed"):
        _v().verify(t, now=T0)


def test_future_dated_beyond_skew_rejected_within_skew_ok():
    t = _tok()
    with pytest.raises(TokenError, match="invalid lifetime"):
        _v().verify(t, now=T0 - 31)
    _v().verify(t, now=T0 - 30)


@pytest.mark.parametrize("ttl", [0, -1, MAX_TTL_S + 1])
def test_mint_rejects_bad_ttl(ttl):
    with pytest.raises(ValueError, match="ttl_s"):
        mint(S, caller="api", audience=AUD, ttl_s=ttl)


def test_mint_requires_secret():
    with pytest.raises(ValueError, match="secret"):
        mint("", caller="api", audience=AUD)


@pytest.mark.parametrize("h", ["", "Bearer", "Bearer ", "Basic abc", "abc"])
def test_bearer_rejects_missing_or_wrong_scheme(h):
    with pytest.raises(TokenError):
        bearer(h)


def test_bearer_extracts_token_case_insensitive():
    assert bearer("bearer abc.def") == "abc.def"
