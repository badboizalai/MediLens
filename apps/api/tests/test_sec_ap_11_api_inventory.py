"""SEC-AP-11: API versioning with deprecation, and an API inventory that cannot drift silently.

INVENTORY is the reviewed list of every operation the app serves. Adding, removing or renaming an
endpoint fails here until the list is edited in the same PR, so
the change is visible in review and the authz/route-matrix tests get a prompt to cover it.
"""

from fastapi.testclient import TestClient
from medilens.core.config import Settings
from medilens.main import create_app

INVENTORY = {
    "GET /healthz",
    "GET /readyz",
    "POST /v1/admin/break-glass",
    "GET /v1/admin/break-glass/{grant_id}/documents",
    "GET /v1/admin/stats",
    "DELETE /v1/ct-uploads/{upload_id}",
    "POST /v1/ct-uploads/{upload_id}/complete",
    "POST /v1/ct-uploads/{upload_id}/parts:presign",
    "GET /v1/documents/{document_id}",
    "POST /v1/documents/{document_id}/complete",
    "POST /v1/documents/{document_id}/confirm",
    "GET /v1/documents/{document_id}/events",
    "GET /v1/documents/{document_id}/fields",
    "PATCH /v1/documents/{document_id}/fields/{field_id}",
    "GET /v1/documents/{document_id}/pages/{page_no}/image",
    "GET /v1/flags",
    "DELETE /v1/me",
    "GET /v1/me",
    "GET /v1/me/consents",
    "POST /v1/me/consents/{consent_type}",
    "POST /v1/me/consents/{consent_type}/withdraw",
    "POST /v1/me/sessions/revoke",
    "GET /v1/me/export",
    "GET /v1/profiles/{profile_id}/anatomy",
    "PUT /v1/profiles/{profile_id}/anatomy",
    "GET /v1/profiles/{profile_id}/ct-findings",
    "POST /v1/profiles/{profile_id}/ct-uploads",
    "POST /v1/profiles/{profile_id}/documents",
    "GET /v1/profiles/{profile_id}/export/fhir",
    "GET /v1/profiles/{profile_id}/findings",
    "POST /v1/profiles/{profile_id}/knowledge/search",
    "POST /v1/profiles/{profile_id}/reported-findings",
    "GET /v1/profiles/{profile_id}/shares",
    "POST /v1/profiles/{profile_id}/shares",
    "GET /v1/shared/{share_id}",
    "GET /v1/shared/{share_id}/findings",
    "DELETE /v1/shares/{share_id}",
}
UNVERSIONED_OK = {"/healthz", "/readyz"}  # liveness probes for the load balancer, no data
APP = create_app(Settings(env="local"))
SPEC = TestClient(APP, raise_server_exceptions=False).get("/openapi.json").json()


def _ops(spec: dict) -> set[str]:
    return {f"{m.upper()} {p}" for p, item in spec["paths"].items() for m in item}


def _unversioned(spec: dict) -> set[str]:
    return (
        {o.split(" ", 1)[1] for o in _ops(spec)}
        - UNVERSIONED_OK
        - {p for p in spec["paths"] if p.startswith("/v1/")}
    )


def _deprecated_without_sunset(spec: dict) -> set[str]:
    """Deprecated operations must document the Deprecation and Sunset response headers."""
    bad = set()
    for path, item in spec["paths"].items():
        for method, op in item.items():
            headers = {h.lower() for r in op["responses"].values() for h in r.get("headers", {})}
            if op.get("deprecated") and not {"deprecation", "sunset"} <= headers:
                bad.add(f"{method.upper()} {path}")
    return bad


def test_the_openapi_document_matches_the_reviewed_inventory_exactly():
    # Routes hidden from OpenAPI are caught by authz/test_route_matrix.py::test_every_route_is_classified.
    assert _ops(SPEC) == INVENTORY


def test_every_data_endpoint_is_versioned_under_v1():
    assert not _unversioned(SPEC)


def test_no_operation_is_deprecated_without_announcing_its_sunset():
    assert not _deprecated_without_sunset(SPEC)


def test_the_rules_flag_violations_on_a_synthetic_spec():
    ok = {"responses": {"200": {"headers": {"Deprecation": {}, "Sunset": {}}}}}
    spec = {
        "paths": {
            "/v1/a": {"get": {"deprecated": True, "responses": {"200": {}}}},
            "/v1/b": {"get": {"deprecated": True, **ok}},
            "/api/c": {"post": {"responses": {"200": {}}}},
        }
    }
    assert _unversioned(spec) == {"/api/c"}
    assert _deprecated_without_sunset(spec) == {"GET /v1/a"}
