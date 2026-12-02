"""CONSENT-ENF: grant/list purpose consents (BR-002, Law 91/2025). Needs Docker (Testcontainers)."""

from tests.dsr.conftest import Env

V = {"terms_version": "consent-v0.1-draft"}


def _types(env: Env) -> dict[str, object]:
    return {c["type"]: c for c in env.client.get("/v1/me/consents").json()}


def test_grant_records_terms_version_and_audit(env: Env) -> None:
    r = env.client.post("/v1/me/consents/ai_processing_overseas", json=V)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["type"] == "ai_processing_overseas"
    assert body["terms_version"] == V["terms_version"] and body["withdrawn_at"] is None
    assert env.query(
        "SELECT count(*) FROM audit.audit_events WHERE actor_id=:u AND action='consent.grant'",
        u=env.ids["alice"],
    ) == [(1,)]


def test_grant_is_idempotent_for_same_version(env: Env) -> None:
    env.client.post("/v1/me/consents/data_donation", json=V)
    env.client.post("/v1/me/consents/data_donation", json=V)
    rows = env.query(
        "SELECT count(*) FROM identity.consents WHERE user_id=:u AND type='data_donation'",
        u=env.ids["alice"],
    )
    assert rows == [(1,)]


def test_regrant_after_withdraw_adds_a_row_and_keeps_history(env: Env) -> None:
    env.client.post("/v1/me/consents/product_analytics", json=V)
    assert env.client.post("/v1/me/consents/product_analytics/withdraw").status_code == 200
    assert env.client.post("/v1/me/consents/product_analytics/withdraw").status_code == 200
    assert _types(env)["product_analytics"]["withdrawn_at"] is not None  # type: ignore[index]
    assert env.client.post("/v1/me/consents/product_analytics", json=V).status_code == 200
    assert _types(env)["product_analytics"]["withdrawn_at"] is None  # type: ignore[index]
    rows = env.query(
        "SELECT withdrawn_at IS NULL FROM identity.consents WHERE user_id=:u "
        "AND type='product_analytics' ORDER BY id",
        u=env.ids["alice"],
    )
    assert rows == [(False,), (True,)]


def test_list_shows_current_state_of_own_consents_only(env: Env) -> None:
    env.client.post("/v1/me/consents/ai_processing_overseas", json=V)
    env.current["sub"] = "bob"
    assert "ai_processing_overseas" not in _types(env)
    env.current["sub"] = "alice"
    assert set(_types(env)) == {"health_data_processing", "research_use", "ai_processing_overseas"}


def test_unknown_type_and_missing_version_are_rejected(env: Env) -> None:
    r = env.client.post("/v1/me/consents/research_use", json=V)
    assert r.status_code == 400  # validation is a 400 Problem here
    assert r.headers["content-type"].startswith("application/problem+json")
    assert env.client.post("/v1/me/consents/data_donation", json={}).status_code == 400


def test_consents_need_a_token(env: Env) -> None:
    assert env.anon.get("/v1/me/consents").status_code == 401
    assert env.anon.post("/v1/me/consents/data_donation", json=V).status_code == 401


def test_unknown_account_is_404(env: Env) -> None:
    env.current["sub"] = "nobody"
    assert env.client.get("/v1/me/consents").status_code == 404
    assert env.client.post("/v1/me/consents/data_donation", json=V).status_code == 404
