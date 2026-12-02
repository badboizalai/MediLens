"""BUG-17: ownership holds in the app layer even when the DB login bypasses RLS."""

from .conftest import Env


def test_foreign_document_fields_are_404_with_rls_bypassed(env: Env) -> None:
    env.rls["on"] = False  # superuser session: RLS does not filter anything
    env.current["sub"] = "bob"
    base = f"/v1/documents/{env.doc}"
    assert env.client.get(f"{base}/fields").status_code == 404
    r = env.client.patch(f"{base}/fields/{env.low}", json={"user_value": "x"})
    assert r.status_code == 404
    assert env.client.post(f"{base}/confirm").status_code == 404
    assert env.query("SELECT 1 FROM clinical.extraction_fields WHERE user_value IS NOT NULL") == []
    assert env.query("SELECT status FROM clinical.extraction_runs") == [("needs_review",)]
    assert env.query("SELECT count(*) FROM audit.audit_events") == [(0,)]

    env.current["sub"] = "alice"  # the owner still works without RLS
    assert env.client.get(f"{base}/fields").status_code == 200
