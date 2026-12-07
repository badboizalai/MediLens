"""S18-T174: organ_status, devices and variants on the patient profile (plan 27.4)."""

import uuid

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from tests.patient.conftest import Env

GOOD = {
    "organ_status": [
        {"region_code": "kidney_l", "status": "resected", "since_year": 2019, "source": "record"}
    ],
    "devices": [{"kind": "stent", "region_code": "heart_lv", "source": "patient_reported"}],
    "variants": [{"code": "single_kidney", "note": "synthetic note", "source": "record"}],
}
EMPTY: dict[str, list] = {"organ_status": [], "devices": [], "variants": []}


def url(profile: uuid.UUID) -> str:
    return f"/v1/profiles/{profile}/anatomy"


def test_defaults_are_empty_lists(env: Env) -> None:
    r = env.client.get(url(env.alice_profile))
    assert r.status_code == 200
    assert r.json() == EMPTY


def test_put_get_round_trip_and_audit(env: Env) -> None:
    r = env.client.put(url(env.alice_profile), json=GOOD)
    assert r.status_code == 200, r.text
    assert r.json()["organ_status"][0]["since_year"] == 2019
    again = env.client.get(url(env.alice_profile)).json()
    assert again["devices"][0]["kind"] == "stent"
    assert again["variants"][0]["note"] == "synthetic note"
    audit = env.query(
        "SELECT action, resource_type, resource_id FROM audit.audit_events "
        "WHERE action = 'profile.anatomy.update'"
    )
    assert audit == [("profile.anatomy.update", "profile", env.alice_profile)]


def test_put_replaces_lists(env: Env) -> None:
    env.client.put(url(env.alice_profile), json=GOOD)
    env.client.put(url(env.alice_profile), json=EMPTY)
    assert env.client.get(url(env.alice_profile)).json() == EMPTY


@pytest.mark.parametrize(
    "field,item",
    [
        ("organ_status", {"region_code": "not_a_region", "status": "resected", "source": "record"}),
        ("organ_status", {"region_code": "kidney_l", "status": "gone", "source": "record"}),
        ("organ_status", {"region_code": "kidney_l", "status": "present", "source": "guess"}),
        (
            "organ_status",
            {
                "region_code": "kidney_l",
                "status": "present",
                "since_year": 1700,
                "source": "record",
            },
        ),
        ("devices", {"kind": "robot", "region_code": "heart_lv", "source": "record"}),
        ("devices", {"kind": "stent", "region_code": "nope", "source": "record"}),
        ("variants", {"code": "extra_head", "source": "record"}),
        ("variants", {"code": "other", "note": "x" * 201, "source": "record"}),
    ],
)
def test_invalid_input_is_problem_details_400(env: Env, field: str, item: dict) -> None:
    # The API maps request validation to 400 problem+json (core/errors.py), not FastAPI's 422.
    r = env.client.put(url(env.alice_profile), json={**EMPTY, field: [item]})
    assert r.status_code == 400
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["errors"][0]["field"].startswith(field)
    assert env.client.get(url(env.alice_profile)).json() == EMPTY  # nothing stored


def test_other_users_profile_is_404_and_unchanged(env: Env) -> None:
    for call in (
        lambda: env.client.get(url(env.bob_profile)),
        lambda: env.client.put(url(env.bob_profile), json=GOOD),
        lambda: env.client.get(url(uuid.uuid4())),
    ):
        r = call()
        assert r.status_code == 404
        assert r.headers["content-type"].startswith("application/problem+json")
    rows = env.query(
        "SELECT devices FROM identity.patient_profiles WHERE id = :p", p=env.bob_profile
    )
    assert rows == [([],)]


def test_anonymous_is_401(env: Env) -> None:
    assert env.anon.get(url(env.alice_profile)).status_code == 401
    assert env.anon.put(url(env.alice_profile), json=GOOD).status_code == 401


def test_migration_0014_down_and_up(env: Env, alembic_cfg: Config) -> None:
    cols = (
        "SELECT column_name FROM information_schema.columns WHERE table_schema = 'identity' "
        "AND table_name = 'patient_profiles' AND column_name IN "
        "('organ_status','devices','variants')"
    )
    assert len(env.query(cols)) == 3
    env.engine.dispose()
    command.downgrade(alembic_cfg, "0013")
    assert env.query(cols) == []
    command.upgrade(alembic_cfg, "head")
    assert len(env.query(cols)) == 3
    with env.engine.connect() as c:  # rows that predate the migration get empty lists
        assert c.execute(text("SELECT organ_status FROM identity.patient_profiles")).first() == (
            [],
        )


def test_viewer_open_recorded_once_per_day(env: Env) -> None:
    env.client.get(url(env.alice_profile))
    env.client.get(url(env.alice_profile))
    assert env.query("SELECT profile_id FROM identity.viewer_opens") == [(env.alice_profile,)]


def test_viewer_open_not_recorded_for_foreign_or_anonymous(env: Env) -> None:
    assert env.client.get(url(env.bob_profile)).status_code == 404
    assert env.anon.get(url(env.alice_profile)).status_code == 401
    assert env.query("SELECT 1 FROM identity.viewer_opens") == []


def test_viewer_open_failure_does_not_break_the_read(env: Env) -> None:
    with env.engine.begin() as c:  # an invalid insert: the table is gone
        c.execute(text("ALTER TABLE identity.viewer_opens RENAME TO viewer_opens_x"))
    try:
        assert env.client.get(url(env.alice_profile)).status_code == 200
    finally:
        with env.engine.begin() as c:
            c.execute(text("ALTER TABLE identity.viewer_opens_x RENAME TO viewer_opens"))


def test_viewer_open_commit_failure_is_swallowed(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(self: Session) -> None:
        raise SQLAlchemyError("synthetic commit failure")

    monkeypatch.setattr(Session, "commit", boom)
    r = env.client.get(url(env.alice_profile))
    assert r.status_code == 200 and r.json() == EMPTY
