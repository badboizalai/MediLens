"""SEC-AP-01 / SEC-AZ-07 mass-assignment defence: every request body object rejects unknown fields (R14-08)."""

import pytest
from fastapi.testclient import TestClient
from medilens.core.config import Settings
from medilens.main import create_app

CLIENT = TestClient(create_app(Settings(env="local")), raise_server_exceptions=False)
SPEC = CLIENT.get("/openapi.json").json()
SCHEMAS = SPEC["components"]["schemas"]
BODIES = [
    (method, path, op["requestBody"]["content"]["application/json"]["schema"])
    for path, item in SPEC["paths"].items()
    for method, op in item.items()
    if "requestBody" in op
]


def _objects(schema, seen=()):
    """Yield (name, object schema) for the schema and every nested object it reaches."""
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        if name not in seen:
            yield from _objects(SCHEMAS[name], (*seen, name))
        return
    if schema.get("type") == "object" or "properties" in schema:
        yield "/".join(seen), schema
    for sub in (
        *schema.get("properties", {}).values(),
        *([schema["items"]] if "items" in schema else []),
    ):
        yield from _objects(sub, seen)
    for sub in (*schema.get("anyOf", []), *schema.get("allOf", [])):
        yield from _objects(sub, seen)


def test_request_bodies_exist() -> None:
    assert len(BODIES) >= 10


@pytest.mark.parametrize(
    ("method", "path", "schema"), BODIES, ids=lambda v: v if isinstance(v, str) else ""
)
def test_request_body_rejects_unknown_fields(method, path, schema) -> None:
    objs = list(_objects(schema))
    assert objs, (method, path)
    for name, obj in objs:
        assert obj.get("additionalProperties") is False, (method, path, name)
