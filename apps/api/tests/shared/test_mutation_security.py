"""Behavioural pins for security-critical code, added to kill the surviving mutants found by the
R13-02 mutation run (docs/qa/mutation-2026-12.md). Pure unit tests: fakes, no DB, synthetic data."""

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Annotated
from uuid import UUID, uuid4

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from medilens.core import db
from medilens.core.errors import AppError, app_error_handler
from medilens.core.logging import REDACTED, SENSITIVE_KEYS, drop_phi
from medilens.modules.admin.api.router import admin_role, require_admin
from medilens.modules.document.application.service import UploadService
from medilens.modules.document.domain.models import (
    CONSENT_AI,
    CONSENT_PROCESSING,
    AiConsentRequired,
)
from medilens.modules.sharing.application.service import SharingService
from medilens.modules.sharing.domain.models import Grant, ShareDenied, ShareNotFound
from medilens.shared.auth import (
    InvalidToken,
    Principal,
    get_current_user,
    get_token_validator,
    require_role,
)

# ---------------------------------------------------------------- Principal / bearer / roles


class _Validator:
    def __init__(self, principal: Principal | None = None) -> None:
        self.principal, self.seen = principal, []

    def validate(self, token: str) -> Principal:
        self.seen.append(token)
        if self.principal is None:
            raise InvalidToken
        return self.principal


def _client(validator: _Validator) -> TestClient:
    app = FastAPI()
    app.add_exception_handler(AppError, app_error_handler)
    app.dependency_overrides[get_token_validator] = lambda: validator

    @app.get("/me")
    def me(user: Annotated[Principal, Depends(get_current_user)]) -> dict:
        return {"sub": user.sub}

    @app.get("/doctor")
    def doctor(user: Annotated[Principal, Depends(require_role("doctor", "nurse"))]) -> dict:
        return {"sub": user.sub}

    @app.get("/admin")
    def admin(user: Annotated[Principal, Depends(require_admin)]) -> dict:
        return {"sub": user.sub}

    return TestClient(app)


def test_has_role_is_true_only_for_an_overlap():
    p = Principal("u1", frozenset({"a", "b"}))
    assert p.has_role("a") and p.has_role("x", "b")
    assert not p.has_role("x") and not p.has_role()
    assert not Principal("u1").has_role("a")


@pytest.mark.parametrize(
    "header", [None, "", "Bearer", "Bearer   ", "Basic abc", "abc", "Token abc", "Bearerabc"]
)
def test_missing_or_malformed_authorization_is_401_without_calling_the_validator(header):
    v = _Validator(Principal("u1"))
    r = _client(v).get("/me", headers={} if header is None else {"Authorization": header})
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"  # no error=invalid_token: nothing presented
    assert r.json()["detail"] == "Missing bearer token"
    assert v.seen == []


def test_rejected_token_is_401_invalid_token():
    r = _client(_Validator(None)).get("/me", headers={"Authorization": "Bearer bad"})
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == 'Bearer error="invalid_token"'
    assert r.json()["detail"] == "Invalid or expired token"


@pytest.mark.parametrize("scheme", ["Bearer", "bearer", "BEARER"])
def test_scheme_is_case_insensitive_and_token_is_trimmed(scheme):
    v = _Validator(Principal("u1"))
    r = _client(v).get("/me", headers={"Authorization": f"{scheme}  tok123 "})
    assert r.status_code == 200 and r.json() == {"sub": "u1"}
    assert v.seen == ["tok123"]


def test_require_role_allows_any_listed_role_and_denies_the_rest():
    ok = _client(_Validator(Principal("u1", frozenset({"nurse"}))))
    assert ok.get("/doctor", headers={"Authorization": "Bearer t"}).status_code == 200
    denied = _client(_Validator(Principal("u2", frozenset({"patient"}))))
    r = denied.get("/doctor", headers={"Authorization": "Bearer t"})
    assert r.status_code == 403 and r.json()["detail"] == "Insufficient role"
    assert (
        _client(_Validator(Principal("u3")))
        .get("/doctor", headers={"Authorization": "Bearer t"})
        .status_code
        == 403
    )


def test_require_admin_uses_the_configured_role(monkeypatch):
    h = {"Authorization": "Bearer t"}
    monkeypatch.delenv("MEDILENS_ADMIN_ROLE", raising=False)
    assert admin_role() == "medilens-admin"
    assert (
        _client(_Validator(Principal("a", frozenset({"medilens-admin"}))))
        .get("/admin", headers=h)
        .status_code
        == 200
    )
    r = _client(_Validator(Principal("p", frozenset({"doctor"})))).get("/admin", headers=h)
    assert r.status_code == 403 and r.json()["detail"] == "Admin role required"
    monkeypatch.setenv("MEDILENS_ADMIN_ROLE", "ops")
    assert admin_role() == "ops"
    assert (
        _client(_Validator(Principal("a", frozenset({"ops"})))).get("/admin", headers=h).status_code
        == 200
    )
    assert (
        _client(_Validator(Principal("a", frozenset({"medilens-admin"}))))
        .get("/admin", headers=h)
        .status_code
        == 403
    )


# ---------------------------------------------------------------- log scrubbing (drop_phi)


def test_drop_phi_redacts_every_sensitive_key_case_insensitively():
    event = {k: f"value-{k}" for k in SENSITIVE_KEYS}
    event["Email"], event["PASSWORD"] = "x@example.test", "pw"
    out = drop_phi(None, "info", event)
    assert set(out) == set(event)
    assert all(v == REDACTED for v in out.values())


def test_drop_phi_keeps_safe_keys_and_scrubs_nested_containers():
    out = drop_phi(
        None,
        "info",
        {
            "event": "upload",
            "profile_id": "p-1",
            "count": 3,
            "ctx": {"user": "u", "email": "a@b.test", "deep": {"token": "t", "ok": 1}},
            "rows": [{"name": "n", "id": 1}, ({"ssn": "s"},)],
            7: "int-key",
        },
    )
    assert out == {
        "event": "upload",
        "profile_id": "p-1",
        "count": 3,
        "ctx": {"user": "u", "email": REDACTED, "deep": {"token": REDACTED, "ok": 1}},
        "rows": [{"name": REDACTED, "id": 1}, [{"ssn": REDACTED}]],
        7: "int-key",
    }


def test_drop_phi_does_not_mutate_its_input():
    src = {"email": "a@b.test", "nested": {"text": "t"}}
    drop_phi(None, "info", src)
    assert src == {"email": "a@b.test", "nested": {"text": "t"}}


def test_redacted_marker_is_stable():
    assert REDACTED == "[REDACTED]"


# ---------------------------------------------------------------- RLS scope (db.py)


class _Session:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def execute(self, stmt, params=None):
        self.calls.append((str(stmt), params))


def test_scope_to_profiles_sets_a_transaction_local_comma_list():
    a, b = uuid4(), uuid4()
    s = _Session()
    db.scope_to_profiles(s, [a, str(b)])  # type: ignore[list-item]
    ((sql, params),) = s.calls
    assert sql == "SELECT set_config('app.profile_ids', :ids, true)"
    assert params == {"ids": f"{a},{b}"}


def test_scope_to_profiles_empty_scope_is_an_empty_string_and_generators_work():
    s = _Session()
    db.scope_to_profiles(s, [])
    assert s.calls[0][1] == {"ids": ""}
    one = uuid4()
    db.scope_to_profiles(s, (i for i in [one]))
    assert s.calls[1][1] == {"ids": str(one)}


@pytest.mark.parametrize("bad", ["x", "1; DROP TABLE t", "", "0000"])
def test_scope_to_profiles_rejects_non_uuid_before_touching_the_session(bad):
    s = _Session()
    with pytest.raises(ValueError):
        db.scope_to_profiles(s, [uuid4(), bad])  # type: ignore[list-item]
    assert s.calls == []


class _Engine:
    def __init__(self, bypasses) -> None:
        self.bypasses, self.connected, self.sql = bypasses, 0, ""

    @contextmanager
    def connect(self):
        self.connected += 1
        outer = self

        class Conn:
            def execute(self, stmt):
                outer.sql = str(stmt)
                return SimpleNamespace(scalar=lambda: outer.bypasses)

        yield Conn()


def test_rls_guard_is_skipped_only_for_env_local():
    e = _Engine(True)
    db.assert_rls_enforced(e, "local")  # type: ignore[arg-type]
    assert e.connected == 0


@pytest.mark.parametrize("env", ["dev", "staging", "prod", "Local", ""])
def test_rls_guard_refuses_a_bypassing_login_outside_local(env):
    e = _Engine(True)
    with pytest.raises(RuntimeError) as exc:
        db.assert_rls_enforced(e, env)  # type: ignore[arg-type]
    assert str(exc.value) == (
        "DB login role is a superuser or has BYPASSRLS; refusing to start outside ENV=local"
    )
    assert e.sql == (
        "SELECT bool_or(rolsuper OR rolbypassrls) FROM pg_roles "
        "WHERE rolname IN (current_user, session_user)"
    )


@pytest.mark.parametrize("bypasses", [False, None])
def test_rls_guard_accepts_a_restricted_login(bypasses):
    db.assert_rls_enforced(_Engine(bypasses), "prod")  # type: ignore[arg-type]


# ---------------------------------------------------------------- consent gate (UploadService)


class _Gate:
    def __init__(self, granted: set[str]) -> None:
        self.granted_types, self.asked = granted, []

    def granted(self, subject: str, consent_type: str) -> bool:
        self.asked.append((subject, consent_type))
        return consent_type in self.granted_types


class _Owners:
    def __init__(self, ids: list[UUID]) -> None:
        self.ids = ids

    def owned_profile_ids(self, subject: str) -> list[UUID]:
        return self.ids


class _Repo:
    def __init__(self) -> None:
        self.scoped: list | None = None

    def scope_to(self, ids) -> None:
        self.scoped = ids


def _svc(granted: set[str], owned: list[UUID] | None = None):
    gate, repo = _Gate(granted), _Repo()
    svc = UploadService(None, repo, _Owners(owned or []), None, gate)  # type: ignore[arg-type]
    return svc, gate, repo


@pytest.mark.parametrize(
    "granted",
    [set(), {CONSENT_PROCESSING}, {CONSENT_AI}, {"marketing", "other"}],
)
def test_upload_needs_both_consents(granted):
    svc, gate, _ = _svc(granted)
    with pytest.raises(AiConsentRequired) as exc:
        svc._require_consents("sub-1")
    assert exc.value.detail == "Grant the health-data and AI processing consents to upload."
    assert all(s == "sub-1" for s, _ in gate.asked)


def test_upload_passes_when_both_consents_are_granted_and_asks_for_the_right_types():
    svc, gate, _ = _svc({CONSENT_PROCESSING, CONSENT_AI})
    svc._require_consents("sub-1")
    assert {t for _, t in gate.asked} == {"health_data_processing", "ai_processing_overseas"}


def test_scope_binds_the_repo_to_the_owned_profiles_and_returns_them():
    mine = [uuid4(), uuid4()]
    svc, _, repo = _svc(set(), mine)
    assert svc._scope("sub-1") == mine
    assert repo.scoped == mine


def test_get_hides_a_document_of_another_profile_even_when_the_repo_returns_it():
    mine, other = uuid4(), uuid4()
    doc = SimpleNamespace(profile_id=other)
    svc, _, repo = _svc(set(), [mine])
    repo.get = lambda _id: doc  # a BYPASSRLS login would return it
    from medilens.modules.document.domain.models import DocumentNotFound

    with pytest.raises(DocumentNotFound):
        svc.get("sub-1", uuid4())
    doc.profile_id = mine
    assert svc.get("sub-1", uuid4()) is doc


# ---------------------------------------------------------------- sharing ownership


T0 = datetime(2026, 10, 24, 12, 0, tzinfo=timezone.utc)


class _ShareRepo:
    def __init__(self) -> None:
        self.user, self.owned, self.users = uuid4(), set(), set()
        self.grants: dict[UUID, Grant] = {}
        self.log: list = []
        self.profile_of: dict[UUID, UUID] = {}

    def resolve_user(self, subject):
        return self.user if subject == "owner" else (uuid4() if subject == "grantee" else None)

    def scope_to_owned(self, user_id):
        self.log.append(("scope_to_owned", user_id))

    def owns(self, user_id, profile_id):
        return user_id == self.user and profile_id in self.owned

    def user_exists(self, user_id):
        return user_id in self.users

    def insert(self, profile_id, grantee, scope, expires_at):
        g = Grant(uuid4(), profile_id, grantee, scope, expires_at, None)
        self.grants[g.id] = g
        self.log.append(("insert", scope, expires_at))
        return g

    def list_for(self, profile_id):
        return [g for g in self.grants.values() if g.profile_id == profile_id]

    def share_profile(self, share_id):
        g = self.grants.get(share_id)
        return g.profile_id if g else None

    def revoke(self, share_id, at):
        self.log.append(("revoke", share_id, at))
        return share_id in self.grants

    def grant_for_grantee(self, share_id, user_id):
        g = self.grants.get(share_id)
        return g if g and g.grantee_user_id == user_id else None

    def scope_to(self, profile_id):
        self.log.append(("scope_to", profile_id))

    def findings(self, profile_id, after, limit):
        self.log.append(("findings", profile_id, after, limit))
        return [SimpleNamespace(id=uuid4()) for _ in range(limit)]

    def audit(self, actor_id, action, share_id):
        self.log.append(("audit", action, actor_id, share_id))

    def commit(self):
        self.log.append(("commit",))


class _Authz:
    def __init__(self, permit=True) -> None:
        self.permit, self.args = permit, None

    def is_permitted(self, user_id, action, grant, now):
        self.args = (user_id, action, grant, now)
        return self.permit


def _share(permit=True):
    repo, authz = _ShareRepo(), _Authz(permit)
    return SharingService(repo, authz, clock=lambda: T0), repo, authz


def test_unknown_user_never_reaches_the_grant_lookup():
    svc, repo, _ = _share()
    repo.grant_for_grantee = lambda *_: pytest.fail("looked up a grant for an unknown user")  # type: ignore[method-assign]
    with pytest.raises(ShareNotFound):
        svc.get_share("nobody", uuid4())


def test_unknown_subject_is_not_found_everywhere():
    svc, repo, _ = _share()
    p = uuid4()
    for call in (
        lambda: svc.create("nobody", p, uuid4(), 1),
        lambda: svc.list_shares("nobody", p),
        lambda: svc.revoke("nobody", uuid4()),
    ):
        with pytest.raises(ShareNotFound):
            call()
    assert ("scope_to_owned", repo.user) not in repo.log


def test_create_requires_owning_the_profile_and_an_existing_grantee():
    svc, repo, _ = _share()
    mine, theirs, grantee = uuid4(), uuid4(), uuid4()
    repo.owned = {mine}
    repo.users = {grantee}
    with pytest.raises(ShareNotFound):
        svc.create("owner", theirs, grantee, 1)  # not mine
    with pytest.raises(ShareNotFound):
        svc.create("owner", mine, uuid4(), 1)  # grantee unknown
    assert not any(e[0] == "insert" for e in repo.log)
    g = svc.create("owner", mine, grantee, 5)
    assert (g.profile_id, g.grantee_user_id, g.scope) == (mine, grantee, "findings:read")
    assert g.expires_at == T0 + timedelta(hours=5)
    assert ("scope_to_owned", repo.user) in repo.log
    assert ("audit", "share.create", repo.user, g.id) in repo.log
    assert repo.log[-1] == ("commit",)


@pytest.mark.parametrize(
    "hours,expected", [(0, 1), (-5, 1), (1, 1), (168, 168), (169, 168), (9999, 168)]
)
def test_create_clamps_the_expiry(hours, expected):
    svc, repo, _ = _share()
    mine, grantee = uuid4(), uuid4()
    repo.owned, repo.users = {mine}, {grantee}
    assert svc.create("owner", mine, grantee, hours).expires_at == T0 + timedelta(hours=expected)


def test_list_shares_is_owner_only():
    svc, repo, _ = _share()
    mine, other = uuid4(), uuid4()
    repo.owned, repo.users = {mine}, {uuid4()}
    g = svc.create("owner", mine, next(iter(repo.users)), 1)
    assert svc.list_shares("owner", mine) == [g]
    with pytest.raises(ShareNotFound):
        svc.list_shares("owner", other)


def test_revoke_checks_ownership_and_audits():
    svc, repo, _ = _share()
    mine, grantee = uuid4(), uuid4()
    repo.owned, repo.users = {mine}, {grantee}
    g = svc.create("owner", mine, grantee, 1)
    foreign = uuid4()
    repo.grants[foreign] = Grant(foreign, uuid4(), grantee, "findings:read", T0, None)
    with pytest.raises(ShareNotFound):
        svc.revoke("owner", foreign)  # someone else's share
    with pytest.raises(ShareNotFound):
        svc.revoke("owner", uuid4())  # unknown share
    assert not any(e[0] == "revoke" for e in repo.log)
    repo.log.clear()
    svc.revoke("owner", g.id)
    assert repo.log == [
        ("scope_to_owned", repo.user),
        ("revoke", g.id, T0),
        ("audit", "share.revoke", repo.user, g.id),
        ("commit",),
    ]


def test_revoke_of_an_already_gone_share_is_not_found_and_not_audited():
    svc, repo, _ = _share()
    mine, grantee = uuid4(), uuid4()
    repo.owned, repo.users = {mine}, {grantee}
    g = svc.create("owner", mine, grantee, 1)
    repo.revoke = lambda share_id, at: False  # type: ignore[method-assign]
    repo.log.clear()
    with pytest.raises(ShareNotFound):
        svc.revoke("owner", g.id)
    assert not any(e[:2] == ("audit", "share.revoke") for e in repo.log)


def _grant_to_grantee(svc, repo):
    mine = uuid4()
    repo.owned = {mine}
    # the "grantee" subject resolves to a fresh uuid per call, so pin it
    gid = uuid4()
    repo.resolve_user = lambda s: gid if s == "grantee" else (repo.user if s == "owner" else None)
    repo.users = {gid}
    return mine, gid, svc.create("owner", mine, gid, 2)


def test_only_the_grantee_can_use_a_share_and_a_stranger_sees_not_found():
    svc, repo, authz = _share()
    _, gid, g = _grant_to_grantee(svc, repo)
    assert svc.get_share("grantee", g.id) == g
    assert authz.args == (gid, "read", g, T0)
    for who in ("owner", "nobody"):
        with pytest.raises(ShareNotFound):
            svc.get_share(who, g.id)
    with pytest.raises(ShareNotFound):
        svc.get_share("grantee", uuid4())


def test_denied_share_is_audited_and_committed_before_raising():
    svc, repo, _ = _share(permit=False)
    _, gid, g = _grant_to_grantee(svc, repo)
    repo.log.clear()
    with pytest.raises(ShareDenied):
        svc.get_share("grantee", g.id)
    assert repo.log == [("audit", "share.use_denied", gid, g.id), ("commit",)]


def test_read_findings_scopes_to_the_one_profile_audits_and_pages():
    svc, repo, _ = _share()
    mine, gid, g = _grant_to_grantee(svc, repo)
    repo.log.clear()
    rows, nxt = svc.read_findings("grantee", g.id, None, 2)
    assert len(rows) == 2 and nxt == rows[1].id
    assert repo.log[:3] == [
        ("scope_to", mine),
        ("audit", "share.use", gid, g.id),
        ("findings", mine, None, 3),
    ]
    assert repo.log[-1] == ("commit",)
    cursor = uuid4()
    svc.read_findings("grantee", g.id, cursor, 1)
    assert ("findings", mine, cursor, 2) in repo.log


@pytest.mark.parametrize("limit,asked", [(0, 2), (-3, 2), (100, 101), (500, 101)])
def test_read_findings_clamps_the_page_size(limit, asked):
    svc, repo, _ = _share()
    mine, _, g = _grant_to_grantee(svc, repo)
    repo.log.clear()
    rows, _ = svc.read_findings("grantee", g.id, None, limit)
    assert ("findings", mine, None, asked) in repo.log
    assert len(rows) == asked - 1


def test_last_page_has_no_next_cursor():
    svc, repo, _ = _share()
    _, _, g = _grant_to_grantee(svc, repo)
    repo.findings = lambda p, a, n: [SimpleNamespace(id=uuid4()) for _ in range(n - 1)]  # type: ignore[method-assign]
    rows, nxt = svc.read_findings("grantee", g.id, None, 5)  # exactly a full page, nothing after
    assert len(rows) == 5 and nxt is None
