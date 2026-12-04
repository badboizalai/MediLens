"""GET /v1/profiles/{profile_id}/export/fhir against Postgres with RLS (S25-T241). Synthetic."""

from uuid import uuid4

from .conftest import CARDIOLOGY, ONCOLOGY, Env

PATHS = {"primary.size_mm": "22.5", "metastases[0].site": "liver"}


def url(env: Env) -> str:
    return f"/v1/profiles/{env.alice_profile}/export/fhir"


def test_owner_gets_confirmed_data_as_fhir_bundle_and_export_is_audited(env: Env) -> None:
    env.run(ONCOLOGY, PATHS)
    assert env.confirm() == 204
    env.run(CARDIOLOGY)  # never confirmed: must not be exported
    assert (
        env.client.post(
            f"/v1/profiles/{env.alice_profile}/reported-findings", json={"text": "dau than phai"}
        ).status_code
        == 201
    )
    r = env.client.get(url(env))
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/fhir+json")
    b = r.json()
    assert b["resourceType"] == "Bundle" and b["type"] == "collection"
    kinds = [e["resource"]["resourceType"] for e in b["entry"]]
    assert kinds == ["Patient", "Condition", "Condition", "Condition", "Condition"]  # no LVEF
    tags = {e["resource"]["meta"]["tag"][0]["code"] for e in b["entry"][1:]}
    assert tags == {"record", "patient_reported"}
    sites = [
        s["coding"][0]["code"] for e in b["entry"][1:] for s in e["resource"].get("bodySite", [])
    ]
    assert {"lung_left_upper", "liver"} <= set(sites)
    assert str(env.alice_profile) not in r.text
    assert env.query(
        "SELECT actor_id IS NOT NULL, resource_id FROM audit.audit_events "
        "WHERE action = 'clinical.fhir_export'"
    ) == [(True, env.alice_profile)]


def test_other_user_is_404(env: Env) -> None:
    env.current["sub"] = "bob"
    assert env.client.get(url(env)).status_code == 404
    assert env.client.get(f"/v1/profiles/{uuid4()}/export/fhir").status_code == 404
    env.current["sub"] = "stranger"
    assert env.client.get(url(env)).status_code == 404
    assert env.query(
        "SELECT count(*) FROM audit.audit_events WHERE action = 'clinical.fhir_export'"
    ) == [(0,)]


def test_unauthenticated_is_401(env: Env) -> None:
    r = env.anon.get(url(env))
    assert r.status_code == 401
    assert r.headers["content-type"].startswith("application/problem+json")
