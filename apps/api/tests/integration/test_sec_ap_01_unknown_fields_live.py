"""SEC-AP-01 / SEC-AZ-07 (F2) live evidence: every mutating route rejects an unknown JSON field.

Complements the schema-level tests/test_request_dtos_forbid_extra.py with real requests: the app
from `create_app` over a throwaway PostgreSQL (Testcontainers, skips without Docker), an
authenticated owner of a synthetic profile, and routes enumerated from the app's own OpenAPI
(derived from `app.routes`) so the list cannot drift. Contract: 400 problem+json naming the field.

Per JSON-body route: a minimal valid body is sent first (control: must NOT be a validation 400, so
the fixture is sound), then the same body plus one unknown field (must be a 400 naming it).
Mutating routes without a JSON body are skipped explicitly with the reason.
"""

from collections.abc import Iterator
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from medilens.core.config import Settings, get_settings
from medilens.core.db import make_engine, make_session_factory
from medilens.main import create_app
from medilens.modules.admin.api import router as admin_api
from medilens.modules.admin.api.router import admin_role
from medilens.modules.clinical.api import router as clinical_api
from medilens.modules.document.api import router as doc_api
from medilens.modules.extraction.api import router as extraction_api
from medilens.modules.identity.api import router as id_router
from medilens.modules.knowledge.api import router as knowledge_api
from medilens.modules.patient.api import router as patient_api
from medilens.modules.sharing.api import router as sharing_api
from medilens.shared.auth import Principal, get_current_user
from sqlalchemy import event, text

from tests.db.conftest import (  # noqa: F401  (Testcontainers fixtures)
    alembic_cfg,
    migrated_url,
    pg_url,
)

UNKNOWN = "zz_unknown_field"
APP = create_app(Settings(env="local"))
SPEC = APP.openapi()
SCHEMAS = SPEC["components"]["schemas"]
MUTATING = [
    (method.upper(), path, op)
    for path, item in SPEC["paths"].items()
    for method, op in item.items()
    if method in ("post", "put", "patch")
]
WITH_BODY = [
    (m, p, op["requestBody"]["content"]["application/json"]["schema"])
    for m, p, op in MUTATING
    if "application/json" in op.get("requestBody", {}).get("content", {})
]
NO_BODY = [(m, p) for m, p, op in MUTATING if "requestBody" not in op]


def minimal(schema: dict) -> object:
    """Smallest synthetic value satisfying the schema (required properties only)."""
    if "$ref" in schema:
        return minimal(SCHEMAS[schema["$ref"].rsplit("/", 1)[-1]])
    if "anyOf" in schema:
        return minimal(schema["anyOf"][0])
    if schema.get("examples"):
        return schema["examples"][0]
    kind = schema.get("type")
    if kind == "object":
        props = schema.get("properties", {})
        return {k: minimal(props[k]) for k in schema.get("required", [])}
    if kind == "array":
        return [minimal(schema["items"])] * schema.get("minItems", 0)
    if kind == "integer":
        return int(schema.get("minimum", schema.get("exclusiveMinimum", 0) + 1))
    if kind == "string":
        if schema.get("format") == "uuid":
            return str(uuid4())
        return "x" * max(schema.get("minLength", 1), 1)
    raise AssertionError(f"no synthetic value for {schema}")


@pytest.fixture
def live(
    migrated_url: str,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[tuple[TestClient, dict[str, object], dict]]:
    """(client, path-param values, current principal) for one synthetic owner with a profile."""
    su = make_engine(migrated_url)
    app_engine = make_engine(migrated_url)

    @event.listens_for(app_engine, "begin")
    def _as_app_rw(conn):  # type: ignore[no-untyped-def]
        conn.exec_driver_sql("SET LOCAL ROLE app_rw")  # RLS applies, like the real login role

    monkeypatch.setattr(get_settings(), "ct_enabled", True)  # flagged routes 404 before validation
    sub = f"sub-{uuid4()}"
    with su.begin() as c:
        uid = c.execute(
            text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"),
            {"s": sub},
        ).scalar_one()
        pid = c.execute(
            text("INSERT INTO identity.patient_profiles (owner_user_id) VALUES (:u) RETURNING id"),
            {"u": uid},
        ).scalar_one()
        did = c.execute(
            text(
                "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status) "
                "VALUES (:p, 'k', '', 'image/png', 'uploaded') RETURNING id"
            ),
            {"p": pid},
        ).scalar_one()
    factory = make_session_factory(app_engine)
    app = create_app(Settings(env="local"))
    cur = {"principal": Principal(sub, frozenset())}
    app.dependency_overrides[get_current_user] = lambda: cur["principal"]
    for m in (
        id_router,
        doc_api,
        extraction_api,
        clinical_api,
        knowledge_api,
        sharing_api,
        patient_api,
        admin_api,
    ):
        app.dependency_overrides[m.get_session_factory] = lambda: factory
    params: dict[str, object] = {
        "profile_id": pid,
        "document_id": did,
        "consent_type": "product_analytics",
        "field_id": uuid4(),
        "upload_id": uuid4(),
    }
    yield TestClient(app, raise_server_exceptions=False), params, cur
    su.dispose()
    app_engine.dispose()


def send(live, method: str, path: str, body: dict) -> httpx.Response:
    client, params, cur = live
    role = frozenset({admin_role()}) if path.startswith("/v1/admin/") else frozenset()
    cur["principal"] = Principal(cur["principal"].sub, role)
    url = path.format(**params)
    return client.request(method, url, json=body)


def test_mutating_routes_enumerated() -> None:
    assert len(WITH_BODY) >= 9
    assert len(WITH_BODY) + len(NO_BODY) == len(MUTATING)
    for m, p in NO_BODY:  # reported, not silent: nothing to add a field to
        print(f"SKIPPED {m} {p}: no JSON request body")


@pytest.mark.parametrize(
    ("method", "path", "schema"), WITH_BODY, ids=lambda v: v if isinstance(v, str) else ""
)
def test_unknown_field_rejected_live(live, method, path, schema) -> None:
    body = minimal(schema)
    assert isinstance(body, dict)

    ok = send(live, method, path, body)  # control: the body itself is valid
    is_validation_error = ok.status_code == 400 and ok.json().get("type", "").endswith(
        "/validation"
    )
    assert not is_validation_error, ok.text

    bad = send(live, method, path, {**body, UNKNOWN: "x"})
    assert bad.status_code == 400, (bad.status_code, bad.text)
    assert bad.headers["content-type"].startswith("application/problem+json")
    assert bad.json()["type"].endswith("/validation")
    assert UNKNOWN in {e["field"] for e in bad.json()["errors"]}
