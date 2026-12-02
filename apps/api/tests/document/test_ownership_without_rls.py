"""BUG-17: ownership holds in the app layer even when the DB login bypasses RLS."""

from .conftest import Env
from .test_page_image import FakePages, pages  # noqa: F401  (fixture)
from .test_upload import upload


def test_foreign_document_is_404_with_rls_bypassed(env: Env, pages: FakePages) -> None:  # noqa: F811
    doc_id = upload(env)  # alice's, uploaded file in place
    env.rls["on"] = False  # superuser session: RLS does not filter anything
    env.as_user("bob")
    assert env.client.get(f"/v1/documents/{doc_id}").status_code == 404
    assert env.client.get(f"/v1/documents/{doc_id}/pages/1/image").status_code == 404
    assert env.client.get(f"/v1/documents/{doc_id}/events").status_code == 404
    assert env.client.post(f"/v1/documents/{doc_id}/complete").status_code == 404
    assert env.query("SELECT status FROM clinical.documents") == [("uploaded-pending",)]
    assert env.query("SELECT count(*) FROM clinical.outbox") == [(0,)]

    env.as_user("alice")  # the owner still works without RLS
    assert env.client.get(f"/v1/documents/{doc_id}").status_code == 200
