"""BUG-17: ownership holds in the app layer even when the DB login bypasses RLS."""

from .conftest import Env


def test_foreign_share_revoke_is_404_with_rls_bypassed(env: Env) -> None:
    sid = env.share()  # alice's profile shared with bob
    env.rls["on"] = False  # superuser session: RLS does not filter anything
    for sub in ("bob", "carol"):  # the grantee and a stranger
        env.current["sub"] = sub
        assert env.client.delete(f"/v1/shares/{sid}").status_code == 404
    assert env.query("SELECT revoked_at FROM clinical.share_grants") == [(None,)]

    env.current["sub"] = "alice"  # the owner still works without RLS
    assert env.client.delete(f"/v1/shares/{sid}").status_code == 204
