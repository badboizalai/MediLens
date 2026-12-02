"""CONSENT-ENF / CONSENT-LEGACY: no upload or AI extraction without both active consents
(health_data_processing and ai_processing_overseas). Default-deny: no row means refused."""

from medilens.core.db import make_engine
from sqlalchemy import text

from .conftest import PNG, Env
from .test_upload import outbox, request, upload


def _sql(env: Env, sql: str) -> None:
    engine = make_engine(env.url)
    try:
        with engine.begin() as c:
            c.execute(text(sql))
    finally:
        engine.dispose()


def _withdraw_ai(env: Env) -> None:
    _sql(
        env,
        "UPDATE identity.consents SET withdrawn_at = now() WHERE type = 'ai_processing_overseas'",
    )


def test_upload_refused_when_ai_consent_withdrawn(env: Env) -> None:
    _withdraw_ai(env)
    r = request(env)
    assert r.status_code == 403
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["type"].endswith("ai-consent-required")
    assert env.query("SELECT count(*) FROM clinical.documents") == [(0,)]


def test_upload_refused_when_ai_consent_never_given(env: Env) -> None:
    _sql(env, "DELETE FROM identity.consents")
    assert request(env).status_code == 403


def test_in_flight_upload_is_not_enqueued_after_withdrawal(env: Env) -> None:
    doc_id = upload(env)
    _withdraw_ai(env)
    r = env.client.post(f"/v1/documents/{doc_id}/complete")
    assert r.status_code == 403
    assert outbox(env) == []
    assert env.query("SELECT status FROM clinical.documents") == [("uploaded-pending",)]


def test_other_users_profile_is_still_404_first(env: Env) -> None:
    _withdraw_ai(env)
    assert request(env, profile=env.bob_profile, size_bytes=len(PNG)).status_code == 404


def _refused(env: Env) -> None:
    r = request(env)
    assert r.status_code == 403
    assert r.json()["type"].endswith("ai-consent-required")  # the web consent step recovers
    assert env.query("SELECT count(*) FROM clinical.documents") == [(0,)]


def test_upload_refused_when_health_consent_never_given(env: Env) -> None:
    _sql(env, "DELETE FROM identity.consents WHERE type = 'health_data_processing'")
    _refused(env)


def test_upload_refused_when_health_consent_withdrawn(env: Env) -> None:
    _sql(
        env,
        "UPDATE identity.consents SET withdrawn_at = now() WHERE type = 'health_data_processing'",
    )
    _refused(env)


def test_upload_allowed_with_both_consents_active(env: Env) -> None:
    assert request(env).status_code == 201
