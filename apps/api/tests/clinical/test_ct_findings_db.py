"""S23-T224 against PostgreSQL + RLS (Testcontainers, run by CI). Synthetic data only."""

import json
from typing import Any
from uuid import UUID

import pytest
from medilens.core.config import get_settings
from sqlalchemy import text

from .conftest import Env
from .test_ct_link import ct, item


@pytest.fixture(autouse=True)
def ct_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "ct_enabled", True)


def confirmed_run(env: Env, raw: dict[str, Any], doc: UUID | None = None) -> UUID:
    with env.engine.begin() as c:
        if doc is None:
            doc = c.execute(
                text(
                    "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime) "
                    "VALUES (:p, 'k-ct', '', 'application/zip') RETURNING id"
                ),
                {"p": env.alice_profile},
            ).scalar_one()
        c.execute(
            text(
                "INSERT INTO clinical.extraction_runs (profile_id, document_id, status, raw_output) "
                "VALUES (:p, :d, 'confirmed', CAST(:raw AS jsonb))"
            ),
            {"p": env.alice_profile, "d": doc, "raw": json.dumps(raw)},
        )
    return doc


def get(env: Env, qs: str = "") -> Any:
    return env.client.get(f"/v1/profiles/{env.alice_profile}/ct-findings{qs}")


def test_report_findings_placed_on_the_same_series_mesh(env: Env) -> None:
    report = confirmed_run(
        env,
        ct(item("kidney_l", "left"), item("liver"), item("spleen", assertion="absent")),
        env.doc,
    )
    series = confirmed_run(env, {"mesh_regions": ["kidney_l"], "provenance": "segmentation"})
    r = get(env, f"?report_id={report}&series_id={series}")
    assert r.status_code == 200, r.text
    got = {f["region_code"]: f["mesh_ref"] for f in r.json()["findings"]}
    assert got == {"kidney_l": "kidney_l", "liver": None}


def test_stub_mesh_never_counts_as_the_users_scan(env: Env) -> None:
    confirmed_run(env, ct(item("kidney_l", "left")), env.doc)
    stub = confirmed_run(env, {"mesh_regions": ["kidney_l"], "provenance": "stub"})
    assert [f["mesh_ref"] for f in get(env, f"?series_id={stub}").json()["findings"]] == [None]


def test_other_user_and_anonymous_are_denied(env: Env) -> None:
    confirmed_run(env, ct(item("liver")), env.doc)
    env.current["sub"] = "bob"
    denied = get(env)
    assert denied.status_code == 404 and "liver" not in denied.text
    assert env.anon.get(f"/v1/profiles/{env.alice_profile}/ct-findings").status_code == 401
