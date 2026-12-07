"""Regression tests for the S12-T117 DAST/fuzz contract drift (fixed in S14-T133)."""

import re

from fastapi.testclient import TestClient
from medilens.core.config import Settings
from medilens.main import create_app

CLIENT = TestClient(create_app(Settings(env="local")), raise_server_exceptions=False)
SPEC = CLIENT.get("/openapi.json").json()


def _ops():
    for path, item in SPEC["paths"].items():
        for method, op in item.items():
            yield path, method, op


def test_validation_errors_documented_as_400_not_default_422() -> None:
    # Runtime answers 400 problem+json (core/errors.py); the spec must agree (schemathesis ST103).
    for path, method, op in _ops():
        r = op["responses"]
        assert r.get("422", {}).get("description") != "Validation Error", (method, path)
        if op.get("parameters") or op.get("requestBody"):
            assert "400" in r, (method, path)


def test_400_documented_where_baseline_found_drift() -> None:
    paths = SPEC["paths"]
    assert "400" in paths["/v1/shares/{share_id}"]["delete"]["responses"]
    assert "400" in paths["/v1/admin/break-glass"]["post"]["responses"]
    assert "404" in paths["/v1/admin/break-glass"]["post"]["responses"]  # R11-06 ST103


def test_domain_422_kept() -> None:
    # extraction/confirm documents its own 422 (low-confidence fields); not a validation error.
    r = SPEC["paths"]["/v1/documents/{document_id}/confirm"]["post"]["responses"]
    assert "422" in r and "400" in r


def test_405_allow_lists_every_method_of_the_path() -> None:
    # Starlette reports only the first partially matching route (schemathesis ST205).
    r = CLIENT.options("/v1/me")
    documented = {m.upper() for m in SPEC["paths"]["/v1/me"]}
    allow = set(r.headers["allow"].replace(" ", "").split(","))
    assert r.status_code == 405
    assert documented <= allow and "OPTIONS" not in allow  # HEAD is implied by GET
    assert r.headers["content-type"].startswith("application/problem+json")


def test_unknown_route_is_problem_details() -> None:
    r = CLIENT.get("/nope")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")


def test_db_data_error_is_400_not_500() -> None:
    # Fuzz found NUL bytes / out-of-range ints reaching Postgres -> 500 (S14-T133 retest).
    from sqlalchemy.exc import DataError

    app = create_app(Settings(env="local"))

    def boom() -> None:
        raise DataError("INSERT ...", {"v": "\x00"}, Exception("text fields cannot contain NUL"))

    app.add_api_route("/boom", boom)
    r = TestClient(app, raise_server_exceptions=False).get("/boom")
    assert r.status_code == 400
    assert r.headers["content-type"].startswith("application/problem+json")
    assert "NUL" not in r.text and "INSERT" not in r.text  # never echo SQL or values


def _schema(name: str) -> dict:
    return SPEC["components"]["schemas"][name]


def test_erase_confirmation_schema_states_the_phrase() -> None:
    # R11-06 ST202: schema accepted "" but the handler only accepts the exact phrase.
    from medilens.modules.identity.domain.dsr import CONFIRM_PHRASE

    p = _schema("EraseIn")["properties"]["confirmation"]
    assert re.fullmatch(p["pattern"], CONFIRM_PHRASE) and not re.fullmatch(p["pattern"], "")


def test_report_observed_at_rejects_numbers_accepts_iso_json() -> None:
    # R11-06 ST201: `observed_at: 0` (epoch) was accepted though the schema says a date-time string.
    import pytest
    from medilens.modules.clinical.api.router import ReportIn
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        ReportIn.model_validate({"text": "x", "observed_at": 0})
    assert ReportIn.model_validate({"text": "x", "observed_at": "2026-01-02T03:04:05Z"})
    assert ReportIn.model_validate_json('{"text": "x", "observed_at": "2026-01-02T03:04:05Z"}')


def test_sse_event_schema_is_event_and_data() -> None:
    # R11-06 ST108: events are parsed as {event, data}; the spec said plain string.
    r = SPEC["paths"]["/v1/documents/{document_id}/events"]["get"]["responses"]["200"]
    s = r["content"]["text/event-stream"]["schema"]
    assert s["type"] == "object" and {"event", "data"} <= set(s["properties"])


def test_report_text_schema_rejects_blank() -> None:
    # R11-06 ST202: text "" was schema-valid but 400 at runtime.
    p = _schema("ReportIn")["properties"]["text"]
    assert p.get("minLength", 0) >= 1 and "pattern" in p


def test_profile_region_code_schema_lists_known_regions() -> None:
    # R11-06 ST202: region_code "" was schema-valid but 400 at runtime.
    from medilens.modules.patient.infra.regions import region_codes

    for name in ("OrganStatusItem", "DeviceItem"):
        assert set(_schema(name)["properties"]["region_code"]["enum"]) == set(region_codes())
